#!/usr/bin/env python3
"""Regress mixed PowerPoint beats through native timing and import.

Usage:
    python3 -m unittest tests.test_animation_beat_timing

Dependencies:
    The animation scripts' normal dependencies.
"""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from pptx_animations import (  # noqa: E402
    NATIVE_ANIMATIONS,
    create_sequence_timing_xml,
    read_slide_animation_sequence,
    validate_generated_animation_xml,
)
from pptx_to_svg.animation_import import AnimationImportError, read_animation_config  # noqa: E402
from svg_to_pptx.pptx_package.builder import _build_sequence_targets  # noqa: E402

PML_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS = {"p": PML_NS}
_SVG = ('<svg xmlns="http://www.w3.org/2000/svg"><g id="content" '
        'data-pptx-shape-scope="slide" data-pptx-shape-id="2"/></svg>')


def _target(duration: float, trigger: str = "after-previous", delay_ms: int = 0,
            **options: object) -> dict:
    return {"shape_id": 2, "effect": "entrance_fade", "duration": duration,
            "trigger": trigger, "delay_ms": delay_ms, **options}


def _issue_targets() -> list[dict]:
    return [
        _target(0.75),
        _target(0.28, effect="entrance_zoom", effect_options={"direction": "out"}, accelerate=1),
        _target(0.12, "with-previous"),
        _target(0.09, effect="emphasis_grow_shrink", effect_options={"size": 110}, auto_reverse=True),
    ]


def _slide(targets: list[dict]) -> str:
    timing = create_sequence_timing_xml(targets)
    shape_ids = {target["shape_id"] for target in targets}
    shape_ids.update(target["trigger_shape_id"] for target in targets if "trigger_shape_id" in target)
    shapes = "".join(f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="item"/>'
                     '</p:nvSpPr></p:sp>' for shape_id in sorted(shape_ids))
    return (f'<p:sld xmlns:p="{PML_NS}"><p:cSld><p:spTree>{shapes}'
            f'</p:spTree></p:cSld>{timing}</p:sld>')


