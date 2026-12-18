"""add-window-constructor: engine and cutting scenarios (no database)."""

import json
from dataclasses import replace
from pathlib import Path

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


# ------------------------------------------------------------------ the sash (adopt-profstroy-builder step 2)


def test_schema_1_results_did_not_change():
    """Every template of the editor, as the engine calculated it before schema 2 (stored results must stay valid)."""
    golden = json.loads((Path(__file__).parent / "golden_schema1.json").read_text(encoding="utf-8"))
    for case in golden["cases"]:
        res = calculate(case["design"], Params(**golden["params"])).as_dict()
        assert res.pop("warnings") == [], case["name"]
        assert (res["counts"].pop("shtulp"), res["counts"].pop("net")) == (0, 0)
        # add-section-sizes-and-lambri: totals of lambri strips (the golden drawings have no lambri)
        assert (res["counts"].pop("lambri_strips"), res["lengths_m"].pop("lambri")) == (0, 0)
        # add-quote-sheet-lines: cleats follow the sashes; the opening seal is new; no sill or dismantling was drawn
        assert res["counts"].pop("corners") == 4 + 4 * res["counts"]["sash"], case["name"]
        assert (res["counts"].pop("dismantle"), res.pop("sill")) == (0, None)
        assert res["lengths_m"].pop("rubber_opening") >= 0
        assert res == case["result"], case["name"]


def sash(type="tilt_turn", hinge="left", **more):
    return {"type": type, "hinge": hinge, **more}


def door_with_crossbar(**more):
    """A balcony door: glass over a panel with an impost between them, inside one sash."""
    return {"split": "h", "sizes": [1400, 750], "sash": sash("door", **more),
            "cells": [{"fill": "glass"}, {"fill": "panel"}]}


def test_impost_inside_a_sash():
    res = calculate({"w": 750, "h": 2150, "root": door_with_crossbar()}, P)
    assert res.counts["sash"] == res.counts["door"] == 1 and len(lengths(res, "door_sash")) == 4
    assert len(res.glass) == 1 and [f["fill"] for f in res.fills] == ["panel"]
    # sash 750 − 2 × 60 + 2 × 8 = 646 wide, 494 inside it: the crossbar, and the width of what it divides
    assert lengths(res, "mullion") == [494 + 6] and res.counts["mullion_ends"] == 2
    assert res.glass[0]["w"] == 484 and res.fills[0]["w"] == 494
    # the light openings and the crossbar fill the sash from top to bottom: 2150 − 2 × 60 + 16 − 2 × 76
    assert res.cells[0]["opening"][1] + 80 + res.cells[1]["opening"][1] == 1894
    assert [c["sash_size"] for c in res.cells] == [[646, 2046]] * 2
    assert {p.label for p in res.pieces if p.role == "door_sash"} == {
        f"Eshik tabaqasi 1–2 — {s}" for s in ("yuqori", "past", "chap", "o'ng")}


def test_a_sash_with_one_cell_and_a_divided_one_agree():
    """The same sash, whole or divided: its own pieces do not depend on what stands inside."""
    whole = calculate({"w": 750, "h": 2150, "root": {"fill": "glass", "sash": sash("door")}}, P)
    divided = calculate({"w": 750, "h": 2150, "root": door_with_crossbar()}, P)
    assert lengths(whole, "door_sash") == lengths(divided, "door_sash")
    assert whole.lengths_m["rubber_sash"] == divided.lengths_m["rubber_sash"]
    assert whole.glass[0]["w"] == divided.glass[0]["w"]


@pytest.mark.parametrize("root, path, message", [
    ({**door_with_crossbar(), "cells": [{"fill": "glass", "sash": sash()}, {}]}, "root.cells.0", "Tabaqa ichida tabaqa"),
    ({**door_with_crossbar(), "sash": sash("sliding", panels=2, slide="left")}, "root", "Razdvijnoy tabaqa ichiga"),
    ({"sash": sash(handle={"at": 3000})}, "root", "ruchka 3000 mm da"),
    ({"sash": sash(handle={"at": -5})}, "root", "Ruchka balandligi"),
    ({"sash": sash(handle="high")}, "root", "Ruchka balandligi"),
    ({"sash": sash(handle={"at": "x"})}, "root", "Ruchka balandligi"),
    ({"sash": sash(net="yes")}, "root", "belgisi"), ({"sash": "door"}, "root", "Tabaqa turi")])
def test_bad_sash(root, path, message):
    with pytest.raises(EngineError) as e:
        calculate({"w": 900, "h": 2150, "root": root}, P)
    assert e.value.path == path and message in e.value.message


