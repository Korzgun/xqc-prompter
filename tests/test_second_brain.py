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
    build_agent_command,
    compile_prompt,
    format_workspace_lines,
    load_brain,
    matching_memory,
    record_history,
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
            set_alias("bizim bot", "Nexus_Quant TradeBot_v4 python repo", path=bp)
            set_alias("geçenki edit", "Swiss Bauhaus 9:16 video", path=bp)
            brain = load_brain(bp)

            raw = "kanka bizim bot için https://example.com/bizim-bot?q=1 kontrol et ve geçenki edit gibi yap"
            expanded, matched = resolve_aliases(raw, brain["aliases"])
            self.assertIn("Nexus_Quant TradeBot_v4 python repo", expanded)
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
