#!/usr/bin/env python3
"""
PPT Master - Native SVG Metadata Store

Hydrate inline native metadata from the compressed payload and attribute
records in an existing template workspace.

Usage:
    Imported by SVG validation and SVG-to-PPTX export.

Examples:
    from native_payloads import hydrate_native_payload_refs

Dependencies:
    None (standard library only).
"""

from __future__ import annotations

import base64
import binascii
import gzip
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET


LEGACY_PAYLOAD_STORE_SCHEMA = "ppt-master.native-payload-store.v1"
PAYLOAD_STORE_SCHEMA = "ppt-master.native-payload-store.v2"
PAYLOAD_STORE_FILENAME = "native_payloads.json.gz"
PAYLOAD_STORE_RELATIVE_PATH = Path("templates") / PAYLOAD_STORE_FILENAME

NATIVE_RECORD_REF_ATTRIBUTE = "data-pptx-native-ref"
TXBODY_REF_ATTRIBUTE = "data-pptx-ref"
SHAPE_STYLE_ATTRIBUTE = "data-pptx-shape-style"
SHAPE_STYLE_REF_ATTRIBUTE = "data-pptx-shape-style-ref"
CUSTOM_GEOMETRY_ATTRIBUTE = "data-pptx-custgeom"
CUSTOM_GEOMETRY_REF_ATTRIBUTE = "data-pptx-custgeom-ref"

_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_NATIVE_RECORD_ID_RE = re.compile(r"r(?:0|[1-9][0-9]*)")
_NATIVE_RECORD_ATTRIBUTES = frozenset({
    "data-pptx-custgeom-ref",
    "data-pptx-frame",
    "data-pptx-geometry-kind",
    "data-pptx-geometry-sha256",
    "data-pptx-object",
    "data-pptx-part",
    "data-pptx-preview-sha256",
    "data-pptx-prst",
    "data-pptx-ref",
    "data-pptx-shape-id",
    "data-pptx-shape-name",
    "data-pptx-shape-scope",
    "data-pptx-shape-style-ref",
    "data-pptx-text-sha256",
})
_NATIVE_RECORD_PREFIXES = (
    "data-pptx-av-",
    "data-pptx-end-",
    "data-pptx-start-",
)


class NativePayloadError(ValueError):
    """Reject malformed, missing, or contradictory native metadata transport."""


@dataclass(frozen=True)
class NativePayloadStore:
    """Validated payload and native-attribute records loaded from one store."""

    payloads: dict[str, bytes]
    native_records: dict[str, dict[str, str]]


_STORE_CACHE: dict[Path, tuple[int, int, NativePayloadStore]] = {}


