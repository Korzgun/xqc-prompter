"""Zero-dependency bilingual (EN/TR) prompt compiler turning chaotic ideas into Staff-level specs."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any
from xml.sax.saxutils import escape as _xml_escape

from .brain import matching_memory, resolve_aliases
from .context import format_workspace_lines, has_coding_stack

VALID_FORMATS: tuple[str, ...] = ("spec", "compact", "xml", "json")
VALID_LANGUAGES: tuple[str, ...] = ("en", "tr")

_TR_DIACRITICS_RE = re.compile(r"[ğşıİöüçĞŞÖÜÇ]")
_TR_WORDS = frozenset(
    {
        "kanka", "bi", "bir", "falan", "filan", "işte", "iste", "yap", "yapalım", "olsun",
        "güzel", "guzel", "bunu", "şunu", "sunu", "nasıl", "nasil", "istiyorum", "lazım",
        "lazim", "ama", "çok", "cok", "sade", "hızlı", "hizli", "için", "icin", "gibi",
        "daha", "sonra", "hemen", "bize", "benim", "senin", "şöyle", "boyle", "böyle",
        "sey", "şey", "video", "ses", "hatta", "yani", "yaani", "patlasın", "patlasin",
    }
)
_EN_FILLERS = (
    r"\bdud+e?\b",
    r"\bbruh\b",
    r"\bbro\b",
    r"\bidk\b",
    r"\btbh\b",
    r"\bngl\b",
    r"\buh+\b",
    r"\bum+\b",
    r"\blmao\b",
    r"\bwhatever\b",
    r"\bor\s+something\b",
    r"\bya\s+know\b",
    r"\byou\s+know\b",
    r"\bkinda\b",
    r"\bsorta\b",
    r"\bstuff\s+like\s+that\b",
    r"\band\s+shit\b",
)
_TR_FILLERS = (
    r"\bkanka\b",
    r"\bfalan\s+filan\b",
    r"\bfalan\b",
    r"\bfilan\b",
    r"\bişte\b",
    r"\byaani\b",
    r"\byani\b",
    r"\bhani\b",
    r"\bıı+\b",
    r"\bşey\b",
    r"\bmı\s+ne\b",
    r"\bne\s+bileyim\b",
    r"\bne\s+bilim\b",
    r"\bfalanca\b",
    r"\baq\b",
    r"\bamk\b",
)

_URL_RE = re.compile(r"https?://\S+")

DOMAIN_KEYWORDS: dict[str, dict[str, int]] = {
    "coding": {
        "api": 3, "app": 2, "backend": 3, "frontend": 3, "python": 3, "typescript": 3,
        "javascript": 3, "react": 3, "next": 2, "node": 2, "cli": 3, "repo": 3,
        "database": 3, "sql": 3, "sqlite": 3, "postgres": 3, "docker": 2, "bug": 3,
        "refactor": 3, "test": 2, "deploy": 2, "server": 2, "endpoint": 3, "sdk": 3,
        "package": 2, "library": 2, "kod": 3, "uygulama": 2, "site": 2, "yazılım": 3,
        "sunucu": 2, "veritabanı": 3, "hata": 2, "bot": 2, "git": 2, "github": 2,
    },
    "video_edit": {
        "video": 3, "edit": 3, "reel": 3, "reels": 3, "short": 3, "shorts": 3,
        "tiktok": 3, "youtube": 2, "caption": 3, "subtitle": 3, "render": 3, "ffmpeg": 3,
        "remotion": 3, "hyperframes": 3, "bauhaus": 3, "swiss": 2, "b-roll": 3, "hook": 2,
        "cut": 2, "cuts": 2, "audio": 2, "sfx": 3, "music": 2, "voiceover": 3,
        "kurgu": 3, "altyazı": 3, "montaj": 3, "klip": 3, "sahne": 3, "ses": 2, "kanca": 2,
    },
    "design_ui": {
        "ui": 3, "ux": 3, "design": 3, "layout": 3, "landing": 3, "dashboard": 3,
        "figma": 3, "css": 2, "tailwind": 3, "theme": 2, "palette": 3, "poster": 3,
        "thumbnail": 3, "cover": 2, "logo": 3, "brand": 2, "wallpaper": 3, "mobile": 2,
        "tasarım": 3, "arayüz": 3, "kapak": 3, "afiş": 3, "renk": 2, "tipografi": 3,
    },
    "growth_marketing": {
        "viral": 3, "views": 3, "growth": 3, "seo": 3, "ctr": 3, "retention": 3,
        "engagement": 3, "followers": 3, "marketing": 3, "funnel": 3, "launch": 2,
        "monetize": 3, "pricing": 3, "conversion": 3, "instagram": 2, "ads": 3,
        "izlenme": 3, "milyon": 3, "etkileşim": 3, "patlasın": 3, "patlama": 3,
        "büyüme": 3, "para": 2, "satış": 3, "pazarlama": 3, "takipçi": 3, "algoritma": 3,
    },
    "automation": {
        "automate": 3, "automation": 3, "cron": 3, "workflow": 3, "pipeline": 3,
        "agent": 3, "swarm": 3, "scrape": 3, "sync": 2, "webhook": 3, "telegram": 3,
        "discord": 3, "slack": 3, "schedule": 2, "autopilot": 3, "daemon": 3,
        "otomatik": 3, "otomasyon": 3, "ajan": 3, "akış": 2, "zamanlayıcı": 3,
        "ısıtma": 3, "bildirim": 2, "otopilot": 3, "takvim": 2,
    },
    "research": {
        "research": 3, "analyze": 3, "analysis": 3, "compare": 3, "benchmark": 3,
        "audit": 3, "investigate": 3, "review": 2, "study": 2, "report": 2, "paper": 3,
        "araştır": 3, "araştırma": 3, "incele": 3, "analiz": 3, "karşılaştır": 3,
        "denetle": 3, "rapor": 2, "kaynak": 2, "bakın": 2, "bul": 2,
    },
    "writing": {
        "write": 2, "essay": 3, "thread": 3, "tweet": 3, "script": 3, "story": 3,
        "blog": 3, "newsletter": 3, "copy": 3, "caption": 2, "pitch": 3, "email": 2,
        "yaz": 2, "metin": 3, "senaryo": 3, "hikaye": 3, "makale": 3, "mesaj": 2,
        "doktrin": 3, "konuşma": 2, "başlık": 2,
    },
}

CONSTRAINT_RULES: list[tuple[str, str, str]] = [
    (
        r"\b(no\s+cringe|no\s+fluff|no\s+slop|clean|minimal|simple|boş\s+yapma|sade|öz|basit|abartma|klişe\s+olmasın)\b",
        "Zero fluff, zero clichés, and minimal clean output (YAGNI).",
        "Gereksiz süs, klişe ve laf kalabalığı yok; en sade ve net çözüm (YAGNI).",
    ),
    (
        r"\b(no\s+bugs?|zero\s+bugs?|zero\s+errors?|bulletproof|production|sıfır\s+hata|hatasız|sağlam|kesin\s+çalışsın)\b",
        "Ship with automated tests and an explicit verification gate before finishing.",
        "Teslimden önce otomatik testler ve somut doğrulama kapısı %100 geçmeli.",
    ),
    (
        r"\b(free|cheap|zero[- ]cost|open[- ]source|local|bedava|ücretsiz|ucuza|yerel|maliyetsiz|açık\s+kaynak)\b",
        "Prefer zero-cost, local-first, or open-source tooling over paid APIs.",
        "Ücretli servis yerine ücretsiz, yerel ve açık kaynak araçları öncelikle seç.",
    ),
    (
        r"\b(fast|quick|asap|instant|low[- ]latency|hızlı|acil|çabuk|hemen|seri)\b",
        "Optimize for fast execution and low latency without sacrificing correctness.",
        "Doğruluktan ödün vermeden en hızlı ve düşük gecikmeli yolu tercih et.",
    ),
    (
        r"\b(mobile|vertical|9:16|phone|reels|shorts|tiktok|mobil\w*|dikey|telefon\w*)\b",
        "Design mobile-first (vertical 9:16 safe zones, legible typography at phone scale).",
        "Mobil öncelikli tasarla (dikey 9:16 güvenli alan, telefonda net okunabilir boyut).",
    ),
    (
        r"\b(best|insane|elite|pro|amazing|viral|million|en\s+iyi|muazzam|profesyonel|patlasın|milyon)\b",
        "Elevate rough intent to the highest production bar; pick the strongest proven defaults.",
        "Kaba fikri en üst profesyonel standarda yükselt; kanıtlanmış en güçlü varsayılanları seç.",
    ),
]

DOMAIN_PROFILES: dict[str, dict[str, Any]] = {
    "coding": {
        "role_en": "Principal Staff Software Engineer",
        "role_tr": "Kıdemli Baş Yazılım Mimarı",
        "defaults_en": [
            "Smallest complete change that solves the root problem (reuse existing helpers & stdlib first).",
            "Clear typed interfaces, strict boundary validation, and zero silent failures.",
            "Include automated unit tests covering happy path and edge cases.",
        ],
        "defaults_tr": [
            "Kök sorunu çözen en küçük tam değişiklik (önce mevcut yardımcılar ve stdlib).",
            "Açık tip tanımları, sınır doğrulamaları ve sessiz yutulmayan net hata yönetimi.",
            "Ana akış ve uç durumları kapsayan otomatik birim testleri ekle.",
        ],
        "gate_en": "All unit tests pass, linter/syntax clean, zero secrets hardcoded, and diff stays scoped.",
        "gate_tr": "Tüm birim testleri geçer, sözdizimi temizdir, gizli anahtar sızıntısı yoktur ve kapsam dışına çıkılmaz.",
        "anti_en": "No speculative abstractions, no unused dependencies, no unrequested refactors.",
        "anti_tr": "Gereksiz soyutlama, şişkin bağımlılık ve istenmeyen yan refactor yasak.",
    },
    "video_edit": {
        "role_en": "Senior Short-Form Film Editor & Motion Director",
        "role_tr": "Kıdemli Kısa Video Kurgucusu ve Hareket Yönetmeni",
        "defaults_en": [
            "Vertical 1080x1920 at 30fps, H.264/AAC, faststart, Telegram/Reels-safe size (<48 MB).",
            "Voice-first rough cut: strip dead air, fillers, and retakes before adding visuals.",
            "High-contrast editorial captions in bottom-safe zone, gentle ducked music bed, and -14 LUFS loudness.",
        ],
        "defaults_tr": [
            "Dikey 1080x1920 30fps, H.264/AAC, mobil ve platform uyumlu boyut (<48 MB).",
            "Ses öncelikli kaba kurgu: boşluk, duraksama ve dil sürçmelerini görselden önce temizle.",
            "Alt güvenli alanda yüksek kontrastlı okunur altyazı, konuşma altında kısılan müzik ve dengeli -14 LUFS ses.",
        ],
        "gate_en": "Inspect ffprobe metadata, loudness levels, final tail transcript, and 6 keyframes visually.",
        "gate_tr": "Çözünürlük/yön, ses seviyesi, son saniye dökümü ve 6 örnek kareyi görsel olarak doğrula.",
        "anti_en": "No sideways frames, no clipped text, no raw sine/white-noise SFX, no sluggish intros.",
        "anti_tr": "Yan dönmüş kare, kesilmiş yazı, rahatsız edici sentetik ses ve yavaş giriş yasak.",
    },
    "design_ui": {
        "role_en": "Principal Product & Editorial Visual Designer",
        "role_tr": "Baş Ürün ve Editoryal Görsel Tasarımcı",
        "defaults_en": [
            "Strict 3-tone palette with strong foreground/background contrast and intentional hierarchy.",
            "Mobile-first responsive layout, generous spacing, and crisp typography.",
            "Consistent iconography and clear primary call-to-action above the fold.",
        ],
        "defaults_tr": [
            "Güçlü kontrastlı 3 tonlu disiplinli renk paleti ve net görsel hiyerarşi.",
            "Mobil öncelikli duyarlı yerleşim, nefes alan boşluklar ve temiz tipografi.",
            "Tutarlı ikon dili ve ilk ekranda göze çarpan tek ana aksiyon.",
        ],
        "gate_en": "Visual screenshot QA across mobile and desktop widths with zero overflow or clipped labels.",
        "gate_tr": "Mobil ve masaüstü genişliklerinde taşma veya kesik yazı olmadan ekran görüntüsü kontrolü.",
        "anti_en": "No rainbow gradients, no cluttered cards, no low-contrast decorative noise.",
        "anti_tr": "Karmaşık neon gradyanlar, tıka basa kartlar ve okunmayan dekoratif gürültü yasak.",
    },
    "growth_marketing": {
        "role_en": "Head of Organic Growth & Viral Packaging",
        "role_tr": "Organik Büyüme ve Viral Paketleme Lideri",
        "defaults_en": [
            "Ground decisions in real channel metrics (saves, shares, retention, median outlier ratio).",
            "Hook within 0-1.5s, mobile-safe title (<=55 chars), zero duplicate title/cover words, seamless loop.",
            "Stagger prime-time publishing slots (no burst dumps) with sharp debate/share CTAs.",
        ],
        "defaults_tr": [
            "Kararları gerçek kanal verisine dayandır (kaydetme, paylaşım, tutma oranı, medyan üstü sıçrama).",
            "0-1.5 sn kanca, mobilde kesilmeyen kısa başlık (<=55 karakter), kapak-başlık tekrarından kaçınma ve döngü.",
            "Yayınları prime-time saatlere aralıklı dağıt; net paylaşım/kaydetme ve yorum sorusu ekle.",
        ],
        "gate_en": "Lint title/thumbnail pairing, confirm measurable KPI target, and verify automated tracking.",
        "gate_tr": "Başlık-kapak eşleşmesini denetle, ölçülebilir KPI hedefi koy ve takibin çalıştığını doğrula.",
        "anti_en": "No generic hashtag spam, no vague clickbait words, no copying without differentiation.",
        "anti_tr": "Genel etiket yığını, boş tık tuzağı kelimeleri ve farklılaştırmadan kopyalama yasak.",
    },
    "automation": {
        "role_en": "Staff Automation & Agent Systems Architect",
        "role_tr": "Baş Otomasyon ve Ajan Sistemleri Mimarı",
        "defaults_en": [
            "Idempotent runs with atomic state writes, lock protection, and bounded retries.",
            "Strict safety guards: fail closed on CAPTCHAs, auth walls, missing state, or destructive ops.",
            "Structured JSON logs and alert-only-on-anomaly notifications (zero spam).",
        ],
        "defaults_tr": [
            "Atomik durum yazımı, kilit koruması ve sınırlı yeniden deneme ile tekrar güvenilir (idempotent) akış.",
            "Sıkı güvenlik kapısı: doğrulama duvarı, eksik durum veya riskli işlemde güvenli duruş.",
            "Yapılandırılmış kayıtlar ve sadece gerçek hata/değişimde sessiz olmayan uyarı.",
        ],
        "gate_en": "Dry-run verified, unit tests pass, rollback/timeout bounded, and live smoke test green.",
        "gate_tr": "Kuru çalışma ve birim testleri yeşil, zaman aşımı sınırlı ve canlı kısa deneme doğrulanmış.",
        "anti_en": "No blind sleeps, no silent exception swallowing, no bypassing access controls or CAPTCHAs.",
        "anti_tr": "Kör bekleme döngüleri, sessiz hata yutma ve güvenlik/doğrulama atlama yasak.",
    },
    "research": {
        "role_en": "Principal Technical Analyst & Strategist",
        "role_tr": "Baş Teknik Analist ve Stratejist",
        "defaults_en": [
            "Separate verified facts, live metrics, and assumptions explicitly.",
            "Compare top 2-3 real options on cost, maintenance, speed, and risk — recommend ONE clear winner.",
            "End with concrete executable next steps instead of open-ended summaries.",
        ],
        "defaults_tr": [
            "Doğrulanmış gerçekleri, canlı veriyi ve varsayımları net olarak ayır.",
            "En iyi 2-3 seçeneği maliyet, bakım, hız ve risk açısından kıyaslayıp TEK net kazanan öner.",
            "Açık uçlu özet yerine doğrudan uygulanabilir somut adımlarla bitir.",
        ],
        "gate_en": "Every claim traces to observed data/sources; recommendation directly answers the core decision.",
        "gate_tr": "Her iddia gerçek kaynağa dayanmalı; öneri doğrudan temel karara cevap vermeli.",
        "anti_en": "No unverified stats, no fence-sitting without a recommendation, no wall-of-text summaries.",
        "anti_tr": "Doğrulanmamış sayı, kararsız yuvarlak cevap ve uzun dolgu paragrafları yasak.",
    },
    "writing": {
        "role_en": "Senior Editorial Writer & Story Architect",
        "role_tr": "Kıdemli Editoryal Yazar ve Hikaye Mimarı",
        "defaults_en": [
            "Open immediately with concrete tension, proof, or insight — zero throat-clearing.",
            "Short crisp sentences, concrete nouns/numbers, natural spoken rhythm.",
            "End with a memorable takeaway or single sharp question.",
        ],
        "defaults_tr": [
            "Selamlama veya ısınma olmadan doğrudan somut gerilim, kanıt veya fikirle aç.",
            "Kısa ve net cümleler, somut kelimeler/sayılar ve doğal konuşma ritmi.",
            "Akılda kalan tek sonuç cümlesi veya net bir soruyla kapat.",
        ],
        "gate_en": "Read aloud for natural cadence; confirm zero filler intros, clichés, or formatting clutter.",
        "gate_tr": "Doğal ritim için sesli oku; giriş dolgusu, klişe ve gereksiz biçim kirliliği olmadığını doğrula.",
        "anti_en": "No robotic transitions, no em-dash spam, no buzzwords or corporate filler.",
        "anti_tr": "Robotik bağlaçlar, aşırı tire kullanımı ve boş kurumsal klişeler yasak.",
    },
    "general": {
        "role_en": "Principal Problem-Solver & Autonomous Executor",
        "role_tr": "Baş Problem Çözücü ve Otonom Uygulayıcı",
        "defaults_en": [
            "Infer the strongest practical outcome and execute end-to-end with minimal friction.",
            "Use proven, low-maintenance defaults when details are unspecified.",
            "Verify the final result before reporting back concisely.",
        ],
        "defaults_tr": [
            "En güçlü pratik sonucu çıkar ve sürtünmesiz biçimde uçtan uca uygula.",
            "Belirtilmeyen ayrıntılarda kanıtlanmış ve bakımı kolay varsayılanları seç.",
            "Kısa sonuç dönmeden önce çıktıyı mutlaka doğrula.",
        ],
        "gate_en": "Final deliverable matches the real intent and passes concrete verification.",
        "gate_tr": "Son çıktı gerçek niyeti karşılar ve somut doğrulamadan geçer.",
        "anti_en": "No vague plans when execution is possible; no unnecessary back-and-forth questions.",
        "anti_tr": "Yapılabilecek iş varken muğlak plan veya gereksiz soru trafiği yok.",
    },
}

VALID_DOMAINS: tuple[str, ...] = tuple(DOMAIN_PROFILES.keys())


@dataclass(frozen=True)
class CompiledPrompt:
    raw_input: str
    cleaned_intent: str
    language: str
    domain: str
    role: str
    objective: str
    requirements: tuple[str, ...]
    smart_defaults: tuple[str, ...]
    constraints: tuple[str, ...]
    verification_gate: str
    autonomy_rules: tuple[str, ...]
    anti_patterns: str
    rendered: str
    workspace_context: tuple[str, ...] = ()
    memory_likes: tuple[str, ...] = ()
    memory_dislikes: tuple[str, ...] = ()
    resolved_aliases: tuple[str, ...] = ()
    auto_filled_gaps: tuple[str, ...] = ()
    quality_score: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def detect_language(raw: str) -> str:
    """Detect Turkish ('tr') vs English ('en') from raw messy input."""
    text = (raw or "").strip()
    if not text:
        return "en"
    if _TR_DIACRITICS_RE.search(text):
        return "tr"
    tokens = re.findall(r"[a-zA-Z]+", text.lower())
    tr_hits = sum(1 for tok in tokens if tok in _TR_WORDS)
    if tr_hits >= 2 or (tr_hits == 1 and len(tokens) <= 5):
        return "tr"
    return "en"


def clean_brain_dump(raw: str) -> str:
    """Strip chaotic filler words/slang while preserving URLs, numbers, and core nouns."""
    text = " ".join((raw or "").split())
    if not text:
        return ""

    # Shield URLs so filler patterns never touch query strings or paths
    urls: list[str] = []

    def _shield(match: re.Match[str]) -> str:
        urls.append(match.group(0))
        return f"__URL_{len(urls) - 1}__"

    shielded = _URL_RE.sub(_shield, text)
    lang = detect_language(shielded)
    patterns = _TR_FILLERS + _EN_FILLERS if lang == "tr" else _EN_FILLERS + _TR_FILLERS
    for pat in patterns:
        shielded = re.sub(pat, " ", shielded, flags=re.IGNORECASE)

    # Collapse repeated punctuation like "???" or ",,," and clean orphan commas
    shielded = re.sub(r"([!?.,]){2,}", r"\1", shielded)
    shielded = re.sub(r"\s+([,.!?;:])", r"\1", shielded)
    shielded = re.sub(r"(?:^|\s)[,;:]+(?=\s|$)", " ", shielded)
    shielded = re.sub(r",\s*,+", ",", shielded)
    shielded = " ".join(shielded.split()).strip(" ,;:-")

    for idx, url in enumerate(urls):
        shielded = shielded.replace(f"__URL_{idx}__", url)

    return shielded or text


def detect_domain(raw: str) -> str:
    """Score domain keywords and return the best matching profile name."""
    lower = (raw or "").replace("İ", "i").replace("I", "ı").lower()
    tokens = set(re.findall(r"[^\W_]+", lower, flags=re.UNICODE))
    scores: dict[str, int] = {}
    for dom, kw_map in DOMAIN_KEYWORDS.items():
        score = 0
        for kw, weight in kw_map.items():
            if kw in tokens or (len(kw) >= 4 and " " not in kw and kw in lower):
                score += weight
        if score > 0:
            scores[dom] = score
    if not scores:
        return "general"
    return max(scores.items(), key=lambda item: item[1])[0]


def extract_constraints(raw: str, lang: str = "en") -> list[str]:
    """Translate casual quality/style hints into crisp engineering guardrails."""
    lower = (raw or "").replace("İ", "i").replace("I", "ı").lower()
    out: list[str] = []
    for pattern, en_rule, tr_rule in CONSTRAINT_RULES:
        if re.search(pattern, lower, flags=re.IGNORECASE):
            out.append(tr_rule if lang == "tr" else en_rule)
    return out


def _extract_requirements(cleaned: str, lang: str) -> list[str]:
    urls = _URL_RE.findall(cleaned)
    reqs: list[str] = []
    if cleaned:
        reqs.append(
            f"Asıl istek: {cleaned}" if lang == "tr" else f"Core request: {cleaned}"
        )
    if urls:
        reqs.append(
            f"Verilen bağlantıları doğrudan incele ve bağlama dahil et: {', '.join(urls)}"
            if lang == "tr"
            else f"Inspect and incorporate referenced link(s): {', '.join(urls)}"
        )
    return reqs


def _autonomy_rules(lang: str, mode: str) -> list[str]:
    if mode != "autonomous":
        return (
            ["Belirsiz kritik kararlarda önce tek kısa soru sor, onay alınca uygula."]
            if lang == "tr"
            else ["Ask one concise clarifying question on ambiguous critical decisions before executing."]
        )
    if lang == "tr":
        return [
            "Kullanıcıya teknik A/B seçeneği sorma; en güçlü kanıtlanmış varsayılanı kendin seç ve tamamla.",
            "Sadece veri silme, para/ödeme, canlı dış yayın veya harici mesaj gönderimi için onay iste.",
            "İş bitince seçtiğin akıllı varsayılanları 1-2 sade satırla özetle.",
            "Yanıtı kısa, sade ve jargonsuz günlük Türkçeyle ver; giriş/çıkış dolgusu ve gereksiz uzatma yapma.",
        ]
    return [
        "Do NOT interrogate the user with technical A/B options; choose the strongest proven default and ship.",
        "Only ask permission before deleting user data, spending money, publishing publicly, or sending external messages.",
        "At the end, state the smart defaults you chose in 1-2 plain lines.",
        "Keep your final reply short, plain, and jargon-free; no filler intro/outro.",
    ]


def render_output(spec: CompiledPrompt, target_format: str = "spec") -> str:
    """Render a CompiledPrompt as Markdown 'spec', agent-ready 'xml', or 'json'."""
    fmt = (target_format or "spec").strip().lower()
    if fmt not in VALID_FORMATS:
        raise ValueError(f"Unsupported format {target_format!r}; expected one of {VALID_FORMATS}")

    if fmt == "json":
        payload = spec.to_dict()
        payload.pop("rendered", None)
        return json.dumps(payload, ensure_ascii=False, indent=2)

    if fmt == "compact":
        is_tr = spec.language == "tr"
        q_part = f"|q={spec.quality_score}" if spec.quality_score is not None else ""
        lines_c = [
            f"[xqc:{spec.domain}{q_part}] {spec.role}",
            f"{'HEDEF' if is_tr else 'GOAL'}: {spec.cleaned_intent}",
        ]
        if spec.workspace_context:
            lines_c.append(f"{'ORTAM' if is_tr else 'CTX'}: {' | '.join(spec.workspace_context[:2])}")
        if spec.resolved_aliases:
            lines_c.append(f"{'KISALTMA' if is_tr else 'ALIAS'}: {'; '.join(spec.resolved_aliases)}")
        do_items = [*spec.smart_defaults[:2], *spec.auto_filled_gaps[:3]]
        do_txt = "; ".join(item.rstrip(".") for item in do_items if item)
        lines_c.append(f"{'YAP' if is_tr else 'DO'}: {do_txt}")
        avoid_items = [spec.anti_patterns.rstrip("."), *[d.rstrip(".") for d in spec.memory_dislikes[:3]]]
        lines_c.append(f"{'KAÇIN' if is_tr else 'AVOID'}: {'; '.join(a for a in avoid_items if a)}")
        if spec.memory_likes:
            lines_c.append(f"{'TERCİH' if is_tr else 'PREFER'}: {'; '.join(lk.rstrip('.') for lk in spec.memory_likes[:3])}")
        lines_c.append(f"{'KAPI' if is_tr else 'GATE'}: {spec.verification_gate.rstrip('.')}")
        lines_c.append(
            "YANIT: Kısa, sade, jargonsuz günlük dil; giriş/çıkış dolgusu yok; onay sadece silme/para/canlı yayın/dış mesajda."
            if is_tr
            else "REPLY: Short, plain, jargon-free reply; no filler; ask only before delete/spend/publish/external msg."
        )
        return "\n".join(lines_c)

    if fmt == "xml":
        def _tags(items: tuple[str, ...]) -> str:
            return "\n".join(f"    <item>{_xml_escape(i)}</item>" for i in items)

        extras: list[str] = []
        if spec.workspace_context:
            extras.append(f"  <workspace_context>\n{_tags(spec.workspace_context)}\n  </workspace_context>")
        if spec.resolved_aliases:
            extras.append(f"  <resolved_aliases>\n{_tags(spec.resolved_aliases)}\n  </resolved_aliases>")
        if spec.memory_likes:
            extras.append(f"  <preferences>\n{_tags(spec.memory_likes)}\n  </preferences>")
        if spec.memory_dislikes:
            extras.append(f"  <avoid_from_memory>\n{_tags(spec.memory_dislikes)}\n  </avoid_from_memory>")
        if spec.auto_filled_gaps:
            extras.append(f"  <gap_fixes>\n{_tags(spec.auto_filled_gaps)}\n  </gap_fixes>")
        extras_block = ("\n" + "\n".join(extras)) if extras else ""
        score_attr = f' quality_score="{spec.quality_score}"' if spec.quality_score is not None else ""

        return (
            f'<prompt_spec lang="{_xml_escape(spec.language)}" domain="{_xml_escape(spec.domain)}"{score_attr}>\n'
            f"  <role>{_xml_escape(spec.role)}</role>\n"
            f"  <objective>{_xml_escape(spec.objective)}</objective>\n"
            f"  <requirements>\n{_tags(spec.requirements)}\n  </requirements>\n"
            f"  <smart_defaults>\n{_tags(spec.smart_defaults)}\n  </smart_defaults>\n"
            f"  <constraints>\n{_tags(spec.constraints)}\n  </constraints>{extras_block}\n"
            f"  <anti_patterns>{_xml_escape(spec.anti_patterns)}</anti_patterns>\n"
            f"  <verification_gate>{_xml_escape(spec.verification_gate)}</verification_gate>\n"
            f"  <autonomy_protocol>\n{_tags(spec.autonomy_rules)}\n  </autonomy_protocol>\n"
            "</prompt_spec>"
        )

    is_tr = spec.language == "tr"
    lines = [
        f"# {'Uzman Brif' if is_tr else 'Compiled Spec'} [{spec.domain}]",
        "",
        f"**{'Rol' if is_tr else 'Role'}:** {spec.role}",
        f"**{'Hedef' if is_tr else 'Objective'}:** {spec.objective}",
        "",
    ]
    if spec.workspace_context:
        lines.extend([
            f"## {'Ortam Bağlamı' if is_tr else 'Workspace Context'}",
            *[f"- {w}" for w in spec.workspace_context],
            "",
        ])
    if spec.resolved_aliases:
        lines.extend([
            f"## {'Çözülen Kısaltmalar' if is_tr else 'Resolved Aliases'}",
            *[f"- {a}" for a in spec.resolved_aliases],
            "",
        ])
    lines.extend([
        f"## {'Gereksinimler' if is_tr else 'Requirements'}",
        *[f"- {r}" for r in spec.requirements],
        "",
        f"## {'Akıllı Varsayılanlar' if is_tr else 'Smart Defaults'}",
        *[f"- {d}" for d in spec.smart_defaults],
        "",
    ])
    if spec.memory_likes or spec.memory_dislikes:
        lines.append(f"## {'2. Beyin Hafızası' if is_tr else 'Second Brain Memory'}")
        for lk in spec.memory_likes:
            lines.append(f"- {'Tercih' if is_tr else 'Prefer'}: {lk}")
        for dl in spec.memory_dislikes:
            lines.append(f"- {'Asla Yapma' if is_tr else 'Avoid'}: {dl}")
        lines.append("")
    if spec.auto_filled_gaps:
        score_lbl = f" ({spec.quality_score}/100)" if spec.quality_score is not None else ""
        lines.extend([
            f"## {'Otomatik Kapatılan Eksikler' if is_tr else 'Self-Audit Gap Fixes'}{score_lbl}",
            *[f"- {g}" for g in spec.auto_filled_gaps],
            "",
        ])
    lines.extend([
        f"## {'Kısıtlar ve Kalite Sınırı' if is_tr else 'Constraints & Guardrails'}",
        *[f"- {c}" for c in spec.constraints],
        f"- {'Kaçın' if is_tr else 'Avoid'}: {spec.anti_patterns}",
        "",
        f"## {'Doğrulama Kapısı' if is_tr else 'Verification Gate'}",
        f"- {spec.verification_gate}",
        "",
        f"## {'Otonomi Protokolü' if is_tr else 'Autonomy Protocol'}",
        *[f"- {a}" for a in spec.autonomy_rules],
    ])
    return "\n".join(lines)


def compile_prompt(
    raw: str,
    *,
    domain: str | None = None,
    lang: str | None = None,
    mode: str = "autonomous",
    target_format: str = "spec",
    brain: dict[str, Any] | None = None,
    workspace: dict[str, Any] | None = None,
) -> CompiledPrompt:
    """Compile a sloppy, chaotic, or non-technical brain dump into a Staff-level spec."""
    raw_text = (raw or "").strip()
    if not raw_text:
        raise ValueError("Input prompt cannot be empty.")

    aliases_map = brain.get("aliases") if isinstance(brain, dict) and isinstance(brain.get("aliases"), dict) else {}
    expanded_text, matched_aliases = resolve_aliases(raw_text, aliases_map)

    eff_lang = (lang or "auto").strip().lower()
    if eff_lang == "auto":
        eff_lang = detect_language(raw_text)
    if eff_lang not in VALID_LANGUAGES:
        raise ValueError(f"Unsupported language {lang!r}; expected 'auto', 'en', or 'tr'.")

    eff_domain = (domain or "auto").strip().lower()
    if eff_domain == "auto":
        eff_domain = detect_domain(expanded_text)
        if eff_domain == "general" and has_coding_stack(workspace):
            eff_domain = "coding"
    if eff_domain not in DOMAIN_PROFILES:
        raise ValueError(f"Unsupported domain {domain!r}; expected 'auto' or one of {VALID_DOMAINS}.")

    cleaned = clean_brain_dump(expanded_text)
    prof = DOMAIN_PROFILES[eff_domain]
    is_tr = eff_lang == "tr"
    role = str(prof["role_tr"] if is_tr else prof["role_en"])
    defaults = tuple(prof["defaults_tr"] if is_tr else prof["defaults_en"])
    gate = str(prof["gate_tr"] if is_tr else prof["gate_en"])
    anti = str(prof["anti_tr"] if is_tr else prof["anti_en"])

    constraints = extract_constraints(expanded_text, eff_lang)
    if not constraints:
        constraints.append(
            "Kaba fikri en güçlü, sade ve bakımı kolay profesyonel çözüme yükselt."
            if is_tr
            else "Elevate rough intent into the strongest, cleanest, low-maintenance production solution."
        )

    likes, dislikes = matching_memory(brain, eff_domain)
    ws_lines = tuple(format_workspace_lines(workspace, eff_lang))
    alias_notes = tuple(f"{trig} -> {tgt}" for trig, tgt in matched_aliases)

    objective = (
        f"Şu ham fikri doğrudan uygulanabilir ve doğrulanmış bir çıktıya dönüştür: {cleaned}"
        if is_tr
        else f"Turn this rough request into a finished, verified deliverable: {cleaned}"
    )
    reqs = tuple(_extract_requirements(cleaned, eff_lang))
    autonomy = tuple(_autonomy_rules(eff_lang, mode))

    draft = CompiledPrompt(
        raw_input=raw_text,
        cleaned_intent=cleaned,
        language=eff_lang,
        domain=eff_domain,
        role=role,
        objective=objective,
        requirements=reqs,
        smart_defaults=defaults,
        constraints=tuple(constraints),
        verification_gate=gate,
        autonomy_rules=autonomy,
        anti_patterns=anti,
        rendered="",
        workspace_context=ws_lines,
        memory_likes=tuple(likes),
        memory_dislikes=tuple(dislikes),
        resolved_aliases=alias_notes,
    )
    rendered = render_output(draft, target_format=target_format)
    return CompiledPrompt(**{**draft.to_dict(), "rendered": rendered})
