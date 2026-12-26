"""Comprehensive stdlib unit tests for xqc-prompter."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from xqc_prompter import (  # noqa: E402
    clean_brain_dump,
    compile_prompt,
    detect_domain,
    detect_language,
    extract_constraints,
)


class TestXqcPrompter(unittest.TestCase):
    def test_detect_language_tr_and_en(self) -> None:
        self.assertEqual(detect_language("kanka bi site yap sade olsun"), "tr")
        self.assertEqual(detect_language("şunu hızlıca düzeltelim"), "tr")
        self.assertEqual(detect_language("dud make a fast python cli tool zero bugs"), "en")
        self.assertEqual(detect_language(""), "en")

    def test_clean_brain_dump_strips_fillers_preserves_urls_and_numbers(self) -> None:
        raw = "dud idk bro make 3 reels from https://example.com/a?x=1&y=2 uhh lmao"
        cleaned = clean_brain_dump(raw)
        self.assertIn("https://example.com/a?x=1&y=2", cleaned)
        self.assertIn("3 reels", cleaned)
        self.assertNotIn("dud", cleaned.lower())
        self.assertNotIn("lmao", cleaned.lower())

        raw_tr = "kanka falan filan işte 64 saniye video yap yani!!!"
        cleaned_tr = clean_brain_dump(raw_tr)
        self.assertIn("64 saniye video yap", cleaned_tr)
        self.assertNotIn("kanka", cleaned_tr.lower())
        self.assertNotIn("falan", cleaned_tr.lower())

    def test_detect_all_seven_domains_and_override(self) -> None:
        self.assertEqual(detect_domain("build a python rest api endpoint with sqlite and tests"), "coding")
        self.assertEqual(detect_domain("kanka videoları kes bauhaus edit altyazı ekle"), "video_edit")
        self.assertEqual(detect_domain("design a clean mobile landing page palette and typography"), "design_ui")
        self.assertEqual(detect_domain("videolarım milyon izlenme alsın viral growth strateji"), "growth_marketing")
        self.assertEqual(detect_domain("automate telegram cron daemon workflow"), "automation")
        self.assertEqual(detect_domain("research and compare benchmarks report"), "research")
        self.assertEqual(detect_domain("write a sharp viral thread script and pitch"), "writing")

        forced = compile_prompt("hello world", domain="video_edit", lang="tr")
        self.assertEqual(forced.domain, "video_edit")
        self.assertEqual(forced.language, "tr")

    def test_extract_constraints(self) -> None:
        en_c = extract_constraints("zero bugs free fast mobile no cringe", "en")
        joined_en = " ".join(en_c).lower()
        self.assertIn("yagni", joined_en)
        self.assertIn("tests", joined_en)
        self.assertIn("zero-cost", joined_en)
        self.assertIn("latency", joined_en)
        self.assertIn("mobile-first", joined_en)

        tr_c = extract_constraints("sade olsun sıfır hata bedava hızlı mobil en iyi", "tr")
        self.assertEqual(len(tr_c), 6)

    def test_render_spec_xml_and_json_formats(self) -> None:
        tricky = "dud fix <tag> & 'quotes' > bug in api repo"
        spec = compile_prompt(tricky, target_format="spec")
        self.assertIn("# Compiled Spec [coding]", spec.rendered)
        self.assertIn("## Verification Gate", spec.rendered)
        self.assertIn("Autonomy Protocol", spec.rendered)

        xml_out = compile_prompt(tricky, target_format="xml")
        root = ET.fromstring(xml_out.rendered)
        self.assertEqual(root.tag, "prompt_spec")
        self.assertEqual(root.attrib["domain"], "coding")
        self.assertEqual(root.attrib["lang"], "en")

        json_out = compile_prompt(tricky, target_format="json")
        data = json.loads(json_out.rendered)
        self.assertEqual(data["domain"], "coding")
        self.assertIn("smart_defaults", data)
        self.assertIn("verification_gate", data)

    def test_cli_end_to_end_and_errors(self) -> None:
        env = {**os.environ, "PYTHONPATH": str(SRC)}
        cmd = [sys.executable, "-m", "xqc_prompter"]

        demo = subprocess.run([*cmd, "--demo"], env=env, capture_output=True, text=True, check=False)
        self.assertEqual(demo.returncode, 0, demo.stderr)
        self.assertIn("DEMO 1 RAW", demo.stdout)
        self.assertIn("DEMO 2 RAW", demo.stdout)

        piped = subprocess.run(
            [*cmd, "--format", "json"],
            input="kanka bi otomasyon yaz telegrama düşsün",
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(piped.returncode, 0, piped.stderr)
        parsed = json.loads(piped.stdout)
        self.assertEqual(parsed["domain"], "automation")
        self.assertEqual(parsed["language"], "tr")

        empty = subprocess.run(cmd, input="", env=env, capture_output=True, text=True, check=False)
        self.assertEqual(empty.returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
