"""Allocate native object parts and prune unused parts in generated PPTX packages."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from xml.etree import ElementTree as ET

from .ooxml import (
    CT_NS,
    REL_NS,
    _normalize_part,
    _qn,
    _rels_name_for_part,
    _xml_bytes,
)

_OFFICE_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_SLIDE_TAG = "{http://schemas.openxmlformats.org/presentationml/2006/main}sld"
# These Slide relationships require explicit XML consumers. Structural links
# (Layout, notes, comments, tags, theme overrides, etc.) are implicit and stay.
_EXPLICIT_SLIDE_REL_KINDS = frozenset({
    "audio", "video", "media", "image", "hyperlink", "slide", "chart", "chartEx",
    "oleObject", "package", "diagramData", "diagramLayout", "diagramQuickStyle",
    "diagramColors", "diagramDrawing", "control", "model3d",
})


class PackagePartRegistry:
    """Reserve package names and reject conflicting native-object writes."""

    def __init__(
        self,
        package_root: Path | None = None,
        content_types: dict[str, str] | None = None,
    ) -> None:
        self.parts: dict[str, bytes] = {}
        self.content_types = dict(content_types or {})
        self.owners: dict[str, str] = dict.fromkeys(self.content_types, "template content types")
        if package_root is not None:
            self.owners.update(
                (path.relative_to(package_root).as_posix(), "template package")
                for path in package_root.rglob("*")
                if path.is_file()
            )

    def next_index(
        self, patterns: tuple[str, ...], start: int, occupied: Iterable[str] = (),
    ) -> int:
        """Keep the preferred number unless any member of the part family exists."""
        used = self.owners.keys() | set(occupied)
        while any(pattern.format(start) in used for pattern in patterns):
            start += 1
        return start

    def register(
        self,
        parts: dict[str, bytes],
        content_types: dict[str, str],
        owner: str,
    ) -> None:
        """Register a native object's complete part family atomically."""
        names = parts.keys() | content_types.keys()
        for name in names:
            previous_owner = self.owners.get(name)
            if previous_owner is not None:
                raise RuntimeError(
                    f"OOXML part collision: {name!r} between {previous_owner!r} and {owner!r}; "
                    "use a distinct part name for each new object"
                )
        self.owners.update(dict.fromkeys(names, owner))
        self.parts.update(parts)
        self.content_types.update(content_types)


def unreferenced_slide_relationships(
    slide: ET.Element,
    relationships: ET.Element,
    *,
    owner_part: str,
    read_part: Callable[[str], bytes],
) -> list[ET.Element]:
    """Find explicit Slide payload relationships with no remaining XML use."""
    if slide.tag != _SLIDE_TAG:
        return []
    referenced = {
        value for node in slide.iter() for name, value in node.attrib.items()
        if name.startswith(f"{{{_OFFICE_REL_NS}}}")
    }
    drawing_ids = {
        rel.get("Id") for rel in relationships
        if rel.get("Type", "").endswith("/diagramDrawing")
    }
    # Older SmartArt stores dataModelExt@relId in the live diagram data XML,
    # but resolves it against the owning Slide's relationships. Newer files
    # resolve it against the data part's own .rels instead.
    for rel in relationships:
        if rel.get("Id") not in referenced or not rel.get("Type", "").endswith("/diagramData"):
            continue
        data_part = _normalize_part(rel.get("Target", ""), owner_part)
        if rel.get("TargetMode") == "External" or data_part == ".." or data_part.startswith("../"):
            continue
        try:
            data = ET.fromstring(read_part(data_part))
        except (KeyError, OSError, ET.ParseError):
            continue
        try:
            data_rels = ET.fromstring(read_part(_rels_name_for_part(data_part)))
            local_ids = {item.get("Id") for item in data_rels}
        except (KeyError, OSError, ET.ParseError):
            local_ids = set()
        referenced.update(
            node.get("relId") for node in data.iter(
                "{http://schemas.microsoft.com/office/drawing/2008/diagram}dataModelExt"
            ) if node.get("relId") in drawing_ids and node.get("relId") not in local_ids
        )
    return [
        rel for rel in relationships
        if rel.get("Type", "").rsplit("/", 1)[-1] in _EXPLICIT_SLIDE_REL_KINDS
        and rel.get("Id") not in referenced
    ]


