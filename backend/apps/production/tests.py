"""add-shop-floor: the scenarios of specs/shop-floor and the access-control delta, at API level."""

import pytest

from apps.access.models import Role
from apps.company.models import Company
from apps.production import services
from apps.production.models import TimeLog, WorkOrder, Workstation
from apps.references.models import RefItem
from conftest import API, login

P = f"{API}/production"


@pytest.fixture
def live(monkeypatch):
    """What the services publish on /ws/live/ (the real publish waits for a commit that tests never make)."""
    sent = []
    monkeypatch.setattr(services, "publish", lambda msg, user_ids=None: sent.append(msg))
    return sent


@pytest.fixture
def on(db):
    c = Company.get()
    c.shop_floor_enabled = True
    c.save()


def _type(name):
    return RefItem.objects.get(kind="product_type", name=name).pk


def _project(admin, items=(("Termo", "12.5", 4), ("PVX", "2", 1)), deadline=None, status="production"):
    c = admin.post(f"{API}/clients/", {"name": "Ali Valiyev"}, format="json").json()
    body = {
        "name": "Uy",
        "client_id": c["id"],
        "items": [{"product_type_id": _type(t), "area_m2": a, "quantity": q} for t, a, q in items],
    }
    if deadline:
        body["deadline"] = deadline
    r = admin.post(f"{API}/projects/", body, format="json")
    assert r.status_code == 201, r.content
    p = r.json()
    for s in ("confirmed", "production")[: ("draft", "confirmed", "production").index(status)]:
        assert (
            admin.post(f"{API}/projects/{p['id']}/status/", {"status": s}, format="json").status_code == 200
        )
    return p


def _worker(admin, api, username="usta1", role="Sex ishchisi", employee=True):
    rid = Role.objects.get(name=role).pk
    r = admin.post(
        f"{API}/users/",
        {
            "username": username,
            "first_name": username.title(),
            "password": "parol12345",
            "role_ids": [rid],
            "shop_floor_mode": True,
        },
        format="json",
    )
    assert r.status_code == 201, r.content
    if employee:
        e = admin.post(
            f"{API}/employees/",
            {"last_name": "Usta", "first_name": username.title(), "user_id": r.json()["id"]},
            format="json",
        )
        assert e.status_code == 201, e.content
    return login(api, username, "parol12345")


def _naryad(project_id):
    return WorkOrder.objects.get(project_id=project_id)


def _op(wo, n=0):
    return wo.operations.order_by("sequence")[n]


# ------------------------------------------------------------------ switch & me


def test_switch_off_closes_the_board(admin, api):
    w = _worker(admin, api)
    r = w.get(f"{P}/board/")
    assert r.status_code == 403
    assert "o'chirilgan" in r.json()["error"]["message"]
    assert w.get(f"{API}/auth/me/").json()["shop_floor_enabled"] is False
    assert admin.patch(f"{API}/company/", {"shop_floor_enabled": True}, format="json").status_code == 200
    r = w.get(f"{P}/board/")
    assert r.status_code == 200
    assert [s["name"] for s in r.json()["workstations"]] == [
        "Kesish",
        "Armirlash",
        "Payvandlash",
        "Tozalash",
        "Furnitura",
        "Oynalash",
        "Qadoqlash",
    ]


def test_me_reports_mode_and_employee(admin, api, on):
    me = _worker(admin, api).get(f"{API}/auth/me/").json()
    assert me["shop_floor_mode"] is True and me["shop_floor_enabled"] is True
    assert me["employee"]["name"] == "Usta Usta1"
    assert me["permissions"] == {"shop_floor": ["update", "view"]}


def test_worker_role_seeded(admin):
    role = Role.objects.get(name="Sex ishchisi")
    assert {(p.page_key, p.can_view, p.can_update, p.can_create) for p in role.permissions.all()} == {
        ("shop_floor", True, True, False)
    }


# ------------------------------------------------------------------ naryad


