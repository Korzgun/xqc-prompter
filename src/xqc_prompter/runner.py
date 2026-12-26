"""Direct execution bridge from xqc-prompter to local coding agent CLIs."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Sequence

SUPPORTED_AGENTS: tuple[str, ...] = ("claude", "codex", "gemini", "agy")


def detect_available_agent(preferred: str = "auto") -> str | None:
    """Return requested installed agent CLI, or first available among SUPPORTED_AGENTS."""
    pref = (preferred or "auto").strip().lower()
    if pref == "auto":
        for name in SUPPORTED_AGENTS:
            if shutil.which(name):
                return name
        return None
    if pref not in SUPPORTED_AGENTS:
        raise ValueError(f"Unsupported agent {preferred!r}; expected 'auto' or one of {SUPPORTED_AGENTS}.")
    return pref if shutil.which(pref) else None


def build_agent_command(
    agent: str,
    compiled_prompt: str,
    extra_args: Sequence[str] = (),
) -> list[str]:
    """Build a safe argv list (never shell=True) for the chosen local agent CLI."""
    name = (agent or "").strip().lower()
    extras = list(extra_args)
    if name == "claude":
        return ["claude", "-p", compiled_prompt, *extras]
    if name == "codex":
        return ["codex", "exec", compiled_prompt, *extras]
    if name == "gemini":
        return ["gemini", "-p", compiled_prompt, *extras]
    if name == "agy":
        return ["agy", "--print", compiled_prompt, *extras]
    raise ValueError(f"Unsupported agent {agent!r}; expected one of {SUPPORTED_AGENTS}.")


def run_with_agent(
    compiled_prompt: str,
    *,
    agent: str = "auto",
    cwd: Path | None = None,
    dry_run: bool = False,
    extra_args: Sequence[str] = (),
    timeout: int = 600,
) -> dict[str, Any]:
    """Run (or dry-run) a compiled prompt against a local agent CLI with shell=False."""
    resolved = detect_available_agent(agent)
    installed = resolved is not None

    if dry_run:
        preview_agent = resolved if resolved is not None else (agent if agent in SUPPORTED_AGENTS else "claude")
        cmd = build_agent_command(preview_agent, compiled_prompt, extra_args=extra_args)
        return {
            "ok": True,
            "dry_run": True,
            "agent": preview_agent,
            "installed": installed,
            "returncode": 0,
            "command": cmd,
            "stdout": "",
            "stderr": "",
        }

    if not installed or resolved is None:
        hint = ", ".join(SUPPORTED_AGENTS)
        raise FileNotFoundError(f"No supported agent CLI found for {agent!r} (checked: {hint}).")

    cmd = build_agent_command(resolved, compiled_prompt, extra_args=extra_args)
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        shell=False,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return {
        "ok": proc.returncode == 0,
        "dry_run": False,
        "agent": resolved,
        "installed": True,
        "returncode": proc.returncode,
        "command": cmd,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }
