# xqc-prompter

**Type like xQc. Ship like a Staff Engineer.**

A zero-dependency bilingual (`EN` / `TR`) prompt compiler and universal AI Agent Skill that turns sloppy, chaotic, non-technical brain dumps into crisp, structured, production-grade specs — offline, in `<5ms`, with zero API keys.

[Türkçe README](README.tr.md)

---

## Why

Most people don't write neat XML prompts with acceptance gates. They type:

> *"dud idk make like a super fast python cli tool that takes messy prompts and turns em into pro specs zero bugs free no cringe"*

Bad agents either output sloppy boilerplate or interrogate you with 8 technical questions. **xqc-prompter** strips the noise, detects the domain (`coding`, `video_edit`, `design_ui`, `growth_marketing`, `automation`, `research`, `writing`), locks in Staff-level defaults, attaches a concrete verification gate, and tells your agent to **just ship it**.

## Before / After

**Input (EN):**
```text
dud idk make like a super fast python cli tool that takes messy prompts and turns em into pro specs zero bugs free no cringe
```

**Compiled (`spec`):**
```markdown
# Compiled Spec [coding]

**Role:** Principal Staff Software Engineer
**Objective:** Turn this rough request into a finished, verified deliverable: make like a super fast python cli tool that takes messy prompts and turns em into pro specs zero bugs free no cringe

## Smart Defaults
- Smallest complete change that solves the root problem (reuse existing helpers & stdlib first).
- Clear typed interfaces, strict boundary validation, and zero silent failures.
- Include automated unit tests covering happy path and edge cases.

## Constraints & Guardrails
- Zero fluff, zero clichés, and minimal clean output (YAGNI).
- Ship with automated tests and an explicit verification gate before finishing.
- Prefer zero-cost, local-first, or open-source tooling over paid APIs.
- Optimize for fast execution and low latency without sacrificing correctness.

## Verification Gate
- All unit tests pass, linter/syntax clean, zero secrets hardcoded, and diff stays scoped.

## Autonomy Protocol
- Do NOT interrogate the user with technical A/B options; choose the strongest proven default and ship.
- Only ask permission before deleting user data, spending money, publishing publicly, or sending external messages.
- At the end, state the smart defaults you chose in 1-2 plain lines.
```

Also works seamlessly in **Turkish**:
```bash
xqc-prompt "kanka şu drive linkteki videoları izle falan boşlukları kes güzel bauhaus edit yap mobilde patlasın sıfır hata istiyorum" --format xml
```

## Quickstart (Zero Dependencies)

Requires Python 3.10+. No `pip` dependencies, no API keys.

```bash
git clone https://github.com/Korzgun/xqc-prompter.git
cd xqc-prompter
pip install -e .
```

Or run straight from source without installing:
```bash
PYTHONPATH=src python3 -m xqc_prompter --demo
```

## CLI Usage

```bash
# Default Markdown spec
xqc-prompt "dud make a landing page clean fast mobile"

# Agent-ready XML block (<prompt_spec>)
xqc-prompt "kanka bi otomasyon yaz telegrama düşsün hatasız" --format xml

# Structured JSON from stdin pipe
echo "bro analyze why my shorts stuck at 1500 views" | xqc-prompt --format json

# Force domain or language
xqc-prompt "tighten this pitch" --domain writing --lang en

# Copy directly to clipboard (macOS)
xqc-prompt "fast sqlite tracker no bloat" --copy
```

## V2 — Second Brain Mode

Turn messy personal shorthand into project-aware execution specs that remember your taste over time:

```bash
# Save personal tastes, dislikes, and shorthand aliases (~/.xqc_prompter/brain.json)
xqc-prompt -d video_edit --like "High-contrast Swiss cream/charcoal/vermilion style"
xqc-prompt --dislike "No neon cyan/purple gradients"
xqc-prompt --alias "our bot=trading-bot python repo"

# Inspect stored Second Brain memory
xqc-prompt --show-brain

# Auto-sniff current workspace (stack, git branch, tests) + apply memory
xqc-prompt "fix our bot speed pls"

# Pipe compiled spec directly to your installed local agent CLI (claude, codex, gemini, agy)
xqc-prompt "add edge case tests for the parser" --run auto --dry-run
xqc-prompt "add edge case tests for the parser" --run claude

# V3: Self-refining gap-closing loop (auto-patches missing edge cases, metrics, safety bounds)
xqc-prompt "make it faster" --loop

# V3: Learn from feedback permanently & import existing markdown anti-slop ledgers
xqc-prompt -d video_edit --feedback "Too slow at the intro, cut faster"
xqc-prompt --sync-md ./dislikes.md

# V4: Two-way simplicity & token-saver (~60-70% shorter prompt + plain-reply lock)
xqc-prompt "speed up our bot" --compact --loop
```

Use `--no-brain` or `--no-context` for pure stateless V1 compilation, or `--brain <path>` / `XQC_PROMPTER_BRAIN` to keep separate brains per workflow.

## Universal Agent Skill

Drop `skills/xqc-prompter/SKILL.md` into your agent's skills directory (Antigravity, Claude Code, Codex, Cursor):

```bash
mkdir -p ~/.gemini/skills/xqc-prompter
cp skills/xqc-prompter/SKILL.md ~/.gemini/skills/xqc-prompter/SKILL.md
```

Once installed, your agent silently upgrades rough requests using the 5-step **xQc → Staff Engineer** loop instead of asking annoying technical A/B questions.

## Domains Included

- `coding` — minimal clean diffs, typed boundaries, unit tests
- `video_edit` — vertical 9:16, voice-first cuts, captions, `-14 LUFS`, keyframe QA
- `design_ui` — 3-tone contrast palette, mobile-first layout, screenshot QA
- `growth_marketing` — real metrics, 0–1.5s hook, mobile-safe title lint, staggered slots
- `automation` — idempotent state, safety gates, bounded retries, anomaly-only alerts
- `research` — verified facts vs assumptions, 1 clear winner, executable next steps
- `writing` — zero throat-clearing, natural spoken cadence, sharp closing takeaway
- `general` — practical autonomous execution fallback

## Development

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

MIT © 2026 [Korzgun](https://github.com/Korzgun)
