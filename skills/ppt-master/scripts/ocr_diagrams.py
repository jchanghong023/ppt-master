#!/usr/bin/env python3
"""PPT Master - OCR Diagrams

Plan editable process flows, milestone timelines and one-level hierarchies.

Usage:
    Import LAYOUTS from the OCR deck planner.

Examples:
    planner, required, optional = LAYOUTS['architecture']

Dependencies:
    The bundled ocr_deck_layout module.
"""

from dataclasses import replace

from ocr_deck_layout import (
    Connector,
    Rect,
    _INK,
    _LEFT,
    _NAVY,
    _PALE,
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

_WHITE = 'FFFFFF'
_LABEL = _Type(17, 23, _NAVY, True)
_DETAIL = _Type(15, 21, _INK)
_ROOT = _Type(21, 28, _WHITE, True)
_STEP = _Type(15, 20, _WHITE, True)
_PAD = 12
_BRANCH_HEIGHT = 56


def _items(data, path):
    for index, raw in enumerate(_array(data['items'], f'{path}.items')):
        key = f'{path}.items[{index}]'
        item = _object(raw, key)
        _fields(item, key, ('label',), ('text',))
        label = _string(item['label'], f'{key}.label', nonempty=True)
        text = _string(item.get('text', ''), f'{key}.text')
        yield key, label, text


def _center(x, y, width, lines, style):
    return replace(_textbox(x, y, width, lines, style), align='center')


def _row_diagram(data, title, notes, path):
    """Balance nodes across pages, retaining the parent or continuing the step numbers."""
    hierarchy = data['type'] == 'architecture'
    center = _LEFT + _WIDTH / 2
    root_width = _WIDTH * 0.64
    if hierarchy:
        root = _string(data['root'], f'{path}.root', nonempty=True)
        root_lines = _lines(root, root_width - 2 * _PAD, _ROOT, f'{path}.root')
        root_height = len(root_lines) * _ROOT.leading + 2 * _PAD
        above = root_height + _BRANCH_HEIGHT
    else:
        above = _STEP.leading + 16

    items = list(_items(data, path))
    flow = _body(title, notes, path, min_body=220)
    if hierarchy and above + _LABEL.leading + 2 * _PAD > flow.room:
        raise ValueError(f'{path}.root leaves no room for children; shorten the root label')
    gap = 18 if hierarchy else 34
    pages = (len(items) + 4) // 5
    start = 0
    for remaining in range(pages, 0, -1):
        if start:
            flow.next_page()
        count = (len(items) - start + remaining - 1) // remaining
        width = min(420, (_WIDTH + gap) / count - gap)
        pitch = width + gap
        left = center - (pitch * count - gap) / 2
        inset_width = width - 2 * _PAD
        nodes = []
        for i in range(start, start + count):
            key, label, text = items[i]
            labels = _lines(label, inset_width, _LABEL, f'{key}.label')
            details = _lines(text, inset_width, _DETAIL, f'{key}.text') if text.strip() else ()
            nodes.append((labels, details))

        header = max(len(labels) for labels, _ in nodes) * _LABEL.leading + 2 * _PAD
        lines = max(len(details) for _, details in nodes)
        detail_height = lines * _DETAIL.leading + 2 * _PAD if lines else 0
        height = above + header + detail_height
        if height > flow.room:
            raise ValueError(
                f'{path}.items[{start}:{start + count}] cannot fit the diagram; '
                'shorten node labels and text or split these nodes across slides'
            )
        top = flow.y + (flow.room - height) / 2
        y = top + above
        elements = flow.elements
        if hierarchy:
            root_x = center - root_width / 2
            elements.append(Rect(root_x, top, root_width, root_height, _NAVY))
            elements.append(_center(root_x + _PAD, top + _PAD, root_width - 2 * _PAD,
                                    root_lines, _ROOT))
            branch_y = y - _BRANCH_HEIGHT / 2
            elements.append(Connector(center, top + root_height, 0, _BRANCH_HEIGHT / 2, _ACCENT))
            if count > 1:
                elements.append(Connector(left + width / 2, branch_y, pitch * (count - 1), 0, _ACCENT))

        for i, (labels, details) in enumerate(nodes):
            x = left + i * pitch
            if hierarchy:
                elements.append(Connector(x + width / 2, branch_y, 0, _BRANCH_HEIGHT / 2, _ACCENT))
            else:
                elements.append(Rect(x, top, width, above, _ACCENT))
                elements.append(_center(x, top + 8, width, (f'{start + i + 1:02d}',), _STEP))
                if i:
                    elements.append(Connector(x - gap + 3, y + header / 2, gap - 6, 0,
                                              _ACCENT, arrow=True))
            elements.append(Rect(x, y, width, header, _PALE))
            label_y = y + (header - len(labels) * _LABEL.leading) / 2
            elements.append(_center(x + _PAD, label_y, inset_width, labels, _LABEL))
            if details:
                elements.append(Rect(x, y + header, width, detail_height, _WHITE))
                elements.append(_textbox(x + _PAD, y + header + _PAD, inset_width, details, _DETAIL))
        start += count
    return flow.finish()


def _timeline(data, title, notes, path):
    """Keep each milestone whole and attach its label and detail to a shared vertical axis."""
    flow = _body(title, notes, path, min_body=160)
    items = list(_items(data, path))
    paired = any(text.strip() for _, _, text in items)
    axis = _LEFT + (224 if paired else 16)
    right = axis + 24
    width = _LEFT + _WIDTH - right
    label_width = axis - _LEFT - 24 if paired else width
    rows = []
    used = 0

    def draw():
        gap = min(32, (flow.room - used) / max(1, len(rows) - 1))
        y = flow.y + (flow.room - used - gap * (len(rows) - 1)) / 2
        previous = None
        for labels, details, height in rows:
            mid = y + height / 2
            if previous is not None:
                flow.elements.append(Connector(axis, previous + 6, 0, mid - previous - 12, _ACCENT))
            flow.elements.append(Rect(axis - 6, mid - 6, 12, 12, _ACCENT))
            label_y = mid - len(labels) * _LABEL.leading / 2
            if paired:
                box = _textbox(_LEFT, label_y, label_width, labels, _LABEL)
                flow.elements.append(replace(box, align='right'))
            else:
                flow.elements.append(_textbox(right, label_y, width, labels, _LABEL))
            if details:
                flow.elements.append(Rect(right, y, width, height, _WHITE))
                text_y = mid - len(details) * _DETAIL.leading / 2
                flow.elements.append(_textbox(right + _PAD, text_y, width - 2 * _PAD, details, _DETAIL))
            previous = mid
            y += height + gap

    for key, label, text in items:
        labels = _lines(label, label_width, _LABEL, f'{key}.label')
        details = _lines(text, width - 2 * _PAD, _DETAIL, f'{key}.text') if text.strip() else ()
        height = max(len(labels) * _LABEL.leading, len(details) * _DETAIL.leading) + 16
        if rows and used + 8 * len(rows) + height > flow.room:
            draw()
            flow.next_page()
            rows.clear()
            used = 0
        if height > flow.room:
            raise ValueError(f'{key} cannot fit one milestone; shorten its label or text')
        rows.append((labels, details, height))
        used += height
    draw()
    return flow.finish()


LAYOUTS = {
    'flow': (_row_diagram, ('items',), ()),
    'timeline': (_timeline, ('items',), ()),
    'architecture': (_row_diagram, ('root', 'items'), ()),
}
