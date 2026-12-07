# SPDX-License-Identifier: MIT

"""The overview's size (spec sections 6, 7.4 and 10.6): how wide and tall the output would be.

The reference implementation places every frame in groups and bands, puts notes below their
screen, and routes arrows through lanes above each band. This port does the same arithmetic,
in the same order, as far as the size of the canvas needs: it places frames and notes and
counts lanes, but it does not draw arrows. The size decides the output-canvas `E701`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ._js import max_
from .components import OVERLAYS
from .layout import Frame, Laid, Layout
from .measure import r, wrap
from .parse import Node
from .theme import Theme
from .validate import Walked, attr, has, is_ref, walk

MARGIN = 32
TITLE = 32
H_GAP = 96
V_GAP = 64
NOTES_GAP = 24
# The narrowest a notes list may be. It is otherwise as wide as its frame.
NOTES_W = 240
LANE = 12
# A lane that carries a label is this far from the lane (or the titles) below it.
LABELLED_LANE = 24
# The widest the overview may be (spec section 16); groups wrap into a new band beyond it.
CANVAS = 16000


@dataclass(eq=False)
class Placed:
    """A frame with its place on the canvas and its notes list."""

    frame: Frame
    x: float = 0.0
    y: float = 0.0
    notes_w: float = 0.0
    notes_h: float = 0.0
    markers: list[tuple[int, float, float]] = field(default_factory=list)
    notes_lines: list[int] = field(default_factory=list)
    """How many lines each note in the list wraps to."""

    @property
    def w(self) -> float:
        return self.frame.w

    @property
    def h(self) -> float:
        return self.frame.h

    @property
    def outer(self) -> float:
        return max_(self.frame.w, self.notes_w)

    @property
    def tall(self) -> float:
        return self.frame.h + NOTES_GAP + self.notes_h if self.notes_h > 0 else self.frame.h


@dataclass
class Overview:
    width: float
    height: float
    layout: Layout


Group = list[list[Placed]]


def frame_elements(f: Frame) -> list[Laid]:
    """Every laid-out element in a frame."""
    out: list[Laid] = []

    def visit(lay: Laid) -> None:
        out.append(lay)
        for c in lay.children:
            visit(c)

    if f.header is not None:
        visit(f.header)
    if f.footer is not None:
        visit(f.footer)
    for s in f.sidebars:
        visit(s)
    for b in f.body:
        visit(b)
    for o in f.open:
        visit(o)
    return out


def _collect(lay: Laid) -> list[Laid]:
    out = [lay]
    for c in lay.children:
        out.extend(_collect(c))
    return out


def _is_variant(s: Node) -> bool:
    return is_ref(attr(s, "of"))


def _overlays_of(s: Node) -> list[Node]:
    return [c for c in s.get("children", []) if c["type"] in OVERLAYS]


def _no_screen(screen: str) -> str:
    return f'The screen option names "{screen}", which is not a screen, modal or drawer in this source'


def build_overview(
    doc: dict[str, Any],
    theme: Theme,
    *,
    screen: str | None = None,
    notes: bool = True,
    flows: bool = True,
) -> Overview:
    """Lays out every frame the overview draws, and works out the size of the canvas.

    It raises ValueError when `screen` names nothing that can be shown.
    """
    layout = Layout(doc, theme)
    u = layout.u
    all_ = walk(doc)

    linked_overlays = {w.node["link"]["to"] for w in all_ if "link" in w.node}
    base_frame: dict[int, Placed] = {}
    extra_frame: dict[int, Placed] = {}

    groups: list[Group] = []
    alone = False
    if screen is not None:
        target = next((w for w in all_ if w.node.get("id") == screen), None)
        if target is None or (target.node["type"] != "screen" and target.node["type"] not in OVERLAYS):
            raise ValueError(_no_screen(screen))
        s = target.screen
        open_ = [o for o in _overlays_of(s) if has(o, "open")]
        if target.node["type"] == "screen":
            f = Placed(layout.frame(s, "", open_))
            base_frame[id(s)] = f
        else:
            o = target.node
            shown = open_ if any(x is o for x in open_) else [*open_, o]
            f = Placed(layout.frame(s, "", shown, o))
            extra_frame[id(o)] = f
        groups = [[[f]]]
        alone = True
    else:
        by_id = {s["id"]: s for s in doc["screens"] if s.get("id")}
        row_of: dict[int, list[Placed]] = {}
        for s in doc["screens"]:
            open_ = [o for o in _overlays_of(s) if has(o, "open")]
            base = Placed(layout.frame(s, "", open_))
            base_frame[id(s)] = base
            row = [base]
            for o in _overlays_of(s):
                if has(o, "open") or "id" not in o or o["id"] not in linked_overlays:
                    continue
                ef = Placed(layout.frame(s, "", [*open_, o], o))
                extra_frame[id(o)] = ef
                row.append(ef)
            row_of[id(s)] = row

        def base_of(s: Node) -> Node | None:
            of = attr(s, "of")
            return by_id.get(of["ref"]) if _is_variant(s) else None

        # Every screen that is not a variant starts a group, in source order. Then each variant
        # joins its base's group, in source order, wherever it is written.
        group_of: dict[int, Group] = {}
        for s in doc["screens"]:
            if base_of(s) is not None:
                continue
            g = [row_of[id(s)]]
            groups.append(g)
            group_of[id(s)] = g
        for s in doc["screens"]:
            b = base_of(s)
            if b is None:
                continue
            g = group_of.get(id(b))
            if g is not None:
                g.append(row_of[id(s)])
            else:
                groups.append([row_of[id(s)]])
        frame_count = sum(len(rw) for g in groups for rw in g)
        any_link = any("link" in w.node for w in all_) or len(doc.get("flows", [])) > 0
        alone = len(doc["screens"]) == 1 and frame_count == 1 and not any_link

    # Notes: a list below each base frame, and markers wherever their target is drawn.
    if notes:
        for s in doc["screens"]:
            note_nodes = [c for c in s.get("children", []) if c["type"] == "note"]
            if not note_nodes:
                continue
            base = base_frame.get(id(s))
            font = layout.body(13, 400)
            list_w = max_(base.w if base is not None else 0, NOTES_W)
            for i, note in enumerate(note_nodes):
                number = i + 1
                f_ = attr(note, "for")
                named = f_["ref"] if is_ref(f_) else None
                # A note whose for= names its own screen is about the whole screen.
                ref = None if named is not None and named == s.get("id") else named
                for frame in [base, *(extra_frame.get(id(o)) for o in _overlays_of(s))]:
                    if frame is None:
                        continue
                    if ref is None:
                        if frame is base:
                            frame.markers.append((number, frame.w, 0))
                        continue
                    if frame is base:
                        scope = frame_elements(frame.frame)
                    elif frame.frame.overlay is not None:
                        scope = _collect(frame.frame.overlay)
                    else:
                        scope = []
                    hit = next((lay for lay in scope if lay.node.get("id") == ref), None)
                    if hit is not None:
                        frame.markers.append((number, hit.box.x + hit.box.w, hit.box.y))
                if base is not None:
                    lines, _clipped = wrap(note.get("label", ""), font, list_w - 24)
                    base.notes_lines.append(len(lines))
            if base is not None:
                base.notes_w = list_w
                h = 0.0
                for n in base.notes_lines:
                    h = h + n * 18
                base.notes_h = 18 + 2 * u + h + (len(base.notes_lines) - 1) * 2 * u

    def column_xs(g: Group) -> list[float]:
        widths: list[float] = []
        for row in g:
            for j, f in enumerate(row):
                if j < len(widths):
                    widths[j] = max_(widths[j], f.outer)
                else:
                    widths.append(max_(0, f.outer))
        xs: list[float] = []
        x = 0.0
        for w in widths:
            xs.append(x)
            x += w + H_GAP
        xs.append(x - H_GAP)  # the right edge of the last column
        return xs

    def group_width(g: Group) -> float:
        return column_xs(g)[-1]

    def group_height(g: Group) -> float:
        h = 0.0
        for row in g:
            h = h + max_(*(f.tall for f in row))
        return h + V_GAP * (len(g) - 1)

    frames = [f for g in groups for row in g for f in row]
    if alone:
        f = frames[0]
        # A marker on the frame's own corner reaches 9 px past it.
        room = 9 if any(mx == f.w and my == 0 for _n, mx, my in f.markers) else 0
        return Overview(r(max_(f.outer, f.w + room)), r(f.tall + room), layout)

    # Groups go left to right in bands. A group that would make the canvas wider than allowed
    # starts a new band below (spec section 7.4).
    bands: list[list[Group]] = []
    x = float(MARGIN)
    for g in groups:
        w = group_width(g)
        if not bands or (len(bands[-1]) > 0 and x + w + MARGIN > CANVAS):
            bands.append([g])
            x = MARGIN + w + H_GAP
        else:
            bands[-1].append(g)
            x += w + H_GAP
    band_of: dict[int, int] = {}
    for b, band in enumerate(bands):
        for g in band:
            for row in g:
                for f in row:
                    band_of[id(f)] = b

    def place(lanes: list[float]) -> None:
        top = MARGIN + (lanes[0] if lanes else 0) + TITLE
        for b, band in enumerate(bands):
            if b > 0:
                top += H_GAP + (lanes[b] if b < len(lanes) else 0)
            x = float(MARGIN)
            band_h = 0.0
            for g in band:
                y = top
                cols = column_xs(g)
                for row in g:
                    rh = 0.0
                    for j, f in enumerate(row):
                        f.x = r(x + cols[j])
                        f.y = r(y)
                        rh = max_(rh, f.tall)
                    y += rh + V_GAP
                x += group_width(g) + H_GAP
                band_h = max_(band_h, group_height(g))
            top += band_h

    # Lanes are counted with the frames placed, then the bands move apart to make room for them.
    # The count depends only on where frames are across, so one count serves both passes.
    place([])
    if flows:
        lanes = _count_lanes(doc, all_, bands, band_of, base_frame, extra_frame, column_xs)
        if any(n > 0 for n in lanes):
            place(lanes)
    width = 0.0
    height = 0.0
    for f in frames:
        width = max_(width, f.x + f.outer)
        height = max_(height, f.y + f.tall)
    return Overview(r(width + MARGIN), r(height + MARGIN), layout)


def _ancestor_overlay(n: Node, screen: Node) -> Node | None:
    for o in screen.get("children", []):
        if o["type"] in OVERLAYS and _contains(o, n):
            return o
    return None


def _contains(a: Node, b: Node) -> bool:
    if a is b:
        return True
    return any(_contains(c, b) for c in a.get("children", []))


def _count_lanes(
    doc: dict[str, Any],
    all_: list[Walked],
    bands: list[list[Group]],
    band_of: dict[int, int],
    base_frame: dict[int, Placed],
    extra_frame: dict[int, Placed],
    column_xs: Any,
) -> list[float]:
    """How tall the lanes above each band are, as the reference implementation's routing counts them."""
    # The gaps on each side of each frame, within its band, as (band, a, b).
    left_gap: dict[int, tuple[int, float, float]] = {}
    right_gap: dict[int, tuple[int, float, float]] = {}
    for band, groups in enumerate(bands):
        prev_group_right = 0.0
        for gi, g in enumerate(groups):
            left = g[0][0].x
            cols = column_xs(g)
            n = len(cols) - 1

            def col_left(j: int, left: float = left, cols: list[float] = cols) -> float:
                return left + cols[j]

            def col_right(j: int, left: float = left, cols: list[float] = cols, n: int = n) -> float:
                return col_left(j, left, cols) - H_GAP if j + 1 < n else left + cols[n]

            group_right = col_right(n - 1)
            next_group_left = groups[gi + 1][0][0].x if gi + 1 < len(groups) else group_right + H_GAP
            for row in g:
                for j, f in enumerate(row):
                    left_gap[id(f)] = (band, col_right(j - 1) if j > 0 else prev_group_right, col_left(j))
                    right_gap[id(f)] = (band, col_right(j), col_left(j + 1) if j + 1 < n else next_group_left)
            prev_group_right = group_right

    # Every link, in order: element links in a depth-first walk of each screen, then flows.
    plans: list[tuple[Placed, Placed, bool]] = []
    for w in all_:
        n = w.node
        if "link" not in n:
            continue
        overlay = _ancestor_overlay(n, w.screen)
        if overlay is not None:
            from_ = base_frame.get(id(w.screen)) if has(overlay, "open") else extra_frame.get(id(overlay))
        else:
            from_ = base_frame.get(id(w.screen))
        target = next((t.node for t in all_ if t.node.get("id") == n["link"]["to"]), None)
        if from_ is None or target is None:
            continue
        if target["type"] in OVERLAYS:
            if has(target, "open"):
                continue  # a link to an open overlay is not drawn
            to = extra_frame.get(id(target))
        else:
            to = base_frame.get(id(target))
        if to is None or to is from_:
            continue
        scope = (
            _collect(from_.frame.overlay)
            if from_.frame.overlay is not None and overlay is not None
            else frame_elements(from_.frame)
        )
        if not any(lay.node is n for lay in scope):
            continue
        label = n["link"].get("label")
        plans.append((from_, to, label is not None and label != ""))
    for fl in doc.get("flows", []):
        fs = next((s for s in doc["screens"] if s.get("id") == fl["from"]), None)
        ts = next((s for s in doc["screens"] if s.get("id") == fl["to"]), None)
        from_ = base_frame.get(id(fs)) if fs is not None else None
        to = base_frame.get(id(ts)) if ts is not None else None
        if from_ is None or to is None or from_ is to:
            continue
        label = fl.get("label")
        plans.append((from_, to, label is not None and label != ""))

    # Gaps in different bands are different gaps; the left margin is one gap for the whole canvas.
    def key(g: tuple[int, float, float]) -> str:
        return "margin" if g[1] == 0 else f"{g[0]}:{g[1]}:{g[2]}"

    lanes: list[float] = [0.0 for _ in bands]
    for s, t, labelled in plans:
        if t.x >= s.x + s.outer:
            dir_right, overlap = True, False
        elif t.x + t.outer <= s.x:
            dir_right, overlap = False, False
        else:
            dir_right, overlap = False, True
        gs = right_gap[id(s)] if dir_right else left_gap[id(s)]
        gt = left_gap[id(t)] if dir_right or overlap else right_gap[id(t)]
        # An arrow with a label always runs through a lane.
        if key(gs) == key(gt) and not labelled:
            continue
        bs = band_of.get(id(s), 0)
        bt = band_of.get(id(t), 0)
        if bt < bs or bt > bs + 1:
            # Out of its own band by the lane next to it, along the left margin, then in.
            out_band = bs if bt < bs else bs + 1
            lanes[out_band] += LANE
        lanes[bt] += LABELLED_LANE if labelled else LANE
    return lanes
