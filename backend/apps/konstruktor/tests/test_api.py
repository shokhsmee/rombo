"""add-window-constructor: profile systems, constructions, preview, cut plan and filling the hisob-kitob."""

from decimal import Decimal

from apps.projects.models import Project
from conftest import API, login

K = f"{API}/konstruktor"
WINDOW = {"w": 1200, "h": 1400, "root": {"split": "v", "sizes": [600, 600], "cells": [
    {"fill": "glass"}, {"fill": "glass", "sash": {"type": "tilt_turn", "hinge": "left"}}]}}


def _system(admin):
    rows = admin.get(f"{K}/systems/").json()["items"]
    return admin.get(f"{K}/systems/{next(s for s in rows if s['name'] == 'Rombo Termo 65')['id']}/").json()


def _project(admin, **extra):
    c = admin.post(f"{API}/clients/", {"name": "Sardor Karimov", "phone": "+998901112233"}, format="json").json()
    r = admin.post(f"{API}/projects/", {"name": "Uy derazalari", "client_id": c["id"], "currency": "USD", **extra},
                   format="json")
    assert r.status_code == 201, r.content
    return r.json()


def _construction(admin, pid, design=WINDOW, count=1, expect=201, **extra):
    r = admin.post(f"{K}/constructions/", {"project_id": pid, "system_id": _system(admin)["id"], "design": design,
                                           "count": count, **extra}, format="json")
    assert r.status_code == expect, r.content
    return r.json()


def test_seeded_system_maps_the_price_list(admin):
    s = _system(admin)
    roles = {(i["role"], i["name"]) for i in s["items"]}
    assert ("frame", "L -ka") in roles and ("tilt_turn", "Фурнитура оконная ПВО") in roles
    assert s["bar_length_mm"] == "6500.0" and s["needs_check"] is True


def test_item_from_another_price_list(admin):
    s = _system(admin)
    other = admin.post(f"{API}/pricing/", {"name": "Boshqa", "items": [{"name": "X", "unit": "шт", "price": "1",
                                                                        "is_active": True}]}, format="json").json()
    items = [{"role": i["role"], "price_list_item": i["price_list_item"], "factor": i["factor"]} for i in s["items"]]
    items.append({"role": "frame", "price_list_item": other["items"][0]["id"]})
    r = admin.patch(f"{K}/systems/{s['id']}/", {"items": items}, format="json")
    assert r.status_code == 400
    assert r.json()["error"]["field"].endswith("price_list_item")


def test_negative_width(admin):
    r = admin.patch(f"{K}/systems/{_system(admin)['id']}/", {"frame_width": "-1"}, format="json")
    assert r.status_code == 400 and "frame_width" in str(r.json())


def test_construction_stores_engine_output_and_items_follow(admin):
    p = _project(admin)
    c = _construction(admin, p["id"], count=4)
    assert c["code"] == "KS-00001" and c["size_label"] == "1200 × 1400, 2 katak"
    assert c["area_m2"] == "1.6800"
    assert len(c["result"]["glass"]) == 2 and c["result"]["counts"]["tilt_turn"] == 1
    _construction(admin, p["id"], design={"w": 1500, "h": 1400, "root": {"fill": "glass"}}, count=1)
    proj = admin.get(f"{API}/projects/{p['id']}/").json()
    assert proj["total_area"] in ("8.82", 8.82, "8.820")  # 1.68 × 4 + 2.1
    assert proj["total_quantity"] == 5
    # typed items are refused while constructions exist
    r = admin.patch(f"{API}/projects/{p['id']}/", {"items": [
        {"product_type_id": proj["items"][0]["product_type"]["id"], "area_m2": "1", "quantity": 1}]}, format="json")
    assert r.status_code == 409


