"""add-quote-sheet-lines: the quote sheet's corner cleats, middle seal, PVC steel, door impost, sill and dismantling."""

from dataclasses import replace
from decimal import Decimal

import pytest

from apps.konstruktor.engine import EngineError, Params, calculate
from apps.konstruktor.tests.test_api import WINDOW, K, _construction, _project, _system
from apps.pricing.models import PriceListItem
from conftest import API

P = Params(frame_width=60, mullion_width=80, sash_width=76, weld_allowance=3, mullion_allowance=6,
           sash_overlap=8, glass_deduction_fixed=10, glass_deduction_sash=10)
DOOR = {"w": 1500, "h": 2800, "root": {"split": "h", "sizes": [600, 2200], "cells": [
    {"fill": "glass"},
    {"split": "v", "sizes": [750, 750], "dividers": ["shtulp"], "cells": [
        {"fill": "glass", "sash": {"type": "door", "hinge": "left"}},
        {"fill": "glass", "sash": {"type": "door", "hinge": "right"}}]}]}}


def roles(res, role):
    return sorted(p.length for p in res.pieces if p.role == role)


# ------------------------------------------------------------------ engine


def test_corners_and_opening_seal():
    res = calculate(WINDOW, P)
    assert res.counts["corners"] == 8  # frame + one sash
    # the sash closes a 600 − 60 − 40 = 500 × 1400 − 120 = 1280 opening
    assert res.lengths_m["rubber_opening"] == pytest.approx(2 * (500 + 1280) / 1000)
    fixed = calculate({"w": 1000, "h": 1000, "root": {"fill": "glass"}}, P)
    assert fixed.counts["corners"] == 4 and fixed.lengths_m["rubber_opening"] == 0


def test_sliding_panels_have_corners():
    res = calculate({"w": 3600, "h": 2400, "root": {"fill": "glass", "sash": {"type": "sliding", "panels": 4}}}, P)
    assert res.counts["corners"] == 4 + 4 * 4


def test_reinforcement_only_when_the_system_has_it():
    assert roles(calculate(WINDOW, P), "reinforcement") == []
    res = calculate(WINDOW, replace(P, reinforce=True, reinforcement_deduction=20))
    profiles = [p for p in res.pieces if p.role in ("frame", "sash", "mullion")]
    steel = roles(res, "reinforcement")
    assert len(steel) == len(profiles) == 9  # 4 frame + 4 sash + 1 impost; beads get none
    assert steel == sorted(p.length - 40 for p in profiles)


def test_door_impost():
    plain = calculate(DOOR, P)
    assert len(roles(plain, "mullion")) == 1 and roles(plain, "door_mullion") == []
    res = calculate(DOOR, replace(P, door_mullion=True))
    assert roles(res, "mullion") == [] and len(roles(res, "door_mullion")) == 1
    assert res.counts["mullion"] == 1 and res.counts["mullion_ends"] == 2
    # a window keeps the window impost even when the system has a door impost
    assert len(roles(calculate(WINDOW, replace(P, door_mullion=True)), "mullion")) == 1


def test_sill_follows_the_width_unless_given():
    res = calculate({**WINDOW, "sill": {"item": 7}}, replace(P, sill_overhang=100))
    assert res.sill == {"item": 7, "length": 1300}
    res = calculate({**WINDOW, "sill": {"item": 7, "length": 1450}}, P)
    assert res.sill == {"item": 7, "length": 1450}
    assert calculate(WINDOW, P).sill is None


@pytest.mark.parametrize("bad", [{"item": 0}, {"item": "x"}, {"item": 3, "length": 50}, "35"])
def test_bad_sill(bad):
    with pytest.raises(EngineError) as e:
        calculate({**WINDOW, "sill": bad}, P)
    assert e.value.path == "sill"


def test_dismantle_count():
    assert calculate({**WINDOW, "dismantle": True}, P).counts["dismantle"] == 1
    assert calculate(WINDOW, P).counts["dismantle"] == 0
    with pytest.raises(EngineError):
        calculate({**WINDOW, "dismantle": "ha"}, P)


# ------------------------------------------------------------------ pricing


def _items(admin) -> dict[tuple[str, str], int]:
    pl = admin.get(f"{API}/pricing/{_system(admin)['price_list_id']}/").json()
    return {(i["name"], i["unit"]): i["id"] for i in pl["items"]}


