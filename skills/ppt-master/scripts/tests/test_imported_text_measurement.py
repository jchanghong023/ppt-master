"""Regress imported text measurement used by the SVG quality checker."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from svg_quality.checker import SVGQualityChecker  # noqa: E402
from svg_quality.checker import (  # noqa: E402
    _resolve_project_font_sizes,
    _resolve_project_letter_spacings,
)

SVG_NS = "http://www.w3.org/2000/svg"


def _parse(svg: str) -> tuple[ET.Element, dict[int, ET.Element]]:
    root = ET.fromstring(svg)
    parents = {id(child): parent for parent in root.iter() for child in parent}
    return root, parents


class ImportedTextModelMeasurementTests(unittest.TestCase):
    """Imported ``paragraphs`` / ``lines`` texts are measured row by row."""

    def _bounds(self, svg: str):
        root, parents = _parse(svg)
        text = next(root.iter(f"{{{SVG_NS}}}text"))
        sizes = _resolve_project_font_sizes(root)
        spacings = _resolve_project_letter_spacings(root, sizes)
        return SVGQualityChecker._estimated_text_bounds(
            text, parents, sizes, spacings, include_headroom=False,
        )

    def test_paragraph_rows_stack_instead_of_concatenating(self) -> None:
        row = "这是一个很长很长的段落文字用来测试宽度估算是否按行进行"
        model = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540">'
            '<g data-pptx-frame="0 0 960 200"><text x="10" y="40" font-size="20" '
            'data-pptx-text-model="paragraphs" data-paragraph-line-height="30">'
            f'<tspan>{row}</tspan><tspan data-paragraph-space-before="6">{row}</tspan>'
            f'<tspan>{row}</tspan></text></g></svg>'
        )
        single = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540">'
            f'<g data-pptx-frame="0 0 960 200"><text x="10" y="40" font-size="20">{row}</text>'
            '</g></svg>'
        )
        stacked = self._bounds(model)
        one_row = self._bounds(single)
        self.assertIsNotNone(stacked)
        self.assertIsNotNone(one_row)
        # Same right edge as one row, three rows tall (two advances + spacing).
        self.assertAlmostEqual(stacked[2], one_row[2], delta=1.0)
        self.assertGreater(stacked[3] - one_row[3], 60.0)

    def test_lines_model_without_positions_is_still_measurable(self) -> None:
        model = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 540">'
            '<g data-pptx-frame="0 0 400 200"><text x="10" y="40" font-size="20" '
            'data-pptx-text-model="lines" data-paragraph-line-height="24">'
            '<tspan>first row</tspan>'
            '<tspan data-paragraph-line-break="1">second row is longer</tspan>'
            '</text></g></svg>'
        )
        bounds = self._bounds(model)
        self.assertIsNotNone(bounds)
        self.assertGreater(bounds[3], 40 + 24 - 5)


if __name__ == "__main__":
    unittest.main()
