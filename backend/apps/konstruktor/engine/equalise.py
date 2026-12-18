"""Make the parts of one split equal by glass, by light opening or by axis (adopt-profstroy-builder D3).

Equal parts to the impost axis give unequal glass: an outer part loses the frame, an inner one two half
imposts. Here the sizes are solved so that what the user sees as equal comes out equal. Every width below is
linear in the part size (`width = slope × size − minus`), so one equation per split is enough. What the profiles
take comes from `geometry`; `test_equalise_*` compare the result with `calculate`.
"""

from __future__ import annotations

import re
from copy import deepcopy
from math import floor

from apps.konstruktor.engine.geometry import EngineError, Params, part_edges, rails, sash_edges, validate

EQUALISE_BY = ("glass", "opening", "axis")
_PATH = re.compile(r"root(\.cells\.\d{1,3})*", re.ASCII)


def equalise(design: dict, path: str, by: str, p: Params) -> dict:
    """A copy of the design with the sizes of the split at `path` ("root.cells.1") made equal by `by`."""
    if by not in EQUALISE_BY:
        raise EngineError("Nimasi teng bo'lishi noto'g'ri")
    w, h, _ = validate(design)
    out = deepcopy(design)
    cell, w, h, edges, in_sash = _find(out.get("root") or {}, path, w, h, p)
    if not cell.get("split"):
        raise EngineError("Bu katak bo'linmagan — tenglash uchun impostni tanlang", path)
    vertical = cell["split"] == "v"
    span, n = (w if vertical else h), len(cell["cells"])

    if by == "axis":
        sizes = _even(span, n)
    else:
        lines = []
        for i, c in enumerate(cell["cells"]):
            left, top, right, bottom = part_edges(cell, i, edges, p)
            lines.append(_measure(c, cell["split"], left + right if vertical else top + bottom, by, p,
                                  f"{path}.cells.{i}", in_sash))
        equal = (span - sum(minus / slope for slope, minus in lines)) / sum(1 / slope for slope, _ in lines)
        if equal <= 0:
            raise EngineError("Tenglash uchun joy yetmaydi", path)
        sizes = _close([round((equal + minus) / slope, 2) for slope, minus in lines], span)

    cell["sizes"] = sizes
    for child, size in zip(cell["cells"], sizes, strict=True):
        _fit(child, size if vertical else w, h if vertical else size)
    validate(out)  # a part may have become too small
    return out


def _find(cell: dict, path: str, w: float, h: float, p: Params) -> tuple[dict, float, float, tuple, bool]:
    """The cell at `path`, its span, what the profiles take from it on each side (inside its own sash, when it
    has one) and whether it stands in a sash."""
    edges, in_sash = (p.frame_width,) * 4, False
    if not isinstance(path, str) or not _PATH.fullmatch(path):
        raise EngineError("Chizmada bunday qism yo'q")
    if cell.get("sash") and cell.get("split"):
        edges, in_sash = sash_edges(edges, p), True
    for i in (int(x) for x in path.split(".")[2::2]):
        if not cell.get("split") or i >= len(cell["cells"]):
            raise EngineError("Chizmada bunday qism yo'q")
        edges, size = part_edges(cell, i, edges, p), float(cell["sizes"][i])
        w, h = (size, h) if cell["split"] == "v" else (w, size)
        cell = cell["cells"][i]
        if cell.get("sash") and cell.get("split"):
            edges, in_sash = sash_edges(edges, p), True
    return cell, w, h, edges, in_sash


def _measure(cell: dict, split: str, inset: float, by: str, p: Params, path: str, in_sash: bool) -> tuple[float, float]:
    """(slope, minus) of what has to be equal; `inset` = what the profiles on both sides take from the part."""
    if by == "opening":
        return 1.0, inset
    sash = cell.get("sash") or None
    if cell.get("split"):
        if sash:
            inset, in_sash = sum(sash_edges((inset / 2, inset / 2), p)), True
        # rows inside a column all span it, so they count as one as long as their glass is equally wide
        inner = set() if cell["split"] == split else {_measure(c, split, inset, by, p, path, in_sash) for c in cell["cells"]}
        if len(inner) != 1:
            raise EngineError("Qism ichida har xil oynalar bor — yorug' joy bo'yicha tenglang", path)
        return inner.pop()
    is_glass = cell.get("fill", "glass") == "glass"
    if not sash:
        deduction = p.glass_deduction_sash if in_sash else p.glass_deduction_fixed
        return 1.0, inset + (deduction if is_glass else 0)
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
