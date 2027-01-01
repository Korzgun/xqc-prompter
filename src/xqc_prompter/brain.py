"""Local Second Brain memory for xqc-prompter (tastes, dislikes, aliases, history)."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

_URL_RE = re.compile(r"https?://\S+")


def default_brain_path() -> Path:
    """Resolve the active brain JSON path (`XQC_PROMPTER_BRAIN` overrides home)."""
    override = os.environ.get("XQC_PROMPTER_BRAIN", "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / ".xqc_prompter" / "brain.json"


def empty_brain() -> dict[str, Any]:
    """Return a clean V1 brain schema."""
    return {
        "version": 1,
        "tastes": [],
        "dislikes": [],
        "aliases": {},
        "history": [],
    }


def _normalize_brain(raw: Any) -> dict[str, Any]:
    base = empty_brain()
    if not isinstance(raw, dict):
        return base
    for key in ("tastes", "dislikes", "history"):
        val = raw.get(key)
        if isinstance(val, list):
            base[key] = val
    aliases = raw.get("aliases")
    if isinstance(aliases, dict):
        base["aliases"] = {str(k): str(v) for k, v in aliases.items() if str(k).strip() and str(v).strip()}
    if isinstance(raw.get("version"), int):
        base["version"] = raw["version"]
    return base


def _tr_fold(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


def load_brain(path: Path | None = None) -> dict[str, Any]:
    """Load local brain JSON safely, returning an empty brain when missing or unreadable."""
    target = Path(path) if path is not None else default_brain_path()
    if not target.is_file():
        return empty_brain()
    try:
        parsed = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return empty_brain()
    return _normalize_brain(parsed)


def save_brain(data: dict[str, Any], path: Path | None = None) -> Path:
    """Write brain JSON atomically with best-effort owner-only (0600) permissions."""
    target = Path(path) if path is not None else default_brain_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    normalized = _normalize_brain(data)
    payload = json.dumps(normalized, ensure_ascii=False, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=f".{target.stem}_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return target


def remember_taste(
    text: str,
    *,
    kind: str = "like",
    domain: str = "all",
    path: Path | None = None,
) -> dict[str, Any]:
    """Persist a taste preference ('like') or anti-preference ('dislike') in the local brain."""
    if kind not in ("like", "dislike"):
        raise ValueError(f"Unsupported taste kind {kind!r}; expected 'like' or 'dislike'.")
    cleaned = " ".join((text or "").split()).strip()
    if not cleaned:
        raise ValueError("Taste text cannot be empty.")
    eff_domain = (domain or "all").strip().lower() or "all"

    brain = load_brain(path)
    bucket_key = "tastes" if kind == "like" else "dislikes"
    bucket: list[dict[str, Any]] = [item for item in brain[bucket_key] if isinstance(item, dict)]

    needle = (_tr_fold(cleaned), eff_domain)
    exists = any(
        (_tr_fold(str(item.get("text") or "")), str(item.get("domain") or "all").lower()) == needle
        for item in bucket
    )
    if not exists:
        bucket.append(
            {
                "text": cleaned,
                "domain": eff_domain,
                "added_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
        )
        brain[bucket_key] = bucket
        save_brain(brain, path)
    return brain


def set_alias(trigger: str, target: str, *, path: Path | None = None) -> dict[str, Any]:
    """Save a personal shorthand alias (e.g. 'our bot' -> 'trading-bot python repo')."""
    trig = " ".join((trigger or "").split()).strip()
    tgt = " ".join((target or "").split()).strip()
    if not trig or not tgt:
        raise ValueError("Both alias trigger and target must be non-empty.")
    brain = load_brain(path)
    # Replace case-insensitively if the trigger already exists
    for existing in list(brain["aliases"].keys()):
        if _tr_fold(existing) == _tr_fold(trig) and existing != trig:
            del brain["aliases"][existing]
    brain["aliases"][trig] = tgt
    save_brain(brain, path)
    return brain


def remove_alias(trigger: str, *, path: Path | None = None) -> bool:
    """Remove an alias by trigger (case-insensitive). Returns True when removed."""
    trig = " ".join((trigger or "").split()).strip()
    if not trig:
        return False
    brain = load_brain(path)
    removed = False
    for existing in list(brain["aliases"].keys()):
        if _tr_fold(existing) == _tr_fold(trig):
            del brain["aliases"][existing]
            removed = True
    if removed:
        save_brain(brain, path)
    return removed


def resolve_aliases(raw: str, aliases: dict[str, str]) -> tuple[str, list[tuple[str, str]]]:
    """Expand personal shorthand aliases longest-first, shielding URLs and word boundaries."""
    text = raw or ""
    if not text or not aliases:
        return text, []

    urls: list[str] = []

    def _shield(match: re.Match[str]) -> str:
        urls.append(match.group(0))
        return f"__XQC_URL_{len(urls) - 1}__"

    shielded = _URL_RE.sub(_shield, text)
    matched: list[tuple[str, str]] = []
    seen_targets: set[str] = set()

    ordered = sorted(
        ((str(k).strip(), str(v).strip()) for k, v in aliases.items() if str(k).strip() and str(v).strip()),
        key=lambda kv: len(kv[0]),
        reverse=True,
    )
    for trig, target in ordered:
        pattern = re.compile(rf"(?<!\w){re.escape(trig)}(?!\w)", flags=re.IGNORECASE | re.UNICODE)
        if pattern.search(shielded):
            shielded = pattern.sub(target, shielded)
            key = _tr_fold(trig)
            if key not in seen_targets:
                matched.append((trig, target))
                seen_targets.add(key)

    for idx, url in enumerate(urls):
        shielded = shielded.replace(f"__XQC_URL_{idx}__", url)

    return shielded, matched


def matching_memory(brain: dict[str, Any] | None, domain: str) -> tuple[list[str], list[str]]:
    """Return `(likes, dislikes)` applicable to `domain` (entries with domain='all' or exact match)."""
    if not isinstance(brain, dict):
        return [], []
    eff = (domain or "general").strip().lower()

    def _pick(key: str) -> list[str]:
        out: list[str] = []
        seen: set[str] = set()
        for item in brain.get(key) or []:
            if not isinstance(item, dict):
                continue
            item_dom = str(item.get("domain") or "all").strip().lower()
            text = str(item.get("text") or "").strip()
            if not text or (item_dom not in ("all", eff)):
                continue
            folded = _tr_fold(text)
            if folded not in seen:
                out.append(text)
                seen.add(folded)
        return out

    return _pick("tastes"), _pick("dislikes")


def record_history(
    raw: str,
    cleaned: str,
    domain: str,
    *,
    path: Path | None = None,
    max_items: int = 50,
) -> None:
    """Append a compiled request summary to history, trimming to `max_items`."""
    brain = load_brain(path)
    hist = list(brain.get("history") or [])
    hist.append(
        {
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
            "domain": domain,
            "raw": raw[:400],
            "cleaned": cleaned[:400],
        }
    )
    brain["history"] = hist[-max(1, int(max_items)):]
    save_brain(brain, path)


def _infer_domain_from_hint(hint: str) -> str:
    low = _tr_fold(hint or "")
    if any(k in low for k in ("video", "edit", "reel", "short", "kapak", "ses", "tts", "audio", "swiss", "finance", "tech", "education", "saas", "media")):
        return "video_edit"
    if any(k in low for k in ("quant", "bot", "kod", "code", "api", "git", "python", "service", "hub")):
        return "coding"
    if any(k in low for k in ("growth", "seo", "ctr", "viral", "sosyal", "x radar", "etkileşim")):
        return "growth_marketing"
    if any(k in low for k in ("otomasyon", "cron", "adb", "redmi", "ısıtma", "agent", "telegram")):
        return "automation"
    return "all"


def import_dislikes_markdown(
    md_path: Path,
    *,
    path: Path | None = None,
    max_items: int = 40,
) -> int:
    """Import anti-slop rules from a markdown table or bullet list into Second Brain dislikes."""
    src = Path(md_path)
    if not src.is_file():
        raise FileNotFoundError(f"Markdown ledger not found: {src}")

    before = len(load_brain(path)["dislikes"])
    imported = 0
    for raw_line in src.read_text(encoding="utf-8").splitlines():
        if imported >= max(1, int(max_items)):
            break
        line = raw_line.strip()
        if not line:
            continue
        # Markdown table row: | date | project | detail | ... |
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) < 3:
                continue
            if all(set(c) <= {"-", ":", " "} for c in cells):
                continue
            if _tr_fold(cells[0]) in ("tarih", "date") or _tr_fold(cells[2]).startswith("beğenilmeyen"):
                continue
            project_hint = cells[1]
            detail = re.sub(r"`([^`]+)`", r"\1", cells[2]).strip()
            if len(detail) < 8:
                continue
            dom = _infer_domain_from_hint(f"{project_hint} {detail}")
            prev_n = len(load_brain(path)["dislikes"])
            remember_taste(detail[:220], kind="dislike", domain=dom, path=path)
            if len(load_brain(path)["dislikes"]) > prev_n:
                imported += 1
        elif line.startswith(("- ", "* ")):
            detail = re.sub(r"^[-*]\s+", "", line).strip()
            if len(detail) < 8 or detail.startswith("**"):
                continue
            dom = _infer_domain_from_hint(detail)
            prev_n = len(load_brain(path)["dislikes"])
            remember_taste(detail[:220], kind="dislike", domain=dom, path=path)
            if len(load_brain(path)["dislikes"]) > prev_n:
                imported += 1

    return len(load_brain(path)["dislikes"]) - before
