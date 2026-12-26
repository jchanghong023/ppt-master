#!/usr/bin/env python3
"""PPT Master - OCR Panel Layouts

Plan measured, editable panels for the explicit OCR profile.
See workflows/profiles/ocr-generate.md for the content contract.

Usage:
    from ocr_panels import LAYOUTS

Examples:
    planner, required, optional = LAYOUTS['dual']

Dependencies:
    ocr_deck_layout
"""

from ocr_deck_layout import (
    Rect,
    _BOTTOM,
    _INK,
    _LEFT,
    _LIGHT,
    _NAVY,
    _PALE,
    _ACCENT,
    _WIDTH,
    _Type,
    _array,
    _body,
    _fields,
    _lines,
    _object,
    _string,
    _textbox,
)

_WHITE = 'FFFFFF'
_GUTTER = 16
_PAD = 18
_LABEL = _Type(19, 25, _NAVY, True)
_TEXT = _Type(17, 23, _INK)
_STAT = _Type(36, 45, _ACCENT, True)
_CAPTION = _Type(16, 22, _INK)
_BAND = _Type(21, 28, _WHITE, True)
_DETAIL = _Type(19, 27, _INK)


def _items(data, path):
    kind = data['type']
    items = _array(data['items'], f'{path}.items')
    count = {'dual': 2, 'before_after': 2, 'issue': 3}.get(kind)
    if count and len(items) != count:
        raise ValueError(f'{path}.items must contain exactly {count} entries for {kind}')
    if len(items) < 2:
        raise ValueError(f'{path}.items must contain at least 2 entries for {kind}')
    field = 'value' if kind == 'metrics' else 'text'
    for i, raw in enumerate(items):
        item_path = f'{path}.items[{i}]'
        item = _object(raw, item_path)
        _fields(item, item_path, ('label', field))
        _string(item['label'], f'{item_path}.label', nonempty=True)
        _string(item[field], f'{item_path}.{field}', nonempty=True)
    return items


def _grid(data, title, notes, path):
    """Keep every row intact, with aligned labels and a shared text baseline."""
    items = _items(data, path)
    metrics = data['type'] == 'metrics'
    label_style, detail_style = (_CAPTION, _STAT) if metrics else (_LABEL, _TEXT)
    field = 'value' if metrics else 'text'
    flow = _body(title, notes, path, 136)
    start = 0
    while start < len(items):
        remaining = len(items) - start
        # Leave a pair rather than a single orphan in the final row.
        columns = 2 if remaining in (2, 4) else 3
        width = (_WIDTH - (columns - 1) * _GUTTER) / columns
        inner = width - 2 * _PAD
        row = []
        for i in range(start, start + columns):
            item_path = f'{path}.items[{i}]'
            label = _lines(items[i]['label'], inner, label_style, f'{item_path}.label')
            detail = _lines(items[i][field], inner, detail_style, f'{item_path}.{field}')
            if metrics and len(detail) != 1:
                raise ValueError(f'{item_path}.value must fit on one line; move units to the label '
                                 'or use a single metric slide')
            row.append((label, detail))
        label_h = max(len(label) for label, _ in row) * label_style.leading
        detail_h = max(len(detail) for _, detail in row) * detail_style.leading
        content_h = label_h + 10 + detail_h
        height = max(136, content_h + 2 * _PAD + 4)
        if height > _BOTTOM - flow.body_top:
            raise ValueError(f'{path}.items[{start}:{start + columns}] cannot fit in a row; '
                             'shorten the labels or split the content across slides')
        if height > flow.room:
            flow.next_page()
        for col, (label, detail) in enumerate(row):
            x = _LEFT + col * (width + _GUTTER)
            y = flow.y + (height - content_h) / 2
            if metrics:
                flow.elements.extend((
                    Rect(x, flow.y, width, height, _PALE),
                    _textbox(x + _PAD, y, inner, detail, detail_style),
                    _textbox(x + _PAD, y + detail_h + 10, inner, label, label_style),
                ))
            else:
                flow.elements.extend((
                    Rect(x, flow.y, width, height, _WHITE),
                    Rect(x, flow.y, width, 4, _ACCENT),
                    _textbox(x + _PAD, y + 2, inner, label, label_style),
                    _textbox(x + _PAD, y + 2 + label_h + 10, inner, detail, detail_style),
                ))
        flow.y += height + _GUTTER
        start += columns
    return flow.finish()