def test_auto_open_on_production(admin, on, live):
    p = _project(admin)
    wo = _naryad(p["id"])
    assert wo.code == "NR-00001" and wo.qty == 5 and wo.status == "planned"
    assert wo.items_text == "Termo 12.5 m² × 4; PVX 2 m² × 1"
    assert [(o.workstation.name, o.qty_planned) for o in wo.operations.order_by("sequence")][:2] == [
        ("Kesish", 5),
        ("Armirlash", 5),
    ]
    assert wo.operations.count() == 7
    assert {"type": "shop_floor", "work_order_id": wo.pk, "operation_id": None} in live


def test_no_naryad_while_off_then_candidate(admin):
    p = _project(admin)
    assert not WorkOrder.objects.filter(project_id=p["id"]).exists()
    c = Company.get()
    c.shop_floor_enabled = True
    c.save()
    assert [x["id"] for x in admin.get(f"{P}/work-orders/candidates/").json()] == [p["id"]]
    r = admin.post(f"{P}/work-orders/", {"project_id": p["id"]}, format="json")
    assert r.status_code == 201, r.content
    assert r.json()["qty"] == 5 and len(r.json()["operations"]) == 7
    assert admin.get(f"{P}/work-orders/candidates/").json() == []
    r = admin.post(f"{P}/work-orders/", {"project_id": p["id"]}, format="json")
    assert r.status_code == 409


def test_naryad_needs_production(admin, on):
    p = _project(admin, status="confirmed")
    r = admin.post(f"{P}/work-orders/", {"project_id": p["id"]}, format="json")
    assert r.status_code == 409


def test_inactive_station_not_in_route(admin, on):
    Workstation.objects.filter(name="Armirlash").update(is_active=False)
    wo = _naryad(_project(admin)["id"])
    assert "Armirlash" not in [o.workstation.name for o in wo.operations.all()]


def test_cancel_only_before_start(admin, api, on):
    w = _worker(admin, api)
    wo = _naryad(_project(admin)["id"])
    assert w.post(f"{P}/operations/{_op(wo).pk}/start/").status_code == 200
    assert admin.delete(f"{P}/work-orders/{wo.pk}/").status_code == 409
    wo2 = _naryad(_project(admin)["id"])
    assert admin.delete(f"{P}/work-orders/{wo2.pk}/").status_code == 204
    wo2.refresh_from_db()
    assert wo2.status == "cancelled"


# ------------------------------------------------------------------ buttons


def test_one_tap_finish(admin, api, on, live):
    w = _worker(admin, api)
    wo = _naryad(_project(admin)["id"])
    kes = _op(wo)
    r = w.post(f"{P}/operations/{kes.pk}/start/")
    assert r.status_code == 200 and r.json()["status"] == "running"
    wo.refresh_from_db()
    assert wo.status == "in_progress"
    r = w.post(f"{P}/operations/{kes.pk}/finish/", {"qty_done": 5}, format="json")
    assert r.status_code == 200, r.content
    assert (r.json()["status"], r.json()["qty_done"], r.json()["qty_left"]) == ("done", 5, 0)
    log = TimeLog.objects.get(operation=kes)
    assert log.ended_at is not None and log.qty_done == 5 and log.employee.user.username == "usta1"
    assert _op(wo, 1).status == "pending"
    assert {"type": "shop_floor", "work_order_id": wo.pk, "operation_id": kes.pk} in live


