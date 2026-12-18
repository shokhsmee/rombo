"""add-profile-offcuts: keeping Raskroy leftovers, offering and using them in another Loyiha."""

from apps.konstruktor.tests.test_api import WINDOW, K, _construction, _project, _system
from apps.projects.models import Project
from conftest import API, login


def _enable(admin, minimum="500"):
    s = _system(admin)
    r = admin.patch(f"{K}/systems/{s['id']}/", {"offcuts_enabled": True, "offcut_min_mm": minimum}, format="json")
    assert r.status_code == 200, r.content
    return s


def _frame_item(admin) -> int:
    return next(i["price_list_item"] for i in _system(admin)["items"] if i["role"] == "frame")


def _summary(admin, pid):
    r = admin.get(f"{K}/projects/{pid}/summary/")
    assert r.status_code == 200, r.content
    return r.json()


def _frame(summary):
    return next(v for v in summary["cut"].values() if v["item"] == "L -ka")


def _status(pid, status):
    Project.objects.filter(pk=pid).update(status=status)


def _offcut(admin, length, **extra):
    r = admin.post(f"{K}/offcuts/", {"item_id": _frame_item(admin), "length_mm": length, **extra}, format="json")
    assert r.status_code == 201, r.content
    return r.json()


def test_setting_off_offers_nothing_to_keep(admin):
    p = _project(admin)
    _construction(admin, p["id"])
    _status(p["id"], "production")
    off = _summary(admin, p["id"])["offcuts"]
    assert off["keepable"] == [] and off["keep_open"] is True
    s = _system(admin)
    assert s["offcuts_enabled"] is False and s["offcut_min_mm"] == "500.0"


def test_keep_leftovers_of_a_final_cut(admin):
    _enable(admin)
    p = _project(admin)
    _construction(admin, p["id"], count=3)
    summary = _summary(admin, p["id"])
    frame_item = _frame_item(admin)
    groups = [g for g in summary["offcuts"]["keepable"] if g["item"] == frame_item]
    assert groups and all(g["length_mm"] >= 500 and g["left"] == g["count"] for g in groups)
    g = groups[0]

    # a draft can still change: nothing is kept
    r = admin.post(f"{K}/projects/{p['id']}/offcuts/keep/",
                   {"rows": [{"item": g["item"], "length_mm": g["length_mm"], "qty": 1}]}, format="json")
    assert r.status_code == 409

    _status(p["id"], "production")
    r = admin.post(f"{K}/projects/{p['id']}/offcuts/keep/",
                   {"rows": [{"item": g["item"], "length_mm": g["length_mm"], "qty": 1, "name": ""}]}, format="json")
    assert r.status_code == 201, r.content
    kept = r.json()["created"]
    assert [(o["code"], o["name"], o["status"]) for o in kept] == [("QL-00001", "L -ka", "free")]
    assert kept[0]["length_mm"] == f"{g['length_mm']}.0" and kept[0]["source_project"]["id"] == p["id"]

    after = next(x for x in _summary(admin, p["id"])["offcuts"]["keepable"]
                 if (x["item"], x["length_mm"]) == (g["item"], g["length_mm"]))
    assert after["kept"] == 1 and after["left"] == g["count"] - 1
    # more than is left
    r = admin.post(f"{K}/projects/{p['id']}/offcuts/keep/",
                   {"rows": [{"item": g["item"], "length_mm": g["length_mm"], "qty": g["count"]}]}, format="json")
    assert r.status_code == 400 and r.json()["error"]["field"] == "rows.0.qty"
    # a length the plan does not have
    r = admin.post(f"{K}/projects/{p['id']}/offcuts/keep/",
                   {"rows": [{"item": g["item"], "length_mm": 1, "qty": 1}]}, format="json")
    assert r.status_code == 400


def test_minimum_length_hides_short_leftovers(admin):
    _enable(admin, minimum="6000")
    p = _project(admin)
    _construction(admin, p["id"])
    assert _summary(admin, p["id"])["offcuts"]["keepable"] == []


