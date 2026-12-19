"""add-quote-sheet-lines Part C: a profile system copied to another price list, variants of a Loyiha, choosing one,
and the new sales statuses as far as the konstruktor is concerned."""

from decimal import Decimal

import pytest

from apps.konstruktor.models import Construction, Offcut, ProfileSystem, ProjectVariant
from apps.konstruktor.tests.test_api import K, _construction, _project, _system
from apps.pricing.models import PriceListItem
from apps.projects.models import Project
from apps.references.models import RefItem
from conftest import API, login

D = Decimal
PLAST = [("L -ка", "шт", "10"), ("Z-ка", "шт", "12"), ("T-ка эконом", "шт", "9"), ("T-ка", "шт", "13"), ("Балкон Z", "шт", "22"),
         ("Штапик", "шт", "4"), ("Соединитель импост", "шт", "0.5"), ("Фурнитура оконная ПВО", "шт", "15"),
         ("фурнитура обычная", "шт", "8"), ("Петля дверная", "шт", "5"), ("Замок", "шт", "20"),
         ("Стеклопакет пепел", "м кв", "14"), ("под оконник 35", "шт", "30"), ("под оконник 35", "м", "7"),
         ("Транспорт", "шт", "3"), ("Пена", "шт", "2"), ("услуги", "м2", "20")]


def _list(admin, name="Plast 60", rows=PLAST, **extra):
    r = admin.post(f"{API}/pricing/", {"name": name, "bar_length_m": "6", "currency": "USD", "is_active": True, "items": [
        {"name": n, "unit": u, "price": p, "is_active": True} for n, u, p in rows], **extra}, format="json")
    assert r.status_code == 201, r.content
    return r.json()


def _copy(admin, pl, name="Plast 60", active=True):
    r = admin.post(f"{K}/systems/{_system(admin)['id']}/copy/", {"price_list_id": pl["id"], "name": name}, format="json")
    assert r.status_code == 201, r.content
    if active:
        ProfileSystem.objects.filter(pk=r.json()["system"]["id"]).update(is_active=True)
    return r.json()


def _item(pl, name, unit):
    return next(i["id"] for i in pl["items"] if (i["name"], i["unit"]) == (name, unit))


def _window(admin, sill=True, glass=None):
    termo = _system(admin)["price_list"]["id"]
    d = {"w": 1400, "h": 1400, "root": {"split": "v", "sizes": [700, 700], "cells": [
        {"fill": "glass", "glass": glass}, {"fill": "glass", "sash": {"type": "tilt_turn", "hinge": "left"}}]}}
    if sill:
        d["sill"] = {"item": PriceListItem.objects.get(price_list_id=termo, name="Подокон 35", unit="м").pk}
    return d


def _add(admin, pid, cs, system_id, **extra):
    r = admin.post(f"{K}/projects/{pid}/variants/", {"lines": [
        {"construction_id": c["id"], "system_id": system_id} for c in cs], **extra}, format="json")
    assert r.status_code == 201, r.content
    return r.json()


def _line(row, name):
    return next((ln for ln in row["lines"] if ln["name"] == name), None)


@pytest.fixture
def two(admin):
    """A Loyiha with one window in Termo 65 and a second system "Plast 60" to compare with."""
    pl = _list(admin)
    system = _copy(admin, pl)["system"]
    p = _project(admin)
    c = _construction(admin, p["id"], design=_window(admin), count=3)
    return p, c, system, pl


# ------------------------------------------------------------------ copying a profile system


def test_copy_maps_lines_by_name_then_by_kind(admin):
    pl = _list(admin)
    r = _copy(admin, pl, active=False)
    s = admin.get(f"{K}/systems/{r['system']['id']}/").json()
    assert s["is_active"] is False and s["needs_check"] is True
    assert s["bar_length_mm"] == "6000.0" and s["frame_width"] == _system(admin)["frame_width"]
    roles = {(i["role"], i["name"]) for i in s["items"]}
    assert {("frame", "L -ка"), ("mullion", "T-ка"), ("bead", "Штапик"), ("turn", "фурнитура обычная"),
            ("door", "Петля дверная"), ("door", "Замок")} <= roles
    guessed = {(g["from"], g["to"]) for g in r["guessed"]}
    assert ("Штапик квадрат", "Штапик") in guessed and ("L -ka", "L -ка") not in guessed
    assert {m["from"] for m in r["missing"]} >= {"Ламбри алкафон"}  # the new list has no lambri and no seals
    assert s["default_glass_id"] == _item(pl, "Стеклопакет пепел", "м кв")


def test_copy_refusals(admin):
    s = _system(admin)
    same = admin.post(f"{K}/systems/{s['id']}/copy/", {"price_list_id": s["price_list"]["id"], "name": "X1"}, format="json")
    assert same.status_code == 400 and same.json()["error"]["field"] == "price_list"
    pl = _list(admin)
    taken = admin.post(f"{K}/systems/{s['id']}/copy/", {"price_list_id": pl["id"], "name": s["name"]}, format="json")
    assert taken.status_code == 409


# ------------------------------------------------------------------ comparing


def test_comparison(admin, two):
    p, c, system, pl = two
    r = _add(admin, p["id"], [c], system["id"])
    cur, v = r["current"], r["variants"][0]
    assert v["name"] == "Plast 60" and v["systems"] == ["Plast 60"] and v["errors"] == []
    # the current column is the Loyiha's own estimate
    summary = admin.get(f"{K}/projects/{p['id']}/summary/").json()
    assert D(cur["total"]) == D(summary["totals"]["USD"])
    # and a variant costs what the construction costs when it is really drawn in that system
    other = _project(admin)
    _construction(admin, other["id"], count=3, system_id=system["id"], design={
        **_window(admin, sill=False), "sill": {"item": _item(pl, "под оконник 35", "м")}})
    same = admin.get(f"{K}/projects/{other['id']}/summary/").json()
    assert D(v["total"]) == D(same["totals"]["USD"]) and v["lines"] == same["lines"]
    assert D(v["diff"]) == D(v["total"]) - D(cur["total"]) < 0
    assert D(v["per_m2"]) == (D(v["total"]) / D(v["area_m2"])).quantize(D("0.01"))
    # sill by its width, in the same unit; glass by its name
    assert _line(v, "под оконник 35")["qty"] == "4.50" and _line(v, "Стеклопакет пепел")
    assert v["notes"] == [] and "Plast 60" in v["needs_check"]
    # nothing was saved on the construction
    assert Construction.objects.get(pk=c["id"]).system_id == c["system_id"]


def test_replacements_are_named(admin, two):
    p, _, system, pl = two
    termo = _system(admin)["price_list"]["id"]
    colon = PriceListItem.objects.get(price_list_id=termo, name="Стекло пакет колонний").pk
    PriceListItem.objects.filter(price_list_id=pl["id"], name="под оконник 35").delete()
    c = _construction(admin, p["id"], design=_window(admin, glass=colon))
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    assert any("колонний" in n and c["code"] in n for n in v["notes"])
    assert any("Подокон 35" in n and "qo'shilmadi" in n for n in v["notes"])


def test_one_construction_the_system_cannot_make(admin, two):
    p, c, system, _ = two
    big = _construction(admin, p["id"], design={"w": 6000, "h": 1000, "root": {"fill": "glass"}})
    # its 6006 mm rail fits the 6.5 m bar, not the 6 m one there
    v = _add(admin, p["id"], [c, big], system["id"])["variants"][0]
    assert v["total"] is None and [e["code"] for e in v["errors"]] == [big["code"]]
    r = admin.post(f"{K}/projects/{p['id']}/variants/{v['id']}/choose/")
    assert r.status_code == 400 and big["code"] in r.json()["error"]["message"]
    assert not Construction.objects.filter(system_id=system["id"]).exists()  # nothing half-applied


def test_two_systems_on_one_price_list_compare_the_same_glass(admin, two):
    """Their default glasses differ: the variant still has the glass the drawing has now."""
    p, c, _, _ = two
    src = ProfileSystem.objects.get(pk=c["system_id"])
    other = PriceListItem.objects.get(price_list=src.price_list, name="Стекло пакет колонний")
    assert src.default_glass_id and src.default_glass_id != other.pk
    twin = ProfileSystem.objects.create(**{f.name: getattr(src, f.name) for f in src._meta.concrete_fields
                                           if f.name not in ("id", "name", "default_glass")}, name="Egizak", default_glass=other)
    for m in src.items.all():
        m.pk, m.system = None, twin
        m.save()
    r = _add(admin, p["id"], [c], twin.pk)
    assert r["variants"][0]["total"] == r["current"]["total"] and r["variants"][0]["notes"] == []


def test_mixed_systems_and_currencies(admin, two):
    """"пвх6000+термо 5700": only the first construction changes, and its list is in so'm."""
    p, c, _, _ = two
    uzs = _list(admin, "Plast so'm", [(n, u, str(D(x) * 10000)) for n, u, x in PLAST], currency="UZS")
    system = _copy(admin, uzs, "Plast so'm")["system"]
    stays = _construction(admin, p["id"], design=_window(admin, sill=False))
    r = _add(admin, p["id"], [c], system["id"], name="PVX + Termo")
    v = r["variants"][0]
    assert v["name"] == "PVX + Termo" and set(v["systems"]) == {"Plast so'm", "Rombo Termo 65"}
    assert set(v["totals"]) == {"USD", "UZS"} and v["total"] is None and v["diff"] is None  # no rate on the Loyiha
    admin.patch(f"{API}/projects/{p['id']}/", {"usd_rate": "12500"}, format="json")
    v = admin.get(f"{K}/projects/{p['id']}/variants/").json()["variants"][0]
    assert D(v["total"]) == D(v["totals"]["USD"]) + (D(v["totals"]["UZS"]) / 12500).quantize(D("0.01"))
    assert {i["code"]: i["system"] for i in v["items"]} == {c["code"]: "Plast so'm", stays["code"]: "Rombo Termo 65"}


def test_what_a_variant_may_hold(admin, two):
    p, c, system, _ = two
    url = f"{K}/projects/{p['id']}/variants/"
    foreign = _construction(admin, _project(admin)["id"])
    for lines in ([], [{"construction_id": c["id"], "system_id": c["system_id"]}],
                  [{"construction_id": foreign["id"], "system_id": system["id"]}],
                  [{"construction_id": c["id"], "system_id": system["id"]}] * 2):
        assert admin.post(url, {"lines": lines}, format="json").status_code == 400, lines
    ProfileSystem.objects.filter(pk=system["id"]).update(is_active=False)
    one = {"lines": [{"construction_id": c["id"], "system_id": system["id"]}]}
    assert admin.post(url, one, format="json").status_code == 400
    ProfileSystem.objects.filter(pk=system["id"]).update(is_active=True)
    for _ in range(4):
        _add(admin, p["id"], [c], system["id"])
    assert admin.post(url, one, format="json").status_code == 409
    vid = ProjectVariant.objects.first().pk
    r = admin.patch(f"{url}{vid}/", {"name": "Arzon"}, format="json")
    assert r.status_code == 200 and r.json()["variants"][0]["name"] == "Arzon" and r.json()["variants"][0]["total"]
    assert admin.delete(f"{url}{vid}/").status_code == 204
    assert admin.delete(f"{K}/projects/{foreign['project_id']}/variants/{ProjectVariant.objects.first().pk}/").status_code == 404


# ------------------------------------------------------------------ choosing


def test_choose_and_take_back(admin, two):
    p, c, system, pl = two
    admin.post(f"{K}/projects/{p['id']}/fill-calc/")
    before = admin.get(f"{API}/projects/{p['id']}/").json()
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    r = admin.post(f"{K}/projects/{p['id']}/variants/{v['id']}/choose/")
    assert r.status_code == 200, r.content
    body = r.json()
    assert body["current"]["total"] == v["total"] and body["current"]["systems"] == ["Plast 60"]
    back = body["variants"][0]
    assert (back["id"], back["name"]) == (v["id"], "Rombo Termo 65") and D(back["diff"]) == -D(v["diff"])
    now = Construction.objects.get(pk=c["id"])
    assert now.system_id == system["id"] and now.design["sill"]["item"] == _item(pl, "под оконник 35", "м")
    # the hisob-kitob follows, and the old list's drawing lines don't count on top of the new ones
    proj = admin.get(f"{API}/projects/{p['id']}/").json()
    assert D(proj["amount"]) == D(v["total"]) and D(before["amount"]) == D(back["total"])
    assert {k["title"]: D(k["total"]) for k in proj["calcs"]}["Rombo Termo 306J 65 seriya"] == 0
    # and back again: the same drawing as at the start, glass and sill included
    r = admin.post(f"{K}/projects/{p['id']}/variants/{v['id']}/choose/")
    assert r.status_code == 200 and r.json()["current"]["total"] == back["total"]
    again = Construction.objects.get(pk=c["id"])
    assert again.design == c["design"] and again.system_id == c["system_id"]
    assert D(admin.get(f"{API}/projects/{p['id']}/").json()["amount"]) == D(before["amount"])


def test_a_lost_sill_comes_back(admin, two):
    p, c, system, pl = two
    PriceListItem.objects.filter(price_list_id=pl["id"], name="под оконник 35").delete()
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    url = f"{K}/projects/{p['id']}/variants/{v['id']}/choose/"
    r = admin.post(url)
    assert r.status_code == 200 and any("Podokonnik" in n for n in r.json()["chosen_notes"])
    assert "sill" not in Construction.objects.get(pk=c["id"]).design
    # a new size is a new drawing: the old one can't be put back as it was, so it is translated again
    admin.post(url)
    assert Construction.objects.get(pk=c["id"]).design["sill"] == c["design"]["sill"]


def test_a_changed_drawing_is_translated_not_restored(admin, two):
    p, c, system, _ = two
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    url = f"{K}/projects/{p['id']}/variants/{v['id']}/choose/"
    admin.post(url)
    design = {**Construction.objects.get(pk=c["id"]).design, "h": 1600}
    assert admin.patch(f"{K}/constructions/{c['id']}/", {"design": design}, format="json").status_code == 200
    admin.post(url)
    now = Construction.objects.get(pk=c["id"])
    assert now.design["h"] == 1600 and now.system_id == c["system_id"]
    assert PriceListItem.objects.get(pk=now.design["sill"]["item"]).name == "Подокон 35"


def test_hands_win_over_the_kept_drawing(admin, two):
    """The sill is removed (or added) after choosing: taking the variant back must not undo that."""
    p, c, system, pl = two
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    url = f"{K}/projects/{p['id']}/variants/{v['id']}/choose/"
    admin.post(url)
    design = Construction.objects.get(pk=c["id"]).design
    sill = design.pop("sill")
    assert admin.patch(f"{K}/constructions/{c['id']}/", {"design": design}, format="json").status_code == 200
    admin.post(url)
    assert not Construction.objects.get(pk=c["id"]).design.get("sill")
    admin.post(url)
    assert admin.patch(f"{K}/constructions/{c['id']}/", {"design": {**design, "sill": sill}}, format="json").status_code == 200
    admin.post(url)
    assert Construction.objects.get(pk=c["id"]).design["sill"]["item"] == c["design"]["sill"]["item"]


def test_a_dropped_sill_stays_named_and_survives_a_resize(admin, two):
    p, c, system, pl = two
    PriceListItem.objects.filter(price_list_id=pl["id"], name="под оконник 35").delete()
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    url = f"{K}/projects/{p['id']}/variants/{v['id']}/choose/"
    admin.post(url)
    back = admin.post(url).json()["variants"][0]
    assert any("Podokonnik" in n for n in back["notes"])  # the cheaper sum still says why
    admin.post(url)
    design = {**Construction.objects.get(pk=c["id"]).design, "h": 1600}
    admin.patch(f"{K}/constructions/{c['id']}/", {"design": design}, format="json")
    admin.post(url)
    now = Construction.objects.get(pk=c["id"]).design
    assert now["h"] == 1600 and now["sill"]["item"] == c["design"]["sill"]["item"]


def test_total_is_the_amount_after_choosing(admin, two):
    """Hand-typed lines, a typed quantity over a drawn one, and a price raised since the calc was made."""
    p, c, system, pl = two
    admin.post(f"{K}/projects/{p['id']}/fill-calc/")
    calc = admin.get(f"{API}/projects/{p['id']}/calcs/").json()[0]
    url = f"{API}/projects/{p['id']}/calcs/{calc['id']}/"
    lines = {x["name"]: x for x in admin.get(url).json()["lines"]}
    admin.patch(url, {"lines": [{"id": lines["Арка"]["id"], "qty": "10", "price": "18"},
                                {"id": lines["услуги"]["id"], "qty": "1"}]}, format="json")
    v = _add(admin, p["id"], [c], system["id"])
    assert D(v["current"]["total"]) == D(admin.get(f"{API}/projects/{p['id']}/").json()["amount"])
    assert D(v["variants"][0]["typed"]["USD"]) == 180 + D(lines["услуги"]["price"])
    choose = f"{K}/projects/{p['id']}/variants/{v['variants'][0]['id']}/choose/"
    admin.post(choose)
    assert D(admin.get(f"{API}/projects/{p['id']}/").json()["amount"]) == D(v["variants"][0]["total"])
    PriceListItem.objects.filter(pk=lines["L -ka"]["item_id"]).update(price=500)
    shown = admin.get(f"{K}/projects/{p['id']}/variants/").json()["variants"][0]
    r = admin.post(choose).json()
    assert D(admin.get(f"{API}/projects/{p['id']}/").json()["amount"]) == D(shown["total"])
    assert any("narx" in n for n in r["chosen_notes"])


def test_hardware_the_system_does_not_map_is_not_hidden(admin, two):
    p, c, _, _ = two
    bare = _list(admin, "Yalang'och", [r for r in PLAST if r[0] in ("L -ка", "Z-ка", "T-ка", "Штапик", "Стеклопакет пепел")])
    copied = _copy(admin, bare, "Yalang'och")
    assert "Bog'lanmagan" in admin.get(f"{K}/systems/{copied['system']['id']}/").json()["notes"]
    v = _add(admin, p["id"], [c], copied["system"]["id"])["variants"][0]
    labels = " ".join(u["label"] for u in v["unmapped"])
    assert "Har konstruksiyaga" in labels and "Yalang'och" in labels and "Lambri" not in labels


def test_no_rate_refuses_a_stale_amount(admin, two):
    p, c, _, _ = two
    uzs = _list(admin, "Plast so'm", [(n, u, str(D(x) * 10000)) for n, u, x in PLAST], currency="UZS")
    system = _copy(admin, uzs, "Plast so'm")["system"]
    admin.post(f"{K}/projects/{p['id']}/fill-calc/")
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    url = f"{K}/projects/{p['id']}/variants/{v['id']}/choose/"
    r = admin.post(url)
    assert r.status_code == 400 and r.json()["error"]["field"] == "usd_rate"
    assert Construction.objects.get(pk=c["id"]).system_id == c["system_id"]
    admin.patch(f"{API}/projects/{p['id']}/", {"usd_rate": "12500"}, format="json")
    assert admin.post(url).status_code == 200


def test_reserved_offcuts_of_the_old_profile_are_freed(admin, two):
    p, c, system, _ = two
    item = PriceListItem.objects.get(price_list_id=_system(admin)["price_list"]["id"], name="L -ka")
    o = Offcut.objects.create(item=item, name="L", length_mm=3000, code="QL-1", reserved_for_id=p["id"])
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    r = admin.post(f"{K}/projects/{p['id']}/variants/{v['id']}/choose/").json()
    o.refresh_from_db()
    assert o.reserved_for_id is None and any("QL-1" in n for n in r["chosen_notes"])


def test_back_to_a_system_switched_off(admin, two):
    p, c, system, _ = two
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    url = f"{K}/projects/{p['id']}/variants/{v['id']}/choose/"
    ProfileSystem.objects.filter(pk=system["id"]).update(is_active=False)
    assert any("nofaol" in n for n in admin.get(f"{K}/projects/{p['id']}/variants/").json()["variants"][0]["notes"])
    assert admin.post(url).status_code == 409
    ProfileSystem.objects.filter(pk=system["id"]).update(is_active=True)
    ProfileSystem.objects.filter(pk=c["system_id"]).update(is_active=False)
    assert admin.post(url).status_code == 200 and admin.post(url).status_code == 200  # the drawing was in it before


def test_order_type_and_confirmed_note(admin, two):
    p, c, system, _ = two
    pvx = RefItem.objects.get_or_create(kind="product_type", name="PVX sinov")[0]
    ProfileSystem.objects.filter(pk=system["id"]).update(product_type=pvx)
    Construction.objects.filter(pk=c["id"]).update(product_type=pvx)
    admin.post(f"{API}/projects/{p['id']}/status/", {"status": "confirmed"}, format="json")
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    url = f"{K}/projects/{p['id']}/variants/{v['id']}/choose/"
    assert any("Materiallar" in n for n in admin.post(url).json()["chosen_notes"])
    admin.post(url)
    assert Construction.objects.get(pk=c["id"]).product_type_id == pvx.pk


def test_other_variants_keep_their_meaning(admin, two):
    """Variant B changes only the door; after A (the window) is chosen, B still means "Termo window + that door"."""
    p, c, system, _ = two
    door = _construction(admin, p["id"], design=_window(admin, sill=False))
    third = _copy(admin, _list(admin, "Uchinchi"), "Uchinchi")["system"]
    a = _add(admin, p["id"], [c], system["id"])["variants"][0]
    b = _add(admin, p["id"], [door], third["id"])["variants"][1]
    r = admin.post(f"{K}/projects/{p['id']}/variants/{a['id']}/choose/").json()
    b2 = next(v for v in r["variants"] if v["id"] == b["id"])
    assert b2["items"] == b["items"] and b2["total"] == b["total"]


def test_hand_typed_lines_of_the_old_list_are_reported(admin, two):
    p, c, system, _ = two
    admin.post(f"{K}/projects/{p['id']}/fill-calc/")
    calc = admin.get(f"{API}/projects/{p['id']}/calcs/").json()[0]
    full = admin.get(f"{API}/projects/{p['id']}/calcs/{calc['id']}/").json()
    ln = next(x for x in full["lines"] if x["name"] == "Арка")
    admin.patch(f"{API}/projects/{p['id']}/calcs/{calc['id']}/", {"lines": [{"id": ln["id"], "qty": "2", "price": "18"}]},
                format="json")
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    r = admin.post(f"{K}/projects/{p['id']}/variants/{v['id']}/choose/").json()
    assert r["other_calcs"] == ["Rombo Termo 306J 65 seriya"]
    assert D(admin.get(f"{API}/projects/{p['id']}/calcs/{calc['id']}/").json()["total"]) == 36


def test_locked_after_confirmation_stages(admin, two):
    p, c, system, _ = two
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    Project.objects.filter(pk=p["id"]).update(status="procurement")
    url = f"{K}/projects/{p['id']}/variants/"
    assert admin.get(url).json()["locked"] is True
    assert admin.post(f"{url}{v['id']}/choose/").status_code == 409
    assert admin.delete(f"{url}{v['id']}/").status_code == 409
    assert admin.post(url, {"lines": [{"construction_id": c["id"], "system_id": system["id"]}]}, format="json").status_code == 409


def test_permissions(admin, api, two):
    p, c, system, _ = two
    v = _add(admin, p["id"], [c], system["id"])["variants"][0]
    role = admin.post(f"{API}/access/roles/", {"name": "Ko'ruvchi", "permissions": [
        {"page_key": "constructions", "can_view": True, "can_create": False, "can_update": False, "can_delete": False}]},
        format="json")
    assert role.status_code == 201, role.content
    admin.post(f"{API}/users/", {"username": "viewer1", "first_name": "V", "password": "password123",
                                 "role_ids": [role.json()["id"]]}, format="json")
    viewer = login(api, "viewer1", "password123")
    url = f"{K}/projects/{p['id']}/variants/"
    assert viewer.get(url).status_code == 200
    assert viewer.post(url, {"lines": []}, format="json").status_code == 403
    assert viewer.patch(f"{url}{v['id']}/", {"name": "x"}, format="json").status_code == 403
    assert viewer.delete(f"{url}{v['id']}/").status_code == 403
    assert viewer.post(f"{url}{v['id']}/choose/").status_code == 403


# ------------------------------------------------------------------ statuses (C3)


def test_drawing_stays_open_while_measured_and_offered(admin):
    p = _project(admin)
    for s in ("measured", "offered"):
        assert admin.post(f"{API}/projects/{p['id']}/status/", {"status": s}, format="json").status_code == 200
        _construction(admin, p["id"], design=_window(admin))
    admin.post(f"{API}/projects/{p['id']}/status/", {"status": "confirmed"}, format="json")
    admin.post(f"{API}/projects/{p['id']}/status/", {"status": "production"}, format="json")
    admin.post(f"{API}/projects/{p['id']}/status/", {"status": "ready"}, format="json")
    r = admin.post(f"{API}/projects/{p['id']}/status/", {"status": "part_delivered"}, format="json")
    assert r.status_code == 200 and r.json()["allowed_statuses"] == ["delivered"]
    _construction(admin, p["id"], expect=409)
    assert admin.get(f"{K}/projects/{p['id']}/summary/").json()["offcuts"]["keep_open"] is True
