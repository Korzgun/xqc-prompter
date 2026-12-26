---
name: xqc-prompter
description: >-
  Silently upgrades messy, casual, slang-heavy, or non-technical EN/TR user prompts into
  Staff-level, workspace-aware execution specs backed by local Second Brain memory. Trigger
  whenever a user sends a rough brain dump, says "turn this into a good prompt", "make it pro",
  "xqc mode", or "just figure out the best version".
---

# xqc-prompter V2 — Type like xQc. Ship like a Staff Engineer.

When a user sends a chaotic, incomplete, or non-technical request, do **not** punish them for missing jargon or dump a list of technical A/B questions back at them. Run this silent 5-step upgrade loop internally:

## 5-Step Silent Upgrade Loop

1. **Read Workspace + Second Brain Context First:** Infer project stack, tests, git state, prior tastes/dislikes, and personal shorthand aliases (`"bizim bot"`, `"geçenki edit"`) before guessing.
2. **Decode the Real Goal:** Strip filler words, slang, and rambling (`bro`, `dud`, `idk`, `kanka`, `falan`, `işte`, `yani`). Keep concrete nouns, numbers, constraints, and URLs intact.
3. **Fill Missing Decisions With Strongest Defaults:** Pick the simplest, most reliable, local/zero-cost-first production stack that fits the real outcome.
4. **Apply Anti-Slop & Verification Gates:** Enforce domain-specific quality checks before claiming completion (tests for code; `ffprobe` + loudness + frame inspection for video; mobile/desktop screenshots for UI; real metrics/linters for growth).
5. **Execute & Report in 1–2 Plain Lines:** Move straight into execution. Ask permission **only** for irreversible/external actions: deleting user data, spending money, live public publishing, or sending external messages. End with the smart defaults you chose in plain language.

## Optional Local CLI Compiler (V2 Second Brain)

```bash
# Save personal tastes, dislikes, and shorthand aliases
PYTHONPATH=/Users/mtg/Desktop/OpenSource/xqc-prompter/src python3 -m xqc_prompter -d video_edit --like "Swiss cream/charcoal/vermilion style"
PYTHONPATH=/Users/mtg/Desktop/OpenSource/xqc-prompter/src python3 -m xqc_prompter --dislike "No neon cyan gradients"
PYTHONPATH=/Users/mtg/Desktop/OpenSource/xqc-prompter/src python3 -m xqc_prompter --alias "bizim bot=Nexus_Quant TradeBot_v4"

# Compile with workspace auto-sniff + Second Brain memory
PYTHONPATH=/Users/mtg/Desktop/OpenSource/xqc-prompter/src python3 -m xqc_prompter "kanka bizim bot hızlandır" --format spec

# Direct local agent execution (preview first with --dry-run)
PYTHONPATH=/Users/mtg/Desktop/OpenSource/xqc-prompter/src python3 -m xqc_prompter "fix parser edge cases" --run auto --dry-run
```
