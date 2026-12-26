#!/usr/bin/env python3
"""PPT Master - Native text picture fill, run effects, and reference intake.

Usage:
    python3 -m unittest tests.test_roundtrip_text_paint

Examples:
    Run the module from the scripts directory.

Dependencies:
    Pillow and the local PPTX/SVG converters.
"""

from __future__ import annotations

import io
import posixpath
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

from pptx_to_svg.converter import ConvertOptions, convert_pptx_to_svg
from pptx_to_svg.emu_units import NS
from svg_slide import Slide
from svg_to_pptx.drawingml.utils import PROJECT_TEXT_IMAGE_FILL_ATTR, resolve_project_text_image_fill
from svg_to_pptx.pptx_package.builder import create_pptx_with_native_svg


class RoundtripTextPaintTests(unittest.TestCase):
    def _build(self, page: Path, output: Path, root: Path) -> None:
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            built = create_pptx_with_native_svg(
                [page], output, resource_root=root, pptx_structure="flat",
                use_compat_mode=False, transition=None, workers=1, verbose=False,
            )
        self.assertTrue(built, log.getvalue())

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        images = self.root / "images"
        images.mkdir()
        self.media = {}
        for mode, color in (("stretch", "#552288"), ("tile", "#005522")):
            path = images / f"{mode}.png"
            Image.new("RGB", (32, 16), color).save(path)
            self.media[mode] = path.read_bytes()
        s = Slide(project_path=self.root)
        s.group("heading").picture_text(
            90, 60, "Hello", image="stretch.png", size=48, opacity=0.59312, filter=s.glow(),
        )
        s.group("subtitle").picture_text(90, 170, "Tile", image="tile.png", size=40, fit="tile")
        s.group("line").text(90, 270, 630, spans=[
            ("Plain", {}), ("Texture", {"fill": s.picture_fill("tile.png", fit="tile")}),
        ])
        s.group("glowing").text(
            90, 400, 630, spans=[("First", {}), ("Second", {"weight": "bold"})],
            filter=s.glow(blur=6, color="#0099AA", opacity=0.4),
        )
        self.page = s.save(self.root / "svg_output" / "01.svg")
        self.source = self.root / "seed.pptx"

    def _assert_package(self, path: Path, changes: dict[str, str]) -> None:
        with zipfile.ZipFile(path) as deck:
            slide = ET.fromstring(deck.read("ppt/slides/slide1.xml"))
            self.assertNotIn(PROJECT_TEXT_IMAGE_FILL_ATTR, ET.tostring(slide, encoding="unicode"))
            rels = ET.fromstring(deck.read("ppt/slides/_rels/slide1.xml.rels"))
            targets = {rel.get("Id"): rel.get("Target") for rel in rels if rel.get("Type") == NS["r"] + "/image"}
            runs = {r.findtext("a:t", namespaces=NS): r.find("a:rPr", NS) for r in slide.findall(".//a:r", NS)}
            for word, mode in (("Hello", "stretch"), ("Tile", "tile"), ("Texture", "tile")):
                props = runs[changes.get(word, word)]
                fill = props.find("a:blipFill", NS)
                self.assertIsNotNone(fill.find(f"a:{mode}", NS))
                self.assertIsNone(props.find("a:solidFill", NS))
                rid = fill.find("a:blip", NS).get(f"{{{NS['r']}}}embed")
                member = posixpath.normpath(posixpath.join("ppt/slides", targets[rid]))
                self.assertEqual(deck.read(member), self.media[mode])
            self.assertIsNotNone(runs["Plain"].find("a:solidFill", NS))
            if "Texture" in changes:
                self.assertEqual(runs[changes["Texture"]].get("b"), "1")
            heading = runs[changes.get("Hello", "Hello")]
            self.assertEqual(heading.find("a:blipFill/a:blip/a:alphaModFix", NS).get("amt"), "59312")
            self.assertEqual(heading.find("a:effectLst/a:glow", NS).get("rad"), "76200")
            for word in ("First", "Second"):
                glow = runs[changes.get(word, word)].find("a:effectLst/a:glow", NS)
                self.assertEqual(glow.get("rad"), "57150")
                self.assertEqual(glow.find("a:srgbClr", NS).get("val"), "0099AA")
                self.assertEqual(glow.find("a:srgbClr/a:alpha", NS).get("val"), "40000")

    def test_authored_text_and_rich_runs_export_picture_paint_and_glow(self) -> None:
        self._build(self.page, self.source, self.root)
        self._assert_package(self.source, {})
        changes = {"Hello": "World", "Tile": "Motif", "Texture": "Pattern", "Second": "Next"}
        root = ET.parse(self.page).getroot()
        for node in root.iter():
            if node.text in changes:
                node.text = changes[node.text]
                if node.text == "Pattern":
                    node.set("font-weight", "bold")
        self.page.write_bytes(ET.tostring(root))
        output = self.root / "new.pptx"
        self._build(self.page, output, self.root)
        self._assert_package(output, changes)

    def test_reference_intake_projects_stretched_and_tiled_image_fills(self) -> None:
        self._build(self.page, self.source, self.root)
        workspace = self.root / "reference"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = convert_pptx_to_svg(self.source, workspace, ConvertOptions(inheritance_mode="flat"))
        root = ET.fromstring(result.slides[0].svg)
        patterns = {pattern.get("id"): pattern for pattern in root.findall(".//{*}pattern")}
        for word, mode in (("Hello", "stretch"), ("Tile", "tile"), ("Texture", "tile")):
            with self.subTest(word=word):
                text = next(node for node in root.iter() if node.text == word)
                parent = next(node for node in root.iter() if text in node)
                paint = text.get("fill", parent.get("fill"))
                self.assertTrue(paint.startswith("url(#"))
                actual_mode, image = resolve_project_text_image_fill(patterns[paint[5:-1]])
                self.assertEqual(actual_mode, mode)
                self.assertEqual((workspace / "svg" / image.get("href")).read_bytes(), self.media[mode])

    def _vary_slide(self, change) -> Path:
        self._build(self.page, self.source, self.root)
        source = self.root / "variant.pptx"
        with zipfile.ZipFile(self.source) as seed, zipfile.ZipFile(source, "w") as deck:
            for name in seed.namelist():
                data = seed.read(name)
                if name == "ppt/slides/slide1.xml":
                    slide = ET.fromstring(data)
                    change(slide)
                    data = ET.tostring(slide)
                deck.writestr(name, data)
        return source

    def test_missing_run_image_diagnoses_only_the_affected_run(self) -> None:
        def break_relationship(slide):
            blip = slide.find(".//a:r[a:t='Tile']/a:rPr/a:blipFill/a:blip", NS)
            blip.set(f"{{{NS['r']}}}embed", "rIdMissing")

        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = convert_pptx_to_svg(
                self._vary_slide(break_relationship), self.root / "missing", ConvertOptions(inheritance_mode="flat"),
            )
        self.assertIn("text-image-fill-omitted", [item.code for item in result.diagnostics])
        svg = ET.fromstring(result.slides[0].svg)
        self.assertIsNotNone(svg.find(".//{*}tspan[.='Tile']"))
        self.assertTrue(svg.find(".//{*}tspan[.='Texture']").get("fill").startswith("url(#"))
