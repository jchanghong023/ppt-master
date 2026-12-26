"""Import PPT Master-owned slide transitions into animations.json rows.

The reverse contract accepts only source XML that passes the existing
generated-transition read-back validator. Unknown third-party carriers remain
outside the reconstruction claim and are handled by the caller's diagnostics.
"""

from __future__ import annotations

from pptx_transitions import (
    read_slide_transition_xml,
    validate_generated_transition_xml,
)

from .ooxml_loader import OoxmlPackage, SlideRef


class TransitionImportError(ValueError):
    """Raised when a source transition is outside the reversible contract."""


def read_transition_config(slide_xml: str | bytes) -> dict[str, object] | None:
    """Read one exact generated-transition contract from slide XML."""
    summary = read_slide_transition_xml(slide_xml)
    if summary.logical_count == 0:
        return None
    if summary.speed is not None:
        raise TransitionImportError(
            "legacy p:transition@spd cannot be represented exactly by "
            "animations.json duration"
        )
    if summary.effect is not None and summary.canonical_effect is None:
        raise TransitionImportError(
            "transition effect is outside the canonical native registry"
        )
    if summary.canonical_effect is not None and summary.duration_ms is None:
        raise TransitionImportError(
            "visual transition is missing the exact p14:dur duration"
        )

    duration = (
        summary.duration_ms / 1000.0
        if summary.duration_ms is not None
        else 0.0
    )
    advance_after = (
        summary.advance_after_ms / 1000.0
        if summary.advance_after_ms is not None
        else None
    )
    try:
        validate_generated_transition_xml(
            slide_xml,
            effect=summary.canonical_effect,
            effect_options=summary.effect_options,
            duration=duration,
            advance_on_click=summary.advance_on_click,
            advance_after=advance_after,
        )
    except ValueError as exc:
        raise TransitionImportError(str(exc)) from exc
    if summary.advance_on_click is not True:
        raise TransitionImportError(
            "advance_on_click=false is outside the animations.json "
            "transition contract"
        )

    config: dict[str, object] = {
        "effect": summary.canonical_effect or "none",
    }
    if summary.effect_options:
        config["effect_options"] = dict(summary.effect_options)
    if summary.canonical_effect is not None:
        config["duration"] = duration
    if advance_after is not None:
        config["auto_advance"] = advance_after
    return config


def import_slide_transition(
    pkg: OoxmlPackage,
    slide: SlideRef,
) -> dict[str, object] | None:
    """Read one slide's visual transition and advance timing."""
    slide_xml = pkg.read_part_bytes(slide.part.path)
    if slide_xml is None:
        raise TransitionImportError(
            f"source slide part is missing: {slide.part.path}"
        )
    return read_transition_config(slide_xml)


__all__ = [
    "TransitionImportError",
    "import_slide_transition",
    "read_transition_config",
]
