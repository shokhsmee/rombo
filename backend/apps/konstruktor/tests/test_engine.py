"""add-window-constructor: engine and cutting scenarios (no database)."""

import pytest

from apps.konstruktor.engine import CutError, EngineError, Params, calculate, cut, equalise, rails

P = Params(frame_width=60, mullion_width=80, sash_width=76, weld_allowance=3, mullion_allowance=6,
           sash_overlap=8, glass_deduction_fixed=10, glass_deduction_sash=10)


def lengths(res, role):
    return sorted(p.length for p in res.pieces if p.role == role)


def test_fixed_window():
    res = calculate({"w": 1200, "h": 1400, "root": {"fill": "glass"}}, P)
    assert lengths(res, "frame") == [1206, 1206, 1406, 1406]
    assert [(g["w"], g["h"]) for g in res.glass] == [(1070, 1270)]
    assert round(res.glass[0]["m2"], 3) == 1.359
    assert res.area_m2 == pytest.approx(1.68)
    assert lengths(res, "bead") == [1080, 1080, 1280, 1280]
    assert res.counts["sash"] == 0


def test_two_cells_one_mullion():
    res = calculate({"w": 1200, "h": 1400, "root": {"split": "v", "sizes": [600, 600],
                                                     "cells": [{"fill": "glass"}, {"fill": "glass"}]}}, P)
    assert lengths(res, "mullion") == [1286]
    assert len(res.glass) == 2
    # each cell: 600 − 60 (frame) − 40 (half impost) = 500 light opening, glass 490
    assert [g["w"] for g in res.glass] == [490, 490]
    assert res.counts["mullion_ends"] == 2


def test_tilt_turn_sash():
    res = calculate({"w": 1200, "h": 1400, "root": {"split": "v", "sizes": [600, 600], "cells": [
        {"fill": "glass"}, {"fill": "glass", "sash": {"type": "tilt_turn", "hinge": "left"}}]}}, P)
    assert lengths(res, "sash") == [522, 522, 1302, 1302]  # opening 500 × 1280 + 2×8 overlap + 2×3 weld
    assert res.glass[1]["w"] == 354 and res.glass[1]["h"] == 1134  # 516 − 2×76 − 10
    assert res.counts["tilt_turn"] == 1 and res.counts["sash"] == 1
    assert res.lengths_m["rubber_sash"] == pytest.approx(2 * (516 + 1296) / 1000)


def test_nested_split_and_door():
    design = {"w": 2000, "h": 2200, "root": {"split": "v", "sizes": [800, 1200], "cells": [
        {"fill": "panel", "sash": {"type": "door", "hinge": "right"}},
        {"split": "h", "sizes": [1500, 700], "cells": [{"fill": "glass"}, {"fill": "lambri"}]}]}}
    res = calculate(design, P)
    assert res.counts["door"] == 1 and len(lengths(res, "door_sash")) == 4
    assert res.counts["mullion"] == 2
    # the horizontal impost runs from the vertical impost to the frame: 1200 − 40 − 60 + 6
    assert 1106 in lengths(res, "mullion")
    assert {f["fill"] for f in res.fills} == {"panel", "lambri"}


@pytest.mark.parametrize("design, message", [
    ({"w": 1200, "h": 1400, "root": {"split": "v", "sizes": [1250, -50], "cells": [{}, {}]}}, "kichik"),
    ({"w": 1200, "h": 1400, "root": {"split": "v", "sizes": [600, 500], "cells": [{}, {}]}}, "yig'indisi"),
    ({"w": 200, "h": 1400}, "Eni"),
    ({"w": 1200, "h": 1400, "root": {"split": "v", "sizes": [600, 600], "sash": {"type": "turn"},
                                      "cells": [{}, {}]}}, "tabaqa"),
])
def test_invalid(design, message):
    with pytest.raises(EngineError) as e:
        calculate(design, P)
    assert message in e.value.message


def test_same_input_same_output():
    d = {"w": 1500, "h": 1500, "root": {"split": "v", "sizes": [500, 500, 500], "cells": [{}, {}, {}]}}
    assert calculate(d, P).as_dict() == calculate(d, P).as_dict()


