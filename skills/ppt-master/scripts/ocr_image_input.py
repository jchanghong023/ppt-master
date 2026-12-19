#!/usr/bin/env python3
"""PPT Master - Local OCR input

Read local images through the installed jchocr CLI without substituting
another engine. Results are source text, not slide-layout instructions.

Usage:
    python3 scripts/ocr_image_input.py <image> [<image> ...]

Examples:
    python3 scripts/ocr_image_input.py notes.png figures/chart.jpg

Dependencies:
    jchocr on PATH (standard library Python only).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from console_encoding import configure_utf8_stdio


class OcrInputError(ValueError):
    """An image could not be used as OCR input."""


def recognize_images(paths: list[Path]) -> list[dict[str, str]]:
    """Return UTF-8 source text in input order; raise on any failed scan."""
    executable = shutil.which('jchocr')
    if executable is None:
        raise OcrInputError('jchocr was not found on PATH. Install it to use OCR on this computer.')

    images = [path.resolve() for path in paths]
    for image in images:
        if not image.is_file():
            raise OcrInputError(f'Image is not a local file: {image}')

    results = []
    for image in images:
        try:
            process = subprocess.run(
                [executable, str(image), '--json'],
                capture_output=True, check=False,
            )
        except OSError as exc:
            raise OcrInputError(f'Could not start jchocr: {exc}') from exc
        if process.returncode != 0:
            stderr = process.stderr.decode('utf-8', errors='replace').strip()
            raise OcrInputError(f'jchocr failed for {image} (exit {process.returncode}): {stderr}')
        try:
            result = json.loads(process.stdout.decode('utf-8-sig'))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise OcrInputError(f'jchocr returned invalid UTF-8 JSON for {image}.') from exc
        if not isinstance(result, dict) or result.get('ok') is not True or not isinstance(result.get('text'), str):
            raise OcrInputError(f'jchocr returned no text field for {image}.')
        results.append({'image': str(image), 'text': result['text']})
    return results


def main(argv: list[str] | None = None) -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description='Read local images using jchocr; output JSON source text.')
    parser.add_argument('images', nargs='+', type=Path, metavar='image')
    args = parser.parse_args(argv)
    try:
        results = recognize_images(args.images)
    except OcrInputError as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    print(json.dumps(results, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
