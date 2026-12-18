"""Construction (a window / door drawn as a split tree) → pieces, glass, rubber, hardware counts.

Pure Python, no Django: the same input always gives the same output (design D1). Lengths are mm.
Formulas follow the Romchi 2.0 chain (drawing → pieces → bars) re-stated in our own terms
(`docs/reference/romchi-formulas.md`); every number the workshop may change is a `Params` field.

Design document::

    {"w": 1200, "h": 1400,
     "root": {"split": "v", "sizes": [600, 600],          # child widths, mullion centre to centre / outer edge
              "cells": [{"fill": "glass"},
                        {"fill": "glass", "sash": {"type": "tilt_turn", "hinge": "left"}}]}}

A leaf cell has `fill` (glass | panel | lambri), optional `glass` (price-list item id) and optional `sash`.
A `sliding` sash also has `panels` (2–8 equal panels, no impost between them) and `slide` (center | left | right).
A split cell has `split` (v | h), `sizes` that add up to the cell's span, and as many `cells`.

Schema 2 (adopt-profstroy-builder D1) adds, all optional, so a schema 1 document means what it meant:

* `sash` on a split cell: the imposts stand inside that sash (a balcony door with a crossbar). Sizes are still
  measured over the whole cell. No sash inside a sash, no imposts inside a sliding one.
* `sash.handle` {"at": "middle" | mm from the sash bottom}, `sash.out` (opens outwards), `sash.net` (mosquito net).
* `dividers` of a split: "impost" (default) or "shtulp" for each gap between its parts.

add-section-sizes-and-lambri adds, optional: `lambri` {"width": mm, "dir": "h" | "v"} on a lambri leaf — the strip
(lamel) width and whether the strips lie (h) or stand (v). Without it a lambri cell is 100 mm strips lying.

add-quote-sheet-lines adds, optional, on the document itself: `sill` {"item": price-list item id, "length": mm} — a
window sill; without `length` it is the outer width + `Params.sill_overhang` — and `dismantle` (bool): an old window
is taken out for this one. The engine returns `sill` {item, length} and `counts.dismantle`; the price-list item is
the service's to check. It also returns `counts.corners` (frame + sash corners), `lengths_m.rubber_opening` (the
frame rebate around every sash opening), reinforcement pieces when `Params.reinforce`, and `door_mullion` pieces
instead of `mullion` in a construction with a door sash when `Params.door_mullion`.

Part B of add-quote-sheet-lines (design.md D1–D5) adds, optional, on the document: `arch` {"h": rise} — the frame top
is a circular segment over the whole width; `joins` {side: "connector" | "adapter"} — a joint with the next
construction along that side; `extenders` {side: mm} — frame extenders outside the frame; `threshold` (bool) — the
bottom frame piece is a door threshold. On a glass leaf: `grid` {"rows", "cols", "kind": "wide" | "narrow"} — the
«Шотланка» bars in the glass. Their counts and lengths appear in the result only when the design uses them, so an
older result reads the same.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

MIN_SIZE, MAX_SIZE = 300, 6000  # outer size, mm
MIN_SILL, MAX_SILL = 100, 8000  # sill length, mm
MIN_CELL = 150  # a cell narrower than this cannot be glazed or opened
FILLS = ("glass", "panel", "lambri")
SASH_TYPES = ("turn", "tilt", "tilt_turn", "door", "sliding")
SLIDES = ("center", "left", "right")  # where the panels open from / to
MIN_PANELS, MAX_PANELS = 2, 8
HINGES = ("left", "right", "top", "bottom")
DIVIDERS = ("impost", "shtulp")
LAMBRI_DIRS = ("h", "v")
LAMBRI_WIDTH, MIN_LAMBRI, MAX_LAMBRI = 100, 50, 600  # strip width, mm
SIDE_HUNG = ("turn", "tilt_turn", "door")  # hinges on the left or right: these can meet at a shtulp
SIDES = ("left", "right", "top", "bottom")
SIDE_LABEL = {"left": "chap", "right": "o'ng", "top": "yuqori", "bottom": "past"}
JOINS = {"connector": "Biriktirgich", "adapter": "Adapter truba"}
GRID_KINDS = ("wide", "narrow")
MAX_GRID = 12  # rows or columns of a glass grid
MIN_ARCH, MIN_STRAIGHT = 100, 300  # arch rise, and the straight sides under it, mm
MIN_EXT, MAX_EXT = 10, 200
MIN_BEAD = 20  # shorter straight bead beside an arched pane is not cut: the bent one covers it  # frame extender width, mm
SASH_LABEL = {"turn": "Burilma", "tilt": "Fortochka", "tilt_turn": "Burilma-qiyalama", "door": "Eshik",
              "sliding": "Razdvijnoy"}


class EngineError(ValueError):
    """A design the workshop cannot make. `path` points at the cell ("root.cells.1")."""

    def __init__(self, message: str, path: str = ""):
        super().__init__(message)
        self.message, self.path = message, path


@dataclass(frozen=True)
class Params:
    """Profile-system values (mm). Defaults are a 60 mm PVC system; each system stores its own."""

    frame_width: float = 60  # what the frame takes from the opening on each outer side
    mullion_width: float = 80  # visible impost width; each neighbour cell loses half of it
    sash_width: float = 76  # what the sash takes from its own outer size on each side
    weld_allowance: float = 3  # added to a mitred piece per welded end (0 for mechanical joints)
    mullion_allowance: float = 6  # impost cut length − clear span between the profiles it joins
    sash_overlap: float = 8  # sash outer size − light opening, per side
    glass_deduction_fixed: float = 10  # light opening − glass, per dimension (both sides together)
    glass_deduction_sash: float = 10  # sash inner opening − glass, per dimension
    bead_allowance: float = 0  # bead cut length − the opening side it holds
    slide_overlap: float = 0  # how much two sliding panels on neighbouring rails cover each other
    shtulp_gap: float = 0  # between the outer edges of the two sashes that meet at a shtulp
    shtulp_deduction: float = 0  # sash height − shtulp cut length
    # sash outer size the hardware allows; 0 = no limit. Outside it is a warning, not an error (D5)
    sash_min_width: float = 0
    sash_max_width: float = 0
    sash_min_height: float = 0
    sash_max_height: float = 0
    reinforcement_deduction: float = 0  # steel piece = profile piece − this at each end (PVC)
    sill_overhang: float = 100  # default sill length = outer width + this
    # what the system maps, so a result carries only what the workshop makes (add-quote-sheet-lines)
    reinforce: bool = False  # steel inside every frame, sash, impost and shtulp piece
    door_mullion: bool = False  # imposts of a construction with a door sash are the door impost profile


@dataclass
class Piece:
    role: str  # frame | sash | door_sash | sliding_sash | mullion | door_mullion | shtulp | bead | reinforcement
    length: float
    label: str

    def as_dict(self) -> dict:
        return {"role": self.role, "length": _r(self.length), "label": self.label}


@dataclass
class Result:
    w: float
    h: float
    pieces: list[Piece] = field(default_factory=list)
    glass: list[dict] = field(default_factory=list)  # {cell, item, w, h, m2}
    fills: list[dict] = field(default_factory=list)  # panel / lambri: {cell, fill, w, h, m2}
    cells: list[dict] = field(default_factory=list)  # every leaf for the drawing: rect, opening, sash
    counts: dict[str, float] = field(default_factory=dict)
    lengths_m: dict[str, float] = field(default_factory=dict)
    warnings: list[dict] = field(default_factory=list)  # {path, code, text}: can be made, but look at it
    sill: dict | None = None  # {item, length}
    door_block: bool = False  # has a door sash: its imposts may be the door impost profile
    arch: Arch | None = None  # the arched top, while walking the cells
    outer: list | None = None  # [w, h] with the frame extenders, only when there are any

    @property
    def area_m2(self) -> float:
        return self.w * self.h / 1_000_000

    def as_dict(self) -> dict:
        return {"w": self.w, "h": self.h, "area_m2": round(self.area_m2, 4),
                "pieces": [p.as_dict() for p in self.pieces], "glass": self.glass, "fills": self.fills,
                "cells": self.cells, "counts": self.counts,
                "lengths_m": {k: round(v, 3) for k, v in self.lengths_m.items()}, "warnings": self.warnings,
                "sill": self.sill, **({"outer": self.outer} if self.outer else {}),
                **({"arch": self.arch.as_dict()} if self.arch else {})}


@dataclass(frozen=True)
class Arch:
    """A circular segment over the whole width w with rise `rise`; y grows downwards from the top of the frame.
    `inner` is the frame's inner edge: the same centre, the radius less the frame width."""

    w: float
    rise: float
    frame: float

    @property
    def radius(self) -> float:
        return (self.w * self.w / 4 + self.rise * self.rise) / (2 * self.rise)

    @property
    def centre(self) -> float:
        return self.w / 2

    def outer_length(self) -> float:
        r = self.radius
        return 2 * r * math.asin(min(1.0, self.w / (2 * r)))

    def inner_y(self, x: float) -> float:
        """Where the frame's inner curve is at x (clamped to the curve's ends)."""
        ri = self.radius - self.frame
        dx = min(abs(x - self.centre), ri)
        return self.radius - math.sqrt(max(ri * ri - dx * dx, 0.0))

    def inner_length(self, x1: float, x2: float) -> float:
        """Length of the inner curve between x1 and x2."""
        ri = self.radius - self.frame
        a = math.asin(max(-1.0, min(1.0, (x1 - self.centre) / ri)))
        b = math.asin(max(-1.0, min(1.0, (x2 - self.centre) / ri)))
        return ri * abs(b - a)

    @property
    def spring(self) -> float:
        """The lowest point of the inner curve: where it meets the frame's inner sides."""
        return self.inner_y(self.frame)

    def as_dict(self) -> dict:
        return {"h": _r(self.rise), "radius": _r(self.radius), "length": _r(self.outer_length())}


def _r(v: float) -> float:
    return round(v + 0.0, 1)


def _num(v, path: str, name: str) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise EngineError(f"{name}: son kiriting", path) from None
    if x != x or x in (float("inf"), float("-inf")):
        raise EngineError(f"{name}: son kiriting", path)
    return x


def validate(design: dict) -> tuple[float, float, dict]:
    """Checks the whole tree; returns (w, h, root). Raises EngineError with a path."""
    if not isinstance(design, dict):
        raise EngineError("Chizma noto'g'ri")
    w = _num(design.get("w"), "w", "Eni")
    h = _num(design.get("h"), "h", "Bo'yi")
    for val, path, name in ((w, "w", "Eni"), (h, "h", "Bo'yi")):
        if not MIN_SIZE <= val <= MAX_SIZE:
            raise EngineError(f"{name} {MIN_SIZE}–{MAX_SIZE} mm oralig'ida bo'lsin", path)
    root = design.get("root") or {"fill": "glass"}
    _check_cell(root, w, h, "root")
    _check_extras(design)
    return w, h, root


def _check_extras(design: dict) -> None:
    for key, name in (("dismantle", "Demontaj"), ("threshold", "Ostona")):
        if not isinstance(design.get(key, False), bool):
            raise EngineError(f"{name} belgisi noto'g'ri", key)
    _check_shape(design)
    sill = design.get("sill")
    if sill is None:
        return
    item = sill.get("item") if isinstance(sill, dict) else None
    if isinstance(item, bool) or not isinstance(item, int) or item <= 0:
        raise EngineError("Podokonnikni tanlang", "sill")
    if sill.get("length") is not None:
        length = _num(sill["length"], "sill", "Podokonnik uzunligi")
        if not MIN_SILL <= length <= MAX_SILL:
            raise EngineError(f"Podokonnik uzunligi {MIN_SILL}–{MAX_SILL} mm bo'lsin", "sill")


def _sides(value, path: str, name: str) -> dict:
    if value is None:
        return {}
    if not isinstance(value, dict) or any(k not in SIDES for k in value):
        raise EngineError(f"{name}: tomonlar noto'g'ri", path)
    return value


def _check_shape(design: dict) -> None:
    """Arch, frame extenders and joints (Part B, D1, D2, D4)."""
    w, h = float(design["w"]), float(design["h"])
    arch = design.get("arch")
    if arch is not None:
        rise = _num(arch.get("h") if isinstance(arch, dict) else None, "arch", "Arka balandligi")
        if not MIN_ARCH <= rise <= w / 2:
            raise EngineError(f"Arka balandligi {MIN_ARCH}–{_r(w / 2):g} mm (eni yarmigacha) bo'lsin", "arch")
        if h - rise < MIN_STRAIGHT:
            raise EngineError(f"Arka ostida to'g'ri qism kamida {MIN_STRAIGHT} mm qolsin", "arch")
    ext = _sides(design.get("extenders"), "extenders", "Kengaytirgich")
    for v in ext.values():
        if not MIN_EXT <= _num(v, "extenders", "Kengaytirgich eni") <= MAX_EXT:
            raise EngineError(f"Kengaytirgich eni {MIN_EXT}–{MAX_EXT} mm bo'lsin", "extenders")
    joins = _sides(design.get("joins"), "joins", "Ulanish")
    if any(not isinstance(v, str) or v not in JOINS for v in joins.values()):
        raise EngineError("Ulanish turi noto'g'ri", "joins")
    if arch is not None and ("top" in ext or "top" in joins):
        raise EngineError("Arka ustiga kengaytirgich yoki ulanish qo'yilmaydi", "arch")


def _check_grid(grid, path: str) -> None:
    if not isinstance(grid, dict) or grid.get("kind", "narrow") not in GRID_KINDS:
        raise EngineError("Shotlanka noto'g'ri", path)
    rows, cols = grid.get("rows", 1), grid.get("cols", 1)
    for v in (rows, cols):
        if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= MAX_GRID:
            raise EngineError(f"Shotlanka: qator va ustun 1–{MAX_GRID} bo'lsin", path)
    if rows == cols == 1:
        raise EngineError("Shotlanka: kamida 2 qator yoki 2 ustun bo'lsin", path)


def _check_cell(cell: dict, w: float, h: float, path: str, in_sash: bool = False) -> None:
    if not isinstance(cell, dict):
        raise EngineError("Katak noto'g'ri", path)
    if w < MIN_CELL - 0.01 or h < MIN_CELL - 0.01:
        raise EngineError(f"Katak juda kichik ({_r(w)} × {_r(h)} mm), kamida {MIN_CELL} mm", path)
    split, sash = cell.get("split"), cell.get("sash")
    if sash:
        if in_sash:
            raise EngineError("Tabaqa ichida tabaqa bo'lmaydi", path)
        _check_sash(sash, w, split is not None, path)
    if split is None:
        if cell.get("fill", "glass") not in FILLS:
            raise EngineError("To'ldirish turi noto'g'ri", path)
        if cell.get("fill") == "lambri":
            _check_lambri(cell.get("lambri"), path)
        if cell.get("grid") is not None:
            if cell.get("fill", "glass") != "glass":
                raise EngineError("Shotlanka faqat oynaga qo'yiladi", path)
            _check_grid(cell["grid"], path)
        return
    if split not in ("v", "h"):
        raise EngineError("Bo'lish yo'nalishi noto'g'ri", path)
    sizes, cells = cell.get("sizes") or [], cell.get("cells") or []
    if not isinstance(sizes, list) or not isinstance(cells, list) or len(sizes) < 2 or len(sizes) != len(cells):
        raise EngineError("Bo'lingan katakda kamida 2 ta qism bo'lsin", path)
    span = w if split == "v" else h
    sizes = [_num(s, path, "Qism o'lchami") for s in sizes]
    if abs(sum(sizes) - span) > 0.5:
        raise EngineError(f"Qismlar yig'indisi {_r(sum(sizes))} mm, {_r(span)} mm bo'lishi kerak", path)
    for i, (s, c) in enumerate(zip(sizes, cells, strict=True)):
        cw, ch = (s, h) if split == "v" else (w, s)
        _check_cell(c, cw, ch, f"{path}.cells.{i}", in_sash or bool(sash))
    _check_dividers(cell, path)