def _map(admin, *rows):
    s = _system(admin)
    items = [{"role": i["role"], "price_list_item": i["price_list_item"], "factor": i["factor"],
              "round_up": i["round_up"]} for i in s["items"]] + list(rows)
    r = admin.patch(f"{K}/systems/{s['id']}/", {"items": items}, format="json")
    assert r.status_code == 200, r.content
    return r.json()


def _line(summary, name):
    return next((ln for ln in summary["lines"] if ln["name"] == name), None)


def _summary(admin, pid):
    r = admin.get(f"{K}/projects/{pid}/summary/")
    assert r.status_code == 200, r.content
    return r.json()


def test_sill_by_the_metre_and_by_the_piece(admin):
    items = _items(admin)
    p = _project(admin)
    _construction(admin, p["id"], design={**WINDOW, "sill": {"item": items[("Подокон 35", "м")]}}, count=3)
    _construction(admin, p["id"], design={**WINDOW, "sill": {"item": items[("Подокон 25", "шт")], "length": 1500}},
                  count=2)
    s = _summary(admin, p["id"])
    # 3 × (1200 + 100) mm
    assert Decimal(next(ln for ln in s["lines"] if ln["item_id"] == items[("Подокон 35", "м")])["qty"]) == Decimal("3.90")
    assert Decimal(next(ln for ln in s["lines"] if ln["item_id"] == items[("Подокон 25", "шт")])["qty"]) == 2


def test_sill_from_another_price_list(admin):
    other = admin.post(f"{API}/pricing/", {"name": "Boshqa", "items": [{"name": "Подокон 30", "unit": "м", "price": "1",
                                                                        "is_active": True}]}, format="json").json()
    p = _project(admin)
    r = admin.post(f"{K}/constructions/", {"project_id": p["id"], "system_id": _system(admin)["id"], "count": 1,
                                           "design": {**WINDOW, "sill": {"item": other["items"][0]["id"]}}},
                   format="json")
    assert r.status_code == 400 and r.json()["error"]["field"] == "design.sill"


def test_corners_and_dismantle_lines(admin):
    items = _items(admin)
    _map(admin, {"role": "corners", "price_list_item": items[("Елка+клей", "шт")], "factor": "1", "round_up": True},
         {"role": "dismantle", "price_list_item": items[("Демонтаж", "шт")], "factor": "1", "round_up": True})
    p = _project(admin)
    _construction(admin, p["id"], design={**WINDOW, "dismantle": True}, count=2)
    _construction(admin, p["id"])
    s = _summary(admin, p["id"])
    assert Decimal(_line(s, "Елка+клей")["qty"]) == 24  # 3 windows × (frame + sash) × 4
    assert Decimal(_line(s, "Демонтаж")["qty"]) == 2


def test_door_impost_applies_from_the_next_save(admin):
    """A system change never re-cuts a drawn construction (add-window-constructor 4.5): saving it again does."""
    items = _items(admin)
    p = _project(admin)
    c = _construction(admin, p["id"], design=DOOR)
    _map(admin, {"role": "door_mullion", "price_list_item": items[("Балкон T", "шт")], "factor": "1"})
    assert "Балкон T" not in {v["item"] for v in _summary(admin, p["id"])["cut"].values()}
    r = admin.patch(f"{K}/constructions/{c['id']}/", {"design": DOOR}, format="json")
    assert r.status_code == 200, r.content
    assert [pc["role"] for pc in r.json()["result"]["pieces"] if "Impost" in pc["label"]] == ["door_mullion"]
    assert any(v["item"] == "Балкон T" for v in _summary(admin, p["id"])["cut"].values())


def test_steel_is_cut_in_the_raskroy(admin):
    metal = PriceListItem.objects.create(price_list_id=_system(admin)["price_list_id"], name="Металл", unit="шт",
                                         price=Decimal("7"), sort_order=999).pk
    s = _system(admin)
    r = admin.patch(f"{K}/systems/{s['id']}/", {"reinforcement_deduction": "20"}, format="json")
    assert r.status_code == 200
    _map(admin, {"role": "reinforcement", "price_list_item": metal, "factor": "1"})
    p = _project(admin)
    _construction(admin, p["id"])
    plan = next(v for v in _summary(admin, p["id"])["cut"].values() if v["item"] == "Металл")
    assert plan["count"] >= 1
    assert len([pc for b in plan["bars"] for pc in b["pieces"]]) == 9
