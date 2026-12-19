#!/usr/bin/env python3
"""Regress narration arguments, semantic SVG text, and note-free export.

Usage: python3 -m unittest tests.test_generation_cli_contracts
Dependencies: PPT Master's normal runtime dependencies.
"""

from __future__ import annotations

import asyncio
import contextlib
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from xml.etree import ElementTree as ET

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import notes_to_audio  # noqa: E402
from pptx_delivery_check import audit_pptx_delivery  # noqa: E402
from svg_quality.checker import SVGQualityChecker  # noqa: E402
from svg_to_pptx.drawingml.converter import convert_svg_to_slide_shapes  # noqa: E402
from svg_to_pptx.pptx_package import cli as export_cli  # noqa: E402

SVG_NS = "http://www.w3.org/2000/svg"
SVG = (
    f'<svg xmlns="{SVG_NS}" viewBox="0 0 1280 720" font-family="Arial">'
    '<rect x="20" y="20" width="500" height="100" fill="#123456"/>'
    '<text x="40" y="80" font-size="24" fill="#FFFFFF">Example</text></svg>'
)


def _invoke(main, *args: str) -> tuple[int, str]:
    output = io.StringIO()
    with patch.object(sys, "argv", ["command", *map(str, args)]), \
            contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        try:
            code = main()
        except SystemExit as exc:
            code = exc.code
    return code or 0, output.getvalue()


def _project(root: Path) -> Path:
    (root / "svg_output").mkdir()
    (root / "notes").mkdir()
    (root / "svg_output/slide_01.svg").write_text(SVG, encoding="utf-8")
    (root / "notes/slide_01.md").write_text("Private speaker note.", encoding="utf-8")
    return root