def test_drawings_list_across_loyihas(api, admin):
    """add-drawings-menu: one list over every Loyiha, searchable by the Loyiha and its client."""
    p = _project(admin)
    c = _construction(admin, p["id"])
    other_client = admin.post(f"{API}/clients/", {"name": "Dilnoza Yusupova", "phone": "+998907776655"},
                              format="json").json()
    other = admin.post(f"{API}/projects/", {"name": "Ofis vitraji", "client_id": other_client["id"],
                                            "currency": "USD"}, format="json").json()
    _construction(admin, other["id"], design={"w": 2000, "h": 1400, "root": {"fill": "glass"}})

    rows = admin.get(f"{K}/constructions/", {"sort": "-area_m2"}).json()
    assert rows["total"] == 2 and rows["items"][0]["project"]["code"] == other["code"]
    hit = admin.get(f"{K}/constructions/", {"q": "Sardor"}).json()["items"]
    assert [r["id"] for r in hit] == [c["id"]]
    assert hit[0]["project"] == {"id": p["id"], "code": p["code"], "name": "Uy derazalari", "status": "draft",
                                 "client": {"id": hit[0]["project"]["client"]["id"], "name": "Sardor Karimov"}}
    assert [r["project"]["id"] for r in admin.get(f"{K}/constructions/", {"q": other["code"]}).json()["items"]] \
        == [other["id"]]

    from apps.access.models import Role

    role = Role.objects.create(name="Chizmasiz")
    r = admin.post(f"{API}/users/", {"username": "begona", "first_name": "Begona", "password": "password123",
                                     "role_ids": [role.pk]}, format="json")
    assert r.status_code == 201, r.content
    assert login(api, "begona", "password123").get(f"{K}/constructions/").status_code == 403


def test_mullion_outside_the_frame(admin):
    p = _project(admin)
    bad = {"w": 1200, "h": 1400, "root": {"split": "v", "sizes": [1250, -50], "cells": [{}, {}]}}
    r = admin.post(f"{K}/constructions/", {"project_id": p["id"], "system_id": _system(admin)["id"], "design": bad},
                   format="json")
    assert r.status_code == 400
    assert r.json()["error"]["field"] == "design.root.cells.1"


def test_locked_loyiha(admin):
    p = _project(admin)
    c = _construction(admin, p["id"])
    Project.objects.filter(pk=p["id"]).update(status="production")
    r = admin.patch(f"{K}/constructions/{c['id']}/", {"count": 2}, format="json")
    assert r.status_code == 409


def test_preview_prices_without_saving(admin):
    r = admin.post(f"{K}/constructions/preview/", {"system_id": _system(admin)["id"], "design": WINDOW}, format="json")
    assert r.status_code == 200, r.content
    body = r.json()
    names = {ln["name"]: ln for ln in body["lines"]}
    assert names["L -ka"]["qty"] == "1.00"  # 4 frame pieces fit one 6.5 m bar
    assert names["Фурнитура оконная ПВО"]["qty"] == "1.00"
    assert body["totals"]["USD"]
    from apps.konstruktor.models import Construction

    assert not Construction.objects.exists()


def test_fill_calc_from_constructions(admin):
    p = _project(admin)
    _construction(admin, p["id"], count=2)
    summary = admin.get(f"{K}/projects/{p['id']}/summary/").json()
    frame_bars = next(ln for ln in summary["lines"] if ln["name"] == "L -ka")["qty"]
    r = admin.post(f"{K}/projects/{p['id']}/fill-calc/", format="json")
    assert r.status_code == 200, r.content
    calc_id = r.json()["calcs"][0]["id"]
    calc = admin.get(f"{API}/projects/{p['id']}/calcs/{calc_id}/").json()
    lines = {ln["name"]: ln for ln in calc["lines"]}
    assert lines["L -ka"]["qty"] == frame_bars and lines["L -ka"]["source"] == "chizma"
    # sales types a manual line; a refill keeps it
    dem = lines["Демонтаж"]
    admin.patch(f"{API}/projects/{p['id']}/calcs/{calc_id}/", {"lines": [{"id": dem["id"], "qty": "1"}]},
                format="json")
    admin.post(f"{K}/projects/{p['id']}/fill-calc/", format="json")
    calc = admin.get(f"{API}/projects/{p['id']}/calcs/{calc_id}/").json()
    lines = {ln["name"]: ln for ln in calc["lines"]}
    assert lines["Демонтаж"]["qty"] == "1.00" and lines["Демонтаж"]["source"] == "manual"
    assert Decimal(calc["total"]) > 0
    assert admin.get(f"{API}/projects/{p['id']}/").json()["amount"] == f"{Decimal(calc['total']):.2f}"


def test_cut_plan_pools_the_loyiha(admin):
    p = _project(admin)
    _construction(admin, p["id"], count=3)
    cut = admin.get(f"{K}/projects/{p['id']}/summary/").json()["cut"]
    frame = next(v for v in cut.values() if v["item"] == "L -ka")
    pieces = sum(len(b["pieces"]) for b in frame["bars"])
    assert pieces == 12  # 4 frame pieces × 3 windows, cut together
    assert all(b["offcut"] >= 0 for b in frame["bars"])


