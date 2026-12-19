#!/usr/bin/env python3
"""Regression coverage for native PPTX round-trip import authoring hashes.

Usage:
    cd skills/ppt-master/scripts && python3 -m unittest tests.test_mirror_windows_paths

Dependencies:
    Standard library and the script runtime dependencies.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

_SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from pptx_to_svg import convert_pptx_to_svg  # noqa: E402
from pptx_to_svg.converter import ConvertOptions  # noqa: E402
from svg_authoring_view import (  # noqa: E402
    AUTHORING_MANIFEST_NAME,
    SOURCE_REF_ATTRIBUTE,
    semantic_subtree_sha256,
)
from svg_to_pptx import create_pptx_with_native_svg  # noqa: E402

SVG_NS = "http://www.w3.org/2000/svg"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def _valid_png_bytes() -> bytes:
    """Build a minimal valid 1x1 RGB PNG using standard library only."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\x33\x66\x99")
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


def _build_fixture_pptx(root: Path) -> Path:
    """Create a real PPTX with a bitmap, duplicate gradients, hyperlink, and a:br."""
    images_dir = root / "src_images"
    images_dir.mkdir(parents=True, exist_ok=True)
    (images_dir / "logo.png").write_bytes(_valid_png_bytes())

    svg_path = root / "01_slide.svg"
    svg_path.write_text(
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 1280 720" width="1280" height="720">\n'
        "  <defs>\n"
        '    <linearGradient id="g1" x1="0%" y1="0%" x2="100%" y2="0%">\n'
        '      <stop offset="0%" stop-color="#1D4ED8"/>\n'
        '      <stop offset="100%" stop-color="#0EA5E9"/>\n'
        "    </linearGradient>\n"
        '    <linearGradient id="g2" x1="0%" y1="0%" x2="100%" y2="0%">\n'
        '      <stop offset="0%" stop-color="#1D4ED8"/>\n'
        '      <stop offset="100%" stop-color="#0EA5E9"/>\n'
        "    </linearGradient>\n"
        "  </defs>\n"
        '  <rect x="0" y="0" width="1280" height="720" fill="#FFFFFF"/>\n'
        '  <rect id="card-1" x="80" y="80" width="240" height="120" fill="url(#g1)"/>\n'
        '  <rect id="card-2" x="360" y="80" width="240" height="120" fill="url(#g2)"/>\n'
        '  <image id="logo" href="src_images/logo.png" x="80" y="260" width="120" height="120"/>\n'
        '  <a href="x://open/slide">\n'
        '    <rect x="80" y="420" width="180" height="48" rx="8" fill="#1D4ED8"/>\n'
        "  </a>\n"
        "</svg>\n",
        encoding="utf-8",
    )

    pptx_path = root / "source.pptx"
    ok = create_pptx_with_native_svg(
        [svg_path],
        pptx_path,
        resource_root=root,
        pptx_structure="flat",
        verbose=False,
    )
    if not ok:
        raise RuntimeError("Failed to create fixture PPTX")

    # Inject a text break so the compact projection must refresh object hashes.
    with zipfile.ZipFile(pptx_path, "r") as zin:
        entries = {name: zin.read(name) for name in zin.namelist()}
    slide_root = ET.fromstring(entries["ppt/slides/slide1.xml"])
    shape = next(
        shape for shape in slide_root.iter(f"{{{P_NS}}}sp")
        if shape.find(f".//{{{A_NS}}}gradFill") is not None
    )
    for old_body in list(shape.findall(f"{{{P_NS}}}txBody")):
        shape.remove(old_body)
    tx_body = ET.SubElement(shape, f"{{{P_NS}}}txBody")
    ET.SubElement(tx_body, f"{{{A_NS}}}bodyPr")
    ET.SubElement(tx_body, f"{{{A_NS}}}lstStyle")
    para = ET.SubElement(tx_body, f"{{{A_NS}}}p")
    for text in ("Line One", "Line Two"):
        if len(para):
            ET.SubElement(para, f"{{{A_NS}}}br")
        run = ET.SubElement(para, f"{{{A_NS}}}r")
        ET.SubElement(run, f"{{{A_NS}}}rPr", {"lang": "en-US", "sz": "1800"})
        ET.SubElement(run, f"{{{A_NS}}}t").text = text
    entries["ppt/slides/slide1.xml"] = ET.tostring(
        slide_root, encoding="utf-8", xml_declaration=True,
    )
    with zipfile.ZipFile(pptx_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, payload in entries.items():
            zout.writestr(name, payload)
    return pptx_path


def _assert_manifest_hashes_fresh(
    test_case: unittest.TestCase,
    authoring_dir: Path,
) -> None:
    manifest = json.loads(
        (authoring_dir / AUTHORING_MANIFEST_NAME).read_text(encoding="utf-8")
    )
    for entry in manifest["documents"]:
        svg_path = authoring_dir / entry["authoring"]
        actual_file = hashlib.sha256(svg_path.read_bytes()).hexdigest()
        test_case.assertEqual(
            entry["initial_authoring_sha256"],
            actual_file,
            f"Stale initial_authoring_sha256 for {entry['authoring']}",
        )
        parser = ET.XMLParser(
            target=ET.TreeBuilder(insert_comments=True, insert_pis=True),
        )
        root = ET.fromstring(svg_path.read_bytes(), parser=parser)
        source_refs = entry.get("source_refs", {})
        for elem in root.iter():
            ref = elem.get(SOURCE_REF_ATTRIBUTE)
            if ref and ref in source_refs:
                actual_sub = semantic_subtree_sha256(
                    elem,
                    ignored_attributes=frozenset({SOURCE_REF_ATTRIBUTE}),
                )
                test_case.assertEqual(
                    source_refs[ref]["initial_authoring_subtree_sha256"],
                    actual_sub,
                    f"Stale initial_authoring_subtree_sha256 for {entry['authoring']} {ref}",
                )


class RoundtripAuthoringHashTests(unittest.TestCase):
    def test_roundtrip_import_refreshes_authoring_manifest_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            pptx_path = _build_fixture_pptx(base)
            roundtrip_ws = base / "roundtrip_ws"
            convert_pptx_to_svg(
                pptx_path,
                roundtrip_ws,
                ConvertOptions(
                    inheritance_mode="both",
                    roundtrip=True,
                ),
            )
            _assert_manifest_hashes_fresh(self, roundtrip_ws / "authoring-svg-flat")