def test_handle_outwards_and_net():
    res = calculate(row(1500, {"sash": sash(handle={"at": 1000}, out=True, net=True)}, {"sash": sash(net=True)}, FIX,
                        part=500), P)
    assert res.counts["net"] == 2 and res.counts["sash"] == 2
    plain = calculate(row(1500, TT, TT, FIX, part=500), P)
    assert [p.as_dict() for p in res.pieces] == [p.as_dict() for p in plain.pieces]


def pair(left=None, right=None, **more):
    """Two sashes that meet without a post between them."""
    return {"w": 1300, "h": 1400, "root": {
        "split": "v", "sizes": [650, 650], "dividers": ["shtulp"],
        "cells": [left or {"sash": sash()}, right or {"sash": sash("turn", "right")}], **more}}


def test_shtulp():
    res = calculate(pair(), replace(P, shtulp_gap=12, shtulp_deduction=40))
    assert not lengths(res, "mullion") and res.counts["mullion"] == res.counts["mullion_ends"] == 0
    # sash height 1400 − 120 + 16 = 1296
    assert lengths(res, "shtulp") == [1296 - 40] and res.counts["shtulp"] == 1
    # the two sashes and the gap between them fill the frame opening and cover it by 8 mm on both sides
    assert [c["sash_size"][0] for c in res.cells] == [592, 592] and 592 * 2 + 12 == 1300 - 120 + 16
    assert not res.warnings
    assert [w["code"] for w in calculate(pair(), P).warnings] == ["shtulp_gap"]  # the workshop has not given it yet


def test_impost_next_to_a_shtulp():
    d = pair()
    d["w"], root = 2000, d["root"]
    root["sizes"], root["cells"], root["dividers"] = [700, 650, 650], [FIX, *root["cells"]], ["impost", "shtulp"]
    res = calculate(d, P)
    assert len(lengths(res, "mullion")) == len(lengths(res, "shtulp")) == 1


@pytest.mark.parametrize("design, path, message", [
    (pair(left=FIX), "root.cells.0", "Shtulpning ikki tomonida tabaqa bo'lsin"),
    (pair(right={"sash": sash("tilt", "bottom")}), "root.cells.1", "Shtulpning ikki tomonida"),
    (pair(left={"sash": sash("turn", "right")}), "root.cells.0", "tashqi tomonda"),
    (pair(right={"sash": sash()}), "root.cells.1", "o'ngdagi tabaqaniki o'ngda"),
    (pair(dividers=["glue"]), "root", "Bo'lgich turi"), (pair(dividers=["shtulp", "impost"]), "root", "Bo'lgich turi"),
    (pair(split="h", sizes=[700, 700]), "root", "yonma-yon")])
def test_bad_shtulp(design, path, message):
    with pytest.raises(EngineError) as e:
        calculate(design, P)
    assert e.value.path == path and message in e.value.message


def test_sash_outside_the_limits_is_a_warning():
    p = replace(P, sash_min_width=400, sash_max_width=1000, sash_min_height=500, sash_max_height=2200)
    # the cell that gives a sash of 1500 × 2400
    res = calculate({"w": 1604, "h": 2504, "root": TT}, p)
    assert res.warnings == [{"path": "root", "code": "sash_size", "text":
                             "Katak 1: tabaqa 1500 × 2400 mm — eni 1000 mm dan katta, bo'yi 2200 mm dan katta"}]
    small = calculate(row(1200, FIX, TT, h=1400, part=780), p)  # opening 320, sash 336
    assert [(w["path"], "kichik" in w["text"]) for w in small.warnings] == [("root.cells.1", True)]
    assert not calculate({"w": 900, "h": 1400, "root": TT}, p).warnings
    assert not calculate({"w": 1604, "h": 2504, "root": TT}, P).warnings  # no limits given


def test_equalise_inside_a_sash_and_next_to_one():
    p = replace(P, glass_deduction_sash=14, shtulp_gap=12)
    both = {**door_with_crossbar(), "cells": [FIX, FIX]}
    res = calculate(equalise({"w": 900, "h": 2150, "root": both}, "root", "glass", p), p)
    assert res.glass[0]["h"] == res.glass[1]["h"]
    # a fixed pane, a divided door and a plain sash side by side: one glass width
    res = calculate(equalise(row(2700, FIX, both, TT, h=2150, part=700), "root", "glass", p), p)
    assert len({g["w"] for g in res.glass}) == 1
    # with a shtulp in the row, the divider stays and the glass is still equal
    d = pair()
    d["w"] = 2000
    d["root"] |= {"sizes": [600, 600, 800], "cells": [FIX, *d["root"]["cells"]], "dividers": ["impost", "shtulp"]}
    out = equalise(d, "root", "glass", p)
    assert out["root"]["dividers"] == ["impost", "shtulp"] and len({g["w"] for g in calculate(out, p).glass}) == 1


