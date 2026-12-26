#!/usr/bin/env python3
"""
PPT Master - Playback CLI Options

Register the common draft and direct export arguments with identical constraints.

Usage:
    Import add_playback_arguments().

Examples:
    add_playback_arguments(parser, draft=True)

Dependencies:
    Standard library and the local visual motion catalogs.
"""

import argparse
import math

from pptx_animations import ANIMATIONS
from pptx_transitions import LEGACY_TRANSITION_KEYS, NATIVE_TRANSITION_KEYS


def add_playback_arguments(parser: argparse.ArgumentParser, *, draft: bool = False) -> None:
    """Share playback, notes and trace flags with the draft verifier."""
    transition_choices = [
        'none',
        *NATIVE_TRANSITION_KEYS,
        *LEGACY_TRANSITION_KEYS,
    ]

    animation_choices = ['none', *ANIMATIONS, 'auto', 'mixed', 'random']

    parser.add_argument(
        '--conversion-trace',
        nargs='?',
        const='',
        default=None,
        metavar='PATH',
        help='Write per-slide SVG conversion diagnostics. Without PATH, write '
             '<project>/validation/<output_stem>.trace.json; relative PATHs '
             'are resolved from the project root.',
    )

    def non_negative_float(value: str) -> float:
        try:
            number = float(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(f"must be a number: {value}") from exc
        if not math.isfinite(number):
            raise argparse.ArgumentTypeError("must be finite")
        if number < 0:
            raise argparse.ArgumentTypeError("must be non-negative")
        return number

    def positive_float(value: str) -> float:
        number = non_negative_float(value)
        if number <= 0:
            raise argparse.ArgumentTypeError("must be greater than zero")
        return number

    parser.add_argument('-t', '--transition', type=str, choices=transition_choices, default=None,
                        help='Page transition effect (default: fade; "none" removes visual motion)')
    parser.add_argument('--transition-duration', type=non_negative_float, default=None,
                        help='Transition duration in seconds (default: 0.4)')
    parser.add_argument('--auto-advance', type=non_negative_float, default=None,
                        help='Auto-advance interval in seconds (default: manual advance)')
    parser.add_argument('--kiosk', action='store_true',
                        help='Export as a looping kiosk show: PowerPoint ignores click and '
                             'keyboard advance, so only --auto-advance timings and hyperlinks '
                             'move between slides')

    parser.add_argument('-a', '--animation', '--animation-effect', type=str,
                        choices=animation_choices,
                        default=None,
                        help='Per-element object animation (native shapes mode '
                             'only). Default "none" (no auto element builds; page '
                             'transitions still apply). Pick a native entrance_*/'
                             'emphasis_*/path_*/exit_* key or "auto" '
                             '(map effect from group id — image-like ids cycle a '
                             'richer canonical pool for visual variation, fallback '
                             'cycles entrance_fade/entrance_wipe/entrance_fly/'
                             'entrance_zoom), "mixed" (canonical 16-preset entrance '
                             'pool), or "random" (the same entrance pool). Use '
                             'explicit keys for emphasis/path/exit. Legacy short '
                             'names remain accepted only for compatibility.')
    parser.add_argument('--animation-duration', type=positive_float, default=None,
                        help='Per-element object-animation duration in seconds '
                             '(default: 0.4; instantaneous native presets keep their '
                             'PowerPoint-authored duration)')
    parser.add_argument('--animation-trigger', type=str,
                        choices=['on-click', 'with-previous', 'after-previous'],
                        default=None,
                        help='Per-element Start mode (matches PowerPoint Start dropdown): '
                             '"on-click" (one click per element), '
                             '"with-previous" (all start together on slide entry), '
                             '"after-previous" (default, cascade after the previous element).')
    parser.add_argument('--animation-stagger', type=non_negative_float, default=None,
                        help='Delay between elements in --animation-trigger=after-previous '
                             '(seconds, default 0.2). Ignored in other modes.')
    animation_source = parser.add_mutually_exclusive_group()
    if draft:
        animation_source.add_argument('--with-animations', action='store_true',
                                      help='Require custom animations even when disabled in the Design Spec')
    animation_source.add_argument(
        '--animation-config',
        type=str,
        default=None,
        help=(
            'Per-slide/per-object animation config. Defaults to '
            '<project>/animations.json when present.'
        ),
    )
    animation_source.add_argument(
        '--no-animations',
        action='store_true',
        help=(
            'Export without object animations or page-transition motion. '
            'Slide advance timings are preserved.'
        ),
    )

    notes_mode = parser.add_mutually_exclusive_group()
    notes_mode.add_argument(
        '--with-notes',
        action='store_true',
        help='Explicitly enable speaker notes embedding (enabled by default whenever notes/ files exist)',
    )
    notes_mode.add_argument(
        '--no-notes',
        action='store_true',
        help='Disable speaker notes embedding (enabled by default whenever notes/ files exist)',
    )
