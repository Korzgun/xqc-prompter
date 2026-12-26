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
