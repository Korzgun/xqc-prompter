"""Iterative self-refining gap-closing loop and feedback learning for xqc-prompter V3."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .brain import remember_taste
from .compiler import CompiledPrompt, compile_prompt, render_output

_GAP_RULES: tuple[dict[str, Any], ...] = (
    {
        "id": "missing_edge_cases",
        "penalty": 12,
        "domains": None,
        "keywords": ("edge case", "edge cases", "error", "invalid", "boundary", "uç durum", "hata", "sınır", "geçersiz"),
        "patch_en": "Handle empty, malformed, and boundary inputs explicitly with clear actionable errors.",
        "patch_tr": "Boş, bozuk ve sınır girdileri açık, anlaşılır hata mesajlarıyla güvenle yönet.",
    },
    {
        "id": "missing_acceptance_metrics",
        "penalty": 12,
        "domains": None,
        "keywords": ("test", "lufs", "1080", "30fps", "latency", "ms", "mb", "metric", "score", "%", "doğrula", "ölç", "boyut", "çözünürlük", "süre"),
        "patch_en": "Define measurable acceptance checks (tests pass, exact sizes/loudness/latency targets verified).",
        "patch_tr": "Ölçülebilir kabul kriterleri belirle (testlerin geçmesi, kesin boyut/ses/süre hedeflerinin doğrulanması).",
    },
    {
        "id": "ambiguous_scope",
        "penalty": 10,
        "domains": None,
        "keywords": (),  # checked via word count < 5
        "patch_en": "Scope to the smallest complete deliverable; avoid unrelated refactors and list assumptions in 1-2 lines.",
        "patch_tr": "Kapsamı en küçük tam teslimle sınırla; alakasız değişiklik yapma ve varsayımları 1-2 satırla yaz.",
    },
    {
        "id": "missing_safety_boundary",
        "penalty": 10,
        "domains": None,
        "keywords": ("delete", "deleting", "confirm", "permission", "irreversible", "silme", "onay", "para", "dış yayın", "harici"),
        "patch_en": "Require explicit confirmation before deleting data, spending money, publishing publicly, or sending external messages.",
        "patch_tr": "Veri silme, harcama, canlı yayın veya dış mesaj gönderimi öncesinde mutlaka açık onay al.",
    },
    {
        "id": "missing_platform_target",
        "penalty": 10,
        "domains": ("video_edit", "design_ui"),
        "keywords": ("9:16", "1080", "1920", "mobile", "responsive", "vertical", "mobil", "dikey", "güvenli alan", "safe zone"),
        "patch_en": "Lock explicit mobile-first target (9:16 vertical 1080x1920 or mobile viewport safe zones).",
        "patch_tr": "Mobil öncelikli hedefi kilitle (dikey 9:16 1080x1920 veya mobil güvenli ekran alanı).",
    },
    {
        "id": "missing_rollback_or_idempotency",
        "penalty": 10,
        "domains": ("automation", "coding"),
        "keywords": ("idempotent", "retry", "rollback", "safe", "atomic", "tekrar", "geri al", "çift", "güvenli", "atomik"),
        "patch_en": "Ensure idempotent re-runs, atomic writes, and safe rollback/retry bounds on failure.",
        "patch_tr": "Tekrar çalıştırmada çift işlem üretmeyen (idempotent), atomik ve sınırlı yeniden denemeli yapı kur.",
    },
)


def _spec_corpus(spec: CompiledPrompt) -> str:
    parts = [
        spec.cleaned_intent,
        *spec.requirements,
        *spec.smart_defaults,
        *spec.constraints,
        spec.verification_gate,
        *spec.autonomy_rules,
        *spec.auto_filled_gaps,
    ]
    return " ".join(parts).replace("İ", "i").replace("I", "ı").lower()


def audit_spec(
    spec: CompiledPrompt,
    *,
    workspace: dict[str, Any] | None = None,  # reserved for future stack-aware checks
) -> dict[str, Any]:
    """Audit a CompiledPrompt for concrete Staff-level gaps and return a 0-100 score."""
    del workspace
    corpus = _spec_corpus(spec)
    intent_words = re.findall(r"[^\W_]+", spec.cleaned_intent, flags=re.UNICODE)
    gaps: list[dict[str, Any]] = []
    penalty_sum = 0

    for rule in _GAP_RULES:
        domains = rule["domains"]
        if domains is not None and spec.domain not in domains:
            continue
        rid = rule["id"]
        if rid == "ambiguous_scope":
            already_patched = any(
                "smallest complete deliverable" in g.lower() or "en küçük tam teslimle" in g.lower()
                for g in spec.auto_filled_gaps
            )
            missing = len(intent_words) < 5 and not already_patched
        else:
            missing = not any(kw in corpus for kw in rule["keywords"])
        if missing:
            penalty_sum += int(rule["penalty"])
            gaps.append(
                {
                    "id": rid,
                    "penalty": int(rule["penalty"]),
                    "patch_en": rule["patch_en"],
                    "patch_tr": rule["patch_tr"],
                }
            )

    score = max(0, min(100, 100 - penalty_sum))
    return {"score": score, "gaps": gaps}


def refine_prompt(
    raw: str,
    *,
    domain: str | None = None,
    lang: str | None = None,
    mode: str = "autonomous",
    target_format: str = "spec",
    brain: dict[str, Any] | None = None,
    workspace: dict[str, Any] | None = None,
    max_rounds: int = 3,
    target_score: int = 92,
) -> dict[str, Any]:
    """Iteratively compile, audit, and patch missing gaps until target_score or max_rounds."""
    current = compile_prompt(
        raw,
        domain=domain,
        lang=lang,
        mode=mode,
        target_format=target_format,
        brain=brain,
        workspace=workspace,
    )
    is_tr = current.language == "tr"
    rounds: list[dict[str, Any]] = []
    added_gaps: list[str] = []
    auto_patches: list[str] = []

    audit = audit_spec(current, workspace=workspace)
    initial_score = int(audit["score"])
    rounds.append({"round": 0, "score": initial_score, "remaining_gaps": [g["id"] for g in audit["gaps"]]})

    for r_idx in range(1, max(1, int(max_rounds)) + 1):
        if int(audit["score"]) >= int(target_score) or not audit["gaps"]:
            break
        batch = audit["gaps"]
        new_ids: list[str] = []
        for gap in batch:
            patch_txt = gap["patch_tr"] if is_tr else gap["patch_en"]
            if patch_txt not in auto_patches:
                auto_patches.append(patch_txt)
                added_gaps.append(gap["id"])
                new_ids.append(gap["id"])
        if not new_ids:
            break
        data = current.to_dict()
        data["auto_filled_gaps"] = tuple(auto_patches)
        tmp_spec = CompiledPrompt(**{**data, "rendered": ""})
        audit = audit_spec(tmp_spec, workspace=workspace)
        data["quality_score"] = int(audit["score"])
        updated = CompiledPrompt(**{**data, "rendered": ""})
        rendered = render_output(updated, target_format=target_format)
        current = CompiledPrompt(**{**updated.to_dict(), "rendered": rendered})
        rounds.append(
            {
                "round": r_idx,
                "score": int(audit["score"]),
                "patched": new_ids,
                "remaining_gaps": [g["id"] for g in audit["gaps"]],
            }
        )

    if current.quality_score is None:
        data = current.to_dict()
        data["quality_score"] = int(audit["score"])
        updated = CompiledPrompt(**{**data, "rendered": ""})
        rendered = render_output(updated, target_format=target_format)
        current = CompiledPrompt(**{**updated.to_dict(), "rendered": rendered})

    return {
        "compiled": current,
        "rounds": rounds,
        "initial_score": initial_score,
        "final_score": int(audit["score"]),
        "added_gaps": added_gaps,
    }


def learn_feedback(
    feedback: str,
    *,
    domain: str = "all",
    path: Path | None = None,
) -> dict[str, Any]:
    """Convert a rough user complaint into a permanent anti-slop dislike rule."""
    cleaned = " ".join((feedback or "").split()).strip(" .,;:-")
    if not cleaned:
        raise ValueError("Feedback text cannot be empty.")
    # Strip conversational lead-ins like "kanka " or "bro "
    cleaned = re.sub(r"^(?:kanka|bro|dud+e?|ya|abi|bak)\s+", "", cleaned, flags=re.IGNORECASE).strip()
    if not cleaned:
        raise ValueError("Feedback text cannot be empty after cleanup.")
    remember_taste(cleaned, kind="dislike", domain=domain, path=path)
    return {"saved": cleaned, "domain": (domain or "all").strip().lower() or "all", "kind": "dislike"}
