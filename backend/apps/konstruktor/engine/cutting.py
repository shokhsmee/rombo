"""Cutting pieces from stock bars (raskroy): best-fit decreasing with saw kerf and end trim.

Deterministic: the same pieces give the same plan. Each piece takes its length plus one kerf (the cut that
frees it); the last piece on a bar may take the end without a kerf when it fits exactly.

Stored offcuts (add-profile-offcuts D6) are bars that exist before the first new one is opened: their own
length, no end trim. `count` is the number of new bars only — what is bought and priced.
"""

from __future__ import annotations

from dataclasses import dataclass, field


class CutError(ValueError):
    def __init__(self, message: str, label: str = ""):
        super().__init__(message)
        self.message, self.label = message, label


@dataclass
class Bar:
    capacity: float
    pieces: list[dict] = field(default_factory=list)
    used: float = 0.0
    offcut: dict | None = None  # a stored offcut this bar is, {id, code, name, length}

    @property
    def remaining(self) -> float:
        return self.capacity - self.used


def cut(pieces: list[dict], *, bar_length: float, kerf: float = 5, trim: float = 0,
        stock: list[dict] | None = None) -> dict:
    """pieces: [{length, label, ...}], stock: [{id, length, ...}] stored offcuts →
    {bars: [{pieces, used, offcut, stock?}], count (new bars), stock_used, stock_unused: [ids], total_length,
    waste_pct}."""
    if bar_length <= 0:
        raise CutError("Profil (xlist) uzunligi kiritilmagan")
    capacity = bar_length - trim
    bars: list[Bar] = [Bar(float(s["length"]), offcut=s)
                       for s in sorted(stock or [], key=lambda s: (float(s["length"]), s["id"]))]
    ordered = sorted(pieces, key=lambda x: (-x["length"], x.get("label", "")))
    for pc in ordered:
        length = float(pc["length"])
        if length > capacity + 1e-6 and not any(b.offcut and b.remaining + 1e-6 >= length for b in bars):
            raise CutError(f"Profil xlistdan uzun: {pc.get('label', '')} {length:g} mm > {capacity:g} mm",
                           pc.get("label", ""))
        best, best_left = None, None
        for b in bars:
            need = length + kerf if b.remaining - length >= kerf else length
            if b.remaining + 1e-6 >= need:
                left = b.remaining - need
                if best is None or left < best_left - 1e-9:
                    best, best_left = b, left
        if best is None:
            best = Bar(capacity)
            bars.append(best)
        take = length + kerf if best.remaining - length >= kerf else length
        best.used += take
        best.pieces.append(pc)
    used = [b for b in bars if b.pieces]
    used.sort(key=lambda b: b.offcut is None)  # stored offcuts first, then new bars in the order opened
    new = sum(1 for b in used if b.offcut is None)
    total = sum(float(p["length"]) for p in pieces)
    material = bar_length * new + sum(b.capacity for b in used if b.offcut)
    return {
        "count": new,
        "bar_length": bar_length,
        "stock_used": len(used) - new,
        "stock_unused": [b.offcut["id"] for b in bars if b.offcut and not b.pieces],
        "total_length": round(total, 1),
        "waste_pct": round((material - total) / material * 100, 1) if material else 0.0,
        "bars": [{"pieces": b.pieces, "used": round(b.used, 1), "offcut": round(b.remaining, 1),
                  **({"stock": b.offcut} if b.offcut else {})} for b in used],
    }