def test_sales_cannot_edit_a_profile_system(api, admin):
    from apps.access.models import Role

    rid = Role.objects.get(name="Savdo menejeri").pk
    r = admin.post(f"{API}/users/", {"username": "sotuv", "first_name": "Sotuvchi", "password": "password123",
                                     "role_ids": [rid]}, format="json")
    assert r.status_code == 201, r.content
    sales = login(api, "sotuv", "password123")
    sid = _system(admin)["id"]
    assert sales.get(f"{K}/systems/{sid}/").status_code == 200
    assert sales.patch(f"{K}/systems/{sid}/", {"kerf_mm": "4"}, format="json").status_code == 403


def test_mrp_need_from_constructions(admin):
    from apps.inventory.models import Product
    from apps.mrp.selectors import live_need
    from apps.pricing.models import PriceListItem

    item = PriceListItem.objects.get(name="L -ka", price_list__name="Rombo Termo 306J 65 seriya")
    prod = Product.objects.create(name="L-ka profil", unit="m", purchase_unit="dona", purchase_factor=Decimal("6.5"),
                                  price_item=item, category="profil")
    p = _project(admin)
    _construction(admin, p["id"], count=2)
    bars = Decimal(next(ln for ln in admin.get(f"{K}/projects/{p['id']}/summary/").json()["lines"]
                        if ln["name"] == "L -ka")["qty"])
    assert live_need(Project.objects.get(pk=p["id"]))[prod.pk] == bars * Decimal("6.5")


def test_system_change_does_not_recut_existing_constructions(admin):
    p = _project(admin)
    _construction(admin, p["id"])
    before = admin.get(f"{K}/projects/{p['id']}/summary/").json()["cut"]
    admin.patch(f"{K}/systems/{_system(admin)['id']}/", {"weld_allowance": "10"}, format="json")
    assert admin.get(f"{K}/projects/{p['id']}/summary/").json()["cut"] == before


def _newton(width):
    third = round(width / 3, 2)
    return {"w": width, "h": 4450, "root": {"split": "h", "sizes": [1450, 3000], "cells": [
        {"split": "v", "sizes": [third, third, width - 2 * third], "cells": [{"fill": "glass"}] * 3},
        {"fill": "glass", "sash": {"type": "sliding", "panels": 6, "slide": "center"}}]}}