def test_cut_one_bar():
    plan = cut([{"length": x, "label": str(x)} for x in (1406, 1406, 1206, 1206)], bar_length=6500, kerf=5)
    assert plan["count"] == 1
    assert plan["bars"][0]["offcut"] == 1256


def test_cut_best_fit_pools_pieces():
    pieces = [{"length": x, "label": ""} for x in (3000, 3000, 3000, 3400, 3400)]
    plan = cut(pieces, bar_length=6500, kerf=5)
    # 3400 + 3000 fit one bar twice; the last 3000 takes a third
    assert plan["count"] == 3


def test_cut_too_long():
    with pytest.raises(CutError) as e:
        cut([{"length": 6800, "label": "Rom — chap"}], bar_length=6500)
    assert "xlistdan uzun" in e.value.message


def newton(width, top=1450, bottom=3000, panels=6, slide="center"):
    """The order of 15.12.2026: three fixed panes over six sliding panels."""
    third = round(width / 3, 2)
    return {"w": width, "h": top + bottom, "root": {"split": "h", "sizes": [top, bottom], "cells": [
        {"split": "v", "sizes": [third, third, width - 2 * third], "cells": [{"fill": "glass"}] * 3},
        {"fill": "glass", "sash": {"type": "sliding", "panels": panels, "slide": slide}}]}}


def test_newton_opening():
    res = calculate(newton(5640), P)
    assert len(lengths(res, "mullion")) == 3  # 1 horizontal + 2 vertical, none between the panels
    assert len(lengths(res, "sliding_sash")) == 24 and not lengths(res, "sash")
    assert len(res.glass) == 9 and [g.get("panel") for g in res.glass[3:]] == [1, 2, 3, 4, 5, 6]
    assert res.counts["sliding"] == 6
    assert res.lengths_m["rail"] == pytest.approx(3 * 5.52)  # 3 rails over the 5640 − 2 × 60 opening
    # (5520 + 2 × 8) / 6 = 922.67 wide, + 2 × 3 weld
    assert max(p.length for p in res.pieces if p.role == "sliding_sash" and "yuqori" in p.label) == pytest.approx(928.667, abs=.01)


def test_newton_order_area():
    assert round(sum(calculate(newton(w), P).area_m2 for w in (5640, 4600, 4370)), 1) == 65.0


def test_slide_overlap_widens_panels():
    from dataclasses import replace

    plain = calculate(newton(5640), P).cells[3]["sash_size"][0]
    # 5 joints, the middle one meets on one rail: 4 overlaps of 30 mm shared by 6 panels
    assert calculate(newton(5640), replace(P, slide_overlap=30)).cells[3]["sash_size"][0] == pytest.approx(plain + 20, abs=.11)


def test_rails():
    assert rails(6, "center") == [1, 2, 3, 3, 2, 1]
    assert rails(3, "left") == [1, 2, 3] and rails(3, "right") == [3, 2, 1]


@pytest.mark.parametrize("sash", [{"panels": 5, "slide": "center"}, {"panels": 1}, {"panels": 9, "slide": "left"},
                                  {}, {"panels": "4"}, {"panels": 4, "slide": "up"}])
def test_bad_sliding(sash):
    with pytest.raises(EngineError) as e:
        calculate({"w": 3000, "h": 2400, "root": {"sash": {"type": "sliding", **sash}}}, P)
    assert e.value.path == "root"


# ------------------------------------------------------------------ equalise (adopt-profstroy-builder)

FIX, TT = {"fill": "glass"}, {"fill": "glass", "sash": {"type": "tilt_turn", "hinge": "left"}}


def row(w, *cells, h=1400, split="v", part=200):
    """A split whose parts are far from equal: the last one takes what is left over the `part` mm ones."""
    span = w if split == "v" else h
    sizes = [part] * (len(cells) - 1)
    return {"w": w, "h": h, "root": {"split": split, "sizes": [*sizes, span - sum(sizes)], "cells": list(cells)}}


