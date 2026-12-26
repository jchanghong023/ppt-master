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

from svg_to_pptx.drawingml.utils import split_project_text_clusters
from text_measure import measure_text, wrap_text

SLIDE_WIDTH = 960.0
SLIDE_HEIGHT = 540.0
FONT_FAMILY = 'Microsoft YaHei'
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
_LIGHT = 'F7F9FC'
_NAVY = '14243B'
_INK = '243A53'
_TEAL = '007F79'
_PALE = 'DBEDEB'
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


Element = TextBox | Rect | Trend | Table


@dataclass(frozen=True, slots=True)
class Page:
    elements: tuple[Element, ...]
    notes: str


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
_VALUE = _Type(72, 84, _TEAL, True)
_CELL = _Type(TABLE_FONT_SIZE, TABLE_LINE_HEIGHT, _INK)
_HEADER = _Type(TABLE_FONT_SIZE, TABLE_LINE_HEIGHT, _NAVY, True)
_TICK = _Type(CHART_FONT_SIZE, 18, _INK)
_BG = Rect(0, 0, SLIDE_WIDTH, SLIDE_HEIGHT, _LIGHT)
_BODY_DECOR = (_BG, Rect(_LEFT, 34, 46, 4, _TEAL))
_COVER_DECOR = (
    _BG,
    Rect(824, 0, 136, SLIDE_HEIGHT, _NAVY),
    Rect(824, 380, 136, 160, _PALE),
    Rect(60, 91, 76, 6, _TEAL),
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
                self.elements.append(Rect(x - 19, self.y + 12, 6, 6, _TEAL))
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


# Layout planners with their required and optional fields beyond the common fields.
_LAYOUTS = {
    'cover': (_cover, (), ('subtitle',)),
    'points': (_points, ('items',), ()),
    'metric': (_metric, ('value',), ('summary',)),
    'trend': (_trend, ('categories', 'series'), ('summary',)),
    'comparison': (_comparison, ('columns', 'rows'), ()),
}


def plan_deck(document: object) -> tuple[Page, ...]:
    """Validate a content document and paginate its slides to native geometry in points."""
    root = _object(document, 'document')
    _fields(root, 'document', ('slides',))
    result: list[Page] = []
    for i, raw in enumerate(_array(root['slides'], 'slides')):
        path = f'slides[{i}]'
        slide = _object(raw, path)
        kind = _string(slide.get('type'), f'{path}.type')
        if kind not in _LAYOUTS:
            raise ValueError(f'{path}.type must be one of: {", ".join(_LAYOUTS)}')
        layout, required, optional = _LAYOUTS[kind]
        _fields(slide, path, ('type', 'title', *required), ('notes', *optional))
        title = _string(slide['title'], f'{path}.title', nonempty=True)
        notes = _string(slide.get('notes', ''), f'{path}.notes')
        result.extend(layout(slide, title, notes, path))
    return tuple(result)
