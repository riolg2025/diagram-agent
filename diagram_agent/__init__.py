"""diagram-agent public Python API, Unified CLI, and MCP Server (V0.5)."""

from __future__ import annotations

__version__ = "0.5.0"

from diagram_agent.api import (
    derive_theme,
    ingest_source,
    lint_diagram,
    list_themes,
    preview_diagram,
    render_diagram,
)

__all__ = [
    "__version__",
    "ingest_source",
    "derive_theme",
    "list_themes",
    "lint_diagram",
    "render_diagram",
    "preview_diagram",
]
