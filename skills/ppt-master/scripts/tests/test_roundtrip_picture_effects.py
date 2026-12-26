#!/usr/bin/env python3
"""Native picture treatments in generated decks and read-only reference intake.

Usage:
    python3 -m unittest tests.test_roundtrip_picture_effects

Dependencies:
    Pillow and the local PPTX/SVG converters.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from PIL import Image

from pptx_effects import picture_effect_attributes
from pptx_to_svg.converter import ConvertOptions, convert_pptx_to_svg
from pptx_to_svg.emu_units import NS
from svg_to_pptx.drawingml.converter import convert_svg_to_slide_shapes
from svg_to_pptx.pptx_package.builder import create_pptx_with_native_svg


_SLIDE = "ppt/slides/slide1.xml"
_SVG = "http://www.w3.org/2000/svg"
_CAMERA = dict(preset="perspectiveRight", fov=70, lat=-14, lon=27, rev=-6,
               light="flat", light_dir="br", depth_pt=5, material="metal")
_BEVEL = dict(preset="coolSlant", width_pt=2, height_pt=3)


class PictureEffectsTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        Image.new("RGB", (24, 24), "red").save(self.root / "photo.png")
        self.page = self.root / "slide.svg"
        self.svg = ET.Element("svg", xmlns=_SVG, viewBox="0 0 960 540")
        for index, effects in enumerate((
            dict(camera=_CAMERA, bevel=_BEVEL, reflection=.23, inner_shadow=5, soft_edge=3),
            dict(camera="perspectiveLeft", yaw=-25, depth=8, bevel=2),
        )):
            ET.SubElement(self.svg, "image", x=str(50 + index * 250), y="90", width="200", height="120",
                          href="photo.png", preserveAspectRatio="xMidYMid slice" if index else "none",
                          **picture_effect_attributes(effects))

    def test_authored_picture_controls_export_independently(self) -> None:
        for depth, material in ((5, "metal"), (7, "plastic")):
            with self.subTest(depth=depth, material=material):
                self.svg[0].set("data-pptx-camera", json.dumps(_CAMERA | {"depth_pt": depth, "material": material}))
                ET.ElementTree(self.svg).write(self.page, encoding="utf-8")
                xml, *_ = convert_svg_to_slide_shapes(self.page, resource_root=self.root)
                first, second = ET.fromstring(xml).findall(".//p:pic", NS)
                camera = first.find(".//a:camera", NS)
                self.assertEqual(camera.attrib, {"prst": "perspectiveRight", "fov": "4200000"})
                self.assertEqual(camera.find("a:rot", NS).attrib,
                                 {"lat": "20760000", "lon": "1620000", "rev": "21240000"})
                self.assertEqual(first.find(".//a:lightRig", NS).attrib, {"rig": "flat", "dir": "br"})
                body = first.find(".//a:sp3d", NS)
                self.assertEqual(body.attrib, {"extrusionH": str(depth * 12700), "prstMaterial": material})
                self.assertEqual(body.find("a:bevelT", NS).attrib,
                                 {"prst": "coolSlant", "w": "25400", "h": "38100"})
                self.assertEqual(first.find(".//a:reflection", NS).get("endPos"), "23000")
                self.assertEqual(first.find(".//a:innerShdw", NS).get("blurRad"), "47625")
                self.assertEqual(first.find(".//a:softEdge", NS).get("rad"), "28575")
                self.assertEqual(second.find(".//a:camera", NS).get("prst"), "perspectiveLeft")
                self.assertEqual(second.find(".//a:camera/a:rot", NS).get("lon"), "20100000")
                self.assertEqual(second.find(".//a:sp3d", NS).get("extrusionH"), "76200")
                self.assertIsNone(second.find(".//a:reflection", NS))

    def test_reference_with_bad_picture_scene_keeps_the_picture(self) -> None:
        ET.ElementTree(self.svg).write(self.page, encoding="utf-8")
        seed = self.root / "seed.pptx"
        self.assertTrue(create_pptx_with_native_svg(
            [self.page], seed, resource_root=self.root, pptx_structure="flat", use_compat_mode=False,
            transition=None, workers=1, verbose=False,
        ))
        broken = self.root / "broken.pptx"
        with ZipFile(seed) as source, ZipFile(broken, "w") as dest:
            slide = ET.fromstring(source.read(_SLIDE))
            slide.find(".//a:camera", NS).set(f'{{{NS["r"]}}}id', "rIdInvalid")
            for name in source.namelist():
                dest.writestr(name, ET.tostring(slide) if name == _SLIDE else source.read(name))
        result = convert_pptx_to_svg(broken, options=ConvertOptions(embed_images=True, inheritance_mode="flat"))
        self.assertIn("picture-3d-omitted", [item.code for item in result.diagnostics])
        first, second = ET.fromstring(result.slides[0].svg).findall(".//{*}image")
        self.assertTrue(first.get("href").startswith("data:image/png;base64,"))
        self.assertIsNone(first.get("data-pptx-camera"))
        self.assertAlmostEqual(float(first.get("data-pptx-depth")), 5 * 12700 / 9525, places=4)
        self.assertEqual(second.get("data-pptx-camera"), "perspectiveLeft")
        with self.assertRaisesRegex(ValueError, "Cannot preserve picture 3D.*relationships"):
            convert_pptx_to_svg(broken, options=ConvertOptions(inheritance_mode="flat", strict=True))
