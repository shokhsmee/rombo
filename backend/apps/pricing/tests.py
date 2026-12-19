"""add-quote-sheet-lines C2: price lists from the workshop's workbook. testdata/sheet.xls is made up (two blocks side
by side on one tab, the second without a "Наименование" header; two below each other on the other)."""

import io
import json
from decimal import Decimal
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.pricing.models import PriceList
from apps.pricing.names import match_line, name_key, sill_key, similar_line, unit_kind
from conftest import API, login

XLS = (Path(__file__).parent / "testdata" / "sheet.xls").read_bytes()


def _file(data=XLS, name="narx.xls"):
    return SimpleUploadedFile(name, data)


def _read(client, **kw):
    return client.post(f"{API}/pricing/sheet/read/", {"file": _file(**kw)}, format="multipart")


def _load(client, picks, **kw):
    return client.post(f"{API}/pricing/sheet/load/", {"file": _file(**kw), "picks": json.dumps(picks)}, format="multipart")


def test_reads_every_block_and_saves_nothing(admin):
    before = PriceList.objects.count()
    r = _read(admin)
    assert r.status_code == 200, r.content
    blocks = r.json()["blocks"]
    assert PriceList.objects.count() == before
    assert [(b["sheet"], b["title"], len(b["lines"])) for b in blocks] == [
        ("PVX 60", "Plast 60 Белый 6м", 14), ("PVX 60", "Plast 60 LAM - 6,5м", 5),
        ("Шотланка", "Шотланка", 2), ("Шотланка", "Plast 60 Белый 6м", 2)]
    white, lam, grid, old = blocks
    assert (white["currency"], white["date"], white["bar_length_m"], white["is_system"]) == ("USD", "2026-01-17", "6", True)
    assert (lam["currency"], lam["date"], lam["bar_length_m"]) == ("UZS", "2023-11-13", "6.5")
    assert grid["is_system"] is False and grid["date"] is None
    # the same title twice: the older one carries its date
    assert white["name"] == "Plast 60 Белый 6м" and old["name"] == "Plast 60 Белый 6м (01.02.2024)"
    lines = {(ln["name"], ln["unit"]): ln for ln in white["lines"]}
    assert lines[("Соединитель импост", "шт")]["price"] == "0.50"  # "0,5" typed as text
    assert "so'mda" in lines[("арка", "м")]["problem"] and lines[("Зацеп", "шт")]["problem"] == "narxi yo'q"
    assert next(ln for ln in lam["lines"] if ln["name"] == "Подокон 25")["problem"].startswith("narxi dollarda")


def test_load_is_inactive_and_unconfirmed(admin):
    white = _read(admin).json()["blocks"][0]
    r = _load(admin, [{"key": white["key"], "name": "Plast 60 oq"}])
    assert r.status_code == 201, r.content
    row = r.json()["created"][0]
    assert row["is_active"] is False and row["needs_check"] is True and row["items_count"] == 14
    pl = admin.get(f"{API}/pricing/{row['id']}/").json()
    off = {i["name"] for i in pl["items"] if not i["is_active"]}
    assert off == {"арка", "Зацеп"}  # never enter a hisob-kitob
    assert "narx.xls" in pl["notes"] and "арка" in pl["notes"] and pl["bar_length_m"] == "6.00"
    assert _read(admin).json()["blocks"][0]["exists"] is False
    # a name already here is refused and nothing of the batch is saved
    n = PriceList.objects.count()
    r = _load(admin, [{"key": _read(admin).json()["blocks"][1]["key"], "name": "Plast 60 LAM"},
                      {"key": white["key"], "name": "plast 60 OQ"}])
    assert r.status_code == 409 and r.json()["error"]["field"] == "picks.1.name"
    assert PriceList.objects.count() == n


def test_currency_chosen_by_hand_rechecks_the_prices(admin):
    white = _read(admin).json()["blocks"][0]
    r = _load(admin, [{"key": white["key"], "name": "Plast 60 so'm", "currency": "UZS"}])
    pl = admin.get(f"{API}/pricing/{r.json()['created'][0]['id']}/").json()
    active = {i["name"] for i in pl["items"] if i["is_active"]}
    assert pl["currency"] == "UZS" and active == {"арка"}  # 50 000 is the only so'm price in that block


@pytest.mark.parametrize(("data", "name"), [(b"not a workbook", "a.xls"), (b"", "a.xlsx"), (XLS[:900], "a.xls")])
def test_a_broken_file_is_a_400(admin, data, name):
    r = _read(admin, data=data or b" ", name=name)
    assert r.status_code == 400 and r.json()["error"]["field"] == "file"


