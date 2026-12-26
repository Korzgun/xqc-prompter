# xqc-prompter

**Dağınık yaz. Kıdemli mühendis gibi teslim al.**

Sıfır dış bağımlılıklı, çift dilli (`TR` / `EN`) komut derleyici ve evrensel yapay zeka ajan becerisi. Günlük konuşma dilindeki, eksik veya terimsiz fikirleri `<5 ms` içinde tamamen çevrimdışı olarak yapılandırılmış, doğrulama kapılı uzman brifine çevirir.

[English README](README.md)

---

## Neden?

Kimse kafasındaki fikri XML şemasıyla yazmak zorunda değil:

> *"kanka şu drive linkteki videoları izle falan boşlukları kes güzel bauhaus edit yap mobilde patlasın sıfır hata istiyorum"*

**xqc-prompter** dolgu kelimelerini temizler, konuyu otomatik algılar (`coding`, `video_edit`, `design_ui`, `growth_marketing`, `automation`, `research`, `writing`), en güçlü profesyonel varsayılanları ekler, zorunlu doğrulama kapısını bağlar ve yapay zekaya **teknik soru sormadan en iyi haliyle bitir** talimatı verir.

## Kurulum (Sıfır Bağımlılık)

Python 3.10+ yeterlidir; API anahtarı veya ek paket gerekmez.

```bash
git clone https://github.com/Korzgun/xqc-prompter.git
cd xqc-prompter
pip install -e .
```

Kurmadan denemek için:
```bash
PYTHONPATH=src python3 -m xqc_prompter --demo
```

## Kullanım

```bash
# Varsayılan Markdown brif
xqc-prompt "kanka hızlı bi site yap sade olsun mobilde iyi dursun"

# Ajanlar için XML şeması (<prompt_spec>)
xqc-prompt "kanka bi otomasyon yaz telegrama düşsün hatasız" --format xml

# Pipe üzerinden JSON çıktı
echo "videolarım 1500 izlenmede takıldı neden araştır" | xqc-prompt --format json

# macOS panoya kopyalama
xqc-prompt "bedava yerel ses temizleyici script sıfır hata" --copy
```

## V2 — 2. Beyin Modu

Dağınık ifadelerini proje bağlamı ve kişisel zevk hafızasıyla otomatik birleştirir:

```bash
# Zevk, beğenmeme ve kişisel kısaltmaları kaydet (~/.xqc_prompter/brain.json)
xqc-prompt -d video_edit --like "Krem/kömür/kırmızı yüksek kontrastlı Swiss stil"
xqc-prompt --dislike "Cırtlak neon veya mor gradyan yok"
xqc-prompt --alias "bizim bot=trading-bot python repo"

# Kayıtlı 2. beyin hafızasını gör
xqc-prompt --show-brain

# Bulunduğun klasörü (dil, framework, git dalı, testler) otomatik okuyup derle
xqc-prompt "bizim botu biraz hızlandır"

# Derlenen brifi doğrudan yerel ajan CLI'ına gönder (claude, codex, gemini, agy)
xqc-prompt "parser için uç durum testleri ekle" --run auto --dry-run
xqc-prompt "parser için uç durum testleri ekle" --run claude

# V3: Kendi kendine eksik kapatan döngü (uç durum, metrik, güvenlik sınırlarını ekler)
xqc-prompt "bunu hızlandır" --loop

# V3: Şikayeti kalıcı derse çevir ve mevcut beğenmeme listesini içe aktar
xqc-prompt -d video_edit --feedback "Giriş çok yavaş kalmış, daha hızlı kes"
xqc-prompt --sync-md ./begenmeme.md

# V4: İki yönlü sadelik ve kota tasarrufu (~%60-70 daha kısa brif + sade yanıt kilidi)
xqc-prompt "bizim botu hızlandır" --compact --loop
```

Hafızasız/bağlamsız derleme için `--no-brain` ve `--no-context`, özel hafıza dosyası için `--brain <yol>` veya `XQC_PROMPTER_BRAIN` kullan.

## Evrensel Ajan Becerisi (SKILL.md)

`skills/xqc-prompter/SKILL.md` dosyasını kullandığın ajanın beceri klasörüne kopyalaman yeterli (Antigravity, Claude Code, Codex, Cursor):

```bash
mkdir -p ~/.gemini/skills/xqc-prompter
cp skills/xqc-prompter/SKILL.md ~/.gemini/skills/xqc-prompter/SKILL.md
```

## Test

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Lisans

MIT © 2026 [Korzgun](https://github.com/Korzgun)
