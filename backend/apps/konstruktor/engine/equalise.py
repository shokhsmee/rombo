"""Make the parts of one split equal by glass, by light opening or by axis (adopt-profstroy-builder D3).

Equal parts to the impost axis give unequal glass: an outer part loses the frame, an inner one two half
imposts. Here the sizes are solved so that what the user sees as equal comes out equal. Every width below is
linear in the part size (`width = slope × size − minus`), so one equation per split is enough. The formulas
repeat `geometry._walk`; `test_equalise_*` compare the two through `calculate`.
"""

from __future__ import annotations

import re
from copy import deepcopy
from math import floor

from apps.konstruktor.engine.geometry import EngineError, Params, _inset, rails, validate

EQUALISE_BY = ("glass", "opening", "axis")
_PATH = re.compile(r"root(\.cells\.\d{1,3})*", re.ASCII)


def equalise(design: dict, path: str, by: str, p: Params) -> dict:
    """A copy of the design with the sizes of the split at `path` ("root.cells.1") made equal by `by`."""
    if by not in EQUALISE_BY:
        raise EngineError("Nimasi teng bo'lishi noto'g'ri")
    w, h, _ = validate(design)
    out = deepcopy(design)
    cell, w, h, edges = _find(out.get("root") or {}, path, w, h)
    if not cell.get("split"):
        raise EngineError("Bu katak bo'linmagan — tenglash uchun impostni tanlang", path)
    vertical = cell["split"] == "v"
    span, n = (w if vertical else h), len(cell["cells"])
    first, last = (edges[0], edges[2]) if vertical else (edges[1], edges[3])

    if by == "axis":
        sizes = _even(span, n)
    else:
        lines = [_measure(c, cell["split"], _inset(first if i == 0 else "mullion", p)
                          + _inset(last if i == n - 1 else "mullion", p), by, p, f"{path}.cells.{i}")
                 for i, c in enumerate(cell["cells"])]
        equal = (span - sum(minus / slope for slope, minus in lines)) / sum(1 / slope for slope, _ in lines)
        if equal <= 0:
            raise EngineError("Tenglash uchun joy yetmaydi", path)
        sizes = _close([round((equal + minus) / slope, 2) for slope, minus in lines], span)

    cell["sizes"] = sizes
    for child, size in zip(cell["cells"], sizes, strict=True):
        _fit(child, size if vertical else w, h if vertical else size)
    validate(out)  # a part may have become too small
    return out


def _find(cell: dict, path: str, w: float, h: float) -> tuple[dict, float, float, tuple]:
    """The cell at `path`, its span and its edges (left, top, right, bottom)."""
    edges = ("frame",) * 4
    if not isinstance(path, str) or not _PATH.fullmatch(path):
        raise EngineError("Chizmada bunday qism yo'q")
    for i in (int(x) for x in path.split(".")[2::2]):
        if not cell.get("split") or i >= len(cell["cells"]):
            raise EngineError("Chizmada bunday qism yo'q")
        left, top, right, bottom = edges
        size, last = float(cell["sizes"][i]), i == len(cell["cells"]) - 1
        if cell["split"] == "v":
            w, edges = size, (left if i == 0 else "mullion", top, right if last else "mullion", bottom)
        else:
            h, edges = size, (left, top if i == 0 else "mullion", right, bottom if last else "mullion")
        cell = cell["cells"][i]
    return cell, w, h, edges


def _measure(cell: dict, split: str, inset: float, by: str, p: Params, path: str) -> tuple[float, float]:
    """(slope, minus) of what has to be equal; `inset` = what the profiles on both sides take from the part."""
    if by == "opening":
        return 1.0, inset
    if cell.get("split"):
        # rows inside a column all span it, so they count as one as long as their glass is equally wide
        inner = set() if cell["split"] == split else {_measure(c, split, inset, by, p, path) for c in cell["cells"]}
        if len(inner) != 1:
            raise EngineError("Qism ichida har xil oynalar bor — yorug' joy bo'yicha tenglang", path)
        return inner.pop()
    sash = cell.get("sash") or None
    is_glass = cell.get("fill", "glass") == "glass"
    if not sash:
        return 1.0, inset + (p.glass_deduction_fixed if is_glass else 0)
    own = 2 * p.sash_width + (p.glass_deduction_sash if is_glass else 0)
    if sash["type"] == "sliding" and split == "v":
        track = rails(sash["panels"], sash.get("slide", "center"))
        joints = sum(a != b for a, b in zip(track, track[1:], strict=False))
        n = sash["panels"]
        return 1 / n, (inset - 2 * p.sash_overlap - joints * p.slide_overlap) / n + own
    return 1.0, inset - 2 * p.sash_overlap + own


def _close(sizes: list[float], span: float) -> list[float]:
    """The last part takes the rounding, so the parts always add up to the span."""
    sizes = [*sizes[:-1], round(span - sum(sizes[:-1]), 2)]
    return [int(s) if float(s).is_integer() else s for s in sizes]


def _even(span: float, n: int) -> list[float]:
    return _close([floor(span / n + 0.5)] * n, span)


def _fit(cell: dict, w: float, h: float) -> None:
    """Scale the splits inside a part that changed size (same rule as `fitCell` in design.ts)."""
    if not cell.get("split"):
        return
    span = w if cell["split"] == "v" else h
    sizes = [float(s) for s in cell["sizes"]]
    total = sum(sizes)
    if abs(total - span) > 0.005:
        sizes = cell["sizes"] = _close([floor(s / total * span + 0.5) for s in sizes], span)
    for child, size in zip(cell["cells"], sizes, strict=True):
        _fit(child, size if cell["split"] == "v" else w, h if cell["split"] == "v" else size)
