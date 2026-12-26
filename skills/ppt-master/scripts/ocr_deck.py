#!/usr/bin/env python3
"""PPT Master - Native OCR Deck Writer

Lay out slide content from JSON and publish a checked, editable PowerPoint deck.

Usage:
    python3 scripts/ocr_deck.py <plan.json> -o <new.pptx> [--pages N]

Examples:
    python3 scripts/ocr_deck.py projects/brief/plan.json -o projects/brief/brief.pptx

Dependencies:
    python-pptx, XlsxWriter, and the shared renderer and delivery checks.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from pptx import Presentation
from pptx.chart.data import ChartData
from pptx.chart.xlsx import CategoryWorkbookWriter
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_CONNECTOR, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_AUTO_SIZE, MSO_VERTICAL_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Pt

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from console_encoding import configure_utf8_stdio  # noqa: E402
from ocr_deck_layout import (  # noqa: E402
    CHART_FONT_SIZE,
    CODE_FONT,
    THEMES,
    CodeBox,
    Connector,
    Picture,
    _INK,
    _LIGHT,
    _ACCENT,
    FONT_FAMILY,
    SLIDE_HEIGHT,
    SLIDE_WIDTH,
    TABLE_FONT_SIZE,
    TABLE_INSET_X,
    TABLE_INSET_Y,
    TABLE_LINE_HEIGHT,
    Page,
    Rect,
    Table,
    TextBox,
    Trend,
    plan_deck,
)
from ocr_code import highlight  # noqa: E402
from text_measure import measure_text  # noqa: E402


_PT_TO_PX = 4 / 3
_XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
_ALIGNMENTS = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}


class _LiteralWorkbookWriter(CategoryWorkbookWriter):
    """Write text labels literally, keeping ChartData's worksheet references."""

    def _populate_worksheet(self, workbook, worksheet):
        data = self._chart_data
        for row, category in enumerate(data.categories, 1):
            worksheet.write_string(row, 0, category.label)
        for column, series in enumerate(data, 1):
            worksheet.write_string(0, column, series.name)
            worksheet.write_column(1, column, series.values)


class _TrendChartData(ChartData):
    @property
    def _workbook_writer(self):
        return _LiteralWorkbookWriter(self)


def _geometry(element):
    x, y, w, h = element.x, element.y, element.w, element.h
    valid_size = (w >= 0 and h >= 0 and w + h > 0) if isinstance(element, Connector) else (w > 0 and h > 0)
    if not (all(map(math.isfinite, (x, y, w, h))) and x >= 0 and y >= 0
            and valid_size and x + w <= SLIDE_WIDTH and y + h <= SLIDE_HEIGHT):
        raise ValueError(f'{type(element).__name__} is outside the {SLIDE_WIDTH:g}×{SLIDE_HEIGHT:g} pt canvas')
    return Pt(x), Pt(y), Pt(w), Pt(h)


def _typeface(font):
    font.name = FONT_FAMILY
    # python-pptx sets a:latin only. Set the East Asian face as well so PowerPoint
    # does not use the theme's metrics for the Chinese portions of a line.
    latin = font._element.find(qn('a:latin'))
    east_asian = latin.getnext()
    if east_asian is None or east_asian.tag != qn('a:ea'):
        east_asian = OxmlElement('a:ea')
        latin.addnext(east_asian)
    east_asian.set('typeface', FONT_FAMILY)


def _set_font(font, size, color, bold):
    _typeface(font)
    font.size = Pt(size)
    font.color.rgb = RGBColor.from_string(color)
    font.bold = bold


def _require_fit(lines, width, height, size, line_height, bold):
    if not (lines and 0 < size <= line_height and len(lines) * line_height <= height + 1e-6):
        raise ValueError('text exceeds its fixed-height area; shorten the content or split the slide')
    weight = 'bold' if bold else 'normal'
    for line in lines:
        if any(separator in line for separator in '\n\r\v'):
            raise ValueError('planned text contains an unprocessed line break')
        if line and measure_text(
            line, size=size * _PT_TO_PX, family=FONT_FAMILY, weight=weight,
        ) > (width + 1e-6) * _PT_TO_PX:
            raise ValueError(f'text exceeds its fixed-width area: {line[:40]!r}; shorten the text')


def _set_text(frame, lines, size, line_height, color, bold, align, *, language=None, palette=None):
    frame.word_wrap = False
    frame.auto_size = MSO_AUTO_SIZE.NONE
    paragraph = frame.paragraphs[0]
    paragraph.alignment = _ALIGNMENTS[align]
    paragraph.space_before = paragraph.space_after = Pt(0)
    paragraph.line_spacing = Pt(line_height)
    _set_font(paragraph.font, size, color, bold)
    for index, line in enumerate(lines):
        if index:
            paragraph.add_line_break()
        if not line:
            continue
        spans = highlight(line, language) if language else ((line, color),)
        for text, ink in spans:
            run = paragraph.add_run()
            run.text = text
            _set_font(run.font, size, palette.get(ink, ink) if palette else ink, bold)
            if language:
                run.font.name = CODE_FONT
            if text != text.strip():
                run._r.find(qn('a:t')).set(_XML_SPACE, 'preserve')