def unused_slide_relationship_problems(package_root: Path) -> list[str]:
    """Report dangling explicit relationships without rejecting implicit ones."""
    problems = []
    for path in sorted((package_root / "ppt" / "slides").glob("*.xml")):
        part = path.relative_to(package_root).as_posix()
        rels = package_root / _rels_name_for_part(part)
        if not rels.is_file():
            continue
        try:
            unused = unreferenced_slide_relationships(
                ET.parse(path).getroot(), ET.parse(rels).getroot(), owner_part=part,
                read_part=lambda name: (package_root / name).read_bytes(),
            )
        except ET.ParseError:
            continue  # The package XML verifier owns malformed XML.
        problems.extend(
            f"{part}: unreferenced relationship {rel.get('Id')!r} -> {rel.get('Target')!r}; "
            "the slide XML has no reference to this relationship"
            for rel in unused
        )
    return problems


def _content_type_root(root: ET.Element) -> ET.Element:
    if root.tag != _qn(CT_NS, "Types"):
        raise RuntimeError("[Content_Types].xml has an unexpected root element")
    return root


def _enqueue_rel_targets(
    entries: dict[str, bytes],
    rels_part: str,
    base_part: str,
    queue: list[str],
) -> None:
    data = entries.get(rels_part)
    if data is None:
        return
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise RuntimeError(
            f"Cannot parse relationships part {rels_part}: {exc}"
        ) from exc
    for rel in root.findall(_qn(REL_NS, "Relationship")):
        if (rel.attrib.get("TargetMode") or "").strip().lower() == "external":
            continue
        target = rel.attrib.get("Target")
        if target:
            queue.append(_normalize_part(target, base_part or "x"))


def _reachable_parts(entries: dict[str, bytes]) -> set[str]:
    """Parts reachable from the package root by following relationships."""
    keep: set[str] = set()
    queue: list[str] = []
    _enqueue_rel_targets(entries, "_rels/.rels", "", queue)
    while queue:
        part = queue.pop()
        if part in keep:
            continue
        keep.add(part)
        _enqueue_rel_targets(entries, _rels_name_for_part(part), part, queue)
    return keep


def _prune_unreferenced_parts(entries: dict[str, bytes], content_root: ET.Element) -> None:
    """Drop unreachable parts and their content-type overrides."""
    reachable = _reachable_parts(entries)
    keep = set(reachable)
    keep.update({"[Content_Types].xml", "_rels/.rels"})
    for part in reachable:
        rels = _rels_name_for_part(part)
        if rels in entries:
            keep.add(rels)

    for name in list(entries):
        if name not in keep:
            del entries[name]

    for override in list(content_root.findall(_qn(CT_NS, "Override"))):
        part_name = (override.attrib.get("PartName") or "").lstrip("/")
        if part_name and part_name not in reachable:
            content_root.remove(override)


def prune_unreferenced_directory_parts(
    package_root: Path,
    *,
    edited_slide_parts: set[str] | frozenset[str] = frozenset(),
) -> int:
    """Prune unreachable parts from one extracted OOXML package directory."""
    entries = {
        path.relative_to(package_root).as_posix(): path.read_bytes()
        for path in package_root.rglob("*")
        if path.is_file()
    }
    content_types = entries.get("[Content_Types].xml")
    if content_types is None:
        raise RuntimeError("Extracted PPTX package has no [Content_Types].xml")
    content_root = _content_type_root(ET.fromstring(content_types))
    for part in sorted(edited_slide_parts):
        rels_name = _rels_name_for_part(part)
        if part not in entries or rels_name not in entries:
            continue
        relationships = ET.fromstring(entries[rels_name])
        unused = unreferenced_slide_relationships(
            ET.fromstring(entries[part]), relationships, owner_part=part, read_part=entries.__getitem__,
        )
        if unused:
            for rel in unused:
                relationships.remove(rel)
            entries[rels_name] = _xml_bytes(relationships)
            (package_root / rels_name).write_bytes(entries[rels_name])
    before = set(entries)
    _prune_unreferenced_parts(entries, content_root)
    removed = before - set(entries)
    for part_name in sorted(removed):
        target = package_root.joinpath(*part_name.split("/"))
        if target.is_file():
            target.unlink()
    (package_root / "[Content_Types].xml").write_bytes(_xml_bytes(content_root))
    return len(removed)
