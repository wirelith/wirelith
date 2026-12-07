# SPDX-License-Identifier: MIT

"""The public functions. Both are pure: no I/O besides reading the package's own data."""

from __future__ import annotations

from typing import Any

from . import _js
from .overview import build_overview
from .parse import Diagnostic, diagnostic, parse_source
from .theme import resolve_theme
from .validate import CAPS, check, has_errors, sort_diagnostics


def parse(source: str) -> dict[str, Any]:
    """Parses a source into its syntax tree (spec section 13), with the syntax diagnostics.

    Returns a dict with the keys "tree" and "diagnostics".
    """
    p = parse_source(source)
    return {"tree": p.tree, "diagnostics": sort_diagnostics(p.diagnostics)}


def validate(
    source: str,
    themes: dict[str, Any] | None = None,
    default_theme: str | None = None,
    *,
    screen: str | None = None,
    notes: bool = True,
    flows: bool = True,
) -> list[dict[str, Any]]:
    """Every diagnostic for a source (spec section 15), sorted.

    `themes` and `default_theme` are the host's themes and default theme (spec section 9.4).
    `screen`, `notes` and `flows` are the render options of those names: they change what the
    overview draws, and so its layout warnings and its size. With `screen`, only that screen or
    overlay is laid out. It raises ValueError when `screen` names nothing that can be shown, as
    the reference implementation does.
    """
    p = parse_source(source)
    if p.too_large or any(d["code"] == "E103" for d in p.diagnostics):
        return sort_diagnostics(p.diagnostics)
    semantic = check(p.tree)
    if len(semantic) == 1 and semantic[0]["code"] == "E701":
        return semantic
    theme_diagnostics: list[Diagnostic] = []
    theme = resolve_theme(p.tree, themes, default_theme, p.token_lines, theme_diagnostics)
    diagnostics = sort_diagnostics([*p.diagnostics, *semantic, *theme_diagnostics])
    if has_errors(diagnostics):
        return diagnostics
    if not p.tree["screens"]:
        # The theme specimen is drawn instead. It always fits the canvas, and its layout
        # warnings are not the source's.
        if screen is not None:
            raise ValueError(_no_screen(screen))
        return diagnostics
    overview = build_overview(p.tree, theme, screen=screen, notes=notes, flows=flows)
    # The output canvas is the one cap that can only be measured after layout (spec section 16).
    if overview.width > CAPS["canvas"] or overview.height > CAPS["canvas"]:
        return [
            diagnostic(
                "E701",
                1,
                1,
                f"The output would be {_js.number_to_string(overview.width)} by "
                f"{_js.number_to_string(overview.height)} px; the limit is {CAPS['canvas']:,} px on either side",
            )
        ]
    return sort_diagnostics([*diagnostics, *overview.layout.warnings])


def _no_screen(screen: str) -> str:
    return f'The screen option names "{screen}", which is not a screen, modal or drawer in this source'
