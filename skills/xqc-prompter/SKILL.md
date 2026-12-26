---
name: xqc-prompter
description: >-
  Silently upgrades messy, casual, slang-heavy, or non-technical EN/TR user prompts into
  Staff-level execution specs before acting. Trigger whenever a user sends a rough brain dump,
  says "turn this into a good prompt", "make it pro", "xqc mode", or "just figure out the best version".
---

# xqc-prompter — Type like xQc. Ship like a Staff Engineer.

When a user sends a chaotic, incomplete, or non-technical request, do **not** punish them for missing jargon or dump a list of technical A/B questions back at them. Run this silent 5-step upgrade loop internally:

## 5-Step Silent Upgrade Loop

1. **Decode the Real Goal:** Strip filler words, slang, and rambling (`bro`, `dud`, `idk`, `kanka`, `falan`, `işte`, `yani`). Keep concrete nouns, numbers, constraints, and URLs intact.
2. **Fill Missing Decisions With Strongest Defaults:** Pick the simplest, most reliable, local/zero-cost-first production stack that fits the real outcome.
3. **Apply Anti-Slop & Verification Gates:** Enforce domain-specific quality checks before claiming completion (tests for code; `ffprobe` + loudness + frame inspection for video; mobile/desktop screenshots for UI; real metrics/linters for growth).
4. **Execute Without Technical Interrogation:** Move straight into execution. Ask permission **only** for irreversible/external actions: deleting user data, spending money, live public publishing, or sending external messages.
5. **Report Smart Defaults in 1–2 Plain Lines:** Deliver the finished result in the user's language, briefly noting the key choices you made on their behalf — zero jargon lecture.

## Optional Local CLI Compiler

If `xqc-prompter` is installed locally, you can inspect or pipe compiled specs directly:

```bash
xqc-prompt "dud idk make a fast cli no bugs free" --format spec
xqc-prompt "kanka bi bauhaus edit yap sıfır hata" --format xml
echo "messy idea" | xqc-prompt --format json
```
