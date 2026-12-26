"""CLI entrypoint for xqc-prompter V2 (Second Brain Edition)."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .brain import (
    default_brain_path,
    import_dislikes_markdown,
    load_brain,
    record_history,
    remember_taste,
    set_alias,
)
from .compiler import VALID_DOMAINS, VALID_FORMATS, compile_prompt
from .context import sniff_workspace
from .refiner import learn_feedback, refine_prompt
from .runner import SUPPORTED_AGENTS, run_with_agent

DEMO_INPUTS: tuple[str, ...] = (
    "dud idk make like a super fast python cli tool that takes messy prompts and turns em into pro specs zero bugs free no cringe",
    "kanka şu drive linkteki videoları izle falan boşlukları kes güzel bauhaus edit yap mobilde patlasın sıfır hata istiyorum",
)


def _copy_to_clipboard(text: str) -> bool:
    pbcopy = shutil.which("pbcopy")
    if not pbcopy:
        return False
    proc = subprocess.run([pbcopy], input=text, text=True, capture_output=True, check=False)
    return proc.returncode == 0


def _format_brain_summary(brain: dict, brain_path: Path, target_format: str) -> str:
    if target_format == "json":
        payload = {
            "path": str(brain_path),
            "version": brain.get("version", 1),
            "tastes": brain.get("tastes", []),
            "dislikes": brain.get("dislikes", []),
            "aliases": brain.get("aliases", {}),
            "history_count": len(brain.get("history") or []),
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    lines = [f"# xqc-prompter Brain ({brain_path})", ""]
    tastes = brain.get("tastes") or []
    dislikes = brain.get("dislikes") or []
    aliases = brain.get("aliases") or {}
    history = brain.get("history") or []
    lines.append(f"Likes ({len(tastes)}):")
    lines.extend([f"  + [{t.get('domain', 'all')}] {t.get('text', '')}" for t in tastes] or ["  (none)"])
    lines.append(f"Dislikes ({len(dislikes)}):")
    lines.extend([f"  - [{d.get('domain', 'all')}] {d.get('text', '')}" for d in dislikes] or ["  (none)"])
    lines.append(f"Aliases ({len(aliases)}):")
    lines.extend([f"  * {k} -> {v}" for k, v in sorted(aliases.items())] or ["  (none)"])
    lines.append(f"History items: {len(history)}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xqc-prompt",
        description="Type like xQc. Ship like a Staff Engineer. Compiles messy EN/TR prompts into Second-Brain specs.",
    )
    parser.add_argument("prompt", nargs="*", help="Raw messy prompt text (omit to read from stdin).")
    parser.add_argument("-f", "--format", choices=VALID_FORMATS, default=None, help="Output format (default: spec; auto compact with --run).")
    parser.add_argument("--compact", action="store_true", help="Shorthand for -f compact (two-way simplicity & token saver).")
    parser.add_argument("-d", "--domain", choices=("auto", *VALID_DOMAINS), default="auto", help="Override domain detection (or scope memory).")
    parser.add_argument("-l", "--lang", choices=("auto", "en", "tr"), default="auto", help="Override language detection.")
    parser.add_argument("--ask", action="store_true", help="Allow clarifying question mode instead of autonomous defaults.")
    parser.add_argument("--copy", action="store_true", help="Copy compiled output to clipboard (macOS pbcopy).")
    parser.add_argument("--demo", action="store_true", help="Print EN + TR before/after transformation demos.")
    # V2 Second Brain options
    parser.add_argument("--brain", type=Path, default=None, help="Path to brain JSON (default: ~/.xqc_prompter/brain.json).")
    parser.add_argument("--no-brain", action="store_true", help="Compile statelessly without loading local brain memory.")
    parser.add_argument("--no-context", action="store_true", help="Skip automatic workspace stack/git sniffing.")
    parser.add_argument("--cwd", type=Path, default=None, help="Directory to sniff for workspace context (default: cwd).")
    parser.add_argument("--like", dest="likes", action="append", default=[], help="Remember a taste preference.")
    parser.add_argument("--dislike", dest="dislikes", action="append", default=[], help="Remember an anti-preference.")
    parser.add_argument("--alias", dest="aliases", action="append", default=[], help="Save shorthand alias 'trigger=target'.")
    parser.add_argument("--show-brain", action="store_true", help="Print stored Second Brain memory and exit.")
    parser.add_argument(
        "--run",
        nargs="?",
        const="auto",
        choices=("auto", *SUPPORTED_AGENTS),
        default=None,
        help="Pipe compiled spec directly to a local agent CLI (auto, claude, codex, gemini, agy).",
    )
    parser.add_argument("--dry-run", action="store_true", help="With --run, preview the exact command without executing.")
    # V3 Self-Refining Loop & Feedback Learning
    parser.add_argument("--loop", action="store_true", help="Run self-auditing gap-closing loop to patch missing specs.")
    parser.add_argument("--max-rounds", type=int, default=3, help="Max self-audit refinement rounds for --loop (default: 3).")
    parser.add_argument("--feedback", dest="feedbacks", action="append", default=[], help="Learn a complaint/correction as a permanent anti-slop dislike rule.")
    parser.add_argument("--sync-md", type=Path, default=None, help="Import anti-slop rules from a markdown table/bullet file into the brain.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    brain_path = args.brain.expanduser() if args.brain is not None else default_brain_path()
    mem_domain = "all" if args.domain == "auto" else args.domain
    did_mutate = False

    for text in args.likes:
        try:
            remember_taste(text, kind="like", domain=mem_domain, path=brain_path)
            did_mutate = True
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

    for text in args.dislikes:
        try:
            remember_taste(text, kind="dislike", domain=mem_domain, path=brain_path)
            did_mutate = True
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

    for entry in args.aliases:
        if "=" not in entry:
            print(f"Error: --alias must be 'trigger=target', got {entry!r}.", file=sys.stderr)
            return 2
        trigger, target = entry.split("=", 1)
        try:
            set_alias(trigger, target, path=brain_path)
            did_mutate = True
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

    for fb in args.feedbacks:
        try:
            learn_feedback(fb, domain=mem_domain, path=brain_path)
            did_mutate = True
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

    if args.sync_md is not None:
        try:
            added_n = import_dislikes_markdown(args.sync_md.expanduser(), path=brain_path)
            did_mutate = True
            if not args.prompt and not args.show_brain and not args.demo:
                print(f"Synced {added_n} rule(s) into {brain_path}")
                return 0
        except FileNotFoundError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

    eff_format = "compact" if args.compact else (args.format or ("compact" if args.run is not None else "spec"))

    if args.show_brain:
        brain = load_brain(brain_path)
        print(_format_brain_summary(brain, brain_path, eff_format))
        return 0

    if args.demo:
        blocks = []
        for idx, sample in enumerate(DEMO_INPUTS, 1):
            compiled = compile_prompt(sample, target_format=eff_format)
            blocks.append(f"=== DEMO {idx} RAW ===\n{sample}\n\n{compiled.rendered}")
        print("\n\n".join(blocks))
        return 0

    raw = " ".join(args.prompt).strip()
    if not raw and not sys.stdin.isatty():
        raw = sys.stdin.read().strip()

    if not raw:
        if did_mutate:
            print(f"Saved Second Brain updates -> {brain_path}")
            return 0
        print("Error: provide a prompt argument or pipe text via stdin (try --demo).", file=sys.stderr)
        return 2

    brain_data = None if args.no_brain else load_brain(brain_path)
    ws_data = None if args.no_context else sniff_workspace(args.cwd)
    mode = "ask" if args.ask else "autonomous"
    if args.loop:
        loop_res = refine_prompt(
            raw,
            domain=args.domain,
            lang=args.lang,
            mode=mode,
            target_format=eff_format,
            brain=brain_data,
            workspace=ws_data,
            max_rounds=args.max_rounds,
        )
        compiled = loop_res["compiled"]
    else:
        compiled = compile_prompt(
            raw,
            domain=args.domain,
            lang=args.lang,
            mode=mode,
            target_format=eff_format,
            brain=brain_data,
            workspace=ws_data,
        )

    # Hygiene: never silently create surprise dotfiles in $HOME unless user opted into a brain.
    should_record = (
        not args.no_brain
        and (
            args.brain is not None
            or bool(os.environ.get("XQC_PROMPTER_BRAIN", "").strip())
            or brain_path.is_file()
        )
    )
    if should_record:
        record_history(raw, compiled.cleaned_intent, compiled.domain, path=brain_path)

    if args.run is not None:
        try:
            res = run_with_agent(
                compiled.rendered,
                agent=args.run,
                cwd=args.cwd,
                dry_run=args.dry_run,
            )
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2

        if args.dry_run:
            if eff_format == "json":
                print(json.dumps({"compiled": compiled.to_dict(), "run": res}, ensure_ascii=False, indent=2))
            else:
                preview_cmd = " ".join(res["command"][:-1]) + ' "<compiled_prompt>"' if res["command"] else ""
                print(compiled.rendered)
                print(f"\n[dry-run] agent={res['agent']} installed={res['installed']} cmd={preview_cmd}")
            return 0

        if res["stdout"]:
            print(res["stdout"], end="" if res["stdout"].endswith("\n") else "\n")
        if res["stderr"]:
            print(res["stderr"], file=sys.stderr, end="" if res["stderr"].endswith("\n") else "\n")
        return int(res["returncode"])

    print(compiled.rendered)
    if args.copy:
        _copy_to_clipboard(compiled.rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