def test_equalise_glass_three_fixed():
    d = row(2000, FIX, FIX, FIX)
    out = equalise(d, "root", "glass", P)
    assert len({g["w"] for g in calculate(out, P).glass}) == 1
    a, b, c = out["root"]["sizes"]
    assert a - b == pytest.approx(20, abs=.02) and c - b == pytest.approx(20, abs=.02)
    assert a + b + c == pytest.approx(2000)
    assert d["root"]["sizes"] == [200, 200, 1600]  # the input is not changed


def test_equalise_axis():
    assert equalise(row(2000, FIX, FIX, FIX), "root", "axis", P)["root"]["sizes"] == [667, 667, 666]


def test_equalise_next_to_a_sash():
    """A sash takes more than the frame: equal glass and equal light opening are different answers."""
    glass = calculate(equalise(row(1500, FIX, TT), "root", "glass", P), P)
    assert glass.glass[0]["w"] == glass.glass[1]["w"] and glass.cells[0]["opening"] != glass.cells[1]["opening"]
    opening = calculate(equalise(row(1500, FIX, TT), "root", "opening", P), P)
    assert opening.cells[0]["opening"] == opening.cells[1]["opening"]
    assert opening.glass[0]["w"] != opening.glass[1]["w"]


@pytest.mark.parametrize("split, dim", [("v", "w"), ("h", "h")])
@pytest.mark.parametrize("other", [
    {"fill": "panel"}, {"fill": "panel", "sash": {"type": "door", "hinge": "left"}},
    {"fill": "glass", "sash": {"type": "sliding", "panels": 3, "slide": "left"}},
    {"fill": "lambri", "sash": {"type": "sliding", "panels": 4, "slide": "center"}}])
def test_equalise_agrees_with_calculate(split, dim, other):
    """Whatever stands in the parts, the sizes `calculate` gives are the same: the two never drift apart."""
    from dataclasses import replace

    p = replace(P, slide_overlap=30, glass_deduction_sash=14, sash_overlap=7)
    res = calculate(equalise(row(5000, FIX, other, TT, h=3000, split=split, part=700), "root", "glass", p), p)
    sizes = {round(r[dim], 1) for r in (*res.glass, *res.fills)}
    assert max(sizes) - min(sizes) <= .11, sizes


def test_equalise_inner_split_and_scales_what_is_inside():
    # balcony: door | (two windows over a panel); the windows have the impost on one side and the frame on the other
    d = {"w": 2100, "h": 2150, "root": {"split": "v", "sizes": [750, 1350], "cells": [
        {"fill": "glass", "sash": {"type": "door", "hinge": "left"}},
        {"split": "h", "sizes": [1400, 750], "cells": [
            {"split": "v", "sizes": [675, 675], "cells": [FIX, FIX]}, {"fill": "panel"}]}]}}
    out = equalise(d, "root.cells.1.cells.0", "glass", P)
    assert out["root"]["cells"][1]["cells"][0]["sizes"] == [665, 685]
    assert [g["w"] for g in calculate(out, P).glass[1:]] == [575, 575]
    # the whole block by light opening: the windows inside follow their column
    out = equalise(d, "root", "opening", P)
    assert out["root"]["sizes"] == [1050, 1050] and out["root"]["cells"][1]["cells"][0]["sizes"] == [525, 525]
    calculate(out, P)
    # by glass there is no single answer: that column holds two panes side by side
    with pytest.raises(EngineError) as e:
        equalise(d, "root", "glass", P)
    assert e.value.path == "root.cells.1" and "yorug' joy" in e.value.message


@pytest.mark.parametrize("path, by, message", [
    ("root.cells.0", "glass", "bo'linmagan"), ("root.cells.7", "glass", "bunday qism"),
    ("root.cells.0.cells.0", "axis", "bunday qism"), ("__class__", "axis", "bunday qism"),
    ("root", "weight", "Nimasi")])
def test_equalise_refuses(path, by, message):
    with pytest.raises(EngineError) as e:
        equalise(row(1200, FIX, FIX), path, by, P)
    assert message in e.value.message


def test_equalise_too_narrow():
    with pytest.raises(EngineError) as e:  # 4 × 150 mm parts; equal glass would make the middle ones 140
        equalise(row(600, FIX, FIX, FIX, FIX, part=150), "root", "glass", P)
    assert "kichik" in e.value.message