def test_xlsx_and_a_file_without_prices(admin):
    from openpyxl import Workbook

    def book(rows):
        wb = Workbook()
        for row in rows:
            wb.active.append(row)
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()

    ok = book([[None, "Termo X 6,5 м"], ["№", "Наименование", "Ед. изм", "Кол-во", "Цена"], [1, "L-ка", "шт", 0, 51.4],
               [2, "Z-ка", "шт", 0, 55]])
    b = _read(admin, data=ok, name="n.xlsx").json()["blocks"]
    assert len(b) == 1 and b[0]["title"] == "Termo X 6,5 м" and b[0]["bar_length_m"] == "6.5"
    r = _read(admin, data=book([["salom", "dunyo"]]), name="n.xlsx")
    assert r.status_code == 400 and r.json()["error"]["field"] == "file"
    assert admin.post(f"{API}/pricing/sheet/read/", {}, format="multipart").status_code == 400


def test_bad_picks(admin):
    for picks in ([], [{"key": "0:1:1", "name": "Nomi"}], [{"name": "Nomi"}], {"key": 1}, "x"):
        r = _load(admin, picks)
        assert r.status_code == 400, (picks, r.content)


def test_needs_the_pricing_page(api, admin):
    role = admin.get(f"{API}/access/roles/", {"q": "Savdo menejeri"}).json()["items"][0]
    admin.post(f"{API}/users/", {"username": "sotuvchi", "first_name": "S", "password": "password123",
                                 "role_ids": [role["id"]]}, format="json")
    sales = login(api, "sotuvchi", "password123")
    assert _read(sales).status_code == 403 and _load(sales, []).status_code == 403


def test_cells_that_are_not_prices():
    """An .xls error cell reads as a small number and "1,200" may be 1.2 or 1200: neither becomes a live price."""
    from apps.pricing.sheet import _line

    assert _line("Z-ка", "шт", "1,200", "USD").problem.startswith("narxi noaniq")
    assert (_line("Z-ка", "шт", "0,500", "USD").price, _line("Z-ка", "шт", "0,500", "USD").problem) == (Decimal("0.50"), "")
    assert _line("Z-ка", "шт", "12,5", "USD").problem == ""


def test_xls_error_cells(admin, monkeypatch):
    import xlrd

    real = xlrd.sheet.Sheet.cell_type
    monkeypatch.setattr(xlrd.sheet.Sheet, "cell_type", lambda s, r, c: xlrd.XL_CELL_ERROR
                        if s.cell_value(r, c) == 12.5 else real(s, r, c))
    line = next(ln for ln in _read(admin).json()["blocks"][0]["lines"] if ln["name"] == "Z-ка")
    assert line["price"] == "0.00" and line["problem"] == "narxi yo'q"


def test_a_zip_bomb_is_refused_before_unpacking(admin):
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/worksheets/sheet1.xml", b" " * (51 * 1024 * 1024))
    r = _read(admin, data=buf.getvalue(), name="b.xlsx")
    assert r.status_code == 400 and "juda katta" in r.json()["error"]["message"]


class _Line:
    def __init__(self, name, unit):
        self.name, self.unit = name, unit


def test_names_typed_differently():
    assert name_key("Балкон T") == name_key("балкон Т")  # Latin and Cyrillic T
    assert name_key("Стекло пакет пепель") == name_key("Стеклопакет пепел")
    assert sill_key("под оконник 35") == sill_key("Подокон 35") == ("35", False) != sill_key("Подокон 35 овал")
    assert [unit_kind(u) for u in ("м кв", "м2", "м", "п.м", "шт", "кг")] == ["m2", "m2", "m", "m", "pcs", "pcs"]
    lines = [_Line("под оконник 35", "шт"), _Line("под оконник 35", "м"), _Line("T-ка эконом", "шт"), _Line("T-ка", "шт"),
             _Line("Петля дверная", "шт"), _Line("Металл балкон", "шт")]
    assert match_line(_Line("Подокон 35", "м"), lines) is lines[1]
    assert match_line(_Line("Подокон 40", "м"), lines) is None
    sills = [_Line("Подокон 35 LAM", "м"), _Line("Подокон 35", "м")]
    assert match_line(_Line("под оконник 35", "м"), sills) is sills[1]
    assert match_line(_Line("Подокон 35 LAM", "м"), sills) is sills[0]
    assert similar_line(_Line("T-ка импост", "шт"), lines) is lines[3]  # the plain one, not «эконом»
    assert similar_line(_Line("Петля дверная 3ска", "шт"), lines) is lines[4]
    assert similar_line(_Line("Металл", "шт"), lines) is None  # «Металл балкон» is another steel
