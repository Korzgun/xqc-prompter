"""CLI entrypoint for xqc-prompter."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from typing import Sequence

from . import __version__
from .compiler import VALID_DOMAINS, VALID_FORMATS, compile_prompt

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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xqc-prompt",
        description="Type like xQc. Ship like a Staff Engineer. Compiles messy EN/TR prompts into structured specs.",
    )
    parser.add_argument("prompt", nargs="*", help="Raw messy prompt text (omit to read from stdin).")
    parser.add_argument("-f", "--format", choices=VALID_FORMATS, default="spec", help="Output format (default: spec).")
    parser.add_argument("-d", "--domain", choices=("auto", *VALID_DOMAINS), default="auto", help="Override domain detection.")
    parser.add_argument("-l", "--lang", choices=("auto", "en", "tr"), default="auto", help="Override language detection.")
    parser.add_argument("--ask", action="store_true", help="Allow clarifying question mode instead of autonomous defaults.")
    parser.add_argument("--copy", action="store_true", help="Copy compiled output to clipboard (macOS pbcopy).")
    parser.add_argument("--demo", action="store_true", help="Print EN + TR before/after transformation demos.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.demo:
        blocks = []
        for idx, sample in enumerate(DEMO_INPUTS, 1):
            compiled = compile_prompt(sample, target_format=args.format)
            blocks.append(f"=== DEMO {idx} RAW ===\n{sample}\n\n{compiled.rendered}")
        print("\n\n".join(blocks))
        return 0

    raw = " ".join(args.prompt).strip()
    if not raw and not sys.stdin.isatty():
        raw = sys.stdin.read().strip()

    if not raw:
        print("Error: provide a prompt argument or pipe text via stdin (try --demo).", file=sys.stderr)
        return 2

    mode = "ask" if args.ask else "autonomous"
    compiled = compile_prompt(raw, domain=args.domain, lang=args.lang, mode=mode, target_format=args.format)
    print(compiled.rendered)
    if args.copy:
        _copy_to_clipboard(compiled.rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
