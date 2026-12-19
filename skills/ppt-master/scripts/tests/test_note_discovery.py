#!/usr/bin/env python3
"""Regress speaker note discovery and PowerPoint package auditing.

Usage: python3 -m unittest tests.test_note_discovery
Dependencies: python-pptx and the converter's normal dependencies.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from pptx import Presentation  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.util import Inches  # noqa: E402

from pptx_delivery_check import audit_pptx_delivery  # noqa: E402
from svg_to_pptx.pptx_package.discovery import find_notes_files  # noqa: E402


class NoteDiscoveryTests(unittest.TestCase):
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

    def test_exact_note_is_not_an_index_alias_for_another_slide(self) -> None:
        (self.root / 'notes').mkdir()
        (self.root / 'svg_output').mkdir()
        pages = [self.root / 'svg_output' / name for name in ('slide_02.svg', 'slide_03.svg')]
        for page in pages:
            page.touch()
        (self.root / 'notes/slide_02.md').write_text('Opening', encoding='utf-8')
        self.assertEqual(find_notes_files(self.root, pages), {'slide_02': 'Opening'})

        (self.root / 'notes/slide02.md').write_text('Closing', encoding='utf-8')
        self.assertEqual(find_notes_files(self.root, pages), {'slide_02': 'Opening', 'slide_03': 'Closing'})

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
