"""Chizma PDF (add-drawing-sheet): the constructions of a Loyiha as a drawing sheet to one scale with sizes and a
title block, then the data the workshop works from: bars, cut list, glass, other materials. No prices.

Drawn from the stored design and engine output, so the paper shows what will be cut. `build_pdf` gets plain
data and knows nothing about HTTP or the database.
"""

from __future__ import annotations

import io
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from apps.konstruktor.engine import LAMBRI_WIDTH, SIDE_HUNG, Params, is_shtulp, part_edges, sash_edges

FONT, BOLD = "RomboSheet", "RomboSheet-Bold"
_FONTS = Path(__file__).parent / "fonts"

INK = colors.HexColor("#1b1b1b")
MUTED = colors.HexColor("#6b6b6b")
LINE = colors.HexColor("#c9c9c9")
DIM = colors.HexColor("#00795c")
GLASS = colors.HexColor("#cfe6f5")
PANEL = colors.HexColor("#e6e2da")
PROFILE = colors.white
ARROW = colors.HexColor("#1f5f99")
FIXED = colors.HexColor("#d64545")
HEAD = colors.HexColor("#f1f1ef")
WARN = colors.HexColor("#9a5b00")

MARGIN = 8 * mm
SIDE = 52 * mm  # title block
ROW = 5 * mm  # one row of sizes
RAIL_STEP = 1.5 * mm  # plan view: distance between rails on paper, not to scale
GAP = 7 * mm
MAX_PER_PAGE, MIN_SCALE, MAX_SCALE = 6, 1 / 80, 1 / 10

ROLE_LABEL = {"frame": "Rom (L)", "sash": "Tabaqa (Z)", "door_sash": "Eshik tabaqasi",
              "sliding_sash": "Razdvijnoy tabaqa", "mullion": "Impost (T)", "door_mullion": "Eshik imposti",
              "shtulp": "Shtulp", "bead": "Shtapik", "reinforcement": "Armatura", "threshold": "Ostona (porog)",
              "extender": "Kengaytirgich", "connector": "Biriktirgich", "adapter": "Adapter truba"}
SIDE_NAME = {"left": "chap", "right": "o'ng", "top": "yuqori", "bottom": "past"}
JOIN_LABEL = {"connector": "Biriktirgich", "adapter": "Adapter truba"}
GRID_KIND = {"wide": "keng", "narrow": "tor"}
JOIN_BAND = 2.4 * mm  # a joint with the next construction on paper: not to scale
SASH_LABEL = {"turn": "Burilma", "tilt": "Fortochka", "tilt_turn": "Burilma-qiyalama", "door": "Eshik",
              "sliding": "Razdvijnoy"}
HINGE_LABEL = {"left": "chap", "right": "o'ng", "top": "tepa", "bottom": "past"}
LAMBRI_DIR = {"h": "yotiq", "v": "tik"}  # strips lying / standing
FILL_LABEL = {"panel": "Panel", "lambri": "Lambri"}
VIEW = "Ichkaridan ko'rinish"  # the side the handles are on; hinge sides are named from here
DIMS = ("all", "overall", "none")  # size rows on the drawing: every part, the outer size only, nothing


@dataclass
class Item:
    """One construction, ready to draw. `result` is the stored engine output."""

    code: str
    name: str
    count: int
    system: str
    design: dict
    result: dict
    params: Params


@dataclass
class SheetData:
    number: str  # Loyiha code
    title: list[tuple[str, str]]  # title block rows
    specs: list[tuple[str, str]]  # glass, profile colour, shotlandka
    items: list[Item]
    summary: dict  # services.price_lines
    glass_names: dict[int, str] = field(default_factory=dict)
    sill_names: dict[int, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    dims: str = "all"  # one of DIMS; the data pages always have every size


def _register_fonts() -> None:
    if FONT not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(FONT, str(_FONTS / "DejaVuSansCondensed.ttf")))
        pdfmetrics.registerFont(TTFont(BOLD, str(_FONTS / "DejaVuSansCondensed-Bold.ttf")))
        pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=BOLD, italic=FONT, boldItalic=BOLD)


def num(v: float, digits: int = 2) -> str:
    """766.666 → "766.67", 940.0 → "940"."""
    s = f"{float(v):.{digits}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def filling_name(g: dict, names: dict[int, str]) -> str:
    """What a row of `result.glass` or `result.fills` is called; lambri with its strip width and direction."""
    strips = g.get("lambri")
    if strips:
        return f"Lambri {num(strips['width'], 1)} mm, {LAMBRI_DIR.get(strips['dir'], '')}"
    return FILL_LABEL.get(g.get("fill"), "") or names.get(g.get("item")) or "Oyna"


# ------------------------------------------------------------------ geometry (mm, y down, pure)


@dataclass
class Chain:
    """A row of sizes: where it starts and its parts."""

    start: float
    sizes: list[float]
    near: bool  # the first edge (top / left) rather than the far one

    @property
    def end(self) -> float:
        return self.start + sum(self.sizes)


@dataclass
class Layout:
    leaves: list[dict]  # rectangle, what the profiles take on each side, filling, own sash
    framed: list[dict]  # sashes that hold imposts: their first cell, outer box and the opening inside
    shtulps: list[tuple[float, float, float, float]]
    across: list[Chain]
    down: list[Chain]


def layout(design: dict, p: Params) -> Layout:
    """What to draw, and the size chains along the width and the height."""
    width, height = float(design["w"]), float(design["h"])
    leaves: list[dict] = []
    framed: list[dict] = []
    shtulps: list[tuple] = []
    across: list[Chain] = []
    down: list[Chain] = []

    def add(chains, start, sizes, near):
        same = any(abs(c.start - start) < 0.5 and c.near == near and len(c.sizes) == len(sizes)
                   and all(abs(a - b) < 0.5 for a, b in zip(c.sizes, sizes, strict=True)) for c in chains)
        if not same:
            chains.append(Chain(start, sizes, near))

    def walk(cell, x, y, w, h, edges, in_sash=False):
        sash = cell.get("sash") or None
        if cell.get("split"):
            if sash:
                left, top, right, bottom = (e - p.sash_overlap for e in edges)
                edges, in_sash = sash_edges(edges, p), True
                framed.append({"sash": sash, "first": len(leaves) + 1, "outer": (x + left, y + top, w - left - right, h - top - bottom),
                               "inner": (x + edges[0], y + edges[1], w - edges[0] - edges[2], h - edges[1] - edges[3])})
            sizes = [float(s) for s in cell["sizes"]]
            pos = 0.0
            if cell["split"] == "v":
                add(across, x, sizes, near=y < 0.5 and y + h < height - 0.5)
                for i, (s, child) in enumerate(zip(sizes, cell["cells"], strict=True)):
                    walk(child, x + pos, y, s, h, part_edges(cell, i, edges, p), in_sash)
                    pos += s
                    if is_shtulp(cell, i):
                        wide = max(p.shtulp_gap, p.sash_width * 0.45)
                        top, bottom = edges[1] - p.sash_overlap, edges[3] - p.sash_overlap
                        shtulps.append((x + pos - wide / 2, y + top, wide, h - top - bottom))
            else:
                add(down, y, sizes, near=x < 0.5)
                for i, (s, child) in enumerate(zip(sizes, cell["cells"], strict=True)):
                    walk(child, x, y + pos, w, s, part_edges(cell, i, edges, p), in_sash)
                    pos += s
            return
        if sash and sash["type"] == "sliding":
            n = sash["panels"]
            add(across, x, [w / n] * n, near=y < 0.5 and y + h < height - 0.5)
        leaves.append({"x": x, "y": y, "w": w, "h": h, "fill": cell.get("fill") or "glass", "sash": sash,
                       "edges": edges, "in_sash": in_sash, "lambri": cell.get("lambri") or {}, "grid": cell.get("grid")})

    walk(design.get("root") or {"fill": "glass"}, 0.0, 0.0, width, height, (p.frame_width,) * 4)
    return Layout(leaves, framed, shtulps, across, down)