class AnimationBeatTimingTests(unittest.TestCase):
    def test_all_native_presets_roundtrip_effect_and_duration(self) -> None:
        self.assertEqual(len(NATIVE_ANIMATIONS), 203)
        for effect, spec in NATIVE_ANIMATIONS.items():
            with self.subTest(effect=effect):
                # The four fixed 1 ms presets keep their native span.
                duration_ms = 417 if spec["durationScalable"] else spec["defaultDurationMs"] or 417
                target = _target(duration_ms / 1000, effect=effect, delay_ms=17)
                if effect == "emphasis_change_font":
                    target["effect_options"] = {"font_name": "Arial"}
                source = _slide([target])
                imported = read_animation_config(source, _SVG).groups["content"]
                self.assertEqual(imported["effect"], effect)
                self.assertEqual(imported["duration"], target["duration"])
                self.assertEqual(imported["delay"], 0.017)
                if "effect_options" in target:
                    self.assertEqual(imported["effect_options"], target["effect_options"])

    def test_indefinite_behaviors_retain_style_and_have_a_finite_parent(self) -> None:
        targets = [_target(0.725, effect="emphasis_transparency"), _target(0.25)]
        root = ET.fromstring(self._assert_offsets(targets, [0, 725]))
        parent = root.find('.//p:cTn[@presetClass="emph"]', NS)
        self.assertEqual(parent.get("dur"), "725")
        self.assertEqual(parent.get("fill"), "hold")
        self.assertEqual([node.get("dur") for node in parent.findall(".//p:cTn", NS)],
                         ["indefinite", "indefinite"])
        parent.set("dur", "700")
        with self.assertRaisesRegex(ValueError, "duration"):
            validate_generated_animation_xml(ET.tostring(root), targets)
        parent.attrib.pop("dur")
        parent.attrib.pop("fill")
        with self.assertRaisesRegex(AnimationImportError, "no exact playback duration"):
            read_animation_config(ET.tostring(root), _SVG)

    def _assert_offsets(self, targets: list[dict], expected: list[int]) -> str:
        slide = _slide(targets)
        summary = read_slide_animation_sequence(slide, require_supported_effects=True)
        self.assertEqual([row.offset_ms for row in summary.rows], expected)
        validate_generated_animation_xml(slide, targets)
        return slide

    def test_after_previous_waits_for_issue_331_zoom(self) -> None:
        slide = self._assert_offsets(_issue_targets(), [0, 750, 750, 1030])
        rows = read_slide_animation_sequence(slide).rows
        self.assertEqual(max(row.offset_ms + row.playback_duration_ms for row in rows), 1210)

    def test_fixed_preset_playback_and_repeats(self) -> None:
        for effect in ("entrance_appear", "cut", "entrance_random_effects", "exit_appear"):
            with self.subTest(effect=effect):
                self._assert_offsets([
                    _target(0.4, effect=effect),
                    _target(0.4, effect=effect, delay_ms=150, repeat_count=2, auto_reverse=True),
                    _target(0.4, effect=effect, repeat_duration=0.25),
                    _target(0.4),
                ], [0, 151, 155, 405])
        self._assert_offsets([
            _target(0.4, effect="emphasis_transparency"), _target(0.4),
        ], [0, 400])

    def test_each_with_previous_delay_uses_beat_start(self) -> None:
        self._assert_offsets([
            _target(0.2, delay_ms=100),
            _target(0.1, "with-previous", 200),
            _target(0.1, "with-previous", 50),
            _target(0.1, delay_ms=20),
        ], [100, 200, 50, 320])

    def test_long_parallel_playback_includes_repeat_and_reverse(self) -> None:
        for modifiers, end_ms in (({"repeat_count": 3, "auto_reverse": True}, 1200),
                                  ({"repeat_duration": 1.4, "auto_reverse": True}, 1400)):
            with self.subTest(modifiers=modifiers):
                self._assert_offsets([
                    _target(0.1), _target(0.2, "with-previous", **modifiers),
                    _target(0.05, "with-previous"), _target(0.1, delay_ms=30),
                ], [0, 0, 0, end_ms + 30])

    def test_click_resets_beat_and_interactive_rows_do_not_extend_it(self) -> None:
        self._assert_offsets([
            _target(2), _target(0.2, "on-click", 100),
            _target(0.1, "with-previous", 50), _target(0.1),
            _target(5, "on-click", 70, trigger_shape_id=3),
        ], [0, 100, 50, 300, 70])

    def test_uniform_start_modes_remain_consistent(self) -> None:
        for trigger, expected in (("after-previous", [100, 500, 750]),
                                  ("with-previous", [100, 200, 50])):
            with self.subTest(trigger=trigger):
                self._assert_offsets([_target(0.2, trigger, delay) for delay in (100, 200, 50)], expected)

    def test_verifier_rejects_old_early_after_previous_offset(self) -> None:
        targets = _issue_targets()
        root = ET.fromstring(_slide(targets))
        row = root.find('.//p:cTn[@presetClass="emph"]', NS)
        parent = {child: node for node in root.iter() for child in node}
        wrapper = parent[parent[parent[row]]]
        wrapper.find("p:stCondLst/p:cond", NS).set("delay", "870")
        with self.assertRaisesRegex(ValueError, "offset"):
            validate_generated_animation_xml(ET.tostring(root), targets)

    def test_import_preserves_parallel_delays_and_reexports_offsets(self) -> None:
        targets = [
            _target(0.75), _target(0.28, delay_ms=100),
            _target(0.12, "with-previous", 200),
            _target(0.05, "with-previous", 50), _target(0.09),
        ]
        imported = read_animation_config(_slide(targets), _SVG)
        effects = imported.groups["content"]["effects"]
        self.assertEqual([row["delay"] for row in effects], [0, 0.1, 0.2, 0.05, 0])
        rebuilt = [
            {key: value for key, value in row.items() if key not in {"delay", "order"}}
            | {"shape_id": 2, "delay_ms": round(row["delay"] * 1000)} for row in effects
        ]
        self._assert_offsets(rebuilt, [0, 850, 950, 800, 1130])

    def _sidecar_targets(self, groups: dict) -> list[dict]:
        anim_targets = [(index + 2, group_id) for index, group_id in enumerate(groups)]
        targets, _ = _build_sequence_targets(
            anim_targets, "slide", {"groups": groups}, None,
            {"trigger": "after-previous"}, 0.5, 0.5, 0, random.Random(0),
        )
        return targets

    def _staggered_groups(self) -> dict:
        return {
            "images": {"effect": "entrance_fade", "order": 1},
            "bracket": {"effect": "entrance_wipe", "order": 2},
            "legend": {"effect": "entrance_fade", "order": 2, "trigger": "with-previous"},
            "note": {"effect": "entrance_fade", "order": 3, "trigger": "with-previous", "delay": 0.2},
        }

    def test_builder_omitted_with_previous_delay_equals_explicit_zero(self) -> None:
        groups = self._staggered_groups()
        omitted = self._sidecar_targets(groups)
        groups["legend"]["delay"] = 0
        explicit_zero = self._sidecar_targets(groups)
        self.assertEqual(omitted, explicit_zero)
        self.assertEqual([target["delay_ms"] for target in omitted], [0, 500, 0, 200])
        self._assert_offsets(omitted, [0, 1000, 500, 700])

    def test_duplicate_primitive_names_preserve_distinct_targets(self) -> None:
        targets, _ = _build_sequence_targets(
            [(2, "rect"), (3, "rect")], "slide", {}, "entrance_fade", {}, 0.4, 0.2, 0, random.Random(0),
        )
        self.assertEqual([target["shape_id"] for target in targets], [2, 3])

    def test_companion_repeating_leader_delay_starts_together(self) -> None:
        groups = self._staggered_groups()
        groups["legend"]["delay"] = 0.5
        targets = self._sidecar_targets(groups)
        self._assert_offsets(targets, [0, 1000, 1000, 700])

    def test_later_row_with_smaller_delay_starts_before_previous_row(self) -> None:
        groups = self._staggered_groups()
        groups["legend"]["delay"] = 0.2
        groups["note"]["delay"] = 0.05
        slide = self._assert_offsets(self._sidecar_targets(groups), [0, 1000, 700, 550])
        rows = read_slide_animation_sequence(slide).rows
        self.assertEqual([row.shape_id for row in rows], [2, 3, 4, 5])
        self.assertLess(rows[-1].offset_ms, rows[-2].offset_ms)

    def test_builder_delays_roundtrip_through_animation_import(self) -> None:
        for companion_delay in (None, 0, 0.5, 0.7):
            with self.subTest(companion_delay=companion_delay):
                groups = self._staggered_groups()
                if companion_delay is not None:
                    groups["legend"]["delay"] = companion_delay
                targets = self._sidecar_targets(groups)
                expected = [0, 1000, 500 + round((companion_delay or 0) * 1000), 700]
                slide = self._assert_offsets(targets, expected)
                svg_groups = "".join(
                    f'<g id="{group_id}" data-pptx-shape-scope="slide" '
                    f'data-pptx-shape-id="{index + 2}"/>'
                    for index, group_id in enumerate(groups)
                )
                imported = read_animation_config(
                    slide, f'<svg xmlns="http://www.w3.org/2000/svg">{svg_groups}</svg>',
                )
                self.assertEqual(imported.groups["legend"]["delay"], companion_delay or 0)
                self._assert_offsets(self._sidecar_targets(imported.groups), expected)