def test_drawing_pdf_of_the_loyiha(admin):
    p = _project(admin, object_address="Toshkent <A&B>", profile_color="Чорный фак")
    for width in (5640, 4600, 4370):
        _construction(admin, p["id"], design=_newton(width), name="Раздвижной & <b>")
    r = admin.get(f"{K}/projects/{p['id']}/drawing/")
    assert r.status_code == 200, r.content
    assert r["Content-Type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert r["Content-Disposition"] == f'attachment; filename="Chizma-{p["code"]}.pdf"'


def test_drawing_pdf_of_one_construction(admin):
    p, other = _project(admin), _project(admin)
    c = _construction(admin, p["id"])
    r = admin.get(f"{K}/projects/{p['id']}/drawing/", {"construction": c["id"]})
    assert r.status_code == 200 and c["code"] in r["Content-Disposition"]
    assert admin.get(f"{K}/projects/{other['id']}/drawing/", {"construction": c["id"]}).status_code == 404
    assert admin.get(f"{K}/projects/{p['id']}/drawing/", {"construction": "x"}).status_code == 404


def test_drawing_pdf_without_constructions(admin):
    r = admin.get(f"{K}/projects/{_project(admin)['id']}/drawing/")
    assert r.status_code == 400


def test_drawing_data_rows(admin):
    """The data pages: equal pieces and panes are one row, × the construction's count."""
    from apps.konstruktor.drawing import Item, cut_rows, glass_rows
    from apps.konstruktor.engine import Params

    p = _project(admin)
    c = _construction(admin, p["id"], design=_newton(5640), count=2)
    item = Item(code=c["code"], name="", count=2, system="", design=c["design"], result=c["result"],
                params=Params())
    assert sum(int(r[3]) for r in cut_rows([item]) if r[1] == "Razdvijnoy tabaqa") == 48
    rows = glass_rows([item], {})
    assert [r[1] for r in rows][-1] == "4.1–4.6" and rows[-1][4] == "12"
    assert sum(int(r[4]) for r in rows) == 18


def test_equalise_returns_a_design_and_saves_nothing(admin):
    from apps.konstruktor.models import Construction

    body = {"system_id": _system(admin)["id"], "design": WINDOW, "path": "root", "by": "glass"}
    r = admin.post(f"{K}/constructions/equalise/", body, format="json")
    assert r.status_code == 200, r.content
    design = r.json()["design"]
    assert sum(design["root"]["sizes"]) == 1200 and design["root"]["sizes"][1] > 600  # the sash cell is wider
    glass = admin.post(f"{K}/constructions/preview/", {"system_id": body["system_id"], "design": design},
                       format="json").json()["result"]["glass"]
    assert glass[0]["w"] == glass[1]["w"]
    assert not Construction.objects.exists()
    r = admin.post(f"{K}/constructions/equalise/", {**body, "path": "root.cells.0"}, format="json")
    assert r.status_code == 400 and r.json()["error"]["field"] == "design.root.cells.0"
    assert admin.post(f"{K}/constructions/equalise/", {**body, "by": "x"}, format="json").status_code == 400
    assert admin.post(f"{K}/constructions/equalise/", {**body, "design": 5}, format="json").status_code == 400


def test_equalise_needs_the_page_right(api, admin):
    from apps.access.models import Role

    role = Role.objects.create(name="Chizmasiz")
    admin.post(f"{API}/users/", {"username": "begona", "first_name": "Begona", "password": "password123",
                                 "role_ids": [role.pk]}, format="json")
    body = {"system_id": _system(admin)["id"], "design": WINDOW, "path": "root", "by": "axis"}
    assert login(api, "begona", "password123").post(f"{K}/constructions/equalise/", body,
                                                    format="json").status_code == 403


# ------------------------------------------------------------------ the sash (adopt-profstroy-builder step 2)

# balcony block: a door with a crossbar, then two sashes that meet at a shtulp
BALCONY = {"w": 2100, "h": 2150, "root": {"split": "v", "sizes": [750, 1350], "cells": [
    {"split": "h", "sizes": [1400, 750], "cells": [{"fill": "glass"}, {"fill": "panel"}],
     "sash": {"type": "door", "hinge": "left", "handle": {"at": 1000}, "out": True}},
    {"split": "v", "sizes": [675, 675], "dividers": ["shtulp"], "cells": [
        {"fill": "glass", "sash": {"type": "tilt_turn", "hinge": "left", "net": True}},
        {"fill": "glass", "sash": {"type": "turn", "hinge": "right"}}]}]}}


def test_sash_warnings_do_not_stop_the_drawing(admin):
    s = _system(admin)
    body = {"system_id": s["id"], "design": {"w": 1560, "h": 2460, "root": WINDOW["root"]["cells"][1]}}
    r = admin.post(f"{K}/constructions/preview/", body, format="json")
    assert r.status_code == 200 and r.json()["result"]["warnings"] == []  # no limits until the workshop gives them
    r = admin.patch(f"{K}/systems/{s['id']}/", {"sash_max_width": "1000", "sash_max_height": "2200"}, format="json")
    assert r.status_code == 200, r.content
    r = admin.post(f"{K}/constructions/preview/", body, format="json")
    assert r.status_code == 200, r.content
    (w,) = r.json()["result"]["warnings"]
    assert w["path"] == "root" and "1000" in w["text"] and "2200" in w["text"]
    p = _project(admin)
    c = _construction(admin, p["id"], design=body["design"])
    assert c["result"]["warnings"] == [w]
    assert admin.get(f"{K}/projects/{p['id']}/drawing/").status_code == 200


def test_sash_limits_the_wrong_way_round(admin):
    r = admin.patch(f"{K}/systems/{_system(admin)['id']}/", {"sash_min_width": "900", "sash_max_width": "400"},
                    format="json")
    assert r.status_code == 400 and r.json()["error"]["field"] == "sash_max_width"
    assert "900," in r.json()["error"]["message"]


def test_shtulp_next_to_a_fixed_pane(admin):
    bad = {"w": 1200, "h": 1400, "root": {**WINDOW["root"], "dividers": ["shtulp"]}}
    r = admin.post(f"{K}/constructions/preview/", {"system_id": _system(admin)["id"], "design": bad}, format="json")
    assert r.status_code == 400
    assert r.json()["error"]["field"] == "design.root.cells.0"
    assert r.json()["error"]["message"] == "Shtulpning ikki tomonida tabaqa bo'lsin"


def test_shtulp_and_net_reach_the_price(admin):
    """Not in the price list yet: both are named as missing, so the price is not quietly too low."""
    s = _system(admin)
    body = {"system_id": s["id"], "design": BALCONY, "count": 2}
    miss = {u["label"]: u for u in admin.post(f"{K}/constructions/preview/", body, format="json").json()["unmapped"]}
    assert miss["Shtulp profili (Rombo Termo 65)"]["unit"] == "m"
    assert miss["Moskit to'r (dona) (Rombo Termo 65)"]["qty"] == "2.00"
    items = [{k: i[k] for k in ("role", "price_list_item", "factor", "round_up")} for i in s["items"]]
    bar = next(i["price_list_item"] for i in s["items"] if i["role"] == "mullion")
    pcs = next(i["price_list_item"] for i in s["items"] if i["role"] == "mullion_ends")
    items += [{"role": "shtulp", "price_list_item": bar}, {"role": "net", "price_list_item": pcs},
              {"role": "shtulp_count", "price_list_item": pcs, "factor": "3"}]
    assert admin.patch(f"{K}/systems/{s['id']}/", {"items": items}, format="json").status_code == 200
    out = admin.post(f"{K}/constructions/preview/", body, format="json").json()
    assert out["unmapped"] == []
    # per window: 2 crossbar and impost × 2 ends + 1 net + 1 shtulp × 3
    assert next(ln for ln in out["lines"] if ln["item_id"] == pcs)["qty"] == f"{2 * (4 + 1 + 3)}.00"


def test_drawing_pdf_with_sash_details(admin):
    from apps.konstruktor.drawing import Item, cut_rows, sash_rows
    from apps.konstruktor.engine import Params

    p = _project(admin)
    c = _construction(admin, p["id"], design=BALCONY, count=2)
    r = admin.get(f"{K}/projects/{p['id']}/drawing/")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    item = Item(code="KS", name="", count=2, system="", design=c["design"], result=c["result"], params=Params())
    assert [r[1:3] + r[4:] for r in sash_rows([item])] == [
        ["1–2", "Eshik", "chap", "1000", "tashqariga", "2"],
        ["3", "Burilma-qiyalama", "chap", f"o'rtada ({(2150 - 2 * 38 + 16) / 2:.0f})", "moskit to'r", "2"],
        ["4", "Burilma", "o'ng", f"o'rtada ({(2150 - 2 * 38 + 16) / 2:.0f})", "—", "2"]]
    assert [r[3] for r in cut_rows([item]) if r[1] == "Shtulp"] == ["2"]


def test_drawing_pdf_size_rows(admin):
    p = _project(admin)
    _construction(admin, p["id"], design=BALCONY)
    url = f"{K}/projects/{p['id']}/drawing/"
    for dims in ("all", "overall", "none"):
        assert admin.get(url, {"dims": dims}).status_code == 200
    r = admin.get(url, {"dims": "some"})
    assert r.status_code == 400 and r.json()["error"]["field"] == "dims"


def test_drawing_plan_sizes_and_panes(admin):
    """What the sheet prints around and in the drawing, for each choice of size rows."""
    from apps.konstruktor.drawing import Item, Plan, handle_height
    from apps.konstruktor.engine import Params, calculate

    def plan(design, dims="all", names=None):
        item = Item(code="KS", name="", count=1, system="", design=design, result=calculate(design, Params()).as_dict(), params=Params())
        return Plan(item, dims, names)

    full, overall, none = (plan(BALCONY, d) for d in ("all", "overall", "none"))
    rows = [len(full.top) + len(full.bottom), len(full.left) + len(full.right)]
    assert rows == [2, 1]
    assert not any((overall.top, overall.bottom, overall.left, overall.right, none.top, none.bottom, none.left, none.right))
    assert full.pad_bottom > overall.pad_bottom > none.pad_bottom and overall.pad_left > none.pad_left

    glass = full.item.result["glass"][0]
    assert full.panes[1] == (f"{glass['w']:g} × {glass['h']:g}", "Oyna")
    assert full.panes[2][1] == "Panel" and set(full.panes) == {1, 2, 3, 4}
    sliding = {"w": 3000, "h": 2000, "root": {"fill": "glass", "glass": 7, "sash": {"type": "sliding", "panels": 4, "slide": "center"}}}
    assert list(plan(sliding, names={7: "Solar"}).panes) == [1] and plan(sliding, names={7: "Solar"}).panes[1][1] == "Solar"

    assert handle_height({"type": "turn"}, 1359) == 679.5
    assert handle_height({"type": "door", "handle": {"at": 1000}}, 2100) == 1000
    assert handle_height({"type": "tilt"}, 700) is None and handle_height({"type": "sliding"}, 700) is None


def test_handle_height_is_of_the_saved_sash(admin):
    """The sheet and its table say the same, also after the system's widths were corrected."""
    from apps.konstruktor.drawing import Item, Plan, sash_rows
    from apps.konstruktor.engine import Params, calculate

    design = {"w": 900, "h": 1400, "root": {"split": "h", "sizes": [700, 700], "cells": [{"fill": "glass"}, {"fill": "glass"}],
                                            "sash": {"type": "turn", "hinge": "left"}}}
    result = calculate(design, Params(frame_width=60, sash_overlap=8)).as_dict()
    item = Item(code="KS", name="", count=1, system="", design=design, result=result, params=Params(frame_width=70, sash_overlap=8))
    plan = Plan(item)
    assert plan.sash_height(plan.layout.framed[0]["first"]) == 1296
    assert sash_rows([item])[0][5] == "o'rtada (648)"


# ------------------------------------------------------------------ lambri strips (add-section-sizes-and-lambri)

LAMBRI_DOOR = {"w": 1000, "h": 2100, "root": {"split": "h", "sizes": [1340, 760], "cells": [
    {"fill": "glass"}, {"fill": "lambri", "lambri": {"width": 100, "dir": "h"}}]}}


def test_lambri_strips_are_stored_priced_and_printed(admin):
    from apps.konstruktor.drawing import Item, glass_rows, lambri_rows
    from apps.konstruktor.engine import Params

    s = _system(admin)
    p = _project(admin)
    c = _construction(admin, p["id"], design=LAMBRI_DOOR, count=3)
    strips = c["result"]["fills"][0]["lambri"]
    # Rombo Termo 65 (38 mm frame and impost): the lower cell is 1000 − 2 × 38 wide, 760 − 38 − 19 high
    assert strips == {"width": 100, "dir": "h", "strips": 8, "length": 924, "last": 3}
    assert c["design"]["root"]["cells"][1]["lambri"] == {"width": 100, "dir": "h"}  # saved as typed
    assert c["result"]["counts"]["lambri_strips"] == 8 and c["result"]["lengths_m"]["lambri"] == 7.392

    # the roles price them: pieces × factor, metres with the system's junk %
    items = [{k: i[k] for k in ("role", "price_list_item", "factor", "round_up")} for i in s["items"]]
    pcs = next(i["price_list_item"] for i in s["items"] if i["role"] == "mullion_ends")
    items += [{"role": "lambri_strips", "price_list_item": pcs}, {"role": "lambri", "price_list_item": pcs, "factor": "0"}]
    assert admin.patch(f"{K}/systems/{s['id']}/", {"items": items}, format="json").status_code == 200
    out = admin.post(f"{K}/constructions/preview/", {"system_id": s["id"], "design": LAMBRI_DOOR, "count": 3},
                     format="json").json()
    line = next(ln for ln in out["lines"] if ln["item_id"] == pcs)
    assert "Lambri lamellari (dona)" in line["from"] and Decimal(line["qty"]) >= 24

    item = Item(code=c["code"], name="", count=3, system="", design=c["design"], result=c["result"], params=Params())
    assert lambri_rows([item]) == [[c["code"], "2", "100", "yotiq", "924", "24", "3"]]
    assert any(r[2] == "Lambri 100 mm, yotiq" for r in glass_rows([item], {}))
    r = admin.get(f"{K}/projects/{p['id']}/drawing/")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")


def test_bad_lambri_width_names_the_cell(admin):
    bad = {**LAMBRI_DOOR, "root": {**LAMBRI_DOOR["root"], "cells": [{"fill": "glass"}, {"fill": "lambri", "lambri": {"width": 20}}]}}
    r = admin.post(f"{K}/constructions/preview/", {"system_id": _system(admin)["id"], "design": bad}, format="json")
    assert r.status_code == 400
    assert r.json()["error"] == {**r.json()["error"], "field": "design.root.cells.1", "message": "Lambri eni 50–600 mm bo'lsin"}
