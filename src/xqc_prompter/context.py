"""Zero-dependency, read-only workspace sniffer for xqc-prompter V2."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

CODING_STACK_MARKERS = frozenset({"Python", "TypeScript", "Node", "JavaScript", "Rust", "Go"})
_JS_FRAMEWORKS: tuple[tuple[str, str], ...] = (
    ("remotion", "Remotion"),
    ("next", "Next.js"),
    ("react", "React"),
    ("three", "Three.js"),
    ("tailwindcss", "Tailwind"),
    ("vite", "Vite"),
)
_SUPPORTED_AGENTS: tuple[str, ...] = ("claude", "codex", "gemini", "agy")
_DOC_FILES: tuple[str, ...] = ("README.md", "GEMINI.md", "CLAUDE.md", "AGENTS.md")


def _run_git(cwd: Path, args: list[str]) -> str:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def _detect_js_stack(pkg_path: Path) -> list[str]:
    found = ["Node"]
    try:
        raw = json.loads(pkg_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return found
    if not isinstance(raw, dict):
        return found
    deps: set[str] = set()
    for key in ("dependencies", "devDependencies"):
        sec = raw.get(key)
        if isinstance(sec, dict):
            deps.update(str(k).lower() for k in sec.keys())
    for pkg, label in _JS_FRAMEWORKS:
        if pkg in deps:
            found.append(label)
    return found


def sniff_workspace(cwd: Path | None = None) -> dict[str, Any]:
    """Inspect top-level project signals without reading secrets, .env, or deep subtrees."""
    root = (Path(cwd) if cwd is not None else Path.cwd()).resolve()
    stack: list[str] = []

    if any((root / name).is_file() for name in ("pyproject.toml", "requirements.txt", "setup.py")):
        stack.append("Python")
    pkg_json = root / "package.json"
    if pkg_json.is_file():
        stack.extend(_detect_js_stack(pkg_json))
    if (root / "tsconfig.json").is_file() and "TypeScript" not in stack:
        stack.append("TypeScript")
    if (root / "Cargo.toml").is_file():
        stack.append("Rust")
    if (root / "go.mod").is_file():
        stack.append("Go")
    if any((root / name).is_file() for name in ("Dockerfile", "docker-compose.yml", "docker-compose.yaml")):
        stack.append("Docker")

    has_tests = any((root / d).is_dir() for d in ("tests", "test"))
    docs = [name for name in _DOC_FILES if (root / name).is_file()]

    branch = _run_git(root, ["rev-parse", "--abbrev-ref", "HEAD"])
    dirty_files: list[str] = []
    if branch:
        status_out = _run_git(root, ["status", "--short"])
        for line in status_out.splitlines()[:8]:
            parts = line.strip().split(maxsplit=1)
            if len(parts) == 2:
                dirty_files.append(parts[1])

    available_agents = [cli for cli in _SUPPORTED_AGENTS if shutil.which(cli)]
    return {
        "root": root.name or str(root),
        "stack": stack,
        "has_tests": has_tests,
        "docs": docs,
        "git_branch": branch,
        "dirty_files": dirty_files,
        "available_agents": available_agents,
    }


def has_coding_stack(ctx: dict[str, Any] | None) -> bool:
    """Return True when sniffed workspace contains a recognizable code stack."""
    if not isinstance(ctx, dict):
        return False
    return any(item in CODING_STACK_MARKERS for item in (ctx.get("stack") or []))


def format_workspace_lines(ctx: dict[str, Any] | None, lang: str = "en") -> list[str]:
    """Format concise workspace summary lines; returns empty list when no project signals exist."""
    if not isinstance(ctx, dict):
        return []
    stack = list(ctx.get("stack") or [])
    branch = str(ctx.get("git_branch") or "").strip()
    docs = list(ctx.get("docs") or [])
    has_tests = bool(ctx.get("has_tests"))
    dirty = list(ctx.get("dirty_files") or [])
    if not (stack or branch or docs or has_tests):
        return []

    is_tr = lang == "tr"
    root = str(ctx.get("root") or "workspace")
    lines: list[str] = []
    if stack:
        lines.append(
            f"Proje: {root} ({', '.join(stack)})"
            if is_tr
            else f"Project: {root} ({', '.join(stack)})"
        )
    else:
        lines.append(f"Proje: {root}" if is_tr else f"Project: {root}")

    if branch:
        dirty_txt = (
            f", değişen: {', '.join(dirty[:5])}"
            if (dirty and is_tr)
            else (f", dirty: {', '.join(dirty[:5])}" if dirty else "")
        )
        lines.append(f"Git dalı: {branch}{dirty_txt}" if is_tr else f"Git branch: {branch}{dirty_txt}")

    meta_parts: list[str] = []
    if has_tests:
        meta_parts.append("test klasörü mevcut" if is_tr else "tests directory present")
    if docs:
        meta_parts.append(
            f"doküman: {', '.join(docs)}" if is_tr else f"docs: {', '.join(docs)}"
        )
    if meta_parts:
        lines.append(" · ".join(meta_parts))
    return lines
