"""add-quote-sheet-lines Part B (design.md D1–D5): arch, joints, glass grid, frame extenders, door threshold."""

import math
from decimal import Decimal

import pytest

from apps.konstruktor.engine import EngineError, calculate
from apps.konstruktor.tests.test_api import WINDOW, K, _construction, _project, _system
from apps.konstruktor.tests.test_quote_lines import DOOR, P, _line, _map, _summary
from apps.pricing.models import PriceListItem

ARCHED = {"w": 1400, "h": 1800, "arch": {"h": 400}, "root": {"split": "h", "sizes": [550, 1250], "cells": [
    {"fill": "glass"},
    {"split": "v", "sizes": [700, 700], "cells": [{"fill": "glass"},
                                                  {"fill": "glass", "sash": {"type": "tilt_turn", "hinge": "left"}}]}]}}
R = (700 ** 2 + 400 ** 2) / 800  # 812.5: radius of a 400 rise over 1400
RI = R - 60  # the frame's inner curve


def inner_y(x):
    return R - math.sqrt(RI ** 2 - (x - 700) ** 2)


def by_label(res, text):
    return [p for p in res.pieces if text in p.label]


# ------------------------------------------------------------------ D1 arch


def test_arched_frame_pieces_and_bending():
    res = calculate(ARCHED, P)
    outer_arc = 2 * R * math.asin(700 / R)
    top = by_label(res, "Rom — yuqori")[0]
    assert top.length == pytest.approx(outer_arc + 6)
    assert [p.length for p in by_label(res, "Rom — chap") + by_label(res, "Rom — o'ng")] == [1406, 1406]  # 1800 − 400
    bead_arc = RI * 2 * math.asin(640 / RI)  # over the whole inner width 60 … 1340
    assert by_label(res, "Shtapik 1 — arka")[0].length == pytest.approx(bead_arc)
    assert res.lengths_m["arch"] == pytest.approx((outer_arc + bead_arc) / 1000)
    assert res.as_dict()["arch"] == {"h": 400, "radius": 812.5, "length": round(outer_arc, 1)}


def test_arched_cell_glass_is_its_rectangle():
    res = calculate(ARCHED, P)
    top = res.glass[0]
    # under the transom (550 − 40) up to the top of the inner curve (60), less the deduction
    assert (top["w"], top["h"], top.get("arched")) == (1270, 510 - 60 - 10, True)
    assert res.cells[0]["arched"] is True and "arched" not in res.cells[1]
    sides = sorted(p.length for p in by_label(res, "Shtapik 1 — vertikal"))
    assert sides == [pytest.approx(510 - inner_y(60))] * 2


def test_vertical_impost_reaches_the_curve():
    d = {"w": 1400, "h": 1800, "arch": {"h": 700}, "root": {"split": "v", "sizes": [466, 468, 466],
                                                              "cells": [{}, {}, {}]}}
    res = calculate(d, P)
    r, ri = 700, 640  # half circle
    y = r - math.sqrt(ri ** 2 - (466 - 700) ** 2)
    assert [p.length for p in roles_of(res, "mullion")] == [pytest.approx(1740 - y + 6)] * 2
    assert all(c.get("arched") for c in res.cells)


def roles_of(res, role):
    return [p for p in res.pieces if p.role == role]


def test_transom_may_not_cross_the_arch():
    bad = {**ARCHED, "root": {**ARCHED["root"], "sizes": [400, 1400]}}
    with pytest.raises(EngineError) as e:
        calculate(bad, P)
    assert e.value.path == "root.cells.0" and "arka boshlanishidan pastda" in e.value.message


def test_transom_at_the_spring_cuts_no_empty_bead():
    d = {"w": 1000, "h": 1500, "arch": {"h": 500}, "root": {"split": "h", "sizes": [540, 960],
                                                           "cells": [{"fill": "glass"}, {"fill": "glass"}]}}
    res = calculate(d, P)
    assert all(p.length > 20 for p in res.pieces if p.role == "bead")
    assert not by_label(res, "Shtapik 1 — vertikal")


def test_no_sash_under_the_arch():
    d = {"w": 1400, "h": 1800, "arch": {"h": 400}, "root": {"fill": "glass", "sash": {"type": "turn"}}}
    with pytest.raises(EngineError) as e:
        calculate(d, P)
    assert "tabaqa qo'yilmaydi" in e.value.message


@pytest.mark.parametrize("arch", [{"h": 50}, {"h": 800}, {"h": "x"}, 5, {"h": 1550}])
def test_bad_arch(arch):
    with pytest.raises(EngineError) as e:
        calculate({**ARCHED, "h": 1800, "arch": arch}, P)
    assert e.value.path == "arch"


def test_half_circle_rubber_and_corners():
    res = calculate({"w": 1000, "h": 1500, "arch": {"h": 500}, "root": {"fill": "glass"}}, P)
    ri = 440
    expected = 1000 - 120 + 2 * (1500 - 60 - 500) + math.pi * ri  # bottom, sides up to the centre line, the curve
    assert res.lengths_m["rubber_frame"] == pytest.approx(expected / 1000)
    assert res.counts["corners"] == 4 and res.area_m2 == 1.5