def test_partial_pause_then_finish_short(admin, api, on):
    w = _worker(admin, api)
    kes = _op(_naryad(_project(admin)["id"]))
    w.post(f"{P}/operations/{kes.pk}/start/")
    r = w.post(
        f"{P}/operations/{kes.pk}/pause/",
        {"qty_done": 3, "qty_scrap": 1, "reason": "material"},
        format="json",
    )
    assert r.status_code == 200, r.content
    assert (r.json()["status"], r.json()["qty_done"], r.json()["qty_scrap"], r.json()["qty_left"]) == (
        "paused",
        3,
        1,
        1,
    )
    assert TimeLog.objects.get(operation=kes).pause_reason == "material"
    # finish needs an open log, and all the rest
    assert w.post(f"{P}/operations/{kes.pk}/finish/", {"qty_done": 1}, format="json").status_code == 409
    w.post(f"{P}/operations/{kes.pk}/start/")
    r = w.post(f"{P}/operations/{kes.pk}/finish/", {"qty_done": 0}, format="json")
    assert r.status_code == 409 and r.json()["error"]["message"].startswith("Hali 1 dona qoldi")
    assert (
        w.post(f"{P}/operations/{kes.pk}/finish/", {"qty_done": 1}, format="json").json()["status"] == "done"
    )


def test_finish_short_and_over(admin, api, on):
    w = _worker(admin, api)
    kes = _op(_naryad(_project(admin)["id"]))
    w.post(f"{P}/operations/{kes.pk}/start/")
    r = w.post(f"{P}/operations/{kes.pk}/finish/", {"qty_done": 2}, format="json")
    assert r.status_code == 409 and "Hali 3 dona qoldi" in r.json()["error"]["message"]
    r = w.post(f"{P}/operations/{kes.pk}/pause/", {"qty_done": 6}, format="json")
    assert r.status_code == 400 and "5 dona" in r.json()["error"]["message"]


def test_two_jobs_at_once_refused(admin, api, on):
    w = _worker(admin, api)
    a, b = _naryad(_project(admin)["id"]), _naryad(_project(admin)["id"])
    assert w.post(f"{P}/operations/{_op(a).pk}/start/").status_code == 200
    r = w.post(f"{P}/operations/{_op(b).pk}/start/")
    assert r.status_code == 409 and "to'xtating" in r.json()["error"]["message"]
    assert _op(b).status == "pending"


def test_two_workers_share_a_stage(admin, api, on):
    w1, w2 = _worker(admin, api, "usta1"), _worker(admin, api, "usta2")
    kes = _op(_naryad(_project(admin)["id"]))
    w1.post(f"{P}/operations/{kes.pk}/start/")
    assert w2.post(f"{P}/operations/{kes.pk}/start/").status_code == 200
    r = w1.post(f"{P}/operations/{kes.pk}/pause/", {"qty_done": 2}, format="json")
    assert r.json()["status"] == "running"  # usta2 is still on it
    r = w2.post(f"{P}/operations/{kes.pk}/finish/", {"qty_done": 3}, format="json")
    assert r.json()["status"] == "done"
    assert not TimeLog.objects.filter(operation=kes, ended_at__isnull=True).exists()


def test_pause_reaching_plan_closes_stage(admin, api, on):
    w = _worker(admin, api)
    kes = _op(_naryad(_project(admin)["id"]))
    w.post(f"{P}/operations/{kes.pk}/start/")
    assert (
        w.post(f"{P}/operations/{kes.pk}/pause/", {"qty_done": 4, "qty_scrap": 1}, format="json").json()[
            "status"
        ]
        == "done"
    )


def test_last_stage_closes_naryad(admin, api, on):
    w = _worker(admin, api)
    p = _project(admin, items=(("Termo", "2", 1),))
    wo = _naryad(p["id"])
    for op in wo.operations.order_by("sequence"):
        assert w.post(f"{P}/operations/{op.pk}/start/").status_code == 200
        assert w.post(f"{P}/operations/{op.pk}/finish/", {"qty_done": 1}, format="json").status_code == 200
    wo.refresh_from_db()
    assert wo.status == "done" and wo.finished_at is not None
    history = admin.get(f"{API}/chatter/", {"model": "projects.project", "res_id": p["id"]}).json()
    assert any("NR-00001 bajarildi" in (m.get("body") or "") for m in history)
    assert w.post(f"{P}/operations/{_op(wo).pk}/start/").status_code == 409