def _check_sash(sash: dict, w: float, divided: bool, path: str) -> None:
    if not isinstance(sash, dict) or sash.get("type") not in SASH_TYPES:
        raise EngineError("Tabaqa turi noto'g'ri", path)
    if sash.get("hinge", "left") not in HINGES:
        raise EngineError("Lup tomoni noto'g'ri", path)
    if not all(isinstance(sash.get(k, False), bool) for k in ("out", "net")):
        raise EngineError("Tabaqa belgisi noto'g'ri", path)
    handle = sash.get("handle")
    if handle is not None and (not isinstance(handle, dict) or (
            handle.get("at") != "middle" and _num(handle.get("at"), path, "Ruchka balandligi") <= 0)):
        raise EngineError("Ruchka balandligi: o'rtada yoki tabaqa pastidan mm", path)
    if sash["type"] == "sliding":
        if divided:
            raise EngineError("Razdvijnoy tabaqa ichiga impost qo'yilmaydi", path)
        _check_sliding(sash, w, path)


def _check_dividers(cell: dict, path: str) -> None:
    """A shtulp closes two side-hung sashes onto each other, so their hinges are on the outer sides (D4)."""
    dividers, cells = cell.get("dividers"), cell["cells"]
    if dividers is None:
        return
    if not isinstance(dividers, list) or len(dividers) != len(cells) - 1 or any(d not in DIVIDERS for d in dividers):
        raise EngineError("Bo'lgich turi noto'g'ri", path)
    for i, d in enumerate(dividers):
        if d != "shtulp":
            continue
        if cell["split"] != "v":
            raise EngineError("Shtulp faqat yonma-yon tabaqalar orasida bo'ladi", path)
        for k, side, where in ((i, "left", "chapdagi tabaqaniki chapda"), (i + 1, "right", "o'ngdagi tabaqaniki o'ngda")):
            sash = cells[k].get("sash")
            if not sash or sash["type"] not in SIDE_HUNG:
                raise EngineError("Shtulpning ikki tomonida tabaqa bo'lsin", f"{path}.cells.{k}")
            if sash.get("hinge", "left") != side:
                raise EngineError(f"Shtulpda luplar tashqi tomonda bo'lsin: {where}", f"{path}.cells.{k}")


def _check_lambri(lambri, path: str) -> None:
    if lambri is None:
        return
    if not isinstance(lambri, dict) or lambri.get("dir", "h") not in LAMBRI_DIRS:
        raise EngineError("Lambri yo'nalishi noto'g'ri", path)
    width = _num(lambri.get("width", LAMBRI_WIDTH), path, "Lambri eni")
    if not MIN_LAMBRI <= width <= MAX_LAMBRI:
        raise EngineError(f"Lambri eni {MIN_LAMBRI}–{MAX_LAMBRI} mm bo'lsin", path)


def lambri_strips(lambri: dict | None, w: float, h: float) -> dict:
    """Strips that fill a w × h lambri filling: {width, dir, strips, length, last}. `last` is the width the last strip
    is cut to (= width when they fit exactly)."""
    lambri = lambri or {}
    width, direction = float(lambri.get("width", LAMBRI_WIDTH)), lambri.get("dir", "h")
    along, across = (w, h) if direction == "h" else (h, w)
    strips = max(1, math.ceil(across / width - 1e-6))
    return {"width": _r(width), "dir": direction, "strips": strips, "length": _r(along),
            "last": _r(across - (strips - 1) * width)}


def _check_sliding(sash: dict, w: float, path: str) -> None:
    n = sash.get("panels")
    if isinstance(n, bool) or not isinstance(n, int) or not MIN_PANELS <= n <= MAX_PANELS:
        raise EngineError(f"Razdvijnoy tabaqalar soni {MIN_PANELS}–{MAX_PANELS} bo'lsin", path)
    if sash.get("slide", "center") not in SLIDES:
        raise EngineError("Surilish yo'nalishi noto'g'ri", path)
    if sash.get("slide", "center") == "center" and n % 2:
        raise EngineError("Markazdan ochilishda tabaqalar soni juft bo'lsin", path)
    if w / n < MIN_CELL - 0.01:
        raise EngineError(f"Razdvijnoy tabaqa juda tor ({_r(w / n)} mm), kamida {MIN_CELL} mm", path)


