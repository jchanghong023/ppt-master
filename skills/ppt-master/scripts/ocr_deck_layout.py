#!/usr/bin/env python3
"""PPT Master - OCR Deck Layout

Plan fixed-type, editable slide geometry from a slide content document.

Usage:
    Import plan_deck from the OCR deck exporter.

Examples:
    plan_deck({'slides': [{'type': 'cover', 'title': 'Quarterly review'}]})

Dependencies:
    The bundled text_measure module.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from pathlib import Path

from PIL import Image

from svg_to_pptx.drawingml.utils import split_project_text_clusters
from text_measure import measure_text, wrap_text

SLIDE_WIDTH = 960.0
SLIDE_HEIGHT = 540.0
FONT_FAMILY = 'Microsoft YaHei'
CODE_FONT = 'Consolas'
TABLE_FONT_SIZE = 16.0
TABLE_LINE_HEIGHT = 20.0
TABLE_INSET_X = 9.0
TABLE_INSET_Y = 5.0
CHART_FONT_SIZE = 14.0

_PT_TO_PX = 4 / 3
_LEFT = 48.0
_TOP = 52.0
_BOTTOM = 496.0
_WIDTH = SLIDE_WIDTH - 2 * _LEFT
_LIGHT = 'F4F5F7'
_NAVY = '20242A'
_INK = '343941'
_ACCENT = 'C7000B'
_PALE = 'FCEDEF'
THEMES = {
    'red': {},
    'blue': {_ACCENT: '0058A8', _PALE: 'E6F1FC', _NAVY: '152B44', _INK: '283F56'},
    'gray': {_ACCENT: '464D57', _PALE: 'E8EAED'},
}
_TITLE_GAP = 24.0
_BODY_GAP = 16.0
_CHART_MIN_HEIGHT = 250.0
_CHART_MAX_HEIGHT = 328.0
_CHART_LABEL_WIDTH = 700.0
_CHART_TICK_GAP = 18.0
_CHART_LEGEND_KEY_WIDTH = 28.0
_BREAK_RE = re.compile(r'\r\n|[\r\n\u2028\u2029]')
_INVALID_XML_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]')


@dataclass(frozen=True, slots=True)
class TextBox:
    x: float
    y: float
    w: float
    h: float
    lines: tuple[str, ...]
    size: float
    line_height: float
    color: str
    bold: bool
    align: str


@dataclass(frozen=True, slots=True)
class Rect:
    x: float
    y: float
    w: float
    h: float
    color: str


@dataclass(frozen=True, slots=True)
class Trend:
    x: float
    y: float
    w: float
    h: float
    categories: tuple[str, ...]
    series: tuple[tuple[str, tuple[float, ...]], ...]
    axis_limits: tuple[float, float] | None


@dataclass(frozen=True, slots=True)
class Table:
    x: float
    y: float
    w: float
    h: float
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    row_heights: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class Connector:
    x: float
    y: float
    w: float
    h: float
    color: str
    arrow: bool = False


@dataclass(frozen=True, slots=True)
class CodeBox:
    x: float
    y: float
    w: float
    h: float
    lines: tuple[str, ...]
    size: float
    line_height: float
    language: str


@dataclass(frozen=True, slots=True)
class Picture:
    x: float
    y: float
    w: float
    h: float
    source: Path


Element = TextBox | Rect | Trend | Table | Connector | CodeBox | Picture


@dataclass(frozen=True, slots=True)
class Page:
    elements: tuple[Element, ...]
    notes: str
    theme: str = 'red'


@dataclass(frozen=True, slots=True)
class _Type:
    size: float
    leading: float
    color: str
    bold: bool = False


_TITLE = _Type(38, 47, _NAVY, True)
_COVER_TITLE = _Type(56, 67, _NAVY, True)
_COVER_SUBTITLE = _Type(25, 34, _INK)
_BODY = _Type(24, 33, _INK)
_VALUE = _Type(72, 84, _ACCENT, True)
_CELL = _Type(TABLE_FONT_SIZE, TABLE_LINE_HEIGHT, _INK)
_HEADER = _Type(TABLE_FONT_SIZE, TABLE_LINE_HEIGHT, _NAVY, True)
_TICK = _Type(CHART_FONT_SIZE, 18, _INK)
_BG = Rect(0, 0, SLIDE_WIDTH, SLIDE_HEIGHT, 'FFFFFF')
_BODY_DECOR = (_BG, Rect(_LEFT, 34, _WIDTH, 1, 'D9DDE2'), Rect(_LEFT, 32, 80, 4, _ACCENT))
_COVER_DECOR = (
    _BG,
    Rect(824, 0, 136, SLIDE_HEIGHT, _LIGHT),
    Rect(824, 380, 136, 160, _ACCENT),
    Rect(60, 91, 76, 6, _ACCENT),
)


def _object(value, path):
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ValueError(f'{path} must be an object with string keys')
    return value


def _fields(data, path, required, optional=()):
    missing = set(required) - data.keys()
    if missing:
        raise ValueError(f'{path} is missing required field(s): {", ".join(sorted(missing))}')
    extra = data.keys() - set(required) - set(optional)
    if extra:
        raise ValueError(f'{path} has unknown field(s): {", ".join(sorted(extra))}')


def _array(value, path):
    if not isinstance(value, list) or not value:
        raise ValueError(f'{path} must be a nonempty array')
    return value


def _string(value, path, *, nonempty=False):
    if not isinstance(value, str) or (nonempty and not value.strip()):
        kind = 'a nonempty string' if nonempty else 'a string'
        raise ValueError(f'{path} must be {kind}')
    if _INVALID_XML_RE.search(value):
        raise ValueError(f'{path} contains a character PowerPoint cannot store; remove it')
    return value


def _strings(value, path, *, nonempty=False):
    return tuple(
        _string(entry, f'{path}[{i}]', nonempty=nonempty)
        for i, entry in enumerate(_array(value, path))
    )


def _measure(text, style):
    return measure_text(
        text, size=style.size * _PT_TO_PX, family=FONT_FAMILY,
        weight='bold' if style.bold else 'normal',
    ) / _PT_TO_PX


def _split_unit(unit, width, style):
    """Split an oversized word on rendered cluster boundaries instead of shrinking it."""
    clusters = split_project_text_clusters(unit)
    start = 0
    while start < len(clusters):
        if _measure(clusters[start], style) > width:
            raise ValueError('contains a character too wide to fit at the fixed font size')
        end = start + 1
        upper = len(clusters)
        step = 2
        while start + step <= upper:
            candidate = start + step
            if _measure(''.join(clusters[start:candidate]), style) > width:
                upper = candidate - 1
                break
            end = candidate
            step *= 2
        while end < upper:
            candidate = (end + upper + 1) // 2
            if _measure(''.join(clusters[start:candidate]), style) <= width:
                end = candidate
            else:
                upper = candidate - 1
        yield ''.join(clusters[start:end])
        start = end


def _wrap(text, width, style):
    result = []
    for paragraph in _BREAK_RE.split(text):
        lines, widths, oversized = wrap_text(
            paragraph, size=style.size * _PT_TO_PX, max_width=width * _PT_TO_PX,
            family=FONT_FAMILY, weight='bold' if style.bold else 'normal',
        )
        if not oversized:
            result.extend(lines)
            continue
        for line, measured in zip(lines, widths):
            if measured <= width * _PT_TO_PX:
                result.append(line)
                continue
            result.extend(_split_unit(line, width, style))
    return tuple(result)


_cached_wrap = lru_cache(maxsize=512)(_wrap)


def _lines(text, width, style, path):
    try:
        wrap = _cached_wrap if len(text) <= 1024 else _wrap
        return wrap(text, width, style)
    except ValueError as exc:
        raise ValueError(f'{path} {exc}; shorten the field or use fewer table columns') from exc


def _textbox(x, y, width, lines, style):
    return TextBox(
        x, y, width, len(lines) * style.leading, lines,
        style.size, style.leading, style.color, style.bold, 'left',
    )


class _Flow:
    """Stack native elements at fixed sizes and carry optional headings across pages."""

    def __init__(self, backdrop, top, notes, heading=None):
        self.pages: list[Page] = []
        self.backdrop = backdrop
        self.top = top
        self.notes = notes
        self.heading = heading
        self._begin()

    def _begin(self):
        self.elements: list[Element] = list(self.backdrop)
        self.y = self.top
        if self.heading is not None:
            self.add(self.heading, gap=_TITLE_GAP)
        self.body_top = self.y

    @property
    def room(self):
        return _BOTTOM - self.y

    def add(self, element, *, gap=0):
        self.elements.append(element)
        self.y += element.h + gap

    def next_page(self):
        self.pages.append(Page(tuple(self.elements), self.notes))
        self.notes = ''
        self._begin()

    def text(self, lines, style, *, x=_LEFT, width=_WIDTH, bullet=False, gap=_BODY_GAP):
        offset = 0
        if bullet and self.room < len(lines) * style.leading <= _BOTTOM - self.body_top:
            self.next_page()
        while offset < len(lines):
            take = min(len(lines) - offset, int(self.room // style.leading))
            if take <= 0:
                self.next_page()
                continue
            if bullet and offset == 0:
                self.elements.append(Rect(x - 19, self.y + 12, 6, 6, _ACCENT))
            self.add(_textbox(x, self.y, width, lines[offset:offset + take], style), gap=gap)
            offset += take

    def finish(self):
        self.pages.append(Page(tuple(self.elements), self.notes))
        return self.pages


def _body(title, notes, path, min_body):
    lines = _lines(title, _WIDTH, _TITLE, f'{path}.title')
    heading = _textbox(_LEFT, _TOP, _WIDTH, lines, _TITLE)
    if len(lines) <= 3 and heading.h + _TITLE_GAP + min_body <= _BOTTOM - _TOP:
        return _Flow(_BODY_DECOR, _TOP, notes, heading)
    flow = _Flow(_BODY_DECOR, _TOP, notes)
    flow.text(lines, _TITLE, gap=_TITLE_GAP)
    if flow.room < min_body:
        flow.next_page()
    return flow


def _cover(data, title, notes, path):
    subtitle = _string(data.get('subtitle', ''), f'{path}.subtitle')
    x, width = 60.0, 710.0
    flow = _Flow(_COVER_DECOR, 122.0, notes)
    flow.text(_lines(title, width, _COVER_TITLE, f'{path}.title'), _COVER_TITLE,
              x=x, width=width, gap=20)
    if subtitle.strip():
        flow.text(_lines(subtitle, width, _COVER_SUBTITLE, f'{path}.subtitle'), _COVER_SUBTITLE,
                  x=x, width=width)
    return flow.finish()


def _points(data, title, notes, path):
    items = _strings(data['items'], f'{path}.items', nonempty=True)
    flow = _body(title, notes, path, _BODY.leading)
    for i, item in enumerate(items):
        width = _WIDTH - 27
        lines = _lines(item, width, _BODY, f'{path}.items[{i}]')
        flow.text(lines, _BODY, x=_LEFT + 27, width=width, bullet=True)
    return flow.finish()


def _summary(data, path):
    text = _string(data.get('summary', ''), f'{path}.summary')
    return _lines(text, _WIDTH, _BODY, f'{path}.summary') if text.strip() else ()


def _metric(data, title, notes, path):
    value = _string(data['value'], f'{path}.value', nonempty=True)
    summary = _summary(data, path)
    flow = _body(title, notes, path, _VALUE.leading)
    flow.text(_lines(value, _WIDTH, _VALUE, f'{path}.value'), _VALUE, gap=20)
    flow.text(summary, _BODY)
    return flow.finish()


def _chart_label_width(label, path):
    if len(label) > 32767 or _BREAK_RE.search(label) or '\t' in label:
        raise ValueError(f'{path} must fit on one line in the editable chart; shorten the label')
    return _measure(label, _TICK)


def _number(value, path):
    number = None
    if type(value) in (int, float):
        try:
            number = float(value)
        except OverflowError:
            pass
    if number is None or not isfinite(number):
        raise ValueError(f'{path} must be a finite chart number')
    if isinstance(value, int) and number != value:
        raise ValueError(f'{path} exceeds chart number precision; use a smaller unit')
    return number


def _chart_series(value, count, path):
    series = []
    legend_width = 0.0
    for i, entry in enumerate(_array(value, path)):
        here = f'{path}[{i}]'
        entry = _object(entry, here)
        _fields(entry, here, ('name', 'values'))
        name = _string(entry['name'], f'{here}.name')
        width = _chart_label_width(name, f'{here}.name') + _CHART_LEGEND_KEY_WIDTH
        if width > _CHART_LABEL_WIDTH:
            raise ValueError(f'{here}.name is too wide for the chart legend; shorten the name')
        legend_width += width
        values = _array(entry['values'], f'{here}.values')
        if len(values) != count:
            raise ValueError(f'{here}.values must contain one number per category ({count})')
        series.append((name, tuple(_number(num, f'{here}.values[{j}]')
                                   for j, num in enumerate(values))))
    if legend_width > _CHART_LABEL_WIDTH:
        raise ValueError(f'{path} cannot fit the chart legend; shorten names or split the series across slides')
    return tuple(series)


def _chart_ranges(categories, path):
    """Use equal tick slots, sized for the widest label on each chart."""
    start = 0
    widest = 0.0
    for i, label in enumerate(categories):
        label_path = f'{path}[{i}]'
        slot = max(70.0, _chart_label_width(label, label_path) + _CHART_TICK_GAP)
        if slot > _CHART_LABEL_WIDTH:
            raise ValueError(f'{label_path} is too wide for a chart tick; shorten the label')
        if max(widest, slot) * (i - start + 1) > _CHART_LABEL_WIDTH:
            yield start, i
            start, widest = i, slot
        else:
            widest = max(widest, slot)
    yield start, len(categories)


def _trend(data, title, notes, path):
    categories = _strings(data['categories'], f'{path}.categories')
    series = _chart_series(data['series'], len(categories), f'{path}.series')
    summary = _summary(data, path)
    flow = _body(title, notes, path, _CHART_MIN_HEIGHT)
    ranges = tuple(_chart_ranges(categories, f'{path}.categories'))
    axis_limits = None
    if len(ranges) > 1:
        low = min(min(values) for _, values in series)
        high = max(max(values) for _, values in series)
        if low < high:
            axis_limits = low, high

    for start, end in ranges:
        if start:
            flow.next_page()
        height = min(_CHART_MAX_HEIGHT, flow.room)
        if end == len(categories) and summary:
            desired = flow.room - _BODY_GAP - len(summary) * _BODY.leading
            height = min(height, max(_CHART_MIN_HEIGHT, desired))
        chart_series = tuple((name, values[start:end]) for name, values in series)
        flow.add(Trend(_LEFT, flow.y, _WIDTH, height, categories[start:end], chart_series, axis_limits),
                 gap=_BODY_GAP)
    flow.text(summary, _BODY)
    return flow.finish()


def _table_height(line_count):
    return 2 * TABLE_INSET_Y + line_count * TABLE_LINE_HEIGHT


def _comparison(data, title, notes, path):
    columns = _strings(data['columns'], f'{path}.columns')
    width = _WIDTH / len(columns) - 2 * TABLE_INSET_X
    if width <= 0:
        raise ValueError(f'{path}.columns has too many columns for the slide; split the comparison')
    headings = tuple(_lines(label, width, _HEADER, f'{path}.columns[{i}]')
                     for i, label in enumerate(columns))
    headers = tuple('\n'.join(lines) for lines in headings)
    header_height = _table_height(max(map(len, headings)))
    row_padding = 2 * TABLE_INSET_Y
    min_body = header_height + _table_height(1)
    if min_body > _BOTTOM - _TOP:
        raise ValueError(f'{path}.columns headings leave no room for a row; shorten them')
    flow = _body(title, notes, path, min_body)
    fresh_lines = int((_BOTTOM - flow.body_top - header_height - row_padding) // TABLE_LINE_HEIGHT)
    rows: list[tuple[str, ...]] = []
    heights = [header_height]
    height = header_height

    def flush():
        flow.add(Table(_LEFT, flow.y, _WIDTH, height, headers, tuple(rows), tuple(heights)))

    for i, row in enumerate(_array(data['rows'], f'{path}.rows')):
        row_path = f'{path}.rows[{i}]'
        cells = _strings(row, row_path)
        if len(cells) != len(columns):
            raise ValueError(f'{row_path} must contain one cell per column ({len(columns)})')
        wrapped = tuple(_lines(cell, width, _CELL, f'{row_path}[{j}]')
                        for j, cell in enumerate(cells))
        count = max(map(len, wrapped))
        offset = 0
        while offset < count:
            room = int((flow.room - height - row_padding) // TABLE_LINE_HEIGHT)
            keep_whole = offset == 0 and room < count <= fresh_lines
            if room <= 0 or keep_whole:
                if rows:
                    flush()
                    rows.clear()
                    heights[:] = [header_height]
                    height = header_height
                flow.next_page()
                continue
            take = min(count - offset, room)
            fragment = [cell[offset:offset + take] for cell in wrapped]
            if offset and not fragment[0] and cells[0].strip() and len(wrapped[0]) <= room:
                label = _lines(f'↳ {cells[0]}', width, _CELL, f'{row_path}[0]')
                fragment[0] = label if len(label) <= room else wrapped[0]
            rows.append(tuple('\n'.join(cell) for cell in fragment))
            fragment_height = _table_height(max(map(len, fragment)))
            heights.append(fragment_height)
            height += fragment_height
            offset += take
    flush()
    return flow.finish()


def _divider(data, title, notes, path):
    closing = data['type'] == 'closing'
    x = 80 if closing else 206
    width = SLIDE_WIDTH - x - 60
    backdrop = [_BG, Rect(x, 151, 80, 5, _ACCENT)]
    if not closing:
        number = _string(data['number'], f'{path}.number', nonempty=True)
        number_style = _Type(54, 70, _ACCENT, True)
        digits = _lines(number, 138, number_style, f'{path}.number')
        if len(digits) != 1:
            raise ValueError(f'{path}.number must be a short section identifier')
        backdrop.extend((Rect(0, 0, 172, SLIDE_HEIGHT, _PALE),
                         _textbox(28, 181, 138, digits, number_style)))
    flow = _Flow(backdrop, 181, notes)
    flow.text(_lines(title, width, _COVER_TITLE, path), _COVER_TITLE, x=x, width=width)
    subtitle = _string(data.get('subtitle', ''), f'{path}.subtitle')
    if subtitle:
        flow.text(_lines(subtitle, width, _COVER_SUBTITLE, path), _COVER_SUBTITLE, x=x, width=width)
    return flow.finish()


def _numbered(data, title, notes, path):
    items = _strings(data['items'], f'{path}.items', nonempty=True)
    summary = data['type'] == 'summary'
    style = _Type(22, 32, _INK, not summary)
    number = _Type(20, 32, _ACCENT, True)
    flow = _body(title, notes, path, 52)
    width = _WIDTH - 100
    for index, item in enumerate(items, 1):
        lines = _lines(item, width, style, f'{path}.items[{index - 1}]')
        while lines:
            take = int((flow.room - 20) // style.leading)
            if take < 1 or (take < len(lines) and len(lines) * style.leading + 20 <= _BOTTOM - flow.body_top):
                flow.next_page()
                continue
            height = min(take, len(lines)) * style.leading + 20
            if summary:
                flow.elements.extend((Rect(_LEFT, flow.y, _WIDTH, height, _LIGHT),
                                      Rect(_LEFT, flow.y, 4, height, _ACCENT)))
            else:
                flow.elements.append(Rect(_LEFT, flow.y + height - 1, _WIDTH, 1, 'D9DDE2'))
            flow.elements.append(_textbox(_LEFT + 16, flow.y + 10, 62, (f'{index:02}',), number))
            flow.elements.append(_textbox(_LEFT + 82, flow.y + 10, width, lines[:take], style))
            flow.y += height + 10
            lines = lines[take:]
    return flow.finish()


def _figure(data, title, notes, path, directory):
    source = Path(_string(data['image'], f'{path}.image', nonempty=True))
    if source.drive.startswith('\\\\') or '://' in data['image']:
        raise ValueError(f'{path}.image must be a local file')
    source = directory / source
    with Image.open(source) as image:
        if image.format not in ('PNG', 'JPEG', 'BMP', 'GIF', 'TIFF'):
            raise ValueError(f'{path}.image must be a PowerPoint-compatible raster such as PNG or JPEG')
        iw, ih = image.size
    position = data.get('position', 'left')
    if position not in ('left', 'top'):
        raise ValueError(f'{path}.position must be left or top')
    top = position == 'top'
    style = _Type(18, 26, _INK)
    flow = _body(title, notes, path, 260)
    box_w = _WIDTH if top else 514
    text_x = _LEFT + (24 if top else box_w + 48)
    width = _LEFT + _WIDTH - text_x
    items = _strings(data['items'], f'{path}.items', nonempty=True)
    captions = [_lines(item, width, style, path) for item in items]
    gap = 10
    box_h = flow.room
    if top:
        # Give short captions exactly their space. Keep at least half the body for the figure.
        required = sum(len(lines) * style.leading + gap for lines in captions) - gap
        box_h = max(flow.room / 2, flow.room - 16 - required)
    scale = min(box_w / iw, box_h / ih)
    w, h = iw * scale, ih * scale
    picture = Picture(_LEFT + (box_w - w) / 2, flow.y + (box_h - h) / 2, w, h, source)
    start = flow.y + (box_h + 16 if top else 0)
    flow.elements.append(picture)
    flow.y = start
    for lines in captions:
        while lines:
            take = int(flow.room // style.leading)
            if take < 1 or (take < len(lines) and len(lines) * style.leading <= _BOTTOM - start):
                flow.next_page()
                flow.elements.append(picture)
                flow.y = start
                continue
            flow.text(lines[:take], style, x=text_x, width=width, bullet=True, gap=gap)
            lines = lines[take:]
    return flow.finish()


# Layout planners with their required and optional fields beyond the common fields.
_LAYOUTS = {
    'cover': (_cover, (), ('subtitle',)),
    'section': (_divider, ('number',), ('subtitle',)),
    'closing': (_divider, (), ('subtitle',)),
    'agenda': (_numbered, ('items',), ()),
    'summary': (_numbered, ('items',), ()),
    'figure': (_figure, ('image', 'items'), ('position',)),
    'points': (_points, ('items',), ()),
    'metric': (_metric, ('value',), ('summary',)),
    'trend': (_trend, ('categories', 'series'), ('summary',)),
    'comparison': (_comparison, ('columns', 'rows'), ()),
}


def plan_deck(document: object, directory: Path = Path('.'), *, expected_pages: int | None = None) -> tuple[Page, ...]:
    """Validate a content document and paginate its slides to native geometry in points."""
    from ocr_code import LAYOUTS as code
    from ocr_diagrams import LAYOUTS as diagrams
    from ocr_panels import LAYOUTS as panels

    layouts = _LAYOUTS | code | diagrams | panels
    root = _object(document, 'document')
    _fields(root, 'document', ('slides',), ('theme',))
    theme = _string(root.get('theme', 'red'), 'theme')
    if theme not in THEMES:
        raise ValueError(f'theme must be one of: {", ".join(THEMES)}')
    result: list[Page] = []
    splits = []
    for i, raw in enumerate(_array(root['slides'], 'slides')):
        path = f'slides[{i}]'
        slide = _object(raw, path)
        kind = _string(slide.get('type'), f'{path}.type')
        if kind not in layouts:
            raise ValueError(f'{path}.type must be one of: {", ".join(layouts)}')
        layout, required, optional = layouts[kind]
        _fields(slide, path, ('type', 'title', *required), ('notes', *optional))
        title = _string(slide['title'], f'{path}.title', nonempty=True)
        notes = _string(slide.get('notes', ''), f'{path}.notes')
        pages = (layout(slide, title, notes, path, directory) if kind == 'figure'
                 else layout(slide, title, notes, path))
        if expected_pages is not None and len(pages) > 1:
            splits.append(f'{path} ({kind}) → {len(pages)} pages')
        result.extend(Page(page.elements, page.notes, theme) for page in pages)
    if expected_pages is not None and len(result) != expected_pages:
        detail = 'reflow ' + ', '.join(splits) if splits else 'adjust the slide list'
        raise ValueError(f'expected {expected_pages} pages, planned {len(result)}; {detail} without dropping content')
    return tuple(result)