def _dual(data, title, notes, path):
    items = _items(data, path)
    width = (_WIDTH - _GUTTER) / 2
    inner = width - 2 * _PAD
    columns = []
    for i, item in enumerate(items):
        item_path = f'{path}.items[{i}]'
        label = _lines(item['label'], inner, _BAND, f'{item_path}.label')
        text = _lines(item['text'], inner, _DETAIL, f'{item_path}.text')
        columns.append((label, text))
    band_h = max(len(label) for label, _ in columns) * _BAND.leading + 24
    text_h = max(len(text) for _, text in columns) * _DETAIL.leading
    height = max(210, band_h + text_h + 2 * _PAD)
    flow = _body(title, notes, path, 210)
    if height > flow.room:
        raise ValueError(f'{path}.items cannot fit side by side; shorten the title or split '
                         'the paired content across dual slides')
    for i, (label, text) in enumerate(columns):
        x = _LEFT + i * (width + _GUTTER)
        label_y = flow.y + (band_h - len(label) * _BAND.leading) / 2
        flow.elements.extend((
            Rect(x, flow.y, width, band_h, _NAVY if i == 0 else _ACCENT),
            Rect(x, flow.y + band_h, width, height - band_h, _WHITE),
            _textbox(x + _PAD, label_y, inner, label, _BAND),
            _textbox(x + _PAD, flow.y + band_h + _PAD, inner, text, _DETAIL),
        ))
    return flow.finish()


def _stack(data, title, notes, path):
    """Keep the diagnosis or change together; emphasize the outcome row."""
    items = _items(data, path)
    issue = data['type'] == 'issue'
    label_w = 176 if issue else 212
    label_style, text_style = (_LABEL, _TEXT) if issue else (_BAND, _DETAIL)
    text_w = _WIDTH - label_w - 2 * _PAD
    rows = []
    for i, item in enumerate(items):
        item_path = f'{path}.items[{i}]'
        label = _lines(item['label'], label_w - 2 * _PAD, label_style, f'{item_path}.label')
        text = _lines(item['text'], text_w, text_style, f'{item_path}.text')
        height = max(len(label) * label_style.leading, len(text) * text_style.leading) + 28
        rows.append((label, text, height))
    flow = _body(title, notes, path, 240)
    needed = sum(height for _, _, height in rows) + (len(rows) - 1) * _GUTTER
    if needed > flow.room:
        raise ValueError(f'{path}.items cannot fit together; shorten the title or move '
                         'supporting details to a separate slide')
    extra = max(0, min(flow.room, 310) - needed) / len(rows)
    for i, (label, text, height) in enumerate(rows):
        height += extra
        last = i == len(rows) - 1
        if issue:
            flow.elements.extend((
                Rect(_LEFT, flow.y, _WIDTH, height, _PALE if last else _WHITE),
                Rect(_LEFT, flow.y, 5, height, _ACCENT if last else _INK),
                Rect(_LEFT + label_w, flow.y + 12, 2, height - 24, _ACCENT if last else _LIGHT),
            ))
        else:
            flow.elements.extend((
                Rect(_LEFT, flow.y, label_w, height, _ACCENT if last else _NAVY),
                Rect(_LEFT + label_w, flow.y, _WIDTH - label_w, height, _PALE if last else _WHITE),
            ))
        label_y = flow.y + (height - len(label) * label_style.leading) / 2
        text_y = flow.y + (height - len(text) * text_style.leading) / 2
        flow.elements.append(_textbox(_LEFT + _PAD, label_y, label_w - 2 * _PAD, label, label_style))
        flow.elements.append(_textbox(_LEFT + label_w + _PAD, text_y, text_w, text, text_style))
        flow.y += height + _GUTTER
    return flow.finish()


LAYOUTS = {
    'cards': (_grid, ('items',), ()),
    'dual': (_dual, ('items',), ()),
    'metrics': (_grid, ('items',), ()),
    'issue': (_stack, ('items',), ()),
    'before_after': (_stack, ('items',), ()),
}