def test_login_without_employee(admin, api, on):
    w = _worker(admin, api, employee=False)
    kes = _op(_naryad(_project(admin)["id"]))
    r = w.post(f"{P}/operations/{kes.pk}/start/")
    assert r.status_code == 409 and "xodimga bog'lanmagan" in r.json()["error"]["message"]


# ------------------------------------------------------------------ board & rights


def test_board_queue_by_deadline(admin, api, on):
    w = _worker(admin, api)
    a = _project(admin, deadline="2026-12-20")
    b = _project(admin, deadline="2026-12-15")
    kes = Workstation.objects.get(name="Kesish").pk
    data = w.get(f"{P}/board/", {"workstation": kes}).json()
    assert [c["work_order"]["project"]["id"] for c in data["queue"]] == [b["id"], a["id"]]
    assert data["worker"]["name"] == "Usta Usta1"
    assert next(s for s in data["workstations"] if s["id"] == kes)["queue"] == 2
    card = data["queue"][0]
    assert card["prev"] is None and card["qty_left"] == 5 and "amount" not in card["work_order"]["project"]
    assert len(data["orders"]) == 2
    # the next stage sees the previous one's count; my running job comes first
    op = _op(_naryad(b["id"]))
    w.post(f"{P}/operations/{op.pk}/start/")
    w.post(f"{P}/operations/{op.pk}/pause/", {"qty_done": 3}, format="json")
    arm = Workstation.objects.get(name="Armirlash").pk
    data = w.get(f"{P}/board/", {"workstation": arm}).json()
    assert data["queue"][0]["prev"] == {"name": "Kesish", "qty_done": 3, "qty_planned": 5}
    nxt = data["queue"][0]["id"]
    w.post(f"{P}/operations/{nxt}/start/")
    data = w.get(f"{P}/board/", {"workstation": arm}).json()
    assert [c["id"] for c in data["mine"]] == [nxt] and data["mine"][0]["mine"] is not None
    assert data["queue"][0]["workers"][0]["name"] == "Usta Usta1"


def test_pressing_needs_update(admin, api, on):
    role = Role.objects.create(name="Kuzatuvchi")
    role.permissions.create(page_key="shop_floor", can_view=True)
    viewer = _worker(admin, api, "kuzat", role="Kuzatuvchi")
    kes = _op(_naryad(_project(admin)["id"]))
    assert viewer.get(f"{P}/board/").status_code == 200
    assert viewer.post(f"{P}/operations/{kes.pk}/start/").status_code == 403


def test_worker_cannot_open_naryad_or_edit_line(admin, api, on):
    w = _worker(admin, api)
    p = _project(admin)
    WorkOrder.objects.filter(project_id=p["id"]).update(status="cancelled")
    assert w.post(f"{P}/work-orders/", {"project_id": p["id"]}, format="json").status_code == 403
    ws = Workstation.objects.first()
    assert w.patch(f"{P}/workstations/{ws.pk}/", {"name": "X"}, format="json").status_code == 403
    assert admin.patch(f"{P}/workstations/{ws.pk}/", {"name": "Kesish 2"}, format="json").status_code == 200


# ------------------------------------------------------------------ add-shop-floor-timer-items-docs

K = f"{API}/konstruktor"
WINDOW = {
    "w": 1200,
    "h": 1400,
    "root": {
        "split": "v",
        "sizes": [600, 600],
        "cells": [{"fill": "glass"}, {"fill": "glass", "sash": {"type": "tilt_turn", "hinge": "left"}}],
    },
}