def stack(chains: list[Chain]) -> list[list[Chain]]:
    """Rows of chains that do not run into each other; short ones closest to the drawing."""
    rows: list[list[Chain]] = []
    for c in sorted(chains, key=lambda c: (c.end - c.start, c.start)):
        for row in rows:
            if all(c.end <= o.start + 0.5 or c.start >= o.end - 0.5 for o in row):
                row.append(c)
                break
        else:
            rows.append([c])
    return rows


class Plan:
    """A construction with the paper space its sizes need around it."""

    def __init__(self, item: Item, dims: str = "all", glass_names: dict[int, str] | None = None):
        self.item, self.dims = item, dims
        self.w, self.h = float(item.design["w"]), float(item.design["h"])
        self.layout = layout(item.design, item.params)
        self.leaves = self.layout.leaves
        across, down = (self.layout.across, self.layout.down) if dims == "all" else ([], [])
        self.top = stack([c for c in across if c.near])
        self.bottom = stack([c for c in across if not c.near])
        self.left = stack([c for c in down if c.near])
        self.right = stack([c for c in down if not c.near])
        # by cell: what fills it and its cut size; the panels of a sliding cell are alike
        self.panes: dict[int, tuple[str, str]] = {}
        for g in (*item.result.get("glass", []), *item.result.get("fills", [])):
            self.panes.setdefault(g["cell"], (f"{num(g['w'], 1)} × {num(g['h'], 1)}", filling_name(g, glass_names or {})))
        self.rails = [c["rails"] if c.get("rails") else None for c in item.result.get("cells", [])]
        bands = [max(r) for r in self.rails if r]
        self.plan_height = sum(b * RAIL_STEP + 2 * mm for b in bands) + (1.5 * mm if bands else 0)
        design = item.design
        rise = float((design.get("arch") or {}).get("h") or 0)
        self.rise = rise
        self.radius = (self.w * self.w / 4 + rise * rise) / (2 * rise) if rise else 0.0
        self.ext = {k: float(v) for k, v in (design.get("extenders") or {}).items()}
        self.joins = dict(design.get("joins") or {})
        self.threshold = bool(design.get("threshold"))
        band = {k: JOIN_BAND if k in self.joins else 0 for k in ("left", "right", "top", "bottom")}
        outer = 0 if dims == "none" else 1
        wide = outer and bool(self.ext.get("left") or self.ext.get("right"))
        tall = outer and bool(self.ext.get("top") or self.ext.get("bottom"))
        arch_row = ROW if rise and outer else 0
        self.pad_top = 6 * mm + self.plan_height + ROW * len(self.top) + (1 * mm if self.top else 0) + band["top"]
        self.pad_bottom = ROW * (len(self.bottom) + outer + wide) + 1 * mm + band["bottom"]
        self.pad_left = ROW * (len(self.left) + outer + tall) + 1 * mm + band["left"] + arch_row
        self.pad_right = ROW * len(self.right) + 1 * mm + band["right"]
        # extenders are to scale: the frame plus them must fit
        self.span_w = self.w + self.ext.get("left", 0) + self.ext.get("right", 0)
        self.span_h = self.h + self.ext.get("top", 0) + self.ext.get("bottom", 0)

    def curve_y(self, x: float, inset: float = 0.0) -> float:
        """mm from the frame top down to the arch `inset` mm inside the outer curve, at x."""
        r = self.radius - inset
        dx = min(abs(x - self.w / 2), r)
        return self.radius - (max(r * r - dx * dx, 0.0)) ** 0.5

    def sash_height(self, n: int) -> float | None:
        """Of the sash cell n belongs to, as it was calculated: the system's numbers may have changed since."""
        cells = self.item.result.get("cells", [])
        return (cells[n - 1].get("sash_size") or [None, None])[1] if n <= len(cells) else None

    def scale_in(self, bw: float, bh: float) -> float:
        return min((bw - self.pad_left - self.pad_right) / self.span_w, (bh - self.pad_top - self.pad_bottom) / self.span_h)


