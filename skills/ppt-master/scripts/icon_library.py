#!/usr/bin/env python3
"""PPT Master - Bundled SVG library

Read selected icons or their search metadata without extracting the library.
To rebuild after editing an unpacked snapshot:
    python3 scripts/icon_library.py <source_dir> <output.zip>

Example: python3 scripts/icon_library.py ./icons-src ./library.zip
Dependencies: Python standard library only.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from collections.abc import Iterable, Iterator
from functools import cache
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

LIBRARIES = ('tabler-outline', 'tabler-filled', 'phosphor-duotone', 'chunk-filled', 'simple-icons')
_ARCHIVE = Path(__file__).resolve().parents[1] / 'templates' / 'icons' / 'library.zip'
_TAGS = re.compile(r'tags:\s*\[([^\]]*)\]', re.IGNORECASE)
_CATEGORY = re.compile(r'category:\s*([A-Za-z0-9_-]+)', re.IGNORECASE)
_TITLE = re.compile(r'<title>([^<]+)</title>', re.IGNORECASE)


@cache
def bundled_icon_ids() -> frozenset[str]:
    """Validate diagram references using the directory alone, without reading SVGs."""
    with ZipFile(_ARCHIVE) as archive:
        return frozenset(name[:-4] for name in archive.namelist() if name.endswith('.svg'))


def read_icons(ids: Iterable[str], source: Path | None = None) -> Iterator[tuple[str, bytes | None]]:
    """Open once per batch. Never extract archive paths into a project."""
    if source is not None:
        for icon_id in ids:
            path = source / f'{icon_id}.svg'
            yield icon_id, path.read_bytes() if path.is_file() else None
        return
    with ZipFile(_ARCHIVE) as archive:
        for icon_id in ids:
            try:
                data = archive.read(f'{icon_id}.svg')
            except KeyError:
                data = None
            yield icon_id, data


def _metadata(path: Path) -> tuple[str, list[str], str]:
    with path.open('rb') as stream:
        header = stream.read(512).decode('utf-8', errors='ignore')
    category = _CATEGORY.search(header)
    tags = _TAGS.search(header)
    title = _TITLE.search(header)
    return (
        category[1].lower() if category else '',
        [s.strip().strip("\"'").lower() for s in tags[1].split(',') if s.strip()] if tags else [],
        html.unescape(title[1]).strip() if title else '',
    )


def _catalog(source: Path, library: str) -> dict[str, tuple[str, list[str], str]]:
    entries = {}
    for svg in sorted((source / library).glob('*.svg'), key=lambda path: path.name):
        # Filled Tabler icons inherit the corresponding outline's search terms.
        ref = source / 'tabler-outline' / svg.name if library == 'tabler-filled' else svg
        if library in ('tabler-outline', 'tabler-filled', 'simple-icons') and ref.is_file():
            entries[svg.stem] = _metadata(ref)
        else:
            entries[svg.stem] = ('', [], '')
    return entries


def search_catalogs(libraries: Iterable[str], source: Path | None = None) -> Iterator[tuple[str, dict]]:
    """Read only the selected libraries' search records, not the icon payloads."""
    if source is not None:
        for library in libraries:
            yield library, _catalog(source, library)
        return
    with ZipFile(_ARCHIVE) as archive:
        for library in libraries:
            yield library, json.loads(archive.read(f'{library}.json'))


def pack_icons(source: Path, output: Path) -> None:
    """Build a reproducible archive from all five original SVG directories."""
    with ZipFile(output, 'x') as archive:
        for library in LIBRARIES:
            entries = _catalog(source, library)
            if not entries:
                raise ValueError(f'Missing SVGs: supply the complete library under {source / library}')
            index = json.dumps(entries, ensure_ascii=False, separators=(',', ':'))
            archive.writestr(ZipInfo(f'{library}.json'), index, ZIP_DEFLATED, 9)
            for stem in entries:
                name = f'{library}/{stem}.svg'
                archive.writestr(ZipInfo(name), (source / name).read_bytes(), ZIP_DEFLATED, 9)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Pack SVG libraries and rebuild the search index.')
    parser.add_argument('source', type=Path, help='Folder containing the five library directories')
    parser.add_argument('output', type=Path, help='New ZIP path (must not exist)')
    args = parser.parse_args()
    pack_icons(args.source, args.output)
