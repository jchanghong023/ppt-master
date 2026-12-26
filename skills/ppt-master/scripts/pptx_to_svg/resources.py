#!/usr/bin/env python3
"""PPT Master - Extract media and embedded assets for PPTX source inspection.

Usage:
    Imported by the PPTX to SVG converter.

Examples:
    inventory_package_resources(package)

Dependencies:
    None (standard library only).
"""

from __future__ import annotations

import hashlib
import posixpath
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from .emu_units import NS


_IMAGE_EXTENSIONS = frozenset({
    ".avif", ".bmp", ".emf", ".gif", ".jpeg", ".jpg", ".png", ".svg",
    ".tif", ".tiff", ".webp", ".wmf",
})
_VIDEO_EXTENSIONS = frozenset({
    ".avi", ".m4v", ".mkv", ".mov", ".mp4", ".mpeg", ".mpg", ".webm", ".wmv",
})
_AUDIO_EXTENSIONS = frozenset({
    ".aac", ".aif", ".aiff", ".flac", ".m4a", ".mp3", ".oga", ".ogg",
    ".wav", ".wma",
})


@dataclass(frozen=True)
class PackageResource:
    """One source asset and its extracted path."""

    package_part: str
    workspace_path: str
    payload: bytes

    @property
    def is_image(self) -> bool:
        return self.workspace_path.startswith("images/")


@dataclass(frozen=True)
class PackageResourceInventory:
    """Extractable source assets and their links from imported SVG."""

    resources: tuple[PackageResource, ...] = ()

    def image_name_map(self) -> dict[str, str]:
        return {
            resource.package_part: PurePosixPath(resource.workspace_path).name
            for resource in self.resources
            if resource.is_image
        }


def _source_part_for_relationships(rels_path: str) -> str | None:
    if "/_rels/" not in rels_path:
        return None
    parent, filename = rels_path.split("/_rels/", 1)
    return f"{parent}/{filename[:-5]}"


def _cue_only_relationship_ids(
    package: ZipFile,
    source_part: str | None,
) -> set[str]:
    """Identify slide relationships used only by motion cues, not media objects."""
    if source_part is None or not source_part.startswith("ppt/slides/"):
        return set()
    try:
        root = ET.fromstring(package.read(source_part))
    except (KeyError, ET.ParseError):
        return set()
    rel_prefix = f"{{{NS['r']}}}"
    cue_tags = {f"{{{NS['p']}}}snd", f"{{{NS['p']}}}sndTgt"}
    cue_ids: set[str] = set()
    other_ids: set[str] = set()
    for node in root.iter():
        ids = cue_ids if node.tag in cue_tags else other_ids
        ids.update(
            value for name, value in node.attrib.items()
            if name.startswith(rel_prefix) and value
        )
    return cue_ids - other_ids


def _resource_directory(
    package_part: str,
    references: set[str],
) -> str:
    suffix = PurePosixPath(package_part).suffix.lower()
    if suffix in _IMAGE_EXTENSIONS:
        return "images"
    if suffix in _VIDEO_EXTENSIONS or any(
        rel_type.endswith("/video") for rel_type in references
    ):
        return "video"
    if suffix in _AUDIO_EXTENSIONS:
        return "audio"
    if package_part.startswith("ppt/embeddings/"):
        return "native-payloads/embeddings"
    if package_part.startswith("ppt/model3d/"):
        return "native-payloads/model3d"
    return "native-payloads/media"


def inventory_package_resources(package: ZipFile) -> PackageResourceInventory:
    """Assign stable, collision-safe paths to reusable source assets."""
    parts = set(package.namelist())
    asset_parts = {
        name for name in parts
        if not name.endswith("/")
        and name.startswith(("ppt/media/", "ppt/embeddings/", "ppt/model3d/"))
    }
    if not asset_parts:
        return PackageResourceInventory()

    references: dict[str, set[str]] = defaultdict(set)
    cue_parts: set[str] = set()
    for rels_path in (name for name in parts if name.endswith(".rels")):
        source_part = _source_part_for_relationships(rels_path)
        cue_ids = _cue_only_relationship_ids(package, source_part)
        try:
            root = ET.fromstring(package.read(rels_path))
        except ET.ParseError:
            continue
        for relationship in root.findall(f"{{{NS['rel']}}}Relationship"):
            if relationship.get("TargetMode") == "External":
                continue
            rel_id = relationship.get("Id")
            rel_type = relationship.get("Type")
            target = relationship.get("Target")
            if not rel_id or not rel_type or not target:
                continue
            target = target.replace("\\", "/")
            resolved = (
                target.lstrip("/") if target.startswith("/") else
                posixpath.normpath(
                    posixpath.join(posixpath.dirname(source_part or ""), target)
                ).lstrip("/")
            )
            if resolved in asset_parts:
                if rel_id in cue_ids:
                    cue_parts.add(resolved)
                else:
                    references[resolved].add(rel_type)

    allocated: dict[tuple[str, str], list[tuple[bytes, str]]] = defaultdict(list)
    resources: list[PackageResource] = []
    for part in sorted(asset_parts - (cue_parts - references.keys())):
        directory = _resource_directory(part, references[part])
        original_name = re.sub(
            r"[^A-Za-z0-9._-]+", "_", PurePosixPath(part).name.strip()
        ).strip("._") or "resource"
        payload = package.read(part)
        digest = hashlib.sha256(payload).digest()
        allocations = allocated[directory, original_name.lower()]
        name = next((name for known, name in allocations if known == digest), None)
        if name is None:
            original = PurePosixPath(original_name)
            name = (
                original_name if not allocations else
                f"{original.stem}_{len(allocations) + 1}{original.suffix}"
            )
            allocations.append((digest, name))
        resources.append(PackageResource(part, f"{directory}/{name}", payload))
    return PackageResourceInventory(tuple(resources))


def write_workspace_resources(
    workspace: Path,
    inventory: PackageResourceInventory,
    *,
    include_images: bool = True,
) -> None:
    """Write extracted assets without replacing different bytes in staging."""
    for resource in inventory.resources:
        if resource.is_image and not include_images:
            continue
        target = workspace / resource.workspace_path
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if not target.is_file() or target.read_bytes() != resource.payload:
                raise RuntimeError(
                    "Source resource path collides with different content: "
                    f"{resource.workspace_path}"
                )
        else:
            target.write_bytes(resource.payload)
