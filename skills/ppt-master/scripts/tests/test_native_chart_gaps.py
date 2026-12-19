#!/usr/bin/env python3
"""
PPT Master - Native Line Chart Gap Regression Tests

Exercise imported isolated values through ordinary SVG import and native export.

Usage:
    python3 -m unittest tests.test_native_chart_gaps

Examples:
    Run the module from the scripts directory.

Dependencies:
    Standard library and local PPT Master modules.
"""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from pptx_to_svg.converter import ConvertOptions, convert_pptx_to_svg
from svg_to_pptx.pptx_package.builder import create_pptx_with_native_svg

SVG_NS = "http://www.w3.org/2000/svg"
CHART_NS = "http://schemas.openxmlformats.org/drawingml/2006/chart"


class NativeChartGapTests(unittest.TestCase):
    def test_edited_line_values_keep_gaps_and_visible_markers(self) -> None:
        for values in ([1, None, 2, 3], [None, 1, None, 3], [1, 1.5, 2, 3]):
            with self.subTest(values=values), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                source_svg = root / "slide.svg"
                payload = {
                    "type": "line", "x": 80, "y": 80, "width": 700, "height": 400,
                    "categories": ["A", "B", "C", "D"], "line_style": "lineMarker",
                    "series": [{"name": "Values", "values": values}],
                }
                source_svg.write_text(
                    f'<svg xmlns="{SVG_NS}" viewBox="0 0 960 720" font-family="Arial">'
                    '<g id="chart" data-pptx-replace-with="chart" data-pptx-native-authority="json">'
                    f'<metadata type="application/json">{json.dumps(payload)}</metadata></g></svg>',
                    encoding="utf-8",
                )
                source = root / "source.pptx"
                workspace = root / "workspace"
                output = root / "result.pptx"
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertTrue(create_pptx_with_native_svg(
                        [source_svg], source, resource_root=root, native_objects=True,
                        pptx_structure="flat", use_compat_mode=False, workers=1, transition=None, verbose=False,
                    ))
                    convert_pptx_to_svg(source, workspace, ConvertOptions(inheritance_mode="flat"))
                    path = workspace / "svg/slide_01.svg"
                    tree = ET.parse(path)
                    metadata = next(node for node in tree.getroot().iter()
                                    if node.tag == f"{{{SVG_NS}}}metadata"
                                    and node.get("type") == "application/json")
                    edited = json.loads(metadata.text)
                    edited["series"][0]["values"][3] = 9
                    metadata.text = json.dumps(edited)
                    tree.write(path, encoding="utf-8")
                    self.assertTrue(create_pptx_with_native_svg(
                        [path], output, resource_root=workspace, native_objects=True,
                        pptx_structure="flat", use_compat_mode=False, workers=1, transition=None, verbose=False,
                    ))
                with ZipFile(output) as archive:
                    chart_path = next(name for name in archive.namelist()
                                      if name.startswith("ppt/charts/chart") and name.endswith(".xml"))
                    chart = ET.fromstring(archive.read(chart_path))
                cache = chart.find(f".//{{{CHART_NS}}}ser/{{{CHART_NS}}}val/{{{CHART_NS}}}numRef/"
                                   f"{{{CHART_NS}}}numCache")
                actual = [None] * int(cache.find(f"{{{CHART_NS}}}ptCount").get("val"))
                for point in cache.findall(f"{{{CHART_NS}}}pt"):
                    actual[int(point.get("idx"))] = float(point.find(f"{{{CHART_NS}}}v").text)
                self.assertEqual(actual, [*values[:3], 9])
                isolated = [node for node in tree.findall(f".//{{{SVG_NS}}}polyline")
                            if len(node.get("points").split()) == 1]
                self.assertFalse(isolated)
                self.assertEqual(len(tree.findall(f".//{{{SVG_NS}}}circle")),
                                 sum(value is not None for value in values))