def _konstruktor_project(admin):
    """A Loyiha drawn in Konstruktor: "Oshxona" × 2 and "Balkon" × 1, moved to production."""
    c = admin.post(f"{API}/clients/", {"name": "Sardor Karimov"}, format="json").json()
    p = admin.post(f"{API}/projects/", {"name": "Uy", "client_id": c["id"]}, format="json").json()
    rows = admin.get(f"{K}/systems/").json()["items"]
    sid = next(s for s in rows if s["name"] == "Rombo Termo 65")["id"]
    for name, count in (("Oshxona", 2), ("Balkon", 1)):
        r = admin.post(
            f"{K}/constructions/",
            {"project_id": p["id"], "system_id": sid, "design": WINDOW, "count": count, "name": name},
            format="json",
        )
        assert r.status_code == 201, r.content
    for s in ("confirmed", "production"):
        assert (
            admin.post(f"{API}/projects/{p['id']}/status/", {"status": s}, format="json").status_code == 200
        )
    return p


def _card(w, op):
    board = w.get(f"{P}/board/", {"workstation": op.workstation_id}).json()
    return next(c for c in board["mine"] + board["queue"] if c["id"] == op.pk)


def test_items_from_item_lines(admin, api, on):
    p = _project(admin)
    wo = _naryad(p["id"])
    assert [(i.no, i.label, i.qty) for i in wo.items.all()] == [(1, "Termo 12.5 m²", 4), (2, "PVX 2 m²", 1)]
    assert wo.qty == 5
    w = _worker(admin, api)
    items = _card(w, _op(wo))["items"]
    assert [(i["no"], i["qty"], i["qty_left"], i["has_drawing"]) for i in items] == [
        (1, 4, 4, False),
        (2, 1, 1, False),
    ]


def test_items_from_konstruktor(admin, api, on):
    p = _konstruktor_project(admin)
    wo = _naryad(p["id"])
    assert [
        (i.no, i.label.split(" · ")[0], i.qty, i.construction_id is not None) for i in wo.items.all()
    ] == [
        (1, "Oshxona", 2, True),
        (2, "Balkon", 1, True),
    ]
    assert wo.qty == 3 and wo.items.first().size_label.startswith("1200 × 1400")


def test_per_item_pause_and_over(admin, api, on):
    p = _project(admin)
    wo = _naryad(p["id"])
    op = _op(wo)
    one, two = wo.items.order_by("no")
    w = _worker(admin, api)
    assert w.post(f"{P}/operations/{op.pk}/start/").status_code == 200
    r = w.post(f"{P}/operations/{op.pk}/pause/", {"items": [{"item": two.pk, "qty_done": 2}]}, format="json")
    assert r.status_code == 400 and "2-buyum" in r.json()["error"]["message"]
    r = w.post(
        f"{P}/operations/{op.pk}/pause/",
        {"reason": "material", "items": [{"item": two.pk, "qty_done": 1}, {"item": one.pk, "qty_scrap": 1}]},
        format="json",
    )
    assert r.status_code == 200, r.content
    assert (r.json()["qty_done"], r.json()["qty_scrap"], r.json()["qty_left"]) == (1, 1, 3)
    items = {i["no"]: i for i in _card(w, op)["items"]}
    assert (items[1]["qty_left"], items[1]["qty_scrap"], items[2]["qty_left"]) == (3, 1, 0)
    log = TimeLog.objects.get(operation=op)
    assert {(x["no"], x["qty_done"], x["qty_scrap"]) for x in log.items} == {(2, 1, 0), (1, 0, 1)}
    # an item of another naryad is refused
    other = _naryad(_project(admin)["id"]).items.first()
    assert w.post(f"{P}/operations/{op.pk}/start/").status_code == 200
    r = w.post(
        f"{P}/operations/{op.pk}/finish/", {"items": [{"item": other.pk, "qty_done": 1}]}, format="json"
    )
    assert r.status_code == 400


