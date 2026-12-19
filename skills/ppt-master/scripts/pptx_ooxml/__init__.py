"""Reusable OOXML readers and package primitives."""

from __future__ import annotations

from .analyzer import analyze_pptx
from .chart_read import empty_chart_data, read_chart_data
from .diagram_read import read_smartart_diagrams, smartart_to_markdown
from .package import prune_unreferenced_directory_parts

__all__ = [
    "analyze_pptx",
    "empty_chart_data",
    "prune_unreferenced_directory_parts",
    "read_chart_data",
    "read_smartart_diagrams",
    "smartart_to_markdown",
]
