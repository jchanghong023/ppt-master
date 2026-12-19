#!/usr/bin/env python3
"""Regress explicit local OCR input, including fail-closed error handling."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ocr_image_input  # noqa: E402


class OcrImageInputTests(unittest.TestCase):
    def setUp(self) -> None:
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.image = Path(self.scratch.name) / '会议 截图.png'
        self.image.touch()

    def test_missing_jchocr_fails_without_an_ocr_fallback(self) -> None:
        errors = io.StringIO()
        output = io.StringIO()
        with patch('ocr_image_input.shutil.which', return_value=None), patch('ocr_image_input.subprocess.run') as call:
            with redirect_stderr(errors), redirect_stdout(output):
                code = ocr_image_input.main([str(self.image)])
        self.assertEqual(code, 1)
        self.assertIn('jchocr was not found', errors.getvalue())
        self.assertEqual(output.getvalue(), '')
        call.assert_not_called()

    def test_utf8_multiline_text_and_empty_images_stay_in_source_order(self) -> None:
        second = self.image.with_name('empty.png')
        second.touch()
        text = '第一季度：120 万\n第二季度：150 万'
        fixtures = [
            subprocess.CompletedProcess('jchocr', 0, json.dumps({'ok': True, 'text': value}, ensure_ascii=False).encode('utf-8'), b'')
            for value in (text, '')
        ]
        with patch('ocr_image_input.shutil.which', return_value='jchocr'), patch('ocr_image_input.subprocess.run', side_effect=fixtures):
            results = ocr_image_input.recognize_images([self.image, second])
        self.assertEqual(results, [
            {'image': str(self.image.resolve()), 'text': text},
            {'image': str(second.resolve()), 'text': ''},
        ])

    def test_ocr_engine_failure_does_not_publish_partial_input(self) -> None:
        second = self.image.with_name('second.png')
        second.touch()
        first = subprocess.CompletedProcess('jchocr', 0, b'{"ok":true,"text":"First image succeeded"}', b'')
        failure = subprocess.CompletedProcess('jchocr', 3, b'', b'OCR engine unavailable')
        output, errors = io.StringIO(), io.StringIO()
        with patch('ocr_image_input.shutil.which', return_value='jchocr'), patch('ocr_image_input.subprocess.run', side_effect=[first, failure]):
            with redirect_stderr(errors), redirect_stdout(output):
                code = ocr_image_input.main([str(self.image), str(second)])
        self.assertEqual(code, 1)
        self.assertEqual(output.getvalue(), '')
        self.assertIn('OCR engine unavailable', errors.getvalue())
