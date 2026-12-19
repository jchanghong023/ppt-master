#!/usr/bin/env python3
"""Regression coverage for the generated-project animation roster."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from svg_to_pptx.animation_config import resolve_slide_svg_files  # noqa: E402

SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">'
    '<g id="hero" data-pptx-bounds="100 100 400 200"><rect x="100" y="100" width="400" height="200" fill="#123456"/></g>'
    '</svg>\n'
)


class AnimationRosterTests(unittest.TestCase):
    def test_generate_project_uses_svg_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'svg_output').mkdir()
            (root / 'svg_output' / '01_cover.svg').write_text(SVG, encoding='utf-8')
            files, error = resolve_slide_svg_files(root)
            self.assertIsNone(error)
            self.assertEqual([f.name for f in files], ['01_cover.svg'])

    def test_missing_roster_reports_svg_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            files, error = resolve_slide_svg_files(Path(tmp))
            self.assertEqual(files, [])
            self.assertIn('svg_output directory not found', error)

if __name__ == '__main__':
    unittest.main()