def _add_text(shapes, element, geometry, palette):
    code = isinstance(element, CodeBox)
    if not code:
        _require_fit(element.lines, element.w, element.h, element.size, element.line_height, element.bold)
    frame = shapes.add_textbox(*geometry).text_frame
    frame.margin_top = frame.margin_bottom = frame.margin_left = frame.margin_right = Pt(0)
    frame.vertical_anchor = MSO_VERTICAL_ANCHOR.TOP
    _set_text(frame, element.lines, element.size, element.line_height,
              _INK if code else element.color, False if code else element.bold,
              'left' if code else element.align, language=element.language if code else None,
              palette=palette)


def _add_connector(shapes, element, geometry, palette):
    x, y, w, h = geometry
    shape = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, x, y, x + w, y + h)
    shape.line.color.rgb = RGBColor.from_string(palette.get(element.color, element.color))
    shape.line.width = Pt(1.8)
    if element.arrow:
        arrow = OxmlElement('a:tailEnd')
        arrow.set('type', 'triangle')
        shape.line._get_or_add_ln().append(arrow)


def _add_picture(shapes, element, geometry, palette):
    shapes.add_picture(str(element.source), *geometry)


def _add_rect(shapes, element, geometry, palette):
    shape = shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, *geometry)
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(palette.get(element.color, element.color))
    shape.line.fill.background()
    # Remove the theme's auto-shape effects; the planner requests a flat fill.
    style = shape._element.find(qn('p:style'))
    shape._element.remove(style)


def _add_trend(shapes, element, geometry, palette):
    data = _TrendChartData()
    data.categories = element.categories
    for name, values in element.series:
        data.add_series(name, values)
    chart = shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, *geometry, data).chart
    for series, ink in zip(chart.series, (_ACCENT, _INK, '858D98')):
        color = RGBColor.from_string(palette.get(ink, ink))
        series.format.line.color.rgb = color
        series.marker.format.fill.solid()
        series.marker.format.fill.fore_color.rgb = color
        series.marker.format.line.color.rgb = color
    if '' in element.categories:
        # Blank workbook cells are represented by missing cache points, not
        # empty c:v elements (which the native category reader treats as None).
        for point in chart._element.xpath('.//c:cat/c:strRef/c:strCache/c:pt[not(c:v/text())]'):
            point.getparent().remove(point)
    chart.has_title = False
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False  # Do not overlay the plot.
    _set_font(chart.legend.font, CHART_FONT_SIZE, '43536A', False)

    category = chart.category_axis
    category.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    for axis in (category, chart.value_axis):
        _set_font(axis.tick_labels.font, CHART_FONT_SIZE, '43536A', False)
        body = axis._element.find(qn('c:txPr')).find(qn('a:bodyPr'))
        body.set('rot', '0')
        body.set('wrap', 'none')
    skip = OxmlElement('c:tickLblSkip')
    skip.set('val', '1')
    category._element.insert_element_before(skip, 'c:tickMarkSkip', 'c:noMultiLvlLbl', 'c:extLst')
    # Center the first and last categories inside the plot area, not at the edges.
    value_axis = chart.value_axis._element
    cross_between = value_axis.find(qn('c:crossBetween'))
    if cross_between is None:
        cross_between = OxmlElement('c:crossBetween')
        value_axis.insert_element_before(cross_between, 'c:majorUnit', 'c:minorUnit', 'c:dispUnits', 'c:extLst')
    cross_between.set('val', 'between')
    if element.axis_limits is not None:
        chart.value_axis.minimum_scale, chart.value_axis.maximum_scale = element.axis_limits


def _add_table(shapes, element, geometry, palette):
    rows = (element.headers, *element.rows)
    ncols = len(element.headers)
    table = shapes.add_table(len(rows), ncols, *geometry).table
    table.first_row = table.horz_banding = False
    column_width, remainder = divmod(geometry[2], ncols)
    for index, column in enumerate(table.columns):
        column.width = Emu(column_width + (index < remainder))
    if not math.isclose(sum(element.row_heights), element.h, rel_tol=0, abs_tol=1e-6):
        raise ValueError('table row heights do not match the planned table height')
    for row_index, (values, row_height) in enumerate(zip(rows, element.row_heights, strict=True)):
        table.rows[row_index].height = Pt(row_height)
        header = row_index == 0
        fill = palette.get(_ACCENT, _ACCENT) if header else (_LIGHT if row_index % 2 else 'FFFFFF')
        color = 'FFFFFF' if header else palette.get(_INK, _INK)
        for column, value in enumerate(values):
            cell = table.cell(row_index, column)
            lines = value.split('\n')
            _require_fit(lines, element.w / ncols - 2 * TABLE_INSET_X,
                         row_height - 2 * TABLE_INSET_Y, TABLE_FONT_SIZE, TABLE_LINE_HEIGHT, header)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor.from_string(fill)
            cell.margin_left = cell.margin_right = Pt(TABLE_INSET_X)
            cell.margin_top = cell.margin_bottom = Pt(TABLE_INSET_Y)
            cell.vertical_anchor = MSO_VERTICAL_ANCHOR.TOP
            _set_text(cell.text_frame, lines, TABLE_FONT_SIZE, TABLE_LINE_HEIGHT, color, header, 'left')


