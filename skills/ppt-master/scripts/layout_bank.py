#!/usr/bin/env python3
"""PPT Master - Native Layout Bank

Learn content-free composition studies from local reference decks.

Usage:
    python3 scripts/layout_bank.py learn input.pptx [--name my-deck] [--overwrite]
    python3 scripts/layout_bank.py learn decks_dir/ [--overwrite]

Examples:
    python3 scripts/layout_bank.py learn reference.pptx --name editorial
    python3 scripts/layout_bank.py learn templates/local/compositions/ --overwrite

Dependencies:
    lxml, Pillow, and the local PPT Master scripts.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zlib
from collections import Counter
from pathlib import Path
from zipfile import BadZipFile

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from attribution_guard import require_skill_integrity  # noqa: E402
from console_encoding import configure_utf8_stdio  # noqa: E402

_BANK_ERRORS = (ValueError, TypeError, KeyError, RuntimeError, ArithmeticError, OSError, BadZipFile, SyntaxError,
                zlib.error, EOFError)


def _safe_study_stem(raw: str) -> str:
    stem = raw.strip()
    if stem.endswith(".regions.json"):
        stem = stem[: -len(".regions.json")]
    if not stem or Path(stem).name != stem or ".." in stem or re.search(r'[\\/:*?"<>|]', stem):
        raise ValueError(f"Choose a plain study name without path separators: {raw!r}")
    return stem


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[2])
    commands = parser.add_subparsers(dest="command", required=True)
    tool = commands.add_parser("learn")
    tool.add_argument("source", type=Path)
    tool.add_argument("--name", help="Study catalog id under templates/local/compositions/")
    tool.add_argument("-o", "--output", type=Path, help="Explicit output .regions.json path")
    tool.add_argument("--labels", type=Path,
                      help="Optional partial page-to-job overrides (set a page to null to skip)")
    tool.add_argument("--include-hidden", action="store_true", help="Include hidden slides")
    tool.add_argument("--overwrite", action="store_true", help="Replace an existing study catalog")
    return parser


def _learn(args: argparse.Namespace) -> int:
    from composition_recall import _STUDIES
    from pptx_ooxml.layout_bank import write_learned_catalog

    batch = args.source.is_dir()
    if batch and (args.output or args.name is not None or args.labels):
        raise ValueError("Directory learning does not accept --name, -o/--output, or --labels")
    if args.output and args.name is not None:
        raise ValueError("Pass either --name or -o/--output, not both")
    if not batch and args.source.suffix.lower() != ".pptx":
        raise ValueError("Supply a .pptx file or a directory of presentations")
    decks = sorted(
        path for path in args.source.iterdir()
        if path.is_file() and path.suffix.lower() == ".pptx" and not path.name.startswith(("~$", "."))
    ) if batch else [args.source]
    if not decks:
        raise ValueError(f"No .pptx files found in {args.source}")
    labels = json.loads(args.labels.read_text(encoding="utf-8-sig")) if args.labels else {}
    if not isinstance(labels, dict):
        raise ValueError("Supply a labels object keyed by page number")

    learned, skipped = [], []
    targets = {}
    for deck in decks:
        try:
            if args.output:
                targets[deck] = args.output
            else:
                stem = _safe_study_stem(args.name if args.name is not None else deck.stem)
                targets[deck] = _STUDIES / f"{stem}.regions.json"
        except ValueError as exc:
            if not batch:
                raise
            skipped.append({"source": deck.name, "reason": str(exc)})
    counts = Counter(path.name.casefold() for path in targets.values())
    for deck, target in targets.items():
        record = {"source": deck.name} if batch else {}
        skipped_pages = []
        try:
            if counts[target.name.casefold()] > 1:
                raise ValueError(f"conflicting stem: {target.name}")
            catalog = write_learned_catalog(
                deck, target, labels=labels, labels_path=args.labels, include_hidden=args.include_hidden,
                overwrite=args.overwrite, skipped=skipped_pages,
            )
        except _BANK_ERRORS as exc:
            if not batch:
                raise
            record["reason"] = str(exc)
            skipped.append(record)
        else:
            jobs = dict(sorted(Counter(row["job"] for row in catalog).items()))
            record.update(pages=len(catalog), jobs=jobs, output=str(target.resolve()))
            learned.append(record)
        if skipped_pages:
            record["skipped_pages"] = skipped_pages
    print(json.dumps({"learned": learned, "skipped": skipped} if batch else learned[0], ensure_ascii=False))
    return 0 if learned else 1


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    require_skill_integrity()
    try:
        return _learn(args)
    except _BANK_ERRORS as exc:
        print(f"Layout bank failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    configure_utf8_stdio()
    raise SystemExit(main())