def test_totals_fill_items_in_order(admin, api, on):
    p = _project(admin)
    wo = _naryad(p["id"])
    op = _op(wo)
    w = _worker(admin, api)
    w.post(f"{P}/operations/{op.pk}/start/")
    assert (
        w.post(f"{P}/operations/{op.pk}/pause/", {"qty_done": 3, "qty_scrap": 1}, format="json").status_code
        == 200
    )
    items = {i["no"]: (i["qty_done"], i["qty_scrap"]) for i in _card(w, op)["items"]}
    assert items == {1: (3, 1), 2: (0, 0)}
    w.post(f"{P}/operations/{op.pk}/start/")
    r = w.post(f"{P}/operations/{op.pk}/finish/", {"qty_done": 1}, format="json")  # one tap: the rest
    assert r.status_code == 200 and r.json()["status"] == "done"
    assert all(oi.qty_left == 0 for oi in op.item_counts.select_related("item"))


def test_timer_counts_closed_logs_per_worker(admin, api, on):
    from datetime import timedelta

    p = _project(admin)
    op = _op(_naryad(p["id"]))
    a = _worker(admin, api, "usta1")
    b = _worker(admin, api.__class__(), "usta2")
    assert a.post(f"{P}/operations/{op.pk}/start/").status_code == 200
    assert b.post(f"{P}/operations/{op.pk}/start/").status_code == 200
    TimeLog.objects.filter(operation=op).update(started_at=op.logs.first().started_at - timedelta(minutes=10))
    card = _card(a, op)
    assert card["seconds_spent"] == 0 and len(card["workers"]) == 2 and card["mine"]
    assert a.post(f"{P}/operations/{op.pk}/pause/", {}, format="json").status_code == 200
    op.refresh_from_db()
    assert 600 <= op.seconds_spent < 660
    # b's finish closes b's own log: two workers × 10 minutes
    assert b.post(f"{P}/operations/{op.pk}/finish/", {"qty_done": 5}, format="json").status_code == 200
    op.refresh_from_db()
    assert 1200 <= op.seconds_spent < 1320
    assert "now" in a.get(f"{P}/board/").json()


def test_overview_shows_time_and_running(admin, api, on):
    p = _project(admin)
    op = _op(_naryad(p["id"]))
    w = _worker(admin, api)
    w.post(f"{P}/operations/{op.pk}/start/")
    row = next(o for o in admin.get(f"{P}/board/").json()["orders"] if o["project"]["id"] == p["id"])
    cell = row["operations"][0]
    assert cell["seconds_spent"] == 0 and len(cell["running_since"]) == 1


def test_docs_for_a_worker_without_project_rights(admin, api, on):
    from django.core.files.uploadedfile import SimpleUploadedFile

    p = _konstruktor_project(admin)
    up = SimpleUploadedFile("chizma.pdf", b"%PDF-1.4 test", content_type="application/pdf")
    assert admin.post(f"{API}/projects/{p['id']}/files/", {"file": up}, format="multipart").status_code == 201
    wo = _naryad(p["id"])
    w = _worker(admin, api)
    assert w.get(f"{API}/projects/{p['id']}/").status_code == 403  # no Loyiha right…
    d = w.get(f"{P}/work-orders/{wo.pk}/docs/")  # …but the card's documents open
    assert d.status_code == 200, d.content
    d = d.json()
    assert [i["no"] for i in d["items"]] == [1, 2]
    c = d["items"][0]["construction"]
    assert c["design"]["w"] == 1200 and c["widths"]["frame"] > 0 and c["result"]["glass"]
    assert "price" not in str(d) and "sum" not in str(d).replace("'summary'", "")
    f = d["files"][0]
    r = w.get(f"{P}/work-orders/{wo.pk}/files/{f['id']}/")
    assert r.status_code == 200 and b"".join(r.streaming_content).startswith(b"%PDF")
    r = w.get(f"{P}/work-orders/{wo.pk}/drawing/", {"item": d["items"][1]["id"]})
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf" and r.content.startswith(b"%PDF")
    # a file of another Loyiha is not reachable through this naryad
    other = _konstruktor_project(admin)
    up = SimpleUploadedFile("boshqa.pdf", b"%PDF-1.4 x", content_type="application/pdf")
    fid = admin.post(f"{API}/projects/{other['id']}/files/", {"file": up}, format="multipart").json()["id"]
    assert w.get(f"{P}/work-orders/{wo.pk}/files/{fid}/").status_code == 404