def test_offer_reserve_and_one_bar_fewer(admin):
    p = _project(admin)
    _construction(admin, p["id"])
    before = _frame(_summary(admin, p["id"]))
    assert before["count"] == 1
    short = _offcut(admin, 700)  # shorter than every frame piece: not offered
    big = _offcut(admin, 6000, name="Uzun L")  # every frame piece of the window fits

    off = _summary(admin, p["id"])["offcuts"]
    assert off["reserve_open"] is True
    assert [(o["id"], o["saves"]) for o in off["offered"]] == [(big["id"], 1)]
    r = admin.post(f"{K}/projects/{p['id']}/offcuts/{short['id']}/reserve/", format="json")
    assert r.status_code == 400

    # the editor hint says the same and saves nothing
    hint = admin.post(f"{K}/constructions/preview/", {"system_id": _system(admin)["id"], "design": WINDOW},
                      format="json").json()["offcuts"]
    assert hint == [{"item": _frame_item(admin), "item_name": "L -ka", "length_mm": 6000.0, "count": 1}]

    r = admin.post(f"{K}/projects/{p['id']}/offcuts/{big['id']}/reserve/", format="json")
    assert r.status_code == 200, r.content
    assert r.json()["status"] == "reserved" and r.json()["reserved_for"]["id"] == p["id"]
    summary = _summary(admin, p["id"])
    frame = _frame(summary)
    assert frame["count"] == 0 and frame["stock_used"] == 1
    assert frame["bars"][0]["stock"]["code"] == big["code"]
    assert summary["offcuts"]["offered"] == [] and summary["offcuts"]["reserved"][0]["in_plan"] is True
    assert next(ln for ln in summary["lines"] if ln["name"] == "L -ka")["qty"] == "0.00"

    # reserved for another Loyiha
    other = _project(admin)
    _construction(admin, other["id"])
    r = admin.post(f"{K}/projects/{other['id']}/offcuts/{big['id']}/reserve/", format="json")
    assert r.status_code == 409

    # production uses it; release is too late
    _status(p["id"], "production")
    assert admin.get(f"{K}/offcuts/{big['id']}/").json()["status"] == "used"
    assert admin.post(f"{K}/projects/{p['id']}/offcuts/{big['id']}/release/").status_code == 409
    # a cancelled Loyiha gives it back
    _status(p["id"], "cancelled")
    assert admin.get(f"{K}/offcuts/{big['id']}/").json()["status"] == "free"


def test_release_and_write_off(admin):
    p = _project(admin)
    _construction(admin, p["id"])
    o = _offcut(admin, 3000)
    assert admin.post(f"{K}/projects/{p['id']}/offcuts/{o['id']}/reserve/").status_code == 200
    assert admin.post(f"{K}/offcuts/{o['id']}/write-off/").status_code == 409  # reserved: release first
    r = admin.post(f"{K}/projects/{p['id']}/offcuts/{o['id']}/release/")
    assert r.status_code == 200 and r.json()["status"] == "free"
    assert _frame(_summary(admin, p["id"]))["count"] == 1
    r = admin.post(f"{K}/offcuts/{o['id']}/write-off/")
    assert r.status_code == 200 and r.json()["status"] == "written_off"
    assert _summary(admin, p["id"])["offcuts"]["offered"] == []
    rows = admin.get(f"{K}/offcuts/", {"status": "free"}).json()
    assert rows["total"] == 0
    assert admin.get(f"{K}/offcuts/", {"status": "written_off"}).json()["total"] == 1


def test_manual_offcut_must_be_a_profile(admin):
    hardware = next(i["price_list_item"] for i in _system(admin)["items"] if i["role"] == "tilt_turn")
    r = admin.post(f"{K}/offcuts/", {"item_id": hardware, "length_mm": 1000}, format="json")
    assert r.status_code == 400 and r.json()["error"]["field"] == "item"
    profiles = admin.get(f"{K}/offcuts/profiles/").json()
    assert any(p["id"] == _frame_item(admin) and "Rombo Termo 65" in p["systems"] for p in profiles)
    assert all(p["id"] != hardware for p in profiles)
    o = _offcut(admin, 1500)
    assert o["name"] == "L -ka" and o["code"] == "QL-00001" and o["source_project"] is None
    r = admin.patch(f"{K}/offcuts/{o['id']}/", {"name": "Javondagi L", "length_mm": "1490"}, format="json")
    assert r.status_code == 200 and r.json()["name"] == "Javondagi L" and r.json()["length_mm"] == "1490.0"


def test_keeping_needs_the_offcuts_right(api, admin):
    from apps.access.models import Role, RolePermission

    _enable(admin)
    p = _project(admin)
    _construction(admin, p["id"])
    _status(p["id"], "production")
    g = _summary(admin, p["id"])["offcuts"]["keepable"][0]
    role = Role.objects.create(name="Sotuvchi")
    RolePermission.objects.create(role=role, page_key="constructions", can_view=True)
    RolePermission.objects.create(role=role, page_key="offcuts", can_view=True)
    admin.post(f"{API}/users/", {"username": "sotuv", "first_name": "Sotuv", "password": "password123",
                                 "role_ids": [role.pk]}, format="json")
    user = login(api, "sotuv", "password123")
    body = {"rows": [{"item": g["item"], "length_mm": g["length_mm"], "qty": 1}]}
    assert user.post(f"{K}/projects/{p['id']}/offcuts/keep/", body, format="json").status_code == 403
    assert user.get(f"{K}/offcuts/").status_code == 200
