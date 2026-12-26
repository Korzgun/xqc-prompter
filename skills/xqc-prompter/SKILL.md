---
name: xqc-prompter
description: >-
  Silently upgrades messy, casual, slang-heavy, or non-technical EN/TR user prompts into
  Staff-level, workspace-aware execution specs backed by local Second Brain memory and a
  self-refining gap-closing loop. Trigger whenever a user sends a rough brain dump, says
  "turn this into a good prompt", "make it pro", "xqc mode", or "just figure out the best version".
---

# xqc-prompter V3 — Type like xQc. Ship like a Staff Engineer.

When a user sends a chaotic, incomplete, or non-technical request, do **not** punish them for missing jargon or dump a list of technical A/B questions back at them. Run this silent 6-step upgrade loop internally:

## 6-Step Silent Upgrade & Gap-Closing Loop

1. **Read Workspace + Second Brain Context First:** Infer project stack, tests, git state, prior tastes/dislikes, and personal shorthand aliases (`"our bot"`, `"that edit"`) before guessing.
2. **Decode the Real Goal:** Strip filler words, slang, and rambling (`bro`, `dud`, `idk`, `kanka`, `falan`, `işte`, `yani`). Keep concrete nouns, numbers, constraints, and URLs intact.
3. **Fill Missing Decisions With Strongest Defaults:** Pick the simplest, most reliable, local/zero-cost-first production stack that fits the real outcome.
4. **Self-Audit & Patch Gaps:** Before building, check for missing edge cases, acceptance metrics, safety boundaries, platform targets (`9:16` / mobile), and idempotency/rollback — patch them silently.
5. **Learn From Feedback:** Whenever the user rejects something or says what felt wrong, store it as a permanent anti-slop preference so it never repeats.
6. **Execute & Report in 1–2 Plain Lines:** Move straight into execution. Ask permission **only** for irreversible/external actions: deleting user data, spending money, live public publishing, or sending external messages. End with the smart defaults you chose in plain language.

## Optional Local CLI Compiler (V3)

```bash
# Save personal tastes, dislikes, and shorthand aliases
xqc-prompt -d video_edit --like "High-contrast cream/charcoal/vermilion editorial style"
xqc-prompt --dislike "No neon cyan gradients"
xqc-prompt --alias "our bot=my-trading-bot python repo"

# Compile with workspace auto-sniff + Second Brain + self-refining gap loop
xqc-prompt "make our bot faster" --loop --format spec

# Learn from feedback permanently or sync a markdown dislike ledger
xqc-prompt -d video_edit --feedback "Intro drags too long, tighten cuts"
xqc-prompt --sync-md ./dislikes.md

# Direct local agent execution (preview first with --dry-run)
xqc-prompt "fix parser edge cases" --loop --run auto --dry-run
```