def _notes_text(text):
    return text.replace('\r\n', '\n').replace('\r', '\n')


def _render(pages: tuple[Page, ...]):
    deck = Presentation()
    deck.slide_width, deck.slide_height = Pt(SLIDE_WIDTH), Pt(SLIDE_HEIGHT)
    blank_layout = deck.slide_layouts[6]  # Blank layout in the built-in presentation.
    renderers = {TextBox: _add_text, CodeBox: _add_text, Rect: _add_rect, Trend: _add_trend,
                 Table: _add_table, Connector: _add_connector, Picture: _add_picture}
    for index, page in enumerate(pages, 1):
        slide = deck.slides.add_slide(blank_layout)
        try:
            for element in page.elements:
                renderers[type(element)](slide.shapes, element, _geometry(element), THEMES[page.theme])
            if page.notes:
                frame = slide.notes_slide.notes_text_frame
                frame.text = _notes_text(page.notes)
                for paragraph in frame.paragraphs:
                    for run in paragraph.runs:
                        _typeface(run.font)
        except ValueError as exc:
            raise ValueError(f'physical slide {index}: {exc}') from exc
    return deck


def _matches_element(shape, element):
    if isinstance(element, Picture):
        return shape.shape_type == MSO_SHAPE_TYPE.PICTURE and shape.image.blob == element.source.read_bytes()
    if isinstance(element, Connector):
        return shape.shape_type == MSO_SHAPE_TYPE.LINE
    if isinstance(element, (TextBox, CodeBox)):
        return shape.has_text_frame and shape.text == '\v'.join(element.lines)
    if isinstance(element, Trend):
        if not shape.has_chart or shape.chart.chart_type != XL_CHART_TYPE.LINE_MARKERS:
            return False
        chart = shape.chart
        return (
            chart.part.chart_workbook.xlsx_part is not None
            and tuple(item.label for item in chart.plots[0].categories) == element.categories
            and tuple((series.name, tuple(series.values)) for series in chart.series) == element.series
        )
    if isinstance(element, Table):
        if not shape.has_table:
            return False
        return tuple(tuple(cell.text.replace('\v', '\n') for cell in row.cells)
                     for row in shape.table.rows) == (element.headers, *element.rows)
    return shape.auto_shape_type == MSO_AUTO_SHAPE_TYPE.RECTANGLE


def _validate(candidate: Path, pages: tuple[Page, ...]) -> None:
    from pptx_delivery_check import audit_pptx_delivery

    report = audit_pptx_delivery(candidate)
    if report['errors']:
        first = report['errors'][0]
        part = f" ({first['part']})" if first.get('part') else ''
        raise ValueError(f"PPTX validation failed{part}: {first['message']}")

    deck = Presentation(candidate)
    if (deck.slide_width, deck.slide_height, len(deck.slides)) != (Pt(SLIDE_WIDTH), Pt(SLIDE_HEIGHT), len(pages)):
        raise ValueError('PPTX read-back did not match the planned canvas and slide count')
    for index, (slide, page) in enumerate(zip(deck.slides, pages), 1):
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ''
        if notes != _notes_text(page.notes):
            raise ValueError(f'PPTX read-back did not preserve the notes on slide {index}')
        if len(slide.shapes) != len(page.elements) or any(
            not _matches_element(shape, element)
            for shape, element in zip(slide.shapes, page.elements)
        ):
            raise ValueError(f'PPTX read-back did not preserve the editable content on slide {index}')


def main(argv: list[str] | None = None) -> int:
    """Publish a new native PPTX from a JSON content plan."""
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description='Generate an editable PPTX from an OCR slide plan.')
    parser.add_argument('plan', type=Path, help='UTF-8 JSON slide plan')
    parser.add_argument('-o', '--output', type=Path, required=True, help='output .pptx path')
    parser.add_argument('--pages', type=int, help='require this exact physical slide count before export')
    args = parser.parse_args(argv)
    try:
        output = args.output.absolute()
        if output.suffix.lower() != '.pptx' or output.resolve() == args.plan.resolve():
            raise ValueError('choose an output .pptx path distinct from the JSON plan')
        pages = plan_deck(json.loads(args.plan.read_text(encoding='utf-8')), args.plan.resolve().parent,
                          expected_pages=args.pages)
        deck = _render(pages)
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='.ocr-deck-', dir=output.parent) as directory:
            candidate = Path(directory) / 'candidate.pptx'
            deck.save(candidate)
            _validate(candidate, pages)
            candidate.replace(output)
    except (OSError, ValueError) as exc:
        print(f'Cannot generate PPTX: {exc}', file=sys.stderr)
        return 1
    print(f'Wrote {output} ({len(pages)} slides); delivery and content read-back passed')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