def arrange(plans: list[Plan], width: float, height: float) -> tuple[float, int]:
    """(pt per mm, columns) giving the largest common scale."""
    best = (0.0, 1)
    for cols in range(1, len(plans) + 1):
        rows = -(-len(plans) // cols)
        bw, bh = (width - GAP * (cols - 1)) / cols, (height - GAP * (rows - 1)) / rows
        s = min(p.scale_in(bw, bh) for p in plans)
        if s > best[0]:
            best = (s, cols)
    return min(best[0], MAX_SCALE * mm), best[1]


def paginate(plans: list[Plan], width: float, height: float) -> list[list[Plan]]:
    pages, rest = [], plans
    while rest:
        take = 1
        for n in range(min(MAX_PER_PAGE, len(rest)), 1, -1):
            if arrange(rest[:n], width, height)[0] >= MIN_SCALE * mm:
                take = n
                break
        pages.append(rest[:take])
        rest = rest[take:]
    return pages


# ------------------------------------------------------------------ drawing one construction


def _fit(text: str, font: str, size: float, width: float, least: float = 4.5) -> float:
    w = pdfmetrics.stringWidth(text, font, size)
    return size if w <= width or not w else max(least, size * width / w)


def _clip(text: str, font: str, size: float, width: float) -> str:
    if pdfmetrics.stringWidth(text, font, size) <= width:
        return text
    while text and pdfmetrics.stringWidth(text + "…", font, size) > width:
        text = text[:-1]
    return text + "…"


def _arrow(c, x, y, dx, dy, size=1.5 * mm, spread=0.2) -> None:
    """A filled arrow head with its tip at (x, y) pointing along (dx, dy)."""
    p = c.beginPath()
    p.moveTo(x, y)
    p.lineTo(x - dx * size - dy * size * spread, y - dy * size - dx * size * spread)
    p.lineTo(x - dx * size + dy * size * spread, y - dy * size + dx * size * spread)
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def _size_across(c, x1, x2, y, label, *, edge, bold=False) -> None:
    c.setStrokeColor(DIM)
    c.setFillColor(DIM)
    c.setLineWidth(0.4)
    c.line(x1, y, x2, y)
    beyond = -0.8 * mm if y < edge else 0.8 * mm
    for x in (x1, x2):
        c.line(x, edge, x, y + beyond)
    head = min(1.5 * mm, (x2 - x1) / 4)
    _arrow(c, x1, y, -1, 0, head)
    _arrow(c, x2, y, 1, 0, head)
    font = BOLD if bold else FONT
    size = _fit(label, font, 7.5 if bold else 7, x2 - x1 - 1 * mm)
    c.setFont(font, size)
    c.setFillColor(INK)
    c.drawCentredString((x1 + x2) / 2, y + 0.9 * mm, label)


def _size_down(c, y1, y2, x, label, *, edge, bold=False) -> None:
    """y1 is the upper end. The text reads from below, as on a paper drawing."""
    c.setStrokeColor(DIM)
    c.setFillColor(DIM)
    c.setLineWidth(0.4)
    c.line(x, y1, x, y2)
    beyond = -0.8 * mm if x < edge else 0.8 * mm
    for y in (y1, y2):
        c.line(edge, y, x + beyond, y)
    head = min(1.5 * mm, (y1 - y2) / 4)
    _arrow(c, x, y1, 0, 1, head)
    _arrow(c, x, y2, 0, -1, head)
    font = BOLD if bold else FONT
    size = _fit(label, font, 7.5 if bold else 7, y1 - y2 - 1 * mm)
    c.saveState()
    c.translate(x - 0.9 * mm, (y1 + y2) / 2)
    c.rotate(90)
    c.setFont(font, size)
    c.setFillColor(INK)
    c.drawCentredString(0, 0, label)
    c.restoreState()


def _mitres(c, outer, inner) -> None:
    """The 45° joints of a frame or a sash: from its outer corners to its inner ones. Both are (x, y, w, h) on paper."""
    (x, y, w, h), (ix, iy, iw, ih) = outer, inner
    c.setStrokeColor(INK)
    c.setLineWidth(0.3)
    c.lines([(x, y, ix, iy), (x + w, y, ix + iw, iy), (x, y + h, ix, iy + ih), (x + w, y + h, ix + iw, iy + ih)])


def handle_height(sash: dict, height: float) -> float | None:
    """mm from the sash bottom; None for a sash whose handle is not on its side."""
    if sash["type"] not in SIDE_HUNG:
        return None
    at = (sash.get("handle") or {}).get("at", "middle")
    return height / 2 if at == "middle" else float(at)


def _meets(a: tuple, b: tuple) -> bool:
    """Whether two boxes (x, y, w, h) overlap."""
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _handle(c, sash, outer, inner, s, height: float | None, taken: list[tuple]) -> None:
    """The handle opposite the hinges, with its height. `outer`, `inner`: the sash and its opening on paper;
    `height`: the sash's, mm. The number keeps clear of the boxes in `taken` and joins them."""
    (x, y, w, h), (ix, _, iw, _) = outer, inner
    b = ix - x  # visible sash width
    thick, long = max(b * 0.45, 0.5 * mm), max(b * 2, 2.6 * mm)
    c.setFillColor(INK)
    at = handle_height(sash, height or h / s)
    if at is None:  # tilt: in the middle of the side that opens
        cy = y + b / 2 if sash.get("hinge") == "top" else y + h - b / 2
        c.rect(x + w / 2 - long / 2, cy - thick / 2, long, thick, stroke=0, fill=1)
        return
    left = sash.get("hinge", "left") == "right"
    cx, cy = (x + b / 2 if left else x + w - b / 2), y + at * s
    low = min(max(cy - long / 2, y), y + h - long)  # the glyph stays on the sash, the number is exact
    c.rect(cx - thick / 2, low, thick, long, stroke=0, fill=1)
    text, size = num(at, 1), 5.5
    need = pdfmetrics.stringWidth(text, FONT, size) + 1.2 * mm
    if need + 1.5 * mm > iw:
        return
    lowest, highest = y + b + 1.8 * mm, y + h - b - 1.8 * mm
    cy = min(max(cy, lowest), highest)
    nx = ix + 0.7 * mm if left else ix + iw - need - 0.7 * mm
    # the nearest free place beside the handle; none in a very low sash: the number is in the data pages
    spots = (cy + sign * k * 0.4 * mm for k in range(16) for sign in (1, -1))
    note = next((box for box in ((nx, v - 1.3 * mm, need, 2.6 * mm) for v in spots if lowest <= v <= highest)
                 if not any(_meets(box, t) for t in taken)), None)
    if note is None:
        return
    taken.append(note)
    c.setFillColor(colors.white)
    c.setStrokeColor(MUTED)
    c.setLineWidth(0.25)
    c.rect(*note, stroke=1, fill=1)
    c.setFillColor(INK)
    c.setFont(FONT, size)
    c.drawCentredString(note[0] + need / 2, note[1] + 1.3 * mm - size * 0.35, text)


PANE_LEAST = 9 * mm  # lowest opening with room for the size and name at its foot


def _centre(y, h) -> float:
    """Where the mark in the middle of a pane goes: a little up in a low one, clear of the text at its foot."""
    return y + h / 2 if h < PANE_LEAST else max(y + h / 2, y + 7.3 * mm)


def _pane(c, size: str, name: str, fill: str, x, y, w, h, taken: list[tuple]) -> None:
    """Cut size and name of the filling at the foot of its opening. Left out where it has no room or would cover
    something else (`taken`): the data pages have it."""
    room = w - 2 * mm
    if h < PANE_LEAST or pdfmetrics.stringWidth(size, BOLD, 4.8) > room:
        return
    fs = _fit(size, BOLD, 6, room, 4.8)
    fn = _fit(name, FONT, 5.5, room, 4.5)
    name = _clip(name, FONT, fn, room)
    wide = max(pdfmetrics.stringWidth(size, BOLD, fs), pdfmetrics.stringWidth(name, FONT, fn)) + 1 * mm
    bx, by, bh = x + w / 2 - wide / 2, y + 0.7 * mm, 5 * mm
    if any(_meets((bx, by, wide, bh), t) for t in taken):
        return
    c.setFillColor(GLASS if fill == "glass" else PANEL)  # hides the opening lines behind the text
    c.rect(bx, by, wide, bh, stroke=0, fill=1)
    c.setFillColor(INK)
    c.setFont(BOLD, fs)
    c.drawCentredString(x + w / 2, y + 3.6 * mm, size)
    c.setFillColor(MUTED)
    c.setFont(FONT, fn)
    c.drawCentredString(x + w / 2, y + 1.3 * mm, name)


def _filling(c, fill, x, y, w, h, lambri: dict | None = None, s: float = 0, grid: dict | None = None) -> None:
    """A lambri filling shows its strips to scale (`s` = paper per mm), from the bottom or the left: the last one,
    cut narrower, is at the top or on the right. A glass grid («Шотланка») shows its bars."""
    c.setStrokeColor(INK)
    c.setLineWidth(0.35)
    c.setFillColor(GLASS if fill == "glass" else PANEL)
    c.rect(x, y, w, h, stroke=1, fill=1)
    if fill == "glass" and grid:
        rows, cols = grid.get("rows", 1), grid.get("cols", 1)
        c.setStrokeColor(MUTED)
        c.setLineWidth(0.9 if grid.get("kind") == "wide" else 0.5)
        c.lines([(x + w * k / cols, y, x + w * k / cols, y + h) for k in range(1, cols)]
                + [(x, y + h * k / rows, x + w, y + h * k / rows) for k in range(1, rows)])
    if fill == "lambri":
        lambri = lambri or {}
        step = max(float(lambri.get("width") or LAMBRI_WIDTH) * s, 0.8 * mm) if s else 2 * mm
        across = w if lambri.get("dir") == "v" else h
        c.setStrokeColor(LINE)
        pos = step
        while pos < across - 0.05 * mm:
            if lambri.get("dir") == "v":
                c.line(x + pos, y, x + pos, y + h)
            else:
                c.line(x, y + pos, x + w, y + pos)
            pos += step


def _opening_marks(c, sash, x, y, w, h, taken: list[tuple]) -> None:
    """Lines meet at the hinge side, as in the editor; solid when it opens outwards, dashed inwards."""
    kind, hinge = sash["type"], sash.get("hinge", "left")
    c.setStrokeColor(ARROW)
    c.setLineWidth(0.45)
    if not sash.get("out"):
        c.setDash(3, 2)
    if kind in ("turn", "tilt_turn", "door"):
        apex, far = (x + w, x) if hinge == "right" else (x, x + w)
        c.line(far, y, apex, y + h / 2)
        c.line(far, y + h, apex, y + h / 2)
    if kind in ("tilt", "tilt_turn"):
        top = kind == "tilt" and hinge == "top"
        apex, far = (y + h, y) if top else (y, y + h)
        c.line(x, far, x + w / 2, apex)
        c.line(x + w, far, x + w / 2, apex)
    c.setDash()
    _net_mark(c, sash, x, y + h, w, taken)


def _net_mark(c, sash, x, top, w, taken: list[tuple]) -> None:
    """"M" in the upper right corner, as in the editor: this sash gets a mosquito net."""
    if sash.get("net"):
        c.setFillColor(INK)
        c.setFont(BOLD, 7)
        y = top - (3.2 if w > 9.5 * mm else 6.2) * mm  # under the cell number when there is no room beside it
        c.drawRightString(x + w - 1 * mm, y, "M")
        taken.append((x + w - 3.2 * mm, y - 0.2 * mm, 2.4 * mm, 2.4 * mm))


def _tag(c, text, x, y, w, h, taken: list[tuple]) -> None:
    """The cell number the data pages refer to, in the upper left corner of the filling."""
    size = 5.5
    need = pdfmetrics.stringWidth(text, BOLD, size) + 1.6 * mm
    if need > w or h < 4 * mm:
        return
    c.setFillColor(colors.white)
    c.setStrokeColor(MUTED)
    c.setLineWidth(0.25)
    c.roundRect(x + 0.7 * mm, y + h - 3.5 * mm, need, 2.8 * mm, 0.8 * mm, stroke=1, fill=1)
    c.setFillColor(INK)
    c.setFont(BOLD, size)
    c.drawCentredString(x + 0.7 * mm + need / 2, y + h - 2.8 * mm, text)
    taken.append((x + 0.7 * mm, y + h - 3.5 * mm, need, 2.8 * mm))


def _leaf(c, plan: Plan, n: int, leaf: dict, ox: float, oy: float, s: float, taken: list[tuple], handles: list[tuple]) -> list[tuple]:
    """(ox, oy) is the upper left corner of the frame on paper. Returns the boxes of its filling on paper; its marks go
    into `taken` and its handle into `handles`, to draw when all marks are known."""
    p, inset = plan.item.params, leaf["edges"]
    x, y = leaf["x"] + inset[0], leaf["y"] + inset[1]
    w = max(leaf["w"] - inset[0] - inset[2], 1)
    h = max(leaf["h"] - inset[1] - inset[3], 1)
    sash = leaf["sash"]

    def paper(x, y, w, h):
        return ox + x * s, oy - (y + h) * s, w * s, h * s

    if not sash:
        box = paper(x, y, w, h)
        _filling(c, leaf["fill"], *box, leaf["lambri"], s, leaf.get("grid"))
        if leaf["fill"] == "glass" and not leaf["in_sash"]:
            cx, cy, r = box[0] + box[2] / 2, _centre(box[1], box[3]), 1.1 * mm
            c.setStrokeColor(FIXED)
            c.setLineWidth(1)
            c.line(cx - r, cy - r, cx + r, cy + r)
            c.line(cx - r, cy + r, cx + r, cy - r)
        tag = box
        if plan.rise and leaf["y"] < 0.5:  # under the arch: the number goes below the curve at both its ends
            low = max(plan.curve_y(x + 0.7 * mm / s, p.frame_width), plan.curve_y(x + 6 * mm / s, p.frame_width))
            top = oy - (low * s + 0.6 * mm)
            tag = (box[0], box[1], box[2], max(min(box[3], top - box[1]), 0))
        _tag(c, str(n), *tag, taken)
        return [box]

    if sash["type"] == "sliding":
        panels, boxes = sash["panels"], []
        pw = w / panels
        for k in range(panels):
            px, py, pww, phh = paper(x + k * pw, y, pw, h)
            c.setStrokeColor(INK)
            c.setFillColor(PROFILE)
            c.setLineWidth(0.6)
            c.rect(px, py, pww, phh, stroke=1, fill=1)
            b = min(p.sash_width, pw / 4, h / 4) * s
            boxes.append((px + b, py + b, pww - 2 * b, phh - 2 * b))
            _mitres(c, (px, py, pww, phh), boxes[-1])
            _filling(c, leaf["fill"], *boxes[-1], leaf["lambri"], s, leaf.get("grid"))
            cx, cy, half = px + pww / 2, _centre(py + b, phh - 2 * b), min(2.6 * mm, (pww - 2 * b) * 0.38)
            c.setStrokeColor(ARROW)
            c.setFillColor(ARROW)
            c.setLineWidth(0.9)
            c.line(cx - half * 0.7, cy, cx + half * 0.7, cy)
            _arrow(c, cx - half, cy, -1, 0, half * 0.7, 0.45)
            _arrow(c, cx + half, cy, 1, 0, half * 0.7, 0.45)
            _tag(c, f"{n}.{k + 1}", *boxes[-1], taken)
        _net_mark(c, sash, boxes[-1][0], boxes[-1][1] + boxes[-1][3], boxes[-1][2], taken)
        return boxes

    o = p.sash_overlap
    sx, sy, sw, sh = x - o, y - o, w + 2 * o, h + 2 * o
    c.setStrokeColor(INK)
    c.setFillColor(PROFILE)
    c.setLineWidth(0.6)
    outer = paper(sx, sy, sw, sh)
    c.rect(*outer, stroke=1, fill=1)
    b = min(p.sash_width, sw / 3, sh / 3)
    box = paper(sx + b, sy + b, sw - 2 * b, sh - 2 * b)
    _mitres(c, outer, box)
    _filling(c, leaf["fill"], *box, leaf["lambri"], s, leaf.get("grid"))
    _opening_marks(c, sash, *box, taken)
    handles.append((sash, outer, box, plan.sash_height(n)))
    _tag(c, str(n), *box, taken)
    return [box]


def _plan_view(c, plan: Plan, ox: float, top: float, s: float) -> None:
    """The sliding panels from above, each on its rail; thickness is not to scale."""
    y = top
    for leaf, rails in zip(plan.leaves, plan.rails, strict=False):
        if not rails:
            continue
        pw = leaf["w"] / len(rails)
        c.setStrokeColor(INK)
        c.setLineWidth(0.45)
        for k, rail in enumerate(rails):
            # a panel reaches a little under its neighbour on another rail
            before = 0.6 * mm if k and rails[k - 1] != rail else 0
            after = 0.6 * mm if k + 1 < len(rails) and rails[k + 1] != rail else 0
            x1, x2 = ox + (leaf["x"] + k * pw) * s - before, ox + (leaf["x"] + (k + 1) * pw) * s + after
            py = y - rail * RAIL_STEP
            c.setFillColor(PROFILE)
            c.rect(x1, py, x2 - x1, RAIL_STEP * 0.8, stroke=1, fill=1)
            c.setFillColor(INK)
            c.rect(x1 + 0.8 * mm, py + RAIL_STEP * 0.3, max(x2 - x1 - 1.6 * mm, 0.1), RAIL_STEP * 0.2, stroke=0, fill=1)
        y -= max(rails) * RAIL_STEP + 2 * mm


def _outline(c, plan: Plan, ox: float, oy: float, s: float, inset: float):
    """The arched frame (inset 0) or its inner edge as a closed path on paper: bottom, sides, the curve in steps."""
    w, h = plan.w, plan.h
    x1, x2 = inset, w - inset
    path = c.beginPath()
    path.moveTo(ox + x1 * s, oy - (h - inset) * s)
    steps = 48
    for k in range(steps + 1):
        xx = x1 + (x2 - x1) * k / steps
        path.lineTo(ox + xx * s, oy - plan.curve_y(xx, inset) * s)
    path.lineTo(ox + x2 * s, oy - (h - inset) * s)
    path.close()
    return path


def _outside(c, plan: Plan, ox: float, oy: float, s: float) -> None:
    """Frame extenders to scale with their width, and joints as a hatched band beyond them (D2, D4)."""
    ext, w, h = plan.ext, plan.w, plan.h
    el, er, et, eb = (ext.get(k, 0) for k in ("left", "right", "top", "bottom"))
    top = plan.rise
    boxes = {"left": (-el, top, el, h - top), "right": (w, top, er, h - top),
             "top": (-el, -et, w + el + er, et), "bottom": (-el, h, w + el + er, eb)}

    def paper(r):
        x, y, bw, bh = r
        return ox + x * s, oy - (y + bh) * s, bw * s, bh * s

    for side, (x, y, bw, bh) in boxes.items():
        if not ext.get(side):
            continue
        r = paper((x, y, bw, bh))
        c.setStrokeColor(INK)
        c.setFillColor(PANEL)
        c.setLineWidth(0.4)
        c.rect(*r, stroke=1, fill=1)
        _band_text(c, f"+{num(ext[side], 1)}", r)
    for side, kind in plan.joins.items():
        px, py, pw, ph = paper(boxes[side])
        r = {"left": (px - JOIN_BAND, py, JOIN_BAND, ph), "right": (px + pw, py, JOIN_BAND, ph),
             "top": (px, py + ph, pw, JOIN_BAND), "bottom": (px, py - JOIN_BAND, pw, JOIN_BAND)}[side]
        c.setStrokeColor(MUTED)
        c.setFillColor(colors.white)
        c.setLineWidth(0.4)
        c.rect(*r, stroke=1, fill=1)
        c.saveState()
        p = c.beginPath()
        p.rect(*r)
        c.clipPath(p, stroke=0, fill=0)
        c.setLineWidth(0.25)
        x, y, bw, bh = r
        step = 1.2 * mm
        c.lines([(x + k * step, y, x + k * step - bh, y + bh) for k in range(int((bw + bh) / step) + 2)])
        c.restoreState()
        _band_text(c, JOIN_LABEL.get(kind, kind), r)


def _band_text(c, text: str, r: tuple) -> None:
    """Text along a band, upright on a tall one; left out when it does not fit."""
    x, y, w, h = r
    upright = h > w
    size = min(5.5, (w if upright else h) * 0.8)
    if size < 3.5 or pdfmetrics.stringWidth(text, FONT, size) > (h if upright else w) * 0.9:
        return
    c.saveState()
    c.translate(x + w / 2, y + h / 2)
    if upright:
        c.rotate(90)
    c.setFillColor(INK)
    c.setFont(FONT, size)
    c.drawCentredString(0, -size * 0.35, text)
    c.restoreState()


def draw_plan(c, plan: Plan, x: float, top: float, width: float, s: float) -> None:
    """Draws a construction into a box whose upper left corner is (x, top), centred across `width`."""
    it = plan.item
    ext = plan.ext
    total = plan.pad_left + plan.span_w * s + plan.pad_right
    ox = x + max((width - total) / 2, 0) + plan.pad_left + ext.get("left", 0) * s
    oy = top - plan.pad_top - ext.get("top", 0) * s
    right, bottom = ox + plan.w * s, oy - plan.h * s
    # how far what stands outside the frame reaches on paper: the size rows start beyond it
    out = {k: ext.get(k, 0) * s + (JOIN_BAND if k in plan.joins else 0) for k in ("left", "right", "top", "bottom")}

    caption = " · ".join(v for v in (it.code, it.name) if v) + (f"  × {it.count} dona" if it.count > 1 else "")
    c.setFillColor(INK)
    c.setFont(BOLD, 8)
    room = max(plan.w * s, width - (ox - x))
    c.drawString(ox, top - 3 * mm, _clip(caption, BOLD, 8, room))
    _plan_view(c, plan, ox, top - 5.5 * mm, s)

    f = it.params.frame_width
    _outside(c, plan, ox, oy, s)
    c.setStrokeColor(INK)
    c.setFillColor(PROFILE)
    c.setLineWidth(0.9)
    if plan.rise:
        c.drawPath(_outline(c, plan, ox, oy, s, 0), stroke=1, fill=1)
        c.setLineWidth(0.4)
        c.drawPath(_outline(c, plan, ox, oy, s, f), stroke=1, fill=0)
        if not plan.threshold:
            c.setLineWidth(0.3)
            c.lines([(ox, bottom, ox + f * s, bottom + f * s), (right, bottom, right - f * s, bottom + f * s)])
    else:
        c.rect(ox, bottom, plan.w * s, plan.h * s, stroke=1, fill=1)
        inner = (ox + f * s, bottom + f * s, (plan.w - 2 * f) * s, (plan.h - 2 * f) * s)
        _mitres(c, (ox, bottom, plan.w * s, plan.h * s), inner)
        if plan.threshold:  # the threshold is butt-joined: cover the bottom mitres
            c.setFillColor(PROFILE)
            c.rect(ox + 0.3, bottom + 0.3, plan.w * s - 0.6, f * s - 0.3, stroke=0, fill=1)
    if plan.threshold:
        c.setStrokeColor(INK)
        c.setFillColor(PANEL)
        c.setLineWidth(0.5)
        c.rect(ox + f * s, bottom, (plan.w - 2 * f) * s, f * s, stroke=1, fill=1)
        c.setLineWidth(0.3)
        c.lines([(ox + f * s, bottom, ox + f * s, bottom + f * s), (right - f * s, bottom, right - f * s, bottom + f * s)])
    if plan.rise:  # cells and imposts end at the curve
        c.saveState()
        c.clipPath(_outline(c, plan, ox, oy, s, f), stroke=0, fill=0)

    def box(r):
        return ox + r[0] * s, oy - (r[1] + r[3]) * s, r[2] * s, r[3] * s

    def profile(r):
        c.setStrokeColor(INK)
        c.setFillColor(PROFILE)
        c.setLineWidth(0.6)
        c.rect(*box(r), stroke=1, fill=1)

    for sash in plan.layout.framed:
        profile(sash["outer"])
        _mitres(c, box(sash["outer"]), box(sash["inner"]))
    taken: list[tuple] = []  # boxes of text and marks on paper
    handles: list[tuple] = []
    panes = [(n, leaf["fill"], _leaf(c, plan, n, leaf, ox, oy, s, taken, handles)) for n, leaf in enumerate(plan.leaves, 1)]
    for sash in plan.layout.framed:
        _opening_marks(c, sash["sash"], *box(sash["inner"]), taken)
        handles.append((sash["sash"], box(sash["outer"]), box(sash["inner"]), plan.sash_height(sash["first"])))
    for r in plan.layout.shtulps:
        profile(r)
    for sash, outer, inner, height in handles:
        _handle(c, sash, outer, inner, s, height, taken)
    for n, fill, boxes in panes:  # last: the marks of a divided sash run over its cells
        for b in boxes if n in plan.panes else ():
            _pane(c, *plan.panes[n], fill, *b, taken)
    if plan.rise:
        c.restoreState()
        c.setStrokeColor(INK)
        c.setLineWidth(0.4)
        c.drawPath(_outline(c, plan, ox, oy, s, f), stroke=1, fill=0)

    for rows, edge, sign in ((plan.top, oy, 1), (plan.bottom, bottom, -1)):
        for i, row in enumerate(rows):
            y = edge + sign * (out["top" if sign > 0 else "bottom"] + ROW * (i + (0.5 if sign > 0 else 1)))
            for ch in row:
                a = ch.start
                for size in ch.sizes:
                    _size_across(c, ox + a * s, ox + (a + size) * s, y, num(size), edge=edge)
                    a += size
    for rows, edge, sign in ((plan.left, ox, -1), (plan.right, right, 1)):
        for i, row in enumerate(rows):
            px = edge + sign * (out["left" if sign < 0 else "right"] + ROW * (i + 1)) - (0.5 * mm if sign > 0 else 0)
            for ch in row:
                a = ch.start
                for size in ch.sizes:
                    _size_down(c, oy - a * s, oy - (a + size) * s, px, num(size), edge=edge)
                    a += size
    if plan.dims != "none":
        low, side = bottom - out["bottom"] - ROW * (len(plan.bottom) + 1), ox - out["left"] - ROW * (len(plan.left) + 1)
        _size_across(c, ox, right, low, num(plan.w), edge=bottom, bold=True)
        _size_down(c, oy, bottom, side, num(plan.h), edge=ox, bold=True)
        el, er, et, eb = (ext.get(k, 0) for k in ("left", "right", "top", "bottom"))
        if el or er:  # with the extenders
            _size_across(c, ox - el * s, right + er * s, low - ROW, num(plan.w + el + er), edge=bottom - eb * s, bold=True)
        if et or eb:
            _size_down(c, oy + et * s, bottom - eb * s, side - ROW, num(plan.h + et + eb), edge=ox - el * s, bold=True)
        if plan.rise:  # the arch rise, beside the frame's left side
            at = side - ROW * (2 if et or eb else 1)
            _size_down(c, oy, oy - plan.rise * s, at, num(plan.rise), edge=ox)


# ------------------------------------------------------------------ pages


def _logo(c, x, y, width) -> None:
    """frontend/public/brand/rombo-logo.svg (220 × 48), same numbers; that file is the source."""
    s = width / 150
    c.saveState()
    c.translate(x, y)
    c.scale(s, s)
    c.setFillColor(colors.HexColor("#222222"))
    for rx, ry in ((2, 4), (26, 4), (2, 28)):
        c.roundRect(rx, 48 - ry - 18, 18, 18, 4, stroke=0, fill=1)
    p = c.beginPath()
    p.moveTo(26, 20)
    p.lineTo(38.5, 20)
    p.lineTo(44, 2)
    p.lineTo(31.5, 2)
    p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.setFont(BOLD, 25)
    c.drawString(54, 19, "Rombo")
    c.restoreState()


class DrawingPage(Flowable):
    def __init__(self, data: SheetData, plans: list[Plan], page: int, pages: int):
        super().__init__()
        self.data, self.plans, self.page, self.pages = data, plans, page, pages

    def wrap(self, aw, ah):
        self.width, self.height = aw, ah
        return aw, ah

    def draw(self):
        c, w, h = self.canv, self.width, self.height
        c.setStrokeColor(INK)
        c.setLineWidth(0.8)
        c.rect(0, 0, w, h, stroke=1, fill=0)
        c.line(SIDE, 0, SIDE, h)
        self._title_block(c, h)
        ax, aw, ah = SIDE + 5 * mm, w - SIDE - 9 * mm, h - 8 * mm
        s, cols = arrange(self.plans, aw, ah)
        rows = -(-len(self.plans) // cols)
        bh = (ah - GAP * (rows - 1)) / rows
        top = h - 4 * mm
        for r in range(rows):
            row = self.plans[r * cols:(r + 1) * cols]
            bw = (aw - GAP * (len(row) - 1)) / len(row)  # a short last row is centred
            for i, plan in enumerate(row):
                draw_plan(c, plan, ax + i * (bw + GAP), top - r * (bh + GAP), bw, s)
        c.setFillColor(INK)
        c.setFont(BOLD, 7)
        c.drawString(SIDE + 2 * mm, 1.5 * mm, VIEW)
        c.setFillColor(MUTED)
        c.setFont(FONT, 6)
        c.drawRightString(w - 2 * mm, 1.5 * mm, f"O'lchamlar mm · M 1:{round(mm / s)} · varaq {self.page}/{self.pages}")

    def _title_block(self, c, h):
        y, label_w, pad = h, 19 * mm, 1.5 * mm
        c.setLineWidth(0.5)
        value_style = ParagraphStyle("v", fontName=BOLD, fontSize=7.5, leading=9, textColor=INK)
        for label, value in (*self.data.title, *self.data.specs):
            p = Paragraph(escape(value or ""), value_style)
            _, ph = p.wrap(SIDE - label_w - 2 * pad, 40 * mm)
            rh = max(7.5 * mm, ph + 2 * pad)
            y -= rh
            c.setStrokeColor(INK)
            c.line(0, y, SIDE, y)
            c.line(label_w, y, label_w, y + rh)
            c.setFillColor(MUTED)
            c.setFont(FONT, 7)
            c.drawString(pad, y + rh / 2 - 2.5, label)
            p.drawOn(c, label_w + pad, y + (rh - ph) / 2)
        y -= 6 * mm
        c.setFont(FONT, 6.5)
        for kind, text in (("slide", "Razdvijnoy tabaqa"), ("fixed", "Qo'zg'almas oyna"),
                           ("open", "Ochiladi, uchi — lup tomoni"), ("out", "Uzluksiz chiziq — tashqariga")):
            mx = 5 * mm
            if kind == "slide":
                c.setStrokeColor(ARROW)
                c.setFillColor(ARROW)
                c.setLineWidth(0.9)
                c.line(mx - 1.5 * mm, y, mx + 1.5 * mm, y)
                _arrow(c, mx - 2.5 * mm, y, -1, 0, 1.6 * mm, 0.45)
                _arrow(c, mx + 2.5 * mm, y, 1, 0, 1.6 * mm, 0.45)
            elif kind == "fixed":
                c.setStrokeColor(FIXED)
                c.setLineWidth(1)
                r = 1.1 * mm
                c.line(mx - r, y - r, mx + r, y + r)
                c.line(mx - r, y + r, mx + r, y - r)
            else:
                c.setStrokeColor(ARROW)
                c.setLineWidth(0.45)
                if kind == "open":
                    c.setDash(2, 1.4)
                c.lines([(mx + 2 * mm, y - 1.5 * mm, mx - 2 * mm, y), (mx + 2 * mm, y + 1.5 * mm, mx - 2 * mm, y)])
                c.setDash()
            c.setFillColor(MUTED)
            c.drawString(9.5 * mm, y - 2, text)
            y -= 4.5 * mm
        # as many warnings as fit above the logo; the data pages have them all
        style = ParagraphStyle("w", fontName=FONT, fontSize=6.5, leading=8, textColor=WARN)
        for i, text in enumerate(self.data.warnings):
            p, more = Paragraph(escape(text), style), len(self.data.warnings) - i
            _, ph = p.wrap(SIDE - 4 * mm, h)
            if y - ph < 20 * mm + (8 if more > 1 else 0):
                c.setFillColor(WARN)
                c.setFont(BOLD, 6.5)
                c.drawString(2 * mm, y - 8, f"Yana {more} ta ogohlantirish — keyingi betlarda")
                break
            p.drawOn(c, 2 * mm, y - ph)
            y -= ph
        _logo(c, 7 * mm, 5 * mm, 36 * mm)


def _table(head: list[str], rows: list[list], widths: list[float], right: set[int], strong: set[int] = frozenset()):
    cell = ParagraphStyle("c", fontName=FONT, fontSize=8, leading=9.5, textColor=INK)
    data = [head] + [[v if i in right else Paragraph(escape(str(v)), cell) for i, v in enumerate(r)] for r in rows]
    style = [
        ("FONT", (0, 0), (-1, 0), BOLD, 7.5), ("FONT", (0, 1), (-1, -1), FONT, 8),
        ("BACKGROUND", (0, 0), (-1, 0), HEAD), ("GRID", (0, 0), (-1, -1), 0.3, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TEXTCOLOR", (0, 0), (-1, -1), INK),
        ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.8),
    ]
    style += [("ALIGN", (i, 0), (i, -1), "RIGHT") for i in right]
    style += [("FONT", (i, 1), (i, -1), BOLD, 8.5) for i in strong]
    return Table(data, colWidths=[w * mm for w in widths], style=TableStyle(style), repeatRows=1, hAlign="LEFT")


def cut_rows(items: list[Item]) -> list[list]:
    """The same length of the same profile in one construction is one row."""
    out, order = [], list(ROLE_LABEL)
    for it in items:
        n: dict[tuple, int] = defaultdict(int)
        for p in it.result["pieces"]:
            n[(p["role"], p["length"])] += 1
        for (role, length), k in sorted(n.items(), key=lambda r: (order.index(r[0][0]), -r[0][1])):
            out.append([it.code, ROLE_LABEL[role], num(length, 1), str(k * it.count)])
    return out


def _cells_label(tags: list[tuple[int, int | None]]) -> str:
    """[(1, None), (2, None), (4, 1) … (4, 6)] → "1, 2, 4.1–4.6"."""
    panels: dict[int, list[int]] = defaultdict(list)
    parts = []
    for cell, panel in tags:
        if panel is None:
            parts.append(str(cell))
        else:
            panels[cell].append(panel)
    parts += [f"{cell}.{min(ps)}–{cell}.{max(ps)}" for cell, ps in panels.items()]
    return ", ".join(parts)


def glass_rows(items: list[Item], names: dict[int, str]) -> list[list]:
    out = []
    for it in items:
        groups: dict[tuple, list] = {}
        for g in (*it.result["glass"], *it.result["fills"]):
            groups.setdefault((filling_name(g, names), g["w"], g["h"]), []).append(g)
        for (what, w, h), gs in groups.items():
            k = len(gs) * it.count
            out.append([it.code, _cells_label([(g["cell"], g.get("panel")) for g in gs]), what,
                        f"{num(w, 1)} × {num(h, 1)}", str(k), f"{sum(g['m2'] for g in gs) * it.count:.2f}"])
    return out


def lambri_rows(items: list[Item]) -> list[list]:
    """Every lambri filling: what strips it takes, the last one cut to width (add-section-sizes-and-lambri)."""
    out = []
    for it in items:
        for f in it.result["fills"]:
            strips = f.get("lambri")
            if not strips:
                continue
            last = "—" if abs(strips["last"] - strips["width"]) < 0.05 else num(strips["last"], 1)
            out.append([it.code, f"{f['cell']}.{f['panel']}" if f.get("panel") else str(f["cell"]),
                        num(strips["width"], 1), LAMBRI_DIR.get(strips["dir"], ""), num(strips["length"], 1),
                        str(strips["strips"] * it.count), last])
    return out


def sash_rows(items: list[Item]) -> list[list]:
    """Every opening sash with what the drawing does not show in numbers: handle, direction, net."""
    out = []

    def walk(it: Item, cell: dict, first: int) -> int:
        """Returns the number of the next cell."""
        if cell.get("split"):
            after = first
            for child in cell["cells"]:
                after = walk(it, child, after)
        else:
            after = first + 1
        sash = cell.get("sash")
        if sash:
            w, h = it.result["cells"][first - 1]["sash_size"]
            sliding, at = sash["type"] == "sliding", handle_height(sash, h)
            middle = (sash.get("handle") or {}).get("at", "middle") == "middle"
            notes = [t for t, on in (("tashqariga", sash.get("out")), ("moskit to'r", sash.get("net"))) if on]
            k = sash["panels"] if sliding else 1
            out.append([it.code, f"{first}–{after - 1}" if after - first > 1 else str(first), SASH_LABEL[sash["type"]],
                        f"{num(w, 1)} × {num(h, 1)}", "—" if sliding else HINGE_LABEL[sash.get("hinge", "left")],
                        "—" if at is None else f"o'rtada ({num(at, 1)})" if middle else num(at, 1),
                        ", ".join(notes) or "—", str(k * it.count)])
        return after

    for it in items:
        walk(it, it.design.get("root") or {}, 1)
    return out


def extra_rows(items: list[Item], names: dict[int, str]) -> list[list]:
    """Sill and dismantling of every construction that has them (add-quote-sheet-lines)."""
    out = []
    for it in items:
        sill, dismantle = it.result.get("sill"), it.result["counts"].get("dismantle")
        if not sill and not dismantle:
            continue
        out.append([it.code, names.get(sill["item"], "—") if sill else "—", num(sill["length"], 1) if sill else "—",
                    "ha" if dismantle else "—", str(it.count)])
    return out


def shape_rows(items: list[Item]) -> list[list]:
    """Arch, extenders, joints, threshold and glass grids of every construction that has any (Part B)."""
    out = []
    for it in items:
        d = it.design
        arch = (d.get("arch") or {}).get("h")
        ext = ", ".join(f"{SIDE_NAME[k]} {num(v, 1)}" for k, v in (d.get("extenders") or {}).items())
        joins = ", ".join(f"{SIDE_NAME[k]}: {JOIN_LABEL[v]}" for k, v in (d.get("joins") or {}).items())
        grids = ", ".join(f"{g['cell']}{'.' + str(g['panel']) if g.get('panel') else ''}: "
                          f"{g['grid']['rows']}×{g['grid']['cols']} {GRID_KIND.get(g['grid']['kind'], '')}"
                          for g in it.result.get("glass", []) if g.get("grid"))
        if not (arch or ext or joins or d.get("threshold") or grids):
            continue
        out.append([it.code, num(arch, 1) if arch else "—", ext or "—", joins or "—",
                    "ha" if d.get("threshold") else "—", grids or "—", str(it.count)])
    return out


def _data_story(data: SheetData) -> list:
    h1 = ParagraphStyle("h1", fontName=BOLD, fontSize=13, leading=16, textColor=INK)
    h2 = ParagraphStyle("h2", fontName=BOLD, fontSize=9.5, leading=12, textColor=INK, spaceBefore=10, spaceAfter=4, keepWithNext=1)
    note = ParagraphStyle("n", fontName=FONT, fontSize=8, leading=10, textColor=MUTED)
    warn = ParagraphStyle("wn", parent=note, textColor=WARN)
    s, items = data.summary, data.items
    who = " · ".join(v for _, v in data.title[:3] if v)
    story = [Paragraph(f"Chizma ma'lumotlari — {escape(data.number)}", h1), Paragraph(escape(who), note)]
    story += [Paragraph(escape(t), warn) for t in data.warnings]

    story += [Paragraph("Konstruksiyalar", h2), _table(
        ["Kod", "Nomi", "Tizim", "Eni × bo'yi, mm", "Soni", "Jami m²"],
        [[i.code, i.name, i.system, f"{num(i.result['w'])} × {num(i.result['h'])}", str(i.count),
          f"{i.result['w'] * i.result['h'] / 1e6 * i.count:.2f}"] for i in items],
        [22, 52, 40, 36, 16, 24], {3, 4, 5}, {3})]

    plans = list(s["cut"].values())
    missing = [u for u in s["unmapped"] if u["unit"] == "m"]
    story.append(Paragraph("Profillar — nechta xlist kerak", h2))
    story.append(_table(
        ["Profil", "Xlist, m", "Soni, dona", "Detallar jami, m", "Chiqindi"],
        [[p["item"], num(p["bar_length"] / 1000),
          str(p["count"]) + (f" + {p['stock_used']} qoldiq" if p.get("stock_used") else ""),
          f"{p['total_length'] / 1000:.2f}", f"{num(p['waste_pct'], 1)}%"]
         for p in plans] + [[u["label"], "—", "—", num(float(u["qty"])), "—"] for u in missing],
        [86, 22, 26, 34, 22], {1, 2, 3, 4}, {2}))
    if missing:
        story += [Spacer(1, 3), Paragraph("«—»: bu profil narx ro'yxatiga bog'lanmagan, xlist soni hisoblanmaydi. "
                                          "Profil tizimida bog'lang.", warn)]

    story += [Paragraph("Kesish ro'yxati", h2), _table(
        ["Konstruksiya", "Profil", "Uzunlik, mm", "Jami dona"], cut_rows(items), [36, 80, 40, 34], {2, 3}, {2})]
    story += [Paragraph("Oyna va to'ldirish", h2), _table(
        ["Konstruksiya", "Katak", "Turi", "Eni × bo'yi, mm", "Jami dona", "Jami m²"],
        glass_rows(items, data.glass_names), [28, 32, 54, 36, 20, 20], {3, 4, 5}, {3})]

    lambri = lambri_rows(items)
    if lambri:
        story += [Paragraph("Lambri", h2), _table(
            ["Konstruksiya", "Katak", "Lamel eni, mm", "Yo'nalishi", "Uzunligi, mm", "Jami dona", "Oxirgisi, mm"], lambri,
            [28, 18, 26, 22, 28, 22, 26], {2, 4, 5, 6}, {4, 5})]
        story += [Spacer(1, 2), Paragraph("«Oxirgisi»: oxirgi lamel shu enga kesiladi; «—» — butun lamel.", note)]

    sashes = sash_rows(items)
    if sashes:
        story += [Paragraph("Tabaqalar", h2), _table(
            ["Konstruksiya", "Katak", "Turi", "Eni × bo'yi, mm", "Lup", "Ruchka, pastdan", "Belgi", "Jami"], sashes,
            [26, 16, 32, 32, 14, 28, 30, 12], {3, 7}, {3})]

    extras = extra_rows(items, data.sill_names)
    if extras:
        story += [Paragraph("Podokonnik va demontaj", h2), _table(
            ["Konstruksiya", "Podokonnik", "Uzunligi, mm", "Demontaj", "Soni"], extras,
            [28, 70, 30, 24, 18], {2, 4}, {2})]

    shapes = shape_rows(items)
    if shapes:
        story += [Paragraph("Arka, kengaytirgich, ulanish, shotlanka", h2), _table(
            ["Konstruksiya", "Arka, mm", "Kengaytirgich, mm", "Ulanish", "Ostona", "Shotlanka", "Soni"], shapes,
            [24, 18, 36, 40, 14, 46, 12], {1, 6}, set())]

    other = [ln for ln in s["lines"] if not ln["bars"] and ln["item_id"] not in data.glass_names]
    if other:
        story += [Paragraph("Boshqa materiallar", h2), _table(
            ["Nomi", "Miqdor", "Birlik"], [[ln["name"], num(float(ln["qty"])), ln["unit"]] for ln in other],
            [120, 36, 34], {1, 2}, {1})]
    return story


def build_pdf(data: SheetData) -> bytes:
    _register_fonts()
    sheet, paper = landscape(A4), A4
    aw, ah = sheet[0] - 2 * MARGIN, sheet[1] - 2 * MARGIN
    plans = [Plan(i, data.dims, data.glass_names) for i in data.items]
    pages = paginate(plans, aw - SIDE - 9 * mm, ah - 8 * mm)

    def footer(c, doc):
        c.setFont(FONT, 7)
        c.setFillColor(MUTED)
        c.drawString(10 * mm, 7 * mm, f"Rombo · {data.number}")
        c.drawRightString(paper[0] - 10 * mm, 7 * mm, f"{doc.page}-bet")

    out = io.BytesIO()
    doc = BaseDocTemplate(out, title=f"Chizma {data.number}", author="Rombo ERP", pageCompression=1)
    flat = dict(leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate("sheet", [Frame(MARGIN, MARGIN, aw, ah, **flat)], pagesize=sheet),
        PageTemplate("data", [Frame(10 * mm, 13 * mm, paper[0] - 20 * mm, paper[1] - 23 * mm, **flat)],
                     pagesize=paper, onPage=footer),
    ])
    story = []
    for i, page in enumerate(pages, 1):
        if i == len(pages):
            story.append(NextPageTemplate("data"))
        story += [DrawingPage(data, page, i, len(pages)), PageBreak()]
    doc.build(story + _data_story(data))
    return out.getvalue()