# ------------------------------------------------------------------ D2 joints, D4 extenders, D5 threshold


def test_joints_and_extenders_are_pieces_as_long_as_their_side():
    d = {**WINDOW, "joins": {"right": "connector", "bottom": "adapter"}, "extenders": {"left": 40, "top": 30}}
    res = calculate(d, P)
    assert [p.length for p in roles_of(res, "connector")] == [1400]
    assert [p.length for p in roles_of(res, "adapter")] == [1200]
    assert sorted(p.length for p in roles_of(res, "extender")) == [1200, 1400]
    assert res.as_dict()["outer"] == [1240, 1430]
    assert res.area_m2 == pytest.approx(1.68)  # the frame, not the extenders
    plain = calculate(WINDOW, P).as_dict()
    assert "outer" not in plain and "arch" not in plain


@pytest.mark.parametrize("key, value", [("extenders", {"left": 5}), ("extenders", {"middle": 40}),
                                        ("joins", {"left": "glue"}), ("joins", ["left"]), ("joins", {"left": []}),
                                        ("joins", {"top": {}}), ("joins", {"left": None}),
                                        ("threshold", "ha")])
def test_bad_outside(key, value):
    with pytest.raises(EngineError) as e:
        calculate({**WINDOW, key: value}, P)
    assert e.value.path == key


def test_nothing_on_top_of_an_arch():
    with pytest.raises(EngineError):
        calculate({**ARCHED, "extenders": {"top": 40}}, P)
    with pytest.raises(EngineError):
        calculate({**ARCHED, "joins": {"top": "adapter"}}, P)
    res = calculate({**ARCHED, "joins": {"left": "adapter"}}, P)
    assert [p.length for p in roles_of(res, "adapter")] == [1400]  # the straight side under the arch


def test_threshold_replaces_the_bottom_frame_piece():
    res = calculate({**DOOR, "threshold": True}, P)
    assert [p.length for p in roles_of(res, "threshold")] == [1500 - 120]
    assert len(roles_of(res, "frame")) == 3 and not by_label(res, "Rom — past")
    assert [p.length for p in by_label(res, "Rom — chap")] == [DOOR["h"] + 3]  # welded at the top only
    assert res.counts["corners"] == 4 + 4 * 2 - 2
    assert res.warnings == calculate(DOOR, P).warnings  # a door: nothing to warn about
    window = calculate({**WINDOW, "threshold": True}, P)
    assert [w["code"] for w in window.warnings] == ["threshold"]


# ------------------------------------------------------------------ D3 glass grid


def test_grid_bars_crosses_and_ends():
    d = {"w": 1000, "h": 1200, "root": {"fill": "glass", "grid": {"rows": 3, "cols": 2, "kind": "wide"}}}
    res = calculate(d, P)
    g = res.glass[0]  # 870 × 1070
    assert g["grid"] == {"rows": 3, "cols": 2, "kind": "wide"}
    assert res.lengths_m["grid_wide"] == pytest.approx((1 * 1070 + 2 * 870) / 1000)
    assert (res.counts["grid_cross"], res.counts["grid_end"], res.counts["grid_m2"]) == (2, 6, g["m2"])
    assert "grid_narrow" not in res.lengths_m


def test_grid_on_every_sliding_panel():
    d = {"w": 3000, "h": 2000, "root": {"fill": "glass", "grid": {"rows": 2, "cols": 2},
                                        "sash": {"type": "sliding", "panels": 2, "slide": "left"}}}
    res = calculate(d, P)
    assert res.counts["grid_cross"] == 2 and res.counts["grid_end"] == 8
    assert res.lengths_m["grid_narrow"] == pytest.approx(sum(g["w"] + g["h"] for g in res.glass) / 1000)


@pytest.mark.parametrize("grid, fill", [({"rows": 1, "cols": 1}, "glass"), ({"rows": 13, "cols": 2}, "glass"),
                                        ({"rows": 2, "cols": 2, "kind": "gold"}, "glass"),
                                        ({"rows": 2, "cols": 2}, "panel"), ({"rows": True, "cols": 2}, "glass")])
def test_bad_grid(grid, fill):
    with pytest.raises(EngineError) as e:
        calculate({"w": 1000, "h": 1000, "root": {"fill": fill, "grid": grid}}, P)
    assert e.value.path == "root"


# ------------------------------------------------------------------ pricing


def _item(admin, name, unit, price="10"):
    return PriceListItem.objects.create(price_list_id=_system(admin)["price_list_id"], name=name, unit=unit,
                                        price=Decimal(price), sort_order=900).pk


