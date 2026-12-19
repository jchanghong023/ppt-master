#!/usr/bin/env python3
"""Regress generated narration, note discovery, and delivery auditing.

Usage: python3 -m unittest tests.test_narration_and_note_discovery
Dependencies: python-pptx and the converter's normal dependencies.
"""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
import wave
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from pptx import Presentation  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.util import Inches  # noqa: E402

import notes_to_audio  # noqa: E402
from pptx_delivery_check import audit_pptx_delivery  # noqa: E402
from svg_to_pptx.pptx_package import narration  # noqa: E402
from svg_to_pptx.pptx_package.discovery import find_notes_files  # noqa: E402


class NarrationAndNoteDiscoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def _source(self, *, note: bool = False) -> Path:
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1), Inches(1), Inches(2), Inches(1))
        if note:
            slide.notes_slide.notes_text_frame.text = 'Speaker note'
        source = self.root / 'source.pptx'
        prs.save(source)
        return source

    def _audio(self, project: Path, stem: str = 'slide_01', sample: int = 0) -> Path:
        directory = project / 'audio'
        directory.mkdir(exist_ok=True)
        path = directory / f'{stem}.wav'
        with wave.open(str(path), 'wb') as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(8000)
            audio.writeframes(sample.to_bytes(2, 'little', signed=True) * 1600)
        return path

    def test_exact_narration_stem_takes_precedence_over_page_number(self) -> None:
        exact = self._audio(self.root)
        self._audio(self.root, stem='01', sample=200)
        self.assertEqual(
            narration.find_narration_files(self.root / 'audio', [self.root / 'svg_output/slide_01.svg']),
            {'slide_01': exact},
        )

    def test_exact_note_is_not_an_index_alias_for_another_slide(self) -> None:
        (self.root / 'notes').mkdir()
        (self.root / 'svg_output').mkdir()
        pages = [self.root / 'svg_output' / name for name in ('slide_02.svg', 'slide_03.svg')]
        for page in pages:
            page.touch()
        (self.root / 'notes/slide_02.md').write_text('Opening', encoding='utf-8')
        self.assertEqual(find_notes_files(self.root, pages), {'slide_02': 'Opening'})
        roster = notes_to_audio._expected_note_roster(self.root)
        self.assertEqual([entry.note_path.name for entry in roster], ['slide_02.md', 'slide_03.md'])

        (self.root / 'notes/slide02.md').write_text('Closing', encoding='utf-8')
        self.assertEqual(find_notes_files(self.root, pages), {'slide_02': 'Opening', 'slide_03': 'Closing'})
        roster = notes_to_audio._expected_note_roster(self.root)
        self.assertEqual([entry.note_path.name for entry in roster], ['slide_02.md', 'slide02.md'])

    def test_arbitrary_slide_master_and_layout_part_names_are_counted(self) -> None:
        source = self._source(note=True)
        with zipfile.ZipFile(source) as archive:
            entries = {name: archive.read(name) for name in archive.namelist()}
        renames = {'slide1.xml': 'customSlide.xml', 'notesSlide1.xml': 'customNotes.xml',
                   'slideMaster1.xml': 'customMaster.xml', 'slideLayout7.xml': 'customLayout.xml'}
        renamed = self.root / 'renamed.pptx'
        with zipfile.ZipFile(renamed, 'w') as archive:
            for name, data in entries.items():
                for old, new in renames.items():
                    name = name.replace(old, new)
                    if name.endswith(('.xml', '.rels')):
                        data = data.replace(old.encode(), new.encode())
                archive.writestr(name, data)
        parts = audit_pptx_delivery(renamed)['package']['parts']
        self.assertEqual((parts['slides'], parts['notes'], parts['masters'], parts['layouts']), (1, 1, 1, 11))

    def test_negative_rate_is_accepted_without_equals(self) -> None:
        with patch.object(sys, 'argv', ['notes_to_audio.py', '--list-common-voices', '--rate', '-5%']):
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(notes_to_audio.main(), 0)


class SpokenTextHeadingTests(unittest.TestCase):
    def test_only_real_markdown_headings_are_silent(self) -> None:
        notes = "# Slide 1\n#1 产品收入增长 20%。\n## 小节\n其次是服务收入。"
        self.assertEqual(
            notes_to_audio.spoken_text(notes), "#1 产品收入增长 20%。\n其次是服务收入。"
        )
