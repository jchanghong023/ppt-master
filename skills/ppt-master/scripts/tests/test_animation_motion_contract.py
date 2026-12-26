#!/usr/bin/env python3
"""Regress native playback and timing in exported PowerPoint decks.

Usage:
    python3 -m unittest tests.test_animation_motion_contract

Dependencies:
    Standard project dependencies.
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from xml.etree import ElementTree as ET

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from pptx_animations import PML_NS, read_slide_animation_sequence  # noqa: E402
from pptx_transitions import read_slide_transition_xml  # noqa: E402
from svg_to_pptx.animation_config import validate_animation_config  # noqa: E402
from svg_to_pptx.pptx_package import cli  # noqa: E402


class MotionContractTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "svg_output"
        self.source.mkdir()
        self.slide = self.source / "01.svg"
        self.slide.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" lang="en" '
            'data-pptx-page-role="content">'
            '<g id="alpha"><rect x="30" y="40" width="60" height="60" fill="#A0A0A0"/></g>'
            '<g id="beta"><rect x="130" y="40" width="60" height="60" fill="#B0B0B0"/></g>'
            '<g id="gamma"><rect x="230" y="40" width="60" height="60" fill="#C0C0C0"/></g>'
            '</svg>', encoding="utf-8",
        )
        self.config = self.root / "animations.json"

    def _export(self, name: str, *args: str, failed: bool = False) -> Path:
        path = self.root / f"{name}.pptx"
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            code = cli.main([str(self.root), "-s", "svg_output", "-o", str(path), *args])
        self.log = log.getvalue()
        if failed:
            self.assertNotEqual(code, 0, self.log)
        else:
            self.assertEqual(code, 0, self.log)
        return path

    def test_kiosk_advances_survive_disabling_motion(self) -> None:
        (self.source / "02.svg").write_bytes(self.slide.read_bytes())
        config = {
            "defaults": {"animation": {"effect": "entrance_fade"}, "transition": {"auto_advance": 4}},
            "slides": {"02": {"transition": {"effect": "push", "auto_advance": 5}}},
        }
        self.config.write_text(json.dumps(config), encoding="utf-8")
        with zipfile.ZipFile(self._export("base", "--kiosk", "--no-animations")) as deck:
            self.assertIsNotNone(ET.fromstring(deck.read("ppt/presProps.xml")).find(f".//{{{PML_NS}}}kiosk"))
            for number, advance in enumerate([4000, 5000], 1):
                slide = deck.read(f"ppt/slides/slide{number}.xml")
                timing = read_slide_transition_xml(slide)
                self.assertEqual(timing.advance_after_ms, advance)
                self.assertIsNone(timing.effect)
                self.assertFalse(read_slide_animation_sequence(slide).rows)
        self.config.write_text("{}", encoding="utf-8")
        self._export("no-nav", "--kiosk", "--no-animations")
        self.assertIn("no automatic advance or slide jump", self.log)
        self._export("zero", "--kiosk", "--no-animations", "--auto-advance", "0")
        self.assertNotIn("[KIOSK][WARNING]", self.log)

    def test_no_animations_still_reads_default_sidecar_for_advance_timings(self) -> None:
        for payload in ("{", "[]", '{"version": 2}'):
            with self.subTest(payload=payload):
                self.config.write_text(payload, encoding="utf-8")
                path = self._export("broken", "--no-animations", failed=True)
                self.assertIn("Failed to load animation config", self.log)
                self.assertFalse(path.exists())

    def test_static_morph_endpoints_do_not_get_automatic_entrances(self) -> None:
        page = self.slide.read_text(encoding="utf-8").replace('id="alpha"', 'id="footer"')
        self.slide.write_text(page, encoding="utf-8")
        (self.source / "02.svg").write_text(page, encoding="utf-8")
        config = {
            "defaults": {"animation": {"effect": "entrance_fade"}},
            "slides": {"02": {
                "transition": {"effect": "morph"},
                "morph": {"from": "01", "pairs": {"k": {"from": "footer", "to": "footer"}}},
            }},
        }
        self.config.write_text(json.dumps(config), encoding="utf-8")
        with zipfile.ZipFile(self._export("morph")) as deck:
            for number in (1, 2):
                slide = deck.read(f"ppt/slides/slide{number}.xml")
                rows = read_slide_animation_sequence(slide).rows
                endpoint = ET.fromstring(slide).find(".//{*}cNvPr[@name='!!k']")
                self.assertIsNotNone(endpoint)
                self.assertEqual(len(rows), 2)
                self.assertNotIn(int(endpoint.get("id")), [row.shape_id for row in rows])

    def test_trigger_identity_does_not_grant_automatic_entrance(self) -> None:
        page = self.slide.read_text(encoding="utf-8").replace(
            'id="alpha"', 'id="control" data-pptx-role="decoration"')
        self.slide.write_text(page, encoding="utf-8")
        for mode in ("auto", "entrance_fade"):
            for explicit in (False, True):
                with self.subTest(mode=mode, explicit=explicit):
                    groups = {"beta": {"effect": "entrance_fade", "trigger_shape": "control"}}
                    if explicit:
                        groups["control"] = {"effect": "entrance_appear"}
                    config = {"slides": {"01": {"groups": groups}}}
                    self.config.write_text(json.dumps(config), encoding="utf-8")
                    with zipfile.ZipFile(self._export(f"trigger-{mode}-{explicit}", "-a", mode)) as deck:
                        slide = deck.read("ppt/slides/slide1.xml")
                    rows = read_slide_animation_sequence(slide).rows
                    control = ET.fromstring(slide).find(".//{*}cNvPr[@name='control']")
                    control_id = int(control.get("id"))
                    self.assertEqual([r.trigger_shape_id for r in rows if r.trigger_shape_id], [control_id])
                    self.assertEqual([r.effect for r in rows if r.shape_id == control_id],
                                     ["entrance_appear"] if explicit else [])
                    self.assertEqual(len(rows), 3 if explicit else 2)

    def test_native_after_effects_keep_their_click_behavior(self) -> None:
        cases = (
            ("hide-on-next-click", "hide-on-next-click"),
            ({"type": "dim", "color": "#333333"}, "dim"),
            ("hide", "hide"),
        )
        for after_effect, expected in cases:
            with self.subTest(after_effect=after_effect):
                config = {"defaults": {"animation": {"effect": "entrance_fade", "after_effect": after_effect}}}
                self.config.write_text(json.dumps(config), encoding="utf-8")
                with zipfile.ZipFile(self._export("live")) as deck:
                    slide = deck.read("ppt/slides/slide1.xml")
                self.assertEqual(
                    [row.after_effect for row in read_slide_animation_sequence(slide).rows],
                    [expected] * 3,
                )

    def test_trigger_cycles_require_hidden_entrances(self) -> None:
        groups = {
            "alpha": {"effect": "entrance_fade", "trigger_shape": "beta"},
            "beta": {"effect": "entrance_appear", "trigger_shape": "alpha"},
        }
        config = {"slides": {"01": {"groups": groups}}}
        self.assertIn("entrance cycle", " ".join(validate_animation_config(self.root, config)))
        groups["alpha"]["effect"] = "emphasis_grow_shrink"
        self.assertFalse(validate_animation_config(self.root, config))
        groups["alpha"] = {"effects": [
            {"effect": "entrance_fade", "trigger_shape": "beta"},
            {"effect": "entrance_fade", "trigger_shape": "gamma"},
        ]}
        self.assertFalse(validate_animation_config(self.root, config))

    def test_export_preserves_split_push_and_zero_advance(self) -> None:
        config = {"slides": {"01": {
            "transition": {"effect": "push", "effect_options": {"direction": "left"}, "auto_advance": 0},
            "groups": {"alpha": {"effect": "entrance_split", "effect_options": {"direction": "horizontal_out"}}},
        }}}
        self.config.write_text(json.dumps(config), encoding="utf-8")
        with zipfile.ZipFile(self._export("motion")) as deck:
            slide = deck.read("ppt/slides/slide1.xml")
        transition = read_slide_transition_xml(slide)
        self.assertEqual(transition.canonical_effect, "push")
        self.assertEqual(transition.effect_options["direction"], "left")
        self.assertEqual(transition.advance_after_ms, 0)
        row, = read_slide_animation_sequence(slide).rows
        self.assertEqual(row.effect, "entrance_split")
        self.assertEqual(row.effect_options["direction"], "horizontal_out")