def test_unmapped_shapes_show_instead_of_vanishing(admin):
    p = _project(admin)
    design = {**ARCHED, "joins": {"right": "connector"},
              "root": {**ARCHED["root"], "cells": [{"fill": "glass", "grid": {"rows": 2, "cols": 2}},
                                                   ARCHED["root"]["cells"][1]]}}
    _construction(admin, p["id"], design=design, count=2)
    labels = {u["label"].rsplit(" (", 1)[0]: u for u in _summary(admin, p["id"])["unmapped"]}
    assert {"Arka: egilgan profil va shtapik, metr", "Shotlanka tor, metr", "Biriktirgich (Соединитель)"} <= set(labels)
    assert Decimal(labels["Biriktirgich (Соединитель)"]["qty"]) == Decimal("2.80")  # 2 × 1.4 m


def test_mapped_shapes_are_priced_and_cut(admin):
    arch, grid, cross, ends, adapter = (_item(admin, "арка", "м"), _item(admin, "Шотланка узкая", "м"),
                                        _item(admin, "плюсь", "шт"), _item(admin, "финиш", "шт"),
                                        _item(admin, "адаптор труба", "шт"))
    _map(admin, *({"role": r, "price_list_item": i, "factor": "1", "round_up": False}
                  for r, i in (("arch", arch), ("grid_narrow", grid), ("grid_cross", cross), ("grid_end", ends),
                               ("adapter", adapter))))
    s = _system(admin)
    admin.patch(f"{K}/systems/{s['id']}/", {"junk_pct": "0"}, format="json")
    p = _project(admin)
    design = {**ARCHED, "joins": {"left": "adapter"},
              "root": {**ARCHED["root"], "cells": [{"fill": "glass", "grid": {"rows": 2, "cols": 3}},
                                                   ARCHED["root"]["cells"][1]]}}
    c = _construction(admin, p["id"], design=design, count=3)
    res = c["result"]
    summary = _summary(admin, p["id"])
    assert Decimal(_line(summary, "арка")["qty"]) == (Decimal(str(res["lengths_m"]["arch"])) * 3).quantize(Decimal("0.01"))
    assert Decimal(_line(summary, "плюсь")["qty"]) == 6 and Decimal(_line(summary, "финиш")["qty"]) == 18
    assert Decimal(_line(summary, "Шотланка узкая")["qty"]) > 0
    plan = next(v for v in summary["cut"].values() if v["item"] == "адаптор труба")
    assert len([pc for b in plan["bars"] for pc in b["pieces"]]) == 3
    assert not any("арка" in u["label"].lower() or "Shotlanka" in u["label"] for u in summary["unmapped"])


def test_old_constructions_keep_their_result(admin):
    p = _project(admin)
    c = _construction(admin, p["id"])
    assert "arch" not in c["result"] and "outer" not in c["result"]
    assert not any(k.startswith("grid") for k in c["result"]["counts"])


# ------------------------------------------------------------------ drawing


SHAPES = [
    {**ARCHED, "joins": {"right": "connector"},
     "root": {**ARCHED["root"], "cells": [{"fill": "glass", "grid": {"rows": 2, "cols": 4, "kind": "wide"}},
                                          ARCHED["root"]["cells"][1]]}},
    {"w": 1000, "h": 1600, "arch": {"h": 500}, "extenders": {"left": 40, "bottom": 60}, "joins": {"left": "adapter"},
     "root": {"split": "v", "sizes": [500, 500], "cells": [{"fill": "glass", "grid": {"rows": 3, "cols": 2}}, {}]}},
    {**DOOR, "threshold": True, "extenders": {"top": 30, "right": 50}, "joins": {"bottom": "connector", "top": "adapter"}},
]


def test_drawing_pdf_with_shapes(admin, tmp_path):
    from apps.konstruktor.drawing import Item, cut_rows, shape_rows
    from apps.konstruktor.engine import Params

    p = _project(admin)
    made = [_construction(admin, p["id"], design=d, count=k + 1) for k, d in enumerate(SHAPES)]
    for dims in ("all", "overall", "none"):
        r = admin.get(f"{K}/projects/{p['id']}/drawing/", {"dims": dims})
        assert r.status_code == 200 and r.content.startswith(b"%PDF"), dims
        (tmp_path / f"shapes-{dims}.pdf").write_bytes(r.content)
    items = [Item(code=c["code"], name="", count=c["count"], system="", design=c["design"], result=c["result"],
                  params=Params()) for c in made]
    rows = {r[0]: r for r in shape_rows(items)}
    assert rows[made[0]["code"]][1] == "400" and rows[made[0]["code"]][5] == "1: 2×4 keng"
    assert rows[made[1]["code"]][2] == "chap 40, past 60" and rows[made[1]["code"]][3] == "chap: Adapter truba"
    assert rows[made[2]["code"]][4] == "ha"
    assert {"Ostona (porog)", "Kengaytirgich", "Biriktirgich", "Adapter truba"} <= {r[1] for r in cut_rows(items)}


def test_arch_longer_than_a_bar_is_refused_on_save(admin):
    p = _project(admin)
    design = {"w": 6000, "h": 3400, "arch": {"h": 3000}, "root": {"fill": "glass"}}
    r = _construction(admin, p["id"], design=design, expect=400)
    assert r["error"]["field"] == "design.arch" and "xlistdan" in r["error"]["message"]

