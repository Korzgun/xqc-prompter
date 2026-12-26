"""Unit and end-to-end tests for xqc-prompter V2 (Second Brain Edition)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from xqc_prompter import (  # noqa: E402
    audit_spec,
    build_agent_command,
    compile_prompt,
    format_workspace_lines,
    import_dislikes_markdown,
    learn_feedback,
    load_brain,
    matching_memory,
    record_history,
    refine_prompt,
    remember_taste,
    remove_alias,
    resolve_aliases,
    run_with_agent,
    set_alias,
    sniff_workspace,
)


class TestSecondBrainV2(unittest.TestCase):
    def test_brain_tastes_dislikes_dedup_and_domain_filtering(self) -> None:
        with tempfile.TemporaryDirectory() as raw_td:
            bp = Path(raw_td) / "brain.json"
            remember_taste("Keep output concise", kind="like", domain="all", path=bp)
            remember_taste("keep output concise", kind="like", domain="all", path=bp)
            remember_taste("Swiss poster cream palette", kind="like", domain="video_edit", path=bp)
            remember_taste("No neon cyan gradients", kind="dislike", domain="all", path=bp)
            remember_taste("No slow 90s intros", kind="dislike", domain="video_edit", path=bp)

            brain = load_brain(bp)
            self.assertEqual(len(brain["tastes"]), 2)
            self.assertEqual(len(brain["dislikes"]), 2)

            v_likes, v_dis = matching_memory(brain, "video_edit")
            self.assertEqual(len(v_likes), 2)
            self.assertEqual(len(v_dis), 2)

            c_likes, c_dis = matching_memory(brain, "coding")
            self.assertEqual(c_likes, ["Keep output concise"])
            self.assertEqual(c_dis, ["No neon cyan gradients"])

    def test_aliases_turkish_boundaries_and_url_shielding(self) -> None:
        with tempfile.TemporaryDirectory() as raw_td:
            bp = Path(raw_td) / "brain.json"
            set_alias("bizim bot", "demo_trading_bot python repo", path=bp)
            set_alias("geçenki edit", "Swiss Bauhaus 9:16 video", path=bp)
            brain = load_brain(bp)

            raw = "kanka bizim bot için https://example.com/bizim-bot?q=1 kontrol et ve geçenki edit gibi yap"
            expanded, matched = resolve_aliases(raw, brain["aliases"])
            self.assertIn("demo_trading_bot python repo", expanded)
            self.assertIn("Swiss Bauhaus 9:16 video", expanded)
            self.assertIn("https://example.com/bizim-bot?q=1", expanded)
            self.assertEqual(len(matched), 2)

            self.assertTrue(remove_alias("BİZİM BOT", path=bp))
            self.assertFalse(remove_alias("nonexistent", path=bp))

    def test_record_history_caps_entries(self) -> None:
        with tempfile.TemporaryDirectory() as raw_td:
            bp = Path(raw_td) / "brain.json"
            for i in range(60):
                record_history(f"raw {i}", f"clean {i}", "coding", path=bp, max_items=10)
            brain = load_brain(bp)
            self.assertEqual(len(brain["history"]), 10)
            self.assertEqual(brain["history"][-1]["raw"], "raw 59")

    def test_workspace_sniffer_and_domain_auto_nudge(self) -> None:
        with tempfile.TemporaryDirectory() as raw_td:
            ws = Path(raw_td) / "sample_app"
            ws.mkdir()
            (ws / "pyproject.toml").write_text("[project]\nname='sample'\n", encoding="utf-8")
            (ws / "package.json").write_text(
                json.dumps({"dependencies": {"react": "19.0.0", "remotion": "4.0.0"}}),
                encoding="utf-8",
            )
            (ws / "tsconfig.json").write_text("{}", encoding="utf-8")
            (ws / "tests").mkdir()
            (ws / "README.md").write_text("# Sample\n", encoding="utf-8")

            ctx = sniff_workspace(ws)
            self.assertEqual(ctx["root"], "sample_app")
            self.assertIn("Python", ctx["stack"])
            self.assertIn("Node", ctx["stack"])
            self.assertIn("TypeScript", ctx["stack"])
            self.assertIn("React", ctx["stack"])
            self.assertIn("Remotion", ctx["stack"])
            self.assertTrue(ctx["has_tests"])
            self.assertIn("README.md", ctx["docs"])

            tr_lines = format_workspace_lines(ctx, "tr")
            en_lines = format_workspace_lines(ctx, "en")
            self.assertTrue(any("Proje:" in ln for ln in tr_lines))
            self.assertTrue(any("Project:" in ln for ln in en_lines))

            # Generic request inside a coding repo auto-upgrades domain from general -> coding
            compiled = compile_prompt("fix it please", workspace=ctx)
            self.assertEqual(compiled.domain, "coding")
            self.assertTrue(compiled.workspace_context)

    def test_compiler_v2_renders_memory_in_spec_xml_and_json(self) -> None:
        brain = {
            "tastes": [{"text": "Sıcak parşömen tonları <warm>", "domain": "video_edit"}],
            "dislikes": [{"text": "Neon & mor gradyan yok", "domain": "all"}],
            "aliases": {"geçenki edit": "Swiss Bauhaus video"},
            "history": [],
        }
        ws = {"root": "demo", "stack": ["Python"], "has_tests": True, "docs": [], "git_branch": "main", "dirty_files": []}

        spec = compile_prompt("geçenki edit gibi yap", domain="video_edit", lang="tr", brain=brain, workspace=ws)
        self.assertIn("## Ortam Bağlamı", spec.rendered)
        self.assertIn("## Çözülen Kısaltmalar", spec.rendered)
        self.assertIn("## 2. Beyin Hafızası", spec.rendered)
        self.assertIn("Tercih: Sıcak parşömen tonları", spec.rendered)
        self.assertIn("Asla Yapma: Neon & mor gradyan yok", spec.rendered)

        xml_out = compile_prompt("geçenki edit gibi yap", domain="video_edit", lang="tr", target_format="xml", brain=brain, workspace=ws)
        root = ET.fromstring(xml_out.rendered)
        self.assertIsNotNone(root.find("workspace_context"))
        self.assertIsNotNone(root.find("resolved_aliases"))
        self.assertIsNotNone(root.find("preferences"))
        self.assertIsNotNone(root.find("avoid_from_memory"))

        json_out = compile_prompt("geçenki edit gibi yap", domain="video_edit", lang="tr", target_format="json", brain=brain, workspace=ws)
        parsed = json.loads(json_out.rendered)
        self.assertEqual(parsed["memory_likes"], ["Sıcak parşömen tonları <warm>"])
        self.assertEqual(parsed["resolved_aliases"], ["geçenki edit -> Swiss Bauhaus video"])

    def test_runner_commands_dry_run_and_shell_false(self) -> None:
        self.assertEqual(build_agent_command("claude", "HI"), ["claude", "-p", "HI"])
        self.assertEqual(build_agent_command("codex", "HI"), ["codex", "exec", "HI"])
        self.assertEqual(build_agent_command("gemini", "HI"), ["gemini", "-p", "HI"])
        self.assertEqual(build_agent_command("agy", "HI"), ["agy", "--print", "HI"])

        with mock.patch("xqc_prompter.runner.shutil.which", return_value=None):
            preview = run_with_agent("HELLO", agent="auto", dry_run=True)
            self.assertTrue(preview["ok"])
            self.assertFalse(preview["installed"])
            self.assertEqual(preview["command"], ["claude", "-p", "HELLO"])

        fake_proc = subprocess.CompletedProcess(args=["claude", "-p", "HELLO"], returncode=0, stdout="DONE\n", stderr="")
        with mock.patch("xqc_prompter.runner.shutil.which", return_value="/usr/local/bin/claude"), \
             mock.patch("xqc_prompter.runner.subprocess.run", return_value=fake_proc) as run_mock:
            res = run_with_agent("HELLO", agent="claude", dry_run=False)
        self.assertTrue(res["ok"])
        self.assertEqual(res["stdout"], "DONE\n")
        self.assertFalse(run_mock.call_args.kwargs["shell"])

    def test_cli_second_brain_workflow_isolated(self) -> None:
        with tempfile.TemporaryDirectory() as raw_td:
            bp = Path(raw_td) / "brain.json"
            ws = Path(raw_td) / "proj"
            ws.mkdir()
            (ws / "pyproject.toml").write_text("[project]\nname='proj'\n", encoding="utf-8")
            env = {**os.environ, "PYTHONPATH": str(SRC)}
            base = [sys.executable, "-m", "xqc_prompter", "--brain", str(bp)]

            r_save = subprocess.run(
                [
                    *base,
                    "-d", "coding",
                    "--like", "En küçük çalışan değişikliği yap",
                    "--dislike", "Gereksiz paket ekleme",
                    "--alias", "bizim bot=Python cli araç",
                ],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_save.returncode, 0, r_save.stderr)

            r_show = subprocess.run([*base, "--show-brain", "-f", "json"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_show.returncode, 0, r_show.stderr)
            show_data = json.loads(r_show.stdout)
            self.assertEqual(len(show_data["tastes"]), 1)
            self.assertEqual(len(show_data["dislikes"]), 1)
            self.assertIn("bizim bot", show_data["aliases"])

            r_run = subprocess.run(
                [*base, "--cwd", str(ws), "--run", "auto", "--dry-run", "-f", "json", "kanka bizim bot hızlandır"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_run.returncode, 0, r_run.stderr)
            payload = json.loads(r_run.stdout)
            self.assertEqual(payload["compiled"]["domain"], "coding")
            self.assertEqual(payload["compiled"]["memory_likes"], ["En küçük çalışan değişikliği yap"])
            self.assertEqual(payload["compiled"]["resolved_aliases"], ["bizim bot -> Python cli araç"])
            self.assertTrue(payload["run"]["dry_run"])

            # History recorded since --brain was explicitly provided
            self.assertEqual(len(load_brain(bp)["history"]), 1)

    def test_v3_self_refining_loop_patches_gaps_across_formats(self) -> None:
        base = compile_prompt("fix it", domain="coding", lang="en")
        first_audit = audit_spec(base)
        self.assertLess(first_audit["score"], 100)

        res = refine_prompt("fix it", domain="coding", lang="en", target_format="spec", max_rounds=3, target_score=92)
        self.assertGreater(res["final_score"], res["initial_score"])
        self.assertGreaterEqual(res["final_score"], 92)
        self.assertIn("## Self-Audit Gap Fixes", res["compiled"].rendered)
        self.assertTrue(res["added_gaps"])

        res_xml = refine_prompt("güzel yap", domain="video_edit", lang="tr", target_format="xml", max_rounds=3)
        root = ET.fromstring(res_xml["compiled"].rendered)
        self.assertIn("quality_score", root.attrib)
        self.assertIsNotNone(root.find("gap_fixes"))
        self.assertGreaterEqual(res_xml["final_score"], 92)

        res_json = refine_prompt("automate backups", domain="automation", lang="en", target_format="json", max_rounds=3)
        data = json.loads(res_json["compiled"].rendered)
        self.assertEqual(data["quality_score"], res_json["final_score"])
        self.assertTrue(data["auto_filled_gaps"])

    def test_v3_learn_feedback_and_import_dislikes_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as raw_td:
            bp = Path(raw_td) / "brain.json"
            fb = learn_feedback("kanka renkler çok cırtlak olmuş.", domain="video_edit", path=bp)
            self.assertEqual(fb["saved"], "renkler çok cırtlak olmuş")
            self.assertEqual(fb["kind"], "dislike")

            compiled = compile_prompt("video yap", domain="video_edit", lang="tr", brain=load_brain(bp))
            self.assertIn("renkler çok cırtlak olmuş", compiled.rendered)

            md = Path(raw_td) / "dislikes.md"
            md.write_text(
                "| Tarih | Kanal / Proje | Beğenilmeyen Detay | Tekrar | Durum |\n"
                "| :--- | :--- | :--- | :---: | :--- |\n"
                "| 2026-12-01 | Video Pilot | Ham sinüs ıslıklı rahatsız edici ses efektleri | 1 | Açık |\n"
                "| 2026-12-02 | Trading Bot | Onaysız risk limiti değişikliği | 1 | Kapalı |\n"
                "- Gereksiz karmaşık mimari kurma\n",
                encoding="utf-8",
            )
            added = import_dislikes_markdown(md, path=bp)
            self.assertEqual(added, 3)
            # Re-importing same file adds 0 duplicates
            self.assertEqual(import_dislikes_markdown(md, path=bp), 0)

            brain = load_brain(bp)
            v_likes, v_dis = matching_memory(brain, "video_edit")
            self.assertEqual(v_likes, [])
            self.assertTrue(any("sinüs" in d for d in v_dis))
            self.assertTrue(any("karmaşık" in d for d in v_dis))

    def test_v3_cli_loop_feedback_and_sync_md(self) -> None:
        with tempfile.TemporaryDirectory() as raw_td:
            bp = Path(raw_td) / "brain.json"
            md = Path(raw_td) / "ledger.md"
            md.write_text("| Tarih | Proje | Beğenilmeyen | Durum |\n|---|---|---|---|\n| 2026-12-10 | Video Edit | Boş siyah açılış karesi | Açık |\n", encoding="utf-8")
            env = {**os.environ, "PYTHONPATH": str(SRC)}
            base = [sys.executable, "-m", "xqc_prompter", "--brain", str(bp)]

            r_sync = subprocess.run([*base, "--sync-md", str(md)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_sync.returncode, 0, r_sync.stderr)
            self.assertIn("Synced 1 rule", r_sync.stdout)

            r_fb = subprocess.run([*base, "-d", "coding", "--feedback", "bro stop adding bloat deps"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(r_fb.returncode, 0, r_fb.stderr)

            r_loop = subprocess.run(
                [*base, "--no-context", "-d", "coding", "--loop", "-f", "json", "speed it up"],
                env=env, capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_loop.returncode, 0, r_loop.stderr)
            parsed = json.loads(r_loop.stdout)
            self.assertGreaterEqual(parsed["quality_score"], 92)
            self.assertIn("stop adding bloat deps", parsed["memory_dislikes"])
            self.assertTrue(parsed["auto_filled_gaps"])

    def test_v4_compact_format_saves_tokens_and_enforces_plain_reply(self) -> None:
        raw_en = "dud idk make like a super fast python cli tool zero bugs free no cringe"
        spec_en = compile_prompt(raw_en, domain="coding", lang="en", target_format="spec")
        comp_en = compile_prompt(raw_en, domain="coding", lang="en", target_format="compact")
        self.assertLess(len(comp_en.rendered), len(spec_en.rendered) * 0.65)
        self.assertIn("GOAL:", comp_en.rendered)
        self.assertIn("AVOID:", comp_en.rendered)
        self.assertIn("GATE:", comp_en.rendered)
        self.assertIn("REPLY:", comp_en.rendered)

        raw_tr = "kanka bi video yap sade olsun sıfır hata mobilde güzel dursun"
        spec_tr = compile_prompt(raw_tr, domain="video_edit", lang="tr", target_format="spec")
        comp_tr = compile_prompt(raw_tr, domain="video_edit", lang="tr", target_format="compact")
        self.assertLess(len(comp_tr.rendered), len(spec_tr.rendered) * 0.65)
        self.assertIn("HEDEF:", comp_tr.rendered)
        self.assertIn("KAÇIN:", comp_tr.rendered)
        self.assertIn("KAPI:", comp_tr.rendered)
        self.assertIn("YANIT:", comp_tr.rendered)

        env = {**os.environ, "PYTHONPATH": str(SRC)}
        r_comp = subprocess.run(
            [sys.executable, "-m", "xqc_prompter", "--no-brain", "--no-context", "--compact", raw_tr],
            env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(r_comp.returncode, 0, r_comp.stderr)
        self.assertIn("YANIT:", r_comp.stdout)

        r_run = subprocess.run(
            [sys.executable, "-m", "xqc_prompter", "--no-brain", "--no-context", "--run", "auto", "--dry-run", raw_en],
            env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(r_run.returncode, 0, r_run.stderr)
        self.assertIn("REPLY:", r_run.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