def _local_name(name: object) -> str:
    return name.rsplit("}", 1)[-1] if isinstance(name, str) else ""


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _decode_base64(value: str, *, context: str) -> bytes:
    try:
        return base64.b64decode(value.strip(), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise NativePayloadError(f"{context} is not valid base64: {exc}") from exc


def _is_native_record_attribute(name: str) -> bool:
    return (
        name in _NATIVE_RECORD_ATTRIBUTES
        or name.startswith(_NATIVE_RECORD_PREFIXES)
    )


def _parse_reference(value: str) -> tuple[PurePosixPath, str]:
    prefix = "project:"
    marker = "#sha256:"
    if not value.startswith(prefix) or marker not in value:
        raise NativePayloadError(
            f"Unsupported native payload reference: {value!r}"
        )
    path_text, digest = value[len(prefix):].split(marker, 1)
    relative = PurePosixPath(path_text)
    if (
        not path_text
        or relative.is_absolute()
        or any(part in {"", ".", ".."} for part in relative.parts)
    ):
        raise NativePayloadError(
            f"Native payload reference must use a safe project-relative path: {value!r}"
        )
    if _SHA256_RE.fullmatch(digest) is None:
        raise NativePayloadError(
            f"Native payload reference has an invalid SHA-256 digest: {value!r}"
        )
    return relative, digest


def _resolve_store_path(svg_path: Path, relative: PurePosixPath) -> Path:
    start = Path(svg_path).expanduser().resolve().parent
    relative_path = Path(*relative.parts)
    for base in (start, *start.parents):
        candidate = base / relative_path
        if candidate.is_file():
            return candidate.resolve()
    raise NativePayloadError(
        f"Native payload store not found for {svg_path}: {relative.as_posix()}"
    )


def _load_store(path: Path) -> NativePayloadStore:
    resolved = path.resolve()
    try:
        stat = resolved.stat()
    except OSError as exc:
        raise NativePayloadError(
            f"Cannot inspect native payload store {resolved}: {exc}"
        ) from exc
    cached = _STORE_CACHE.get(resolved)
    if cached and cached[0] == stat.st_mtime_ns and cached[1] == stat.st_size:
        return cached[2]

    try:
        document = json.loads(gzip.decompress(resolved.read_bytes()).decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise NativePayloadError(
            f"Cannot decode native payload store {resolved}: {exc}"
        ) from exc
    if not isinstance(document, dict) or document.get("schema") not in {
        LEGACY_PAYLOAD_STORE_SCHEMA,
        PAYLOAD_STORE_SCHEMA,
    }:
        raise NativePayloadError(
            f"Unsupported native payload store schema in {resolved}"
        )
    if document.get("hash") != "sha256":
        raise NativePayloadError(
            f"Unsupported native payload store hash algorithm in {resolved}"
        )
    encoded_payloads = document.get("payloads")
    if not isinstance(encoded_payloads, dict):
        raise NativePayloadError(
            f"Native payload store must contain a payload object: {resolved}"
        )

    payloads: dict[str, bytes] = {}
    for digest, encoded in encoded_payloads.items():
        if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
            raise NativePayloadError(
                f"Native payload store contains an invalid digest key: {digest!r}"
            )
        if not isinstance(encoded, str):
            raise NativePayloadError(
                f"Native payload {digest} must be a base64 string"
            )
        raw = _decode_base64(
            encoded,
            context=f"native payload {digest} in {resolved}",
        )
        if _sha256(raw) != digest:
            raise NativePayloadError(
                f"Native payload {digest} failed content-hash validation"
            )
        payloads[digest] = raw
    schema = document.get("schema")
    if schema == PAYLOAD_STORE_SCHEMA and "native_records" not in document:
        raise NativePayloadError(
            f"Native payload store is missing native_records: {resolved}"
        )
    native_records_value = document.get("native_records", {})
    if schema == PAYLOAD_STORE_SCHEMA and not isinstance(native_records_value, dict):
        raise NativePayloadError(
            f"Native payload store must contain a native_records object: {resolved}"
        )
    if schema == LEGACY_PAYLOAD_STORE_SCHEMA:
        native_records_value = {}

    native_records: dict[str, dict[str, str]] = {}
    for record_id, attributes in native_records_value.items():
        if (
            not isinstance(record_id, str)
            or _NATIVE_RECORD_ID_RE.fullmatch(record_id) is None
        ):
            raise NativePayloadError(
                f"Native payload store contains an invalid record id: {record_id!r}"
            )
        if not isinstance(attributes, dict) or not attributes:
            raise NativePayloadError(
                f"Native metadata record {record_id} must be a non-empty object"
            )
        validated: dict[str, str] = {}
        for name, value in attributes.items():
            if (
                not isinstance(name, str)
                or not isinstance(value, str)
                or not _is_native_record_attribute(name)
            ):
                raise NativePayloadError(
                    f"Native metadata record {record_id} contains an unsupported field"
                )
            validated[name] = value
        native_records[record_id] = validated

    store = NativePayloadStore(
        payloads=payloads,
        native_records=native_records,
    )
    _STORE_CACHE[resolved] = (stat.st_mtime_ns, stat.st_size, store)
    return store


def _payload_for_reference(value: str, svg_path: Path) -> bytes:
    relative, digest = _parse_reference(value)
    store_path = _resolve_store_path(svg_path, relative)
    payload = _load_store(store_path).payloads.get(digest)
    if payload is None:
        raise NativePayloadError(
            f"Native payload {digest} is missing from {store_path}"
        )
    return payload


def _native_record_for_reference(
    value: str,
    svg_path: Path,
) -> dict[str, str]:
    if _NATIVE_RECORD_ID_RE.fullmatch(value) is None:
        raise NativePayloadError(
            f"Native metadata reference has an invalid record id: {value!r}"
        )
    store_path = _resolve_store_path(
        svg_path,
        PurePosixPath(PAYLOAD_STORE_RELATIVE_PATH.as_posix()),
    )
    record = _load_store(store_path).native_records.get(value)
    if record is None:
        raise NativePayloadError(
            f"Native metadata record {value} is missing from {store_path}"
        )
    return record


def hydrate_native_payload_refs(root: ET.Element, svg_path: Path) -> int:
    """Restore compact native records and payloads as legacy inline metadata.

    The operation preflights every reference before mutating the tree, so an
    invalid store leaves the caller's parsed SVG unchanged.
    """
    record_operations: list[tuple[ET.Element, dict[str, str]]] = []
    payload_operations: list[tuple[str, ET.Element, bytes]] = []
    for element in root.iter():
        effective_attributes = dict(element.attrib)
        has_native_record = NATIVE_RECORD_REF_ATTRIBUTE in element.attrib
        native_record_ref = element.get(NATIVE_RECORD_REF_ATTRIBUTE) or ""
        if has_native_record:
            if not native_record_ref:
                raise NativePayloadError(
                    "native metadata has an empty record reference"
                )
            record = _native_record_for_reference(native_record_ref, svg_path)
            conflicts = sorted(set(record) & set(element.attrib))
            if conflicts:
                raise NativePayloadError(
                    "native metadata cannot carry both inline fields and a record: "
                    + ", ".join(conflicts)
                )
            effective_attributes.update(record)
            record_operations.append((element, record))

        if (
            _local_name(element.tag) == "metadata"
            and effective_attributes.get("data-pptx-part") == "txbody"
        ):
            has_reference = TXBODY_REF_ATTRIBUTE in effective_attributes
            reference = effective_attributes.get(TXBODY_REF_ATTRIBUTE) or ""
            if has_reference:
                if not reference:
                    raise NativePayloadError(
                        "txbody metadata has an empty payload reference"
                    )
                if (element.text or "").strip() or element.get("data-pptx-encoding"):
                    raise NativePayloadError(
                        "txbody metadata cannot carry both inline data and a reference"
                    )
                payload_operations.append(
                    ("txbody", element, _payload_for_reference(reference, svg_path))
                )

        has_shape_reference = SHAPE_STYLE_REF_ATTRIBUTE in effective_attributes
        shape_reference = effective_attributes.get(SHAPE_STYLE_REF_ATTRIBUTE) or ""
        if has_shape_reference:
            if not shape_reference:
                raise NativePayloadError(
                    "shape-style metadata has an empty payload reference"
                )
            if effective_attributes.get(SHAPE_STYLE_ATTRIBUTE):
                raise NativePayloadError(
                    "shape-style metadata cannot carry both inline data and a reference"
                )
            payload_operations.append(
                (
                    "shape-style",
                    element,
                    _payload_for_reference(shape_reference, svg_path),
                )
            )

        has_geometry_reference = CUSTOM_GEOMETRY_REF_ATTRIBUTE in effective_attributes
        geometry_reference = (
            effective_attributes.get(CUSTOM_GEOMETRY_REF_ATTRIBUTE) or ""
        )
        if has_geometry_reference:
            if not geometry_reference:
                raise NativePayloadError(
                    "custom-geometry metadata has an empty payload reference"
                )
            if effective_attributes.get(CUSTOM_GEOMETRY_ATTRIBUTE):
                raise NativePayloadError(
                    "custom-geometry metadata cannot carry both inline data and a reference"
                )
            payload_operations.append(
                (
                    "custom-geometry",
                    element,
                    _payload_for_reference(geometry_reference, svg_path),
                )
            )

    for element, record in record_operations:
        element.attrib.pop(NATIVE_RECORD_REF_ATTRIBUTE)
        element.attrib.update(record)

    for kind, element, raw in payload_operations:
        encoded = base64.b64encode(raw).decode("ascii")
        if kind == "txbody":
            element.text = encoded
            element.set("data-pptx-encoding", "base64")
            element.attrib.pop(TXBODY_REF_ATTRIBUTE, None)
        elif kind == "shape-style":
            element.set(SHAPE_STYLE_ATTRIBUTE, encoded)
            element.attrib.pop(SHAPE_STYLE_REF_ATTRIBUTE, None)
        else:
            element.set(CUSTOM_GEOMETRY_ATTRIBUTE, encoded)
            element.attrib.pop(CUSTOM_GEOMETRY_REF_ATTRIBUTE, None)
    return len(record_operations) + len(payload_operations)
