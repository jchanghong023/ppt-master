#!/usr/bin/env python3
"""PPT Master - Read shape and placeholder metadata for native PPTX round trips.

Usage:
    Imported by the PPTX to SVG converter.

Examples:
    extract_placeholders(slide_root)

Dependencies:
    None (standard library only).
"""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any
from xml.etree import ElementTree as ET

from pptx_to_svg.emu_units import NS


EMU_PER_INCH = 914400


def parse_xfrm_record(sp: ET.Element) -> dict[str, float] | None:
    xfrm = sp.find("p:spPr/a:xfrm", NS)
    if xfrm is None:
        return None
    off = xfrm.find("a:off", NS)
    ext = xfrm.find("a:ext", NS)
    if off is None or ext is None:
        return None
    try:
        x = int(off.attrib.get("x", "0"))
        y = int(off.attrib.get("y", "0"))
        w = int(ext.attrib.get("cx", "0"))
        h = int(ext.attrib.get("cy", "0"))
    except ValueError:
        return None
    return {
        "x": x / EMU_PER_INCH * 96,
        "y": y / EMU_PER_INCH * 96,
        "width": w / EMU_PER_INCH * 96,
        "height": h / EMU_PER_INCH * 96,
    }


def part_display_name(root: ET.Element | None, part_path: str) -> str:
    """Return the PowerPoint picker name, falling back to the package stem."""
    if root is not None:
        common_slide = root.find("p:cSld", NS)
        if common_slide is not None:
            name = (common_slide.attrib.get("name") or "").strip()
            if name:
                return name
        matching_name = (root.attrib.get("matchingName") or "").strip()
        if matching_name:
            return matching_name
    return PurePosixPath(part_path).stem


def placeholder_semantic_role(placeholder_type: str | None) -> str:
    """Map an OOXML placeholder type to the exporter role vocabulary."""
    normalized = placeholder_type or "obj"
    role_by_type = {
        "title": "title",
        "ctrTitle": "title",
        "body": "body",
        "subTitle": "subtitle",
        "obj": "object",
        "pic": "picture",
        "chart": "chart",
        "tbl": "table",
        "media": "media",
        "dt": "date",
        "ftr": "footer",
        "sldNum": "slide-number",
    }
    return role_by_type.get(normalized, "other")


def extract_placeholders(root: ET.Element | None) -> list[dict[str, Any]]:
    if root is None:
        return []
    placeholders: list[dict[str, Any]] = []
    for sp in root.findall(".//p:sp", NS):
        ph = sp.find("p:nvSpPr/p:nvPr/p:ph", NS)
        if ph is None:
            continue
        non_visual = sp.find("p:nvSpPr/p:cNvPr", NS)
        placeholder_type = ph.attrib.get("type")
        record: dict[str, Any] = {
            "type": placeholder_type,
            "idx": ph.attrib.get("idx"),
            "size": ph.attrib.get("sz"),
            "orient": ph.attrib.get("orient"),
            "semanticRole": placeholder_semantic_role(placeholder_type),
            "shapeId": non_visual.attrib.get("id") if non_visual is not None else None,
            "shapeName": non_visual.attrib.get("name") if non_visual is not None else None,
            "geometry": parse_xfrm_record(sp),
            "textSamples": extract_text_samples(sp, limit=2),
        }
        style = extract_placeholder_text_style(sp)
        if style:
            record["textStyle"] = style
        placeholders.append(record)
    return placeholders


def count_drawable_shapes(root: ET.Element | None) -> int:
    """Count top-level visual shapes that are not placeholder definitions."""
    if root is None:
        return 0
    sp_tree = root.find("p:cSld/p:spTree", NS)
    if sp_tree is None:
        return 0
    visual_tags = {
        f"{{{NS['p']}}}sp",
        f"{{{NS['p']}}}grpSp",
        f"{{{NS['p']}}}graphicFrame",
        f"{{{NS['p']}}}pic",
        f"{{{NS['p']}}}cxnSp",
    }
    count = 0
    for child in sp_tree:
        if child.tag not in visual_tags:
            continue
        if child.find("p:nvSpPr/p:nvPr/p:ph", NS) is not None:
            continue
        count += 1
    return count


def extract_placeholder_text_style(sp: ET.Element) -> dict[str, Any]:
    style: dict[str, Any] = {}
    rpr = sp.find(".//a:rPr", NS)
    if rpr is None:
        rpr = sp.find(".//a:endParaRPr", NS)
    if rpr is None:
        return style
    if rpr.attrib.get("sz"):
        try:
            style["fontSizePx"] = round(int(rpr.attrib["sz"]) / 75, 2)
        except ValueError:
            pass
    if rpr.attrib.get("b") == "1":
        style["bold"] = True
    if rpr.attrib.get("i") == "1":
        style["italic"] = True
    latin = rpr.find("a:latin", NS)
    ea = rpr.find("a:ea", NS)
    if latin is not None and latin.attrib.get("typeface"):
        style["latinFont"] = latin.attrib["typeface"]
    if ea is not None and ea.attrib.get("typeface"):
        style["eastAsiaFont"] = ea.attrib["typeface"]
    color = rpr.find("a:solidFill/a:srgbClr", NS)
    if color is not None and color.attrib.get("val"):
        style["fill"] = f"#{color.attrib['val']}"
    return style


def extract_text_samples(root: ET.Element | None, limit: int = 6) -> list[str]:
    if root is None:
        return []
    samples: list[str] = []
    for node in root.findall(".//a:t", NS):
        text = (node.text or "").strip()
        if not text:
            continue
        samples.append(text)
        if len(samples) >= limit:
            break
    return samples