def rails(panels: int, slide: str) -> list[int]:
    """The rail each panel runs on, left to right: center 6 → 1 2 3 3 2 1; left / right → one rail each."""
    if slide == "center":
        half = list(range(1, panels // 2 + 1))
        return half + half[::-1]
    order = list(range(1, panels + 1))
    return order if slide == "left" else order[::-1]


def calculate(design: dict, p: Params) -> Result:
    w, h, root = validate(design)
    res = Result(w=w, h=h)
    wd = 2 * p.weld_allowance
    rise = float(design["arch"]["h"]) if design.get("arch") else 0.0
    if rise:
        res.arch = Arch(w, rise, p.frame_width)
        if res.arch.radius <= p.frame_width or res.arch.spring >= h - p.frame_width:
            raise EngineError("Arka uchun rom eni katta", "arch")
    top = res.arch.outer_length() if rise else w
    jamb = wd / 2 if design.get("threshold") else wd  # over a threshold the jambs are welded at the top only
    bottom = (Piece("threshold", w - 2 * p.frame_width, "Ostona (porog)") if design.get("threshold")
              else Piece("frame", w + wd, "Rom — past"))
    res.pieces += [Piece("frame", top + wd, "Rom — yuqori, arka" if rise else "Rom — yuqori"), bottom,
                   Piece("frame", h - rise + jamb, "Rom — chap"), Piece("frame", h - rise + jamb, "Rom — o'ng")]
    counts = dict.fromkeys(("constructions", "sash", "turn", "tilt", "tilt_turn", "door", "sliding", "mullion",
                            "mullion_ends", "glass_units", "shtulp", "net"), 0.0)
    counts["constructions"] = 1
    counts["lambri_strips"] = 0
    counts["dismantle"] = 1 if design.get("dismantle") else 0
    lengths = dict.fromkeys(("rubber_glass", "rubber_sash", "rubber_frame", "rubber_opening", "mullion", "rail",
                             "lambri"), 0.0)
    lengths["rubber_frame"] = 2 * (w + h - 4 * p.frame_width) / 1000
    if rise:  # the inner sides up to where the curve starts, the bottom and the inner curve
        a = res.arch
        lengths["rubber_frame"] = (w - 2 * p.frame_width + 2 * (h - p.frame_width - a.spring)
                                   + a.inner_length(p.frame_width, w - p.frame_width)) / 1000
        lengths["arch"] = a.outer_length() / 1000
    res.counts, res.lengths_m = counts, lengths
    res.door_block = p.door_mullion and _has_door(root)
    _walk(root, 0, 0, w, h, (p.frame_width,) * 4, "root", p, res)
    res.counts["mullion_ends"] = 2 * res.counts["mullion"]
    res.counts["corners"] = 4 + 4 * res.counts["sash"]  # every frame and sash (sliding panel too) has four
    if design.get("threshold"):  # the threshold is screwed between the jambs: two welded frame corners
        res.counts["corners"] -= 2
        if not _has_door(root):
            res.warnings.append({"path": "threshold", "code": "threshold",
                                 "text": "Ostona bor, lekin eshik tabaqasi yo'q"})
    _outside(design, w, h, rise, res)
    if p.reinforce:
        _reinforce(res, p)
    if design.get("sill"):
        s = design["sill"]
        length = float(s["length"]) if s.get("length") is not None else w + p.sill_overhang
        res.sill = {"item": s["item"], "length": _r(length)}
    res.counts["glass_units"] = len(res.glass)
    res.counts["area_m2"] = round(res.area_m2, 4)
    res.counts["panel_m2"] = round(sum(f["m2"] for f in res.fills if f["fill"] == "panel"), 4)
    res.counts["lambri_m2"] = round(sum(f["m2"] for f in res.fills if f["fill"] == "lambri"), 4)
    res.counts["glass_m2"] = round(sum(g["m2"] for g in res.glass), 4)
    return res


def _has_door(cell: dict) -> bool:
    return (cell.get("sash") or {}).get("type") == "door" or any(map(_has_door, cell.get("cells") or []))


def _outside(design: dict, w: float, h: float, rise: float, res: Result) -> None:
    """Frame extenders and joints: one piece each as long as its frame side (D2, D4)."""
    length = {"left": h - rise, "right": h - rise, "top": w, "bottom": w}
    ext = design.get("extenders") or {}
    for side in SIDES:
        if side in ext:
            res.pieces.append(Piece("extender", length[side], f"Kengaytirgich {float(ext[side]):g} — {SIDE_LABEL[side]}"))
    if ext:
        res.outer = [_r(w + float(ext.get("left", 0)) + float(ext.get("right", 0))),
                     _r(h + float(ext.get("top", 0)) + float(ext.get("bottom", 0)))]
    joins = design.get("joins") or {}
    for side in SIDES:
        if side in joins:
            res.pieces.append(Piece(joins[side], length[side], f"{JOINS[joins[side]]} — {SIDE_LABEL[side]}"))


def _grid(grid: dict, pw: float, ph: float, m2: float, res: Result) -> dict:
    """The «Шотланка» of one glass pane: bars, crosses, ends and its area (D3)."""
    rows, cols, kind = grid.get("rows", 1), grid.get("cols", 1), grid.get("kind", "narrow")
    bars = ((cols - 1) * ph + (rows - 1) * pw) / 1000
    key = f"grid_{kind}"
    res.lengths_m[key] = res.lengths_m.get(key, 0.0) + bars
    for k, v in (("grid_cross", (rows - 1) * (cols - 1)), ("grid_end", 2 * (rows - 1) + 2 * (cols - 1)),
                 ("grid_m2", m2)):
        res.counts[k] = round(res.counts.get(k, 0) + v, 4)
    return {"rows": rows, "cols": cols, "kind": kind}


REINFORCED = ("frame", "sash", "door_sash", "sliding_sash", "mullion", "door_mullion", "shtulp")


def _reinforce(res: Result, p: Params) -> None:
    """A steel piece inside every reinforced profile piece, shorter by the deduction at each end."""
    steel = []
    for piece in res.pieces:
        if piece.role not in REINFORCED:
            continue
        length = piece.length - 2 * p.reinforcement_deduction
        if length <= 0:
            raise EngineError(f"Armatura uchun joy qolmadi: {piece.label}")
        steel.append(Piece("reinforcement", length, f"Armatura — {piece.label}"))
    res.pieces += steel


def is_shtulp(cell: dict, i: int) -> bool:
    """Whether the divider between parts i and i + 1 is a shtulp."""
    return (cell.get("dividers") or [])[i:i + 1] == ["shtulp"]


def divider_inset(cell: dict, i: int, p: Params) -> float:
    """What the divider after part i takes from the parts on both its sides, from its axis.

    A shtulp has no fixed post: the sashes stand `shtulp_gap` apart. Written as the light opening a sash would cover
    by `sash_overlap`, so the sash formulas are the same on every side."""
    return p.shtulp_gap / 2 + p.sash_overlap if is_shtulp(cell, i) else p.mullion_width / 2


def sash_edges(edges: tuple, p: Params) -> tuple:
    """From the edges of a cell to the edges of what stands inside its sash."""
    return tuple(e - p.sash_overlap + p.sash_width for e in edges)


def part_edges(cell: dict, i: int, edges: tuple, p: Params) -> tuple:
    """Edges of part i of a split: the split's own on its outer sides, a divider on the others."""
    left, top, right, bottom = edges
    before = divider_inset(cell, i - 1, p) if i else None
    after = divider_inset(cell, i, p) if i < len(cell["cells"]) - 1 else None
    if cell["split"] == "v":
        return (left if before is None else before, top, right if after is None else after, bottom)
    return (left, top if before is None else before, right, bottom if after is None else after)


def _leaf_count(cell: dict) -> int:
    return sum(map(_leaf_count, cell["cells"])) if cell.get("split") else 1


def _walk(cell, x, y, w, h, edges, path, p: Params, res: Result, sash_size: list | None = None) -> None:
    """edges = (left, top, right, bottom): what the profile on each side takes from the cell, mm.
    `sash_size` is set inside a sash that holds its own imposts."""
    left, top, right, bottom = edges
    sash = cell.get("sash") or None
    n = len(res.cells) + 1
    arched = res.arch is not None and y < 0.01  # its top is the frame's curve (D1)
    if arched and sash:
        raise EngineError("Arka ostidagi katakka tabaqa qo'yilmaydi", path)
    ow, oh = w - left - right, h - top - bottom  # light opening of the profiles around the cell
    if arched:  # up to the highest point of the curve over the opening
        x1, x2 = x + left, x + w - right
        oh = y + h - bottom - min(res.arch.inner_y(x1), res.arch.inner_y(x2),
                                  res.arch.inner_y(min(max(res.arch.centre, x1), x2)))
    if ow <= 0 or oh <= 0:
        raise EngineError(f"Katak {n}: profillar orasida joy qolmadi", path)

    if cell.get("split"):
        if sash and res.arch is not None and y < 0.01:
            raise EngineError("Arka ostidagi katakka tabaqa qo'yilmaydi", path)
        if sash:
            sw, sh = _sash(sash, ow, oh, f"{n}–{n + _leaf_count(cell) - 1}", path, p, res)
            sash_size, edges = [_r(sw), _r(sh)], sash_edges(edges, p)
        _split(cell, x, y, w, h, edges, path, p, res, sash_size)
        return

    fill = cell.get("fill", "glass")
    info = {"n": n, "path": path, "x": _r(x), "y": _r(y), "w": _r(w), "h": _r(h),
            "opening": [_r(ow), _r(oh)], "fill": fill, "sash": sash}
    if arched:
        info["arched"] = True

    if sash and sash["type"] == "sliding":
        _sliding(cell, sash, n, ow, oh, path, info, p, res)
        return
    if sash:
        sw, sh = _sash(sash, ow, oh, str(n), path, p, res)
        gw, gh, deduction = sw - 2 * p.sash_width, sh - 2 * p.sash_width, p.glass_deduction_sash
        info["sash_size"] = [_r(sw), _r(sh)]
    elif sash_size:
        gw, gh, deduction = ow, oh, p.glass_deduction_sash
        info["sash_size"] = sash_size
    else:
        gw, gh, deduction = ow, oh, p.glass_deduction_fixed

    if fill == "glass":
        pw, ph = gw - deduction, gh - deduction
        if pw <= 0 or ph <= 0:
            raise EngineError(f"Katak {n}: oyna uchun joy yo'q", path)
        m2 = round(pw * ph / 1_000_000, 4)
        row = {"cell": n, "item": cell.get("glass"), "w": _r(pw), "h": _r(ph), "m2": m2, **_arched(arched)}
        if cell.get("grid"):
            row["grid"] = info["grid"] = _grid(cell["grid"], pw, ph, m2, res)
        res.glass.append(row)
        res.lengths_m["rubber_glass"] += 2 * (pw + ph) / 1000
        info["glass"] = [_r(pw), _r(ph)]
    else:
        m2 = round(gw * gh / 1_000_000, 4)
        res.fills.append(_fill_row(cell, {"cell": n, "fill": fill, "w": _r(gw), "h": _r(gh), "m2": m2,
                                          **_arched(arched)}, gw, gh, res))
    # beads hold the filling on all four sides of the opening it sits in
    ba = p.bead_allowance
    if arched:  # the top one is bent along the curve, the sides reach it
        x1, x2, low = x + left, x + w - right, y + h - bottom
        arc = res.arch.inner_length(x1, x2)
        res.lengths_m["arch"] += arc / 1000
        res.pieces += [Piece("bead", arc + ba, f"Shtapik {n} — arka"), Piece("bead", gw + ba, f"Shtapik {n} — gorizontal")]
        for side in (low - res.arch.inner_y(x1), low - res.arch.inner_y(x2)):
            if side >= MIN_BEAD:  # a side under the spring has no straight part to hold
                res.pieces.append(Piece("bead", side + ba, f"Shtapik {n} — vertikal"))
        res.cells.append(info)
        return
    res.pieces += [Piece("bead", gw + ba, f"Shtapik {n} — gorizontal"), Piece("bead", gw + ba, f"Shtapik {n} — gorizontal"),
                   Piece("bead", gh + ba, f"Shtapik {n} — vertikal"), Piece("bead", gh + ba, f"Shtapik {n} — vertikal")]
    res.cells.append(info)


def _arched(arched: bool) -> dict:
    return {"arched": True} if arched else {}


def _fill_row(cell: dict, row: dict, w: float, h: float, res: Result) -> dict:
    """A panel or lambri filling; lambri gets its strips, counted into the totals."""
    if row["fill"] != "lambri":
        return row
    strips = lambri_strips(cell.get("lambri"), w, h)
    res.counts["lambri_strips"] += strips["strips"]
    res.lengths_m["lambri"] += strips["strips"] * strips["length"] / 1000
    return {**row, "lambri": strips}


def _split(cell, x, y, w, h, edges, path, p: Params, res: Result, sash_size) -> None:
    left, top, right, bottom = edges
    vertical = cell["split"] == "v"
    clear = h - top - bottom if vertical else w - left - right
    under_arch = res.arch is not None and y < 0.01
    if under_arch and not vertical:  # a transom may not cross the curve (D1)
        upper = float(cell["sizes"][0]) - divider_inset(cell, 0, p)
        if upper < res.arch.spring - 0.01:
            raise EngineError("Arka ostidagi gorizontal impost arka boshlanishidan pastda bo'lsin "
                              f"(yuqoridan kamida {math.ceil(res.arch.spring + divider_inset(cell, 0, p)):g} mm)",
                              f"{path}.cells.0")
    pos = 0.0
    for i, child in enumerate(cell["cells"]):
        size, inner = float(cell["sizes"][i]), part_edges(cell, i, edges, p)
        if vertical:
            _walk(child, x + pos, y, size, h, inner, f"{path}.cells.{i}", p, res, sash_size)
        else:
            _walk(child, x, y + pos, w, size, inner, f"{path}.cells.{i}", p, res, sash_size)
        pos += size
        if i == len(cell["cells"]) - 1:
            return
        if is_shtulp(cell, i):
            length = clear + 2 * p.sash_overlap - p.shtulp_deduction  # it is screwed along the sash
            if length <= 0:
                raise EngineError("Shtulp uchun joy qolmadi", path)
            res.counts["shtulp"] += 1
            res.pieces.append(Piece("shtulp", length, f"Shtulp {res.counts['shtulp']:.0f}"))
            if not p.shtulp_gap:
                res.warnings.append({"path": f"{path}.cells.{i}", "code": "shtulp_gap", "text":
                                     "Shtulp oralig'i 0 mm: tabaqalar bir-biriga tegib turadigan qilib hisoblandi. "
                                     "Profil tizimida kiriting"})
            continue
        res.counts["mullion"] += 1
        label = f"Impost {res.counts['mullion']:.0f} — {'vertikal' if vertical else 'gorizontal'}"
        span = clear
        if under_arch and vertical:  # it reaches the curve at its axis; the top end is cut to it
            span = y + h - bottom - res.arch.inner_y(x + pos)
            label += ", arkagacha"
        res.pieces.append(Piece("door_mullion" if res.door_block else "mullion", span + p.mullion_allowance,
                                label + (", tabaqa ichida" if sash_size else "")))
        res.lengths_m["mullion"] += span / 1000


def _sash(sash: dict, ow: float, oh: float, tag: str, path: str, p: Params, res: Result) -> tuple[float, float]:
    """The four sash pieces, its rubber and counts; returns its outer size."""
    stype = sash["type"]
    sw, sh = ow + 2 * p.sash_overlap, oh + 2 * p.sash_overlap
    if sw <= 2 * p.sash_width or sh <= 2 * p.sash_width:
        raise EngineError(f"Katak {tag}: tabaqa uchun juda tor", path)
    at = (sash.get("handle") or {}).get("at", "middle")
    if stype in SIDE_HUNG and at != "middle" and float(at) >= sh:
        raise EngineError(f"Katak {tag}: ruchka {float(at):g} mm da, tabaqa bo'yi esa {_r(sh):g} mm", path)
    role, what = ("door_sash", "Eshik tabaqasi") if stype == "door" else ("sash", "Tabaqa")
    wd = 2 * p.weld_allowance
    res.pieces += [Piece(role, length + wd, f"{what} {tag} — {side}")
                   for length, side in ((sw, "yuqori"), (sw, "past"), (sh, "chap"), (sh, "o'ng"))]
    res.counts["sash"] += 1
    res.counts[stype] += 1
    res.counts["net"] += bool(sash.get("net"))
    res.lengths_m["rubber_sash"] += 2 * (sw + sh) / 1000
    res.lengths_m["rubber_opening"] += 2 * (ow + oh) / 1000  # the frame's rebate the sash closes onto
    _check_limits(sw, sh, tag, path, p, res)
    return sw, sh


def _check_limits(sw: float, sh: float, tag: str, path: str, p: Params, res: Result) -> None:
    """D5: the workshop sometimes makes an oversize sash anyway, so it is told, not stopped."""
    w, h = _r(sw), _r(sh)
    out = [f"{name} {limit:g} mm dan {word}" for name, limit, word, bad in (
        ("eni", p.sash_min_width, "kichik", w < p.sash_min_width),
        ("eni", p.sash_max_width, "katta", w > p.sash_max_width),
        ("bo'yi", p.sash_min_height, "kichik", h < p.sash_min_height),
        ("bo'yi", p.sash_max_height, "katta", h > p.sash_max_height)) if limit and bad]
    if out:
        res.warnings.append({"path": path, "code": "sash_size",
                             "text": f"Katak {tag}: tabaqa {w:g} × {h:g} mm — {', '.join(out)}"})


def _sliding(cell, sash, n, ow, oh, path, info, p: Params, res: Result) -> None:
    """Equal panels on rails: each is a full sash with its own filling; neighbours overlap, nothing stands between."""
    panels, slide = sash["panels"], sash.get("slide", "center")
    track = rails(panels, slide)
    joints = sum(a != b for a, b in zip(track, track[1:], strict=False))  # the middle pair meets on one rail
    sw = (ow + 2 * p.sash_overlap + joints * p.slide_overlap) / panels
    sh = oh + 2 * p.sash_overlap
    iw, ih = sw - 2 * p.sash_width, sh - 2 * p.sash_width
    fill = cell.get("fill", "glass")
    d = p.glass_deduction_sash if fill == "glass" else 0
    fw, fh = iw - d, ih - d
    if fw <= 0 or fh <= 0:
        raise EngineError(f"Katak {n}: razdvijnoy tabaqa uchun juda tor", path)
    wd, ba = 2 * p.weld_allowance, p.bead_allowance
    m2 = round(fw * fh / 1_000_000, 4)
    for k in range(1, panels + 1):
        tag = f"{n}.{k}"
        res.pieces += [Piece("sliding_sash", length + wd, f"Razdvijnoy {tag} — {side}")
                       for length, side in ((sw, "yuqori"), (sw, "past"), (sh, "chap"), (sh, "o'ng"))]
        res.pieces += [Piece("bead", length + ba, f"Shtapik {tag} — {side}")
                       for length, side in ((iw, "gorizontal"), (iw, "gorizontal"), (ih, "vertikal"), (ih, "vertikal"))]
        row = {"cell": n, "panel": k, "w": _r(fw), "h": _r(fh), "m2": m2}
        if fill == "glass":
            if cell.get("grid"):
                row["grid"] = info["grid"] = _grid(cell["grid"], fw, fh, m2, res)
            res.glass.append({**row, "item": cell.get("glass")})
        else:
            res.fills.append(_fill_row(cell, {**row, "fill": fill}, fw, fh, res))
    res.counts["sash"] += panels
    res.counts["sliding"] += panels
    res.counts["net"] += bool(sash.get("net"))
    _check_limits(sw, sh, str(n), path, p, res)
    res.lengths_m["rubber_sash"] += panels * 2 * (sw + sh) / 1000
    res.lengths_m["rail"] += max(track) * ow / 1000
    if fill == "glass":
        res.lengths_m["rubber_glass"] += panels * 2 * (fw + fh) / 1000
        info["glass"] = [_r(fw), _r(fh)]
    info["sash_size"] = [_r(sw), _r(sh)]
    info["rails"] = track
    res.cells.append(info)
