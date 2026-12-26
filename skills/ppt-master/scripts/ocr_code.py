#!/usr/bin/env python3
"""PPT Master - OCR Code Slides

Plan editable source listings and command references; color native text runs.

Usage:
    Import LAYOUTS in the OCR planner and highlight in the exporter.

Examples:
    list(highlight('set chains 8', 'tcl'))

Dependencies:
    Bundled OCR layout and text measurement helpers.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from functools import lru_cache
from itertools import islice

from ocr_deck_layout import (
    CODE_FONT,
    CodeBox,
    Rect,
    _BOTTOM,
    _BREAK_RE,
    _INK,
    _LEFT,
    _NAVY,
    _PALE,
    _PT_TO_PX,
    _ACCENT,
    _Type,
    _WIDTH,
    _array,
    _body,
    _fields,
    _lines,
    _object,
    _string,
    _textbox,
)
from svg_to_pptx.drawingml.utils import split_project_text_clusters
from text_measure import measure_text

_SIZE = 17
_LEADING = 23
_PAD_X = 18
_PAD_Y = 12
_CODE_WIDTH = _WIDTH - 2 * _PAD_X
_LABEL = _Type(16, 22, _NAVY, True)
_DESCRIPTION = _Type(16, 22, _INK)
_LABEL_WIDTH = 246
_ROW_PAD = 8

# Match quoted strings before scanning their contents for comments or options.
_STRING = r'"(?:[^"\\]|\\.)*"'
_LITERAL = r'(?P<literal>\$\{[^}]*\}|\$[\w:]+|\b\d+(?:\.\d+)?\b)'
_COMMAND = r'(?P<key>(?:^|(?<=[;|\[]))[ \t]*[\w:./-]+|(?<!\S)--?[a-zA-Z_][\w-]*)'
_VERILOG = (
    r'(?P<key>\b(?:module|endmodule|input|output|inout|wire|reg|logic|assign|always|always_ff|'
    r'always_comb|initial|begin|end|if|else|case|endcase|default|posedge|negedge|or|parameter|'
    r'localparam|generate|endgenerate|for|function|endfunction|task|endtask)\b|`\w+)'
)
_TOKENS = {
    'tcl': re.compile(rf'(?P<comment>(?<!\S)#.*)|{_STRING}|{_COMMAND}|{_LITERAL}'),
    'shell': re.compile(rf"(?P<comment>(?<!\S)#.*)|{_STRING}|'[^']*'|{_COMMAND}|{_LITERAL}"),
    'verilog': re.compile(
        rf"(?P<comment>//.*|/\*.*?(?:\*/|$))|{_STRING}|{_VERILOG}|\d*'[sS]?[bBoOdDhH][\w?]+|{_LITERAL}"
    ),
}


def highlight(line: str, language: str) -> Iterator[tuple[str, str]]:
    """Yield native text runs without stripping or escaping source characters."""
    start = 0
    for match in _TOKENS[language].finditer(line):
        if start < match.start():
            yield line[start:match.start()], _INK
        color = _ACCENT if match.lastgroup in ('key', 'comment') else _NAVY
        yield match.group(), color
        start = match.end()
    if start < len(line):
        yield line[start:], _INK


@lru_cache(maxsize=512)
def _advance(cluster):
    return measure_text(
        cluster, family=CODE_FONT, size=_SIZE * _PT_TO_PX, include_headroom=False,
    ) / _PT_TO_PX


def _code_lines(source):
    """Wrap fixed-pitch text without prose whitespace normalization or split graphemes."""
    for line in _BREAK_RE.split(source):
        line = line.expandtabs(4)
        if not line:
            yield ''
            continue
        clusters = split_project_text_clusters(line)
        start = 0
        while start < len(clusters):
            width = 0
            boundary = None
            end = start
            while end < len(clusters):
                width += _advance(clusters[end])
                # Leave a cell for font substitution and rounded glyph advances.
                if width > _CODE_WIDTH - _SIZE:
                    break
                end += 1
                if width >= _CODE_WIDTH / 2 and clusters[end - 1].isspace():
                    boundary = end
            if end == start:
                raise ValueError('code contains a character too wide for the slide; replace it')
            if end < len(clusters) and boundary is not None:
                end = boundary
            yield ''.join(clusters[start:end])
            start = end


def _parameters(flow, items, path):
    text_width = _WIDTH - _LABEL_WIDTH - 2 * _PAD_X
    for index, item in enumerate(_array(items, path)):
        key = f'{path}[{index}]'
        _fields(_object(item, key), key, ('label', 'text'))
        label = _string(item['label'], f'{key}.label', nonempty=True)
        text = _string(item['text'], f'{key}.text', nonempty=True)
        labels = _lines(label, _LABEL_WIDTH - 2 * _PAD_X, _LABEL, f'{key}.label')
        lines = _lines(text, text_width, _DESCRIPTION, f'{key}.text')
        capacity = int((_BOTTOM - flow.body_top - 2 * _ROW_PAD) // _DESCRIPTION.leading)
        if len(labels) > capacity:
            raise ValueError(f'{key}.label does not fit on a slide; shorten the parameter name')
        offset = 0
        while offset < len(lines):
            room = int((flow.room - 2 * _ROW_PAD) // _DESCRIPTION.leading)
            if room < len(labels) or (offset == 0 and room < len(lines) <= capacity):
                flow.next_page()
                continue
            fragment = lines[offset:offset + room]
            height = max(len(labels), len(fragment)) * _DESCRIPTION.leading + 2 * _ROW_PAD
            y = flow.y + _ROW_PAD
            flow.elements.extend((
                Rect(_LEFT, flow.y, _WIDTH, height, 'FFFFFF'),
                Rect(_LEFT, flow.y, _LABEL_WIDTH, height, _PALE),
                _textbox(_LEFT + _PAD_X, y, _LABEL_WIDTH - 2 * _PAD_X, labels, _LABEL),
                _textbox(_LEFT + _LABEL_WIDTH + _PAD_X, y, text_width, fragment, _DESCRIPTION),
            ))
            flow.y += height + 2
            offset += len(fragment)


def _listing(data, title, notes, path):
    source = _string(data['code'], f'{path}.code', nonempty=True)
    language = _string(data.get('language', 'tcl'), f'{path}.language')
    if language not in _TOKENS:
        raise ValueError(f'{path}.language must be one of: {", ".join(_TOKENS)}')
    flow = _body(title, notes, path, 2 * _PAD_Y + _LEADING)
    lines = _code_lines(source)
    for first in lines:
        if flow.room < 2 * _PAD_Y + _LEADING:
            flow.next_page()
        room = int((flow.room - 2 * _PAD_Y) // _LEADING)
        fragment = (first, *islice(lines, room - 1))
        height = len(fragment) * _LEADING + 2 * _PAD_Y
        flow.elements.extend((
            Rect(_LEFT, flow.y, _WIDTH, height, 'FFFFFF'),
            Rect(_LEFT, flow.y, 4, height, _ACCENT),
            CodeBox(_LEFT + _PAD_X, flow.y + _PAD_Y, _CODE_WIDTH, len(fragment) * _LEADING,
                    fragment, _SIZE, _LEADING, language),
        ))
        flow.y += height + 14
    if 'parameters' in data:
        _parameters(flow, data['parameters'], f'{path}.parameters')
    return flow.finish()


LAYOUTS = {
    'code': (_listing, ('code',), ('language',)),
    'command': (_listing, ('code', 'parameters'), ('language',)),
}
