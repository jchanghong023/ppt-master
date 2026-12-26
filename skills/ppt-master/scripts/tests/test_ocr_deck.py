#!/usr/bin/env python3
"""PPT Master - Native OCR Deck Delivery Tests

Exercise the JSON-to-PPTX CLI against small, temporary content plans.

Usage:
    python3 -m unittest tests.test_ocr_deck

Examples:
    python3 -m unittest tests.test_ocr_deck.OcrDeckTests

Dependencies:
    python-pptx and the OCR deck writer's dependencies.
"""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.oxml.ns import qn
from pptx.util import Pt

_SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from ocr_deck import main  # noqa: E402
from pptx_delivery.workbook import read_workbook  # noqa: E402


class OcrDeckTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        directory = Path(temp.name)
        self.plan = directory / 'plan.json'
        self.output = directory / 'deck.pptx'

    def _run(self, slides, *args, **options):
        self.plan.write_text(json.dumps({'slides': slides, **options}, ensure_ascii=False), encoding='utf-8')
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            status = main([str(self.plan), '-o', str(self.output), *args])
        return status, stderr.getvalue()

    def _open(self, slides):
        status, error = self._run(slides)
        self.assertEqual(status, 0, error)
        return Presentation(self.output)

    def test_five_editable_slide_types_and_notes(self) -> None:
        notes = '汇报提醒\n\nSecond paragraph with a detail.'
        deck = self._open([
            {'type': 'cover', 'title': '年度回顾', 'subtitle': 'Annual review', 'notes': notes},
            {'type': 'points', 'title': 'Results', 'items': ['Reached a new market', '续约率上升']},
            {'type': 'metric', 'title': 'Renewal', 'value': '92%', 'summary': 'Active subscribers'},
            {'type': 'trend', 'title': 'Retention trend', 'categories': ['一月', '二月', '三月'],
             'series': [{'name': '续约', 'values': [83, 87.5, 92]}, {'name': '目标', 'values': [80, 85, 90]}]},
            {'type': 'comparison', 'title': 'Markets', 'columns': ['Market', 'Status'],
             'rows': [['北区', 'Live'], ['南区', 'Planned']]},
        ])
        self.assertEqual((deck.slide_width, deck.slide_height), (Pt(960), Pt(540)))
        self.assertEqual(len(deck.slides), 5)
        cover, points, metric, trend, comparison = list(deck.slides)
        title = next(shape for shape in cover.shapes if shape.has_text_frame and shape.text == '年度回顾')
        run = title.text_frame.paragraphs[0].runs[0]
        self.assertEqual(run.font.name, 'Microsoft YaHei')
        self.assertEqual(run._r.find(f'{qn("a:rPr")}/{qn("a:ea")}').get('typeface'), 'Microsoft YaHei')
        self.assertEqual(cover.notes_slide.notes_text_frame.text, notes)
        self.assertFalse(points.has_notes_slide)
        self.assertTrue(any(shape.has_text_frame and '续约率上升' in shape.text for shape in points.shapes))
        self.assertTrue(any(shape.has_text_frame and shape.text == '92%' for shape in metric.shapes))

        chart = next(shape.chart for shape in trend.shapes if shape.has_chart)
        self.assertEqual(chart.chart_type, XL_CHART_TYPE.LINE_MARKERS)
        self.assertEqual([category.label for category in chart.plots[0].categories], ['一月', '二月', '三月'])
        self.assertEqual([tuple(series.values) for series in chart.series], [(83, 87.5, 92), (80, 85, 90)])
        sheet = read_workbook(chart.part.chart_workbook.xlsx_part.blob)['sheet1']
        self.assertEqual((sheet['A3'], sheet['B1'], sheet['B3'], sheet['C4']), ('二月', '续约', '87.5', '90'))

        table = next(shape.table for shape in comparison.shapes if shape.has_table)
        self.assertEqual([[cell.text for cell in row.cells] for row in table.rows],
                         [['Market', 'Status'], ['北区', 'Live'], ['南区', 'Planned']])
        self.assertEqual(table.cell(1, 0).text_frame.paragraphs[0].runs[0].font.size, Pt(16))

    def test_code_preserves_indentation_blank_lines_and_literals_across_pages(self) -> None:
        lines = ['module scan;', '', '    // 捕获响应', *[f'    wire scan_{i};' for i in range(28)], 'endmodule']
        deck = self._open([{'type': 'code', 'title': 'Scan', 'language': 'verilog', 'code': '\n'.join(lines)}])
        listings = [shape for slide in deck.slides for shape in slide.shapes
                    if shape.has_text_frame and shape.text and shape.text != 'Scan']
        self.assertGreater(len(deck.slides), 1)
        self.assertEqual([line for shape in listings for line in shape.text.split('\v')], lines)
        runs = listings[0].text_frame.paragraphs[0].runs
        self.assertEqual({run.font.name for run in runs}, {'Consolas'})
        self.assertGreater(len({str(run.font.color.rgb) for run in runs}), 1)

    def test_figures_preserve_pixels_aspect_and_caption_on_continuations(self) -> None:
        image = self.plan.with_name('波形.png')
        Image.new('RGB', (360, 90), 'white').save(image)
        items = [f'CLK_{i}' for i in range(16)]
        deck = self._open([{'type': 'figure', 'title': 'Timing', 'image': image.name,
                            'position': side, 'items': items} for side in ('left', 'top')])
        labels = []
        for slide in deck.slides:
            picture, = [s for s in slide.shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE]
            self.assertEqual(picture.image.blob, image.read_bytes())
            self.assertAlmostEqual(picture.width / picture.height, 4, places=4)
            for shape in slide.shapes:
                if shape.has_text_frame and shape.text.startswith('CLK_'):
                    labels.append(shape.text)
                    self.assertTrue(shape.left >= picture.left + picture.width or
                                    shape.top >= picture.top + picture.height)
        self.assertEqual(labels, items * 2)

    def test_wide_figure_fits_three_captions_and_rejects_excess_before_publication(self) -> None:
        image = self.plan.with_name('timing.png')
        Image.new('RGB', (1300, 340), 'white').save(image)
        slide = {'type': 'figure', 'title': 'Timing', 'image': image.name, 'position': 'top',
                 'items': ['SCAN_EN、SCAN_CLK、SCAN_IN', '移位时使能为高', '捕获时使能为低']}
        status, error = self._run([slide], '--pages', '1')
        self.assertEqual(status, 0, error)
        deck = Presentation(self.output)
        self.assertEqual(len(deck.slides), 1)
        labels = [s.text for s in deck.slides[0].shapes if s.has_text_frame and s.text]
        self.assertEqual(labels, ['Timing', *slide['items']])
        original = self.output.read_bytes()
        slide['items'] *= 5
        status, error = self._run([slide], '--pages', '1')
        self.assertNotEqual(status, 0)
        self.assertIn('slides[0] (figure)', error)
        self.assertEqual(self.output.read_bytes(), original)

    def test_flow_continues_in_order_with_native_arrows(self) -> None:
        names = [f'Scan_{i}' for i in range(9)]
        deck = self._open([{'type': 'flow', 'title': 'Steps', 'items': [{'label': n} for n in names]}])
        seen = []
        for slide in deck.slides:
            nodes = [s.text for s in slide.shapes if s.has_text_frame and s.text.startswith('Scan_')]
            arrows = [s for s in slide.shapes if s.shape_type == MSO_SHAPE_TYPE.LINE
                      and s._element.xpath('.//a:tailEnd[@type="triangle"]')]
            self.assertEqual(len(arrows), len(nodes) - 1)
            seen.extend(nodes)
        self.assertEqual(seen, names)

    def test_metric_format_and_theme_isolation(self) -> None:
        values = ['99.20%', '1.20e-6 s']
        slide = {'type': 'metrics', 'title': 'ATPG',
                 'items': [{'label': label, 'value': v} for label, v in zip(['Coverage', 'Time'], values)]}
        colors = set()
        for theme in ('blue', 'gray', 'red'):
            status, error = self._run([slide], theme=theme)
            self.assertEqual(status, 0, error)
            stats = [s for s in Presentation(self.output).slides[0].shapes if s.has_text_frame and s.text in values]
            self.assertEqual([s.text for s in stats], values)
            colors.add(str(stats[0].text_frame.paragraphs[0].runs[0].font.color.rgb))
        self.assertEqual(len(colors), 3)

    def test_chart_labels_are_literal_workbook_text(self) -> None:
        deck = self._open([
            {'type': 'trend', 'title': 'Series labels', 'categories': ['=1+1', 'https://example.org', ''],
             'series': [{'name': '{=1+1}', 'values': [12, 23, 29]}]},
        ])
        chart = next(shape.chart for shape in deck.slides[0].shapes if shape.has_chart)
        sheet = read_workbook(chart.part.chart_workbook.xlsx_part.blob)['sheet1']
        self.assertEqual((sheet['A2'], sheet['A3'], sheet['B1']), ('=1+1', 'https://example.org', '{=1+1}'))
        self.assertEqual([category.label for category in chart.plots[0].categories], ['=1+1', 'https://example.org', ''])

    def test_trend_pagination_preserves_all_points_and_the_same_axis(self) -> None:
        categories = [f'M{i:02d}' for i in range(14)]
        values = list(range(10, 150, 10))
        deck = self._open([{
            'type': 'trend', 'title': 'Orders by month', 'categories': categories,
            'series': [{'name': 'Orders', 'values': values}],
        }])
        charts = [shape.chart for slide in deck.slides for shape in slide.shapes if shape.has_chart]
        self.assertGreater(len(charts), 1)
        self.assertEqual([cat.label for chart in charts for cat in chart.plots[0].categories], categories)
        self.assertEqual([value for chart in charts for value in chart.series[0].values], values)
        for chart in charts:
            self.assertEqual((chart.value_axis.minimum_scale, chart.value_axis.maximum_scale), (10, 140))

    def test_mismatched_chart_values_preserve_existing_output(self) -> None:
        self._open([{'type': 'cover', 'title': 'Last successful deck'}])
        before = self.output.read_bytes()
        status, error = self._run([
            {'type': 'trend', 'title': 'Incomplete', 'categories': ['Jan', 'Feb'],
             'series': [{'name': 'Actual', 'values': [5]}]},
        ])
        self.assertNotEqual(status, 0)
        self.assertRegex(error, r'(?i)(values|series)')
        self.assertEqual(self.output.read_bytes(), before)

    def test_split_row_repeats_identifier_without_losing_detail(self) -> None:
        details = [f'Detail {n}' for n in range(40)]
        deck = self._open([{
            'type': 'comparison', 'title': 'Accounts', 'columns': ['Account', 'Activity'],
            'rows': [['North', '\n'.join(details)], ['South', 'Done']],
        }])
        rows = [(row.cells[0].text, row.cells[1].text)
                for slide in deck.slides for shape in slide.shapes if shape.has_table
                for row in list(shape.table.rows)[1:]]
        self.assertEqual(rows[0][0], 'North')
        self.assertEqual(rows[-1], ('South', 'Done'))
        self.assertGreater(len(rows), 2)
        self.assertEqual([name for name, _ in rows[1:-1]], ['↳ North'] * (len(rows) - 2))
        self.assertEqual([line for _, text in rows[:-1] for line in text.splitlines()], details)

    def test_points_and_table_overflow_paginate_without_shrinking(self) -> None:
        base = self._open([{'type': 'points', 'title': 'Baseline', 'items': ['PointRef00']}])
        base_item = next(shape for shape in base.slides[0].shapes
                         if shape.has_text_frame and 'PointRef00' in shape.text)
        base_size = base_item.text_frame.paragraphs[0].runs[0].font.size
        items = [f'PointRef{i:02d} with explanatory text' for i in range(26)]
        rows = [[f'MarketRef{i:02d}', 'Oversized explanation with enough words to use most of the table cell. ' * 3]
                for i in range(19)]
        notes = 'Only the first physical page carries this note.'
        deck = self._open([
            {'type': 'points', 'title': 'Renewal outlook across markets and customer cohorts ' * 3,
             'items': items, 'notes': notes},
            {'type': 'comparison', 'title': 'Market outlook', 'columns': ['Market', 'Detail'], 'rows': rows},
        ])
        point_pages = table_pages = 0
        note_texts = []
        refs = []
        market_refs = []
        wrapped_cell_seen = False
        for slide in deck.slides:
            if slide.has_notes_slide:
                note_texts.append(slide.notes_slide.notes_text_frame.text)
            page_refs = []
            for shape in slide.shapes:
                self.assertGreaterEqual(shape.left, 0)
                self.assertGreaterEqual(shape.top, 0)
                self.assertLessEqual(shape.left + shape.width, deck.slide_width)
                self.assertLessEqual(shape.top + shape.height, deck.slide_height)
                if shape.has_text_frame:
                    matches = re.findall(r'PointRef\d{2}', shape.text)
                    if matches:
                        page_refs.extend(matches)
                        self.assertEqual(shape.text_frame.auto_size, MSO_AUTO_SIZE.NONE)
                        self.assertFalse(shape.text_frame.word_wrap)
                        for run in shape.text_frame.paragraphs[0].runs:
                            self.assertEqual(run.font.size, base_size)
                if shape.has_table:
                    table_pages += 1
                    self.assertEqual([cell.text for cell in shape.table.rows[0].cells], ['Market', 'Detail'])
                    for row in list(shape.table.rows)[1:]:
                        market_refs.append(row.cells[0].text)
                        detail = row.cells[1]
                        wrapped_cell_seen |= '\v' in detail.text or '\n' in detail.text
                        for paragraph in detail.text_frame.paragraphs:
                            for run in paragraph.runs:
                                self.assertEqual(run.font.size, Pt(16))
            if page_refs:
                point_pages += 1
                refs.extend(page_refs)
        self.assertGreater(point_pages, 1)
        self.assertGreater(table_pages, 1)
        self.assertTrue(wrapped_cell_seen)
        self.assertEqual(refs, [f'PointRef{i:02d}' for i in range(len(items))])
        self.assertEqual(market_refs, [row[0] for row in rows])
        self.assertEqual(note_texts, [notes])
