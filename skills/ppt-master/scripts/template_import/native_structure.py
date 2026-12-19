#!/usr/bin/env python3
"""
PPT Master - Native PPTX Source Structure Contract

Build the source Master/Layout contract for a native PPTX round-trip workspace.

Usage:
    Imported by the PPTX to SVG converter.

Examples:
    build_native_structure(source_pptx, manifest)

Dependencies:
    None (only uses standard library)
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from pptx_workspace import NATIVE_STRUCTURE_PATH, SOURCE_PPTX_PATH


SCHEMA = "ppt-master.native-structure.v1"
SOURCE_TEMPLATE_NAME = SOURCE_PPTX_PATH.as_posix()
CONTRACT_NAME = NATIVE_STRUCTURE_PATH.as_posix()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_native_structure(
    source_pptx: Path,
    manifest: dict[str, Any],
) -> dict[str, Any]:
    """Build the portable source-package structure contract."""
    masters = manifest.get("masters", [])
    layouts = manifest.get("layouts", [])
    slides = manifest.get("slides", [])
    master_key_by_path = {
        master["path"]: f"master_{index:02d}"
        for index, master in enumerate(masters, start=1)
    }
    layout_key_by_path = {
        layout["path"]: f"layout_{index:02d}"
        for index, layout in enumerate(layouts, start=1)
    }
    complete_graph = (
        bool(masters and layouts)
        and all(
            layout.get("parentPath") in master_key_by_path
            for layout in layouts
        )
        and all(
            slide.get("layoutPath") in layout_key_by_path
            and slide.get("masterPath") in master_key_by_path
            for slide in slides
        )
    )
    master_contracts = []
    for master in masters:
        key = master_key_by_path[master["path"]]
        master_contracts.append({
            "key": key,
            "name": master.get("displayName") or master.get("name") or key,
            "packagePart": master["path"],
            "themePart": master.get("themePath"),
            "theme": master.get("theme") or {"colors": {}, "fonts": {}},
            "backgroundAsset": master.get("backgroundAsset"),
            "imageAssets": master.get("imageAssets", []),
            "shapeImageAssets": master.get("shapeImageAssets", []),
            "drawableShapeCount": master.get("drawableShapeCount", 0),
            "placeholders": master.get("placeholders", []),
            "layoutKeys": [
                layout_key_by_path[layout["path"]]
                for layout in layouts
                if layout.get("parentPath") == master["path"]
            ],
        })

    layout_contracts = []
    for layout in layouts:
        key = layout_key_by_path[layout["path"]]
        layout_contracts.append({
            "key": key,
            "name": layout.get("displayName") or layout.get("name") or key,
            "type": layout.get("layoutType"),
            "packagePart": layout["path"],
            "masterKey": master_key_by_path.get(layout.get("parentPath")),
            "showMasterShapes": layout.get("showMasterShapes", True),
            "backgroundAsset": layout.get("backgroundAsset"),
            "imageAssets": layout.get("imageAssets", []),
            "shapeImageAssets": layout.get("shapeImageAssets", []),
            "drawableShapeCount": layout.get("drawableShapeCount", 0),
            "placeholders": layout.get("placeholders", []),
            "usedBySlides": layout.get("usedBySlides", []),
            "svgFile": layout.get("svgFile"),
        })

    slide_contracts = []
    for slide in slides:
        slide_contracts.append({
            "index": slide["index"],
            "packagePart": slide.get("slidePath"),
            "pageType": slide.get("pageType"),
            "layoutKey": layout_key_by_path.get(slide.get("layoutPath")),
            "masterKey": master_key_by_path.get(slide.get("masterPath")),
            "showInheritedShapes": slide.get("showInheritedShapes", True),
            "placeholders": slide.get("placeholders", []),
            "layeredSvgFile": slide.get("svgFile"),
            "flatSvgFile": slide.get("flatSvgFile"),
        })

    return {
        "schema": SCHEMA,
        "source": {
            "name": source_pptx.name,
            "templateFile": SOURCE_TEMPLATE_NAME,
            "sha256": _sha256(source_pptx),
        },
        "slideSize": manifest.get("slideSize", {}),
        "strategy": {
            "preservationEligible": complete_graph,
            "hasMultipleMasters": len(masters) > 1,
        },
        "masters": master_contracts,
        "layouts": layout_contracts,
        "slides": slide_contracts,
    }