class GenerationCliContractTests(unittest.TestCase):
    def test_negative_voice_options_accept_space_and_equals(self) -> None:
        for option, value in (("--rate", "-5%"), ("--pitch", "-2Hz"), ("--volume", "-10%")):
            for arguments in ([option, value], [f"{option}={value}"]):
                with self.subTest(arguments=arguments):
                    code, output = _invoke(
                        notes_to_audio.main, *arguments, "--list-common-voices",
                    )
                    self.assertEqual(code, 0, output)
        for arguments in (["--rate"], ["--rate", "--unknown"], ["--unknown"]):
            with self.subTest(invalid=arguments):
                code, _ = _invoke(notes_to_audio.main, *arguments, "--list-common-voices")
                self.assertEqual(code, 2)
        job = notes_to_audio.AudioJob(Path("note.md"), "Example", Path("page.mp3"))
        with patch.object(notes_to_audio.backend_edge, "generate", new_callable=AsyncMock) as generate:
            results = asyncio.run(notes_to_audio._generate_edge_jobs(
                [job], Path("subtitles"), voice="en-US-AriaNeural",
                rate="-5%", pitch="-2Hz", volume="-10%",
                subtitle_max_chars=20, concurrency=1,
            ))
        self.assertEqual(results, [None])
        self.assertEqual(generate.await_args.kwargs["rate"], "-5%")
        self.assertEqual(generate.await_args.kwargs["pitch"], "-2Hz")
        self.assertEqual(generate.await_args.kwargs["volume"], "-10%")
        communicate = Mock(return_value=SimpleNamespace(save=AsyncMock()))
        with patch.dict(sys.modules, {"edge_tts": SimpleNamespace(Communicate=communicate)}):
            asyncio.run(notes_to_audio.backend_edge.generate(
                "Example", Path("page.mp3"), voice="en-US-AriaNeural",
                rate="-5%", pitch="-2Hz", volume="-10%",
            ))
        self.assertEqual(communicate.call_args.kwargs["pitch"], "-2Hz")
        self.assertEqual(communicate.call_args.kwargs["volume"], "-10%")
        with patch.object(notes_to_audio.backend_edge, "_generate_with_subtitles", new_callable=AsyncMock) as generate:
            asyncio.run(notes_to_audio.backend_edge.generate(
                "Example", Path("page.mp3"), voice="en-US-AriaNeural",
                rate="-5%", pitch="-2Hz", volume="-10%", subtitle_path=Path("page.srt"),
            ))
        self.assertEqual(generate.await_args.kwargs["pitch"], "-2Hz")
        self.assertEqual(generate.await_args.kwargs["volume"], "-10%")

    def test_semantic_text_contract_matches_checker_and_export(self) -> None:
        first = '<text x="40" y="60" font-size="20">First</text>'
        second = '<text x="40" y="90" font-size="20">Second</text>'
        cases = (
            (first + second, "Semantic shape requires at most one paragraph-based text component"),
            (f"<g>{first}</g>", "Semantic shape text must be one direct SVG text component"),
            (first, None),
            ('<text x="40" y="60" font-size="20">First<tspan x="40" dy="30">Second</tspan></text>', None),
            ("", None),
        )
        with tempfile.TemporaryDirectory() as tmp:
            svg = Path(tmp) / "slide.svg"
            for body, error in cases:
                with self.subTest(body=body):
                    content = (
                        f'<svg xmlns="{SVG_NS}" viewBox="0 0 1280 720" font-family="Arial">'
                        '<g id="shape" data-pptx-semantic-object="shape" data-pptx-frame="20 20 500 100">'
                        '<rect data-pptx-part="geometry" x="20" y="20" width="500" height="100"/>'
                        f'{body}</g></svg>'
                    )
                    svg.write_text(content, encoding="utf-8")
                    if error:
                        with self.assertRaisesRegex(RuntimeError, error):
                            convert_svg_to_slide_shapes(str(svg), resource_root=svg.parent)
                    else:
                        convert_svg_to_slide_shapes(str(svg), resource_root=svg.parent)
                    checker = SVGQualityChecker()
                    with contextlib.redirect_stdout(io.StringIO()):
                        generated = checker.check_file(str(svg))
                    errors = "\n".join(generated["errors"])
                    if error:
                        self.assertIn(error, errors)
                    else:
                        self.assertNotIn("Semantic shape", errors)
            ordinary = (
                f'<svg xmlns="{SVG_NS}" viewBox="0 0 1280 720" font-family="Arial">'
                f'<g id="ordinary">{first}{second}</g></svg>'
            )
            svg.write_text(ordinary, encoding="utf-8")
            convert_svg_to_slide_shapes(str(svg), resource_root=svg.parent)
            with contextlib.redirect_stdout(io.StringIO()):
                result = SVGQualityChecker().check_file(str(svg))
            self.assertNotIn("Semantic shape", "\n".join(result["errors"]))

    def test_no_notes_removes_parts_overrides_and_relationships(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = _project(Path(tmp))
            output = project / "no_notes.pptx"
            code, log = _invoke(export_cli.main, project, "--source", "svg_output", "--no-notes", "-o", output)
            self.assertEqual(code, 0, log)
            with zipfile.ZipFile(output) as archive:
                self.assertFalse([name for name in archive.namelist() if name.startswith((
                    "ppt/notesSlides/", "ppt/notesMasters/",
                ))])
                for name in archive.namelist():
                    if name.endswith(".rels") or name == "[Content_Types].xml":
                        self.assertNotIn(b"notesSlide", archive.read(name), name)
                        self.assertNotIn(b"notesMaster", archive.read(name), name)
            report = audit_pptx_delivery(output)
            self.assertFalse(report["errors"], report)
            orphan = project / "orphan.pptx"
            with zipfile.ZipFile(output) as source, zipfile.ZipFile(orphan, "w") as target:
                for name in source.namelist():
                    payload = source.read(name)
                    if name == "[Content_Types].xml":
                        tree = ET.fromstring(payload)
                        ET.SubElement(tree, f"{tree.tag.removesuffix('Types')}Override", {
                            "PartName": "/ppt/notesSlides/notesSlide1_tf1.xml",
                            "ContentType": "application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml",
                        })
                        payload = ET.tostring(tree)
                    target.writestr(name, payload)
                target.writestr(
                    "ppt/notesSlides/notesSlide1_tf1.xml",
                    '<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
                )
            report = audit_pptx_delivery(orphan)
            self.assertFalse(report["errors"], report)
            advisory = next((
                item for item in report["advisories"] if item["code"] == "orphan_notes_parts"
            ), None)
            self.assertIsNotNone(advisory, report)
            self.assertEqual(advisory["parts"], ["ppt/notesSlides/notesSlide1_tf1.xml"])