# ------------------------------------------------------------------ lambri strips (add-section-sizes-and-lambri)


def lambri(**spec):
    return {"fill": "lambri", **({"lambri": spec} if spec else {})}


def test_lambri_lying_strips():
    """Spec scenario: an 880 × 640 filling with 100 mm strips lying."""
    res = calculate({"w": 1000, "h": 760, "root": lambri(width=100, dir="h")}, P)
    assert res.fills[0]["lambri"] == {"width": 100, "dir": "h", "strips": 7, "length": 880, "last": 40}
    assert res.counts["lambri_strips"] == 7
    assert res.as_dict()["lengths_m"]["lambri"] == 6.16
    assert res.counts["lambri_m2"] == round(0.88 * 0.64, 4)  # the area stays as it was


def test_lambri_standing_strips_and_default():
    res = calculate({"w": 1000, "h": 760, "root": lambri(width=250, dir="v")}, P)
    assert res.fills[0]["lambri"] == {"width": 250, "dir": "v", "strips": 4, "length": 640, "last": 130}
    # an old lambri cell without data: 100 mm, lying
    old = calculate({"w": 1000, "h": 760, "root": lambri()}, P)
    assert old.fills[0]["lambri"]["width"] == 100 and old.fills[0]["lambri"]["dir"] == "h"
    # exact fit: the last strip is a whole one
    exact = calculate({"w": 1000, "h": 720, "root": lambri(width=100)}, P)
    assert (exact.fills[0]["lambri"]["strips"], exact.fills[0]["lambri"]["last"]) == (6, 100)


def test_lambri_in_a_door_and_in_sliding_panels():
    door = calculate({"w": 900, "h": 2100, "root": {**lambri(width=100, dir="v"), "sash": sash("door")}}, P)
    f = door.fills[0]
    assert f["lambri"]["length"] == f["h"] and f["lambri"]["strips"] == -(-f["w"] // 100)
    slide = calculate({"w": 3000, "h": 2000, "root": {**lambri(width=200), "sash": {"type": "sliding", "panels": 2, "slide": "left"}}}, P)
    assert len(slide.fills) == 2 and slide.counts["lambri_strips"] == 2 * slide.fills[0]["lambri"]["strips"]
    # glass and panel cells have none
    assert "lambri" not in calculate({"w": 1000, "h": 760, "root": {"fill": "panel"}}, P).fills[0]


@pytest.mark.parametrize("spec, message", [
    ({"width": 20}, "50–600"), ({"width": 700}, "50–600"), ({"width": "abc"}, "son"), ({"dir": "x"}, "yo'nalishi")])
def test_bad_lambri(spec, message):
    with pytest.raises(EngineError) as e:
        calculate({"w": 1200, "h": 1400, "root": {"split": "v", "sizes": [600, 600], "cells": [FIX, lambri(**spec)]}}, P)
    assert e.value.path == "root.cells.1" and message in e.value.message


# ------------------------------------------------------------------ stored offcuts (add-profile-offcuts D6)


def test_cut_from_a_stored_offcut_first():
    pieces = [{"length": x, "label": ""} for x in (3000, 3000, 1800)]
    assert cut(pieces, bar_length=6500, kerf=5)["count"] == 2  # 3000 + 3000 on one, 1800 opens a second
    plan = cut(pieces, bar_length=6500, kerf=5, stock=[{"id": 7, "length": 2000, "code": "QL-00007"}])
    assert plan["count"] == 1 and plan["stock_used"] == 1 and plan["stock_unused"] == []
    first = plan["bars"][0]
    assert first["stock"]["id"] == 7 and [p["length"] for p in first["pieces"]] == [1800]
    assert first["offcut"] == 195  # 2000 − 1800 − kerf


def test_unused_offcut_is_reported():
    plan = cut([{"length": 3000, "label": ""}], bar_length=6500, kerf=5, stock=[{"id": 3, "length": 900}])
    assert plan["count"] == 1 and plan["stock_used"] == 0 and plan["stock_unused"] == [3]
    assert all("stock" not in b for b in plan["bars"])