def test_drawing_of_an_item_without_construction(admin, api, on):
    p = _project(admin)
    wo = _naryad(p["id"])
    w = _worker(admin, api)
    assert w.get(f"{P}/work-orders/{wo.pk}/drawing/", {"item": wo.items.first().pk}).status_code == 404
    assert w.get(f"{P}/work-orders/{wo.pk}/docs/").json()["items"][0]["construction"] is None


def test_station_instructions_master_only(admin, api, on):
    from django.core.files.uploadedfile import SimpleUploadedFile

    kes = Workstation.objects.get(name="Kesish")
    w = _worker(admin, api)
    up = SimpleUploadedFile("kesish.pdf", b"%PDF-1.4 k", content_type="application/pdf")
    assert w.post(f"{P}/workstations/{kes.pk}/files/", {"file": up}, format="multipart").status_code == 403
    assert w.patch(f"{P}/workstations/{kes.pk}/", {"instructions": "x"}, format="json").status_code == 403
    r = admin.patch(
        f"{P}/workstations/{kes.pk}/", {"instructions": "Arra: 5 mm.\nBurchak 45°"}, format="json"
    )
    assert r.status_code == 200
    up = SimpleUploadedFile("kesish.pdf", b"%PDF-1.4 k", content_type="application/pdf")
    r = admin.post(f"{P}/workstations/{kes.pk}/files/", {"file": up}, format="multipart")
    assert r.status_code == 201, r.content
    fid = r.json()["id"]
    bad = SimpleUploadedFile("x.exe", b"MZ", content_type="application/octet-stream")
    assert (
        admin.post(f"{P}/workstations/{kes.pk}/files/", {"file": bad}, format="multipart").status_code == 400
    )
    st = next(s for s in w.get(f"{P}/board/").json()["workstations"] if s["id"] == kes.pk)
    assert st["instructions"].startswith("Arra") and [f["name"] for f in st["files"]] == ["kesish.pdf"]
    r = w.get(f"{P}/workstations/{kes.pk}/files/{fid}/")
    assert r.status_code == 200 and b"".join(r.streaming_content) == b"%PDF-1.4 k"
    assert w.delete(f"{P}/workstations/{kes.pk}/files/{fid}/").status_code == 403
    assert admin.delete(f"{P}/workstations/{kes.pk}/files/{fid}/").status_code == 204


def test_backfill_migration_gives_old_naryads_items_and_time(admin, on):
    """Migration 0004 on a naryad opened before items existed."""
    from datetime import timedelta
    from importlib import import_module

    from django.apps import apps as django_apps

    from apps.production.models import OperationItem, WorkOrderItem

    p = _project(admin)
    wo = _naryad(p["id"])
    op = _op(wo)
    OperationItem.objects.filter(operation__work_order=wo).delete()
    WorkOrderItem.objects.filter(work_order=wo).delete()
    op.qty_done, op.qty_scrap = 4, 1
    op.save()
    emp = admin.post(f"{API}/employees/", {"last_name": "A", "first_name": "B"}, format="json").json()
    now = op.work_order.created_at
    TimeLog.objects.create(
        operation=op, employee_id=emp["id"], started_at=now, ended_at=now + timedelta(minutes=5)
    )
    import_module("apps.production.migrations.0004_backfill_items_and_time").forwards(django_apps, None)
    assert [(i.no, i.qty) for i in wo.items.all()] == [(1, 4), (2, 1)]
    got = {oi.item.no: (oi.qty_done, oi.qty_scrap) for oi in op.item_counts.select_related("item")}
    assert got == {1: (4, 0), 2: (0, 1)}
    op.refresh_from_db()
    assert op.seconds_spent == 300
