from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.chatter.services import event
from apps.core.exceptions import Conflict, ValidationFailed
from apps.pricing import sheet
from apps.pricing.models import Currency, PriceList, PriceListItem


def _save(pl: PriceList) -> None:
    try:
        with transaction.atomic():
            pl.save()
    except IntegrityError as e:
        raise Conflict("Bunday nomli narx ro'yxati bor", field="name") from e


def _sync_items(pl: PriceList, items: list[dict], *, actor) -> None:
    """Upsert by id: rows with an id are updated, new rows created, missing rows deleted.
    Calculation lines keep their own copy of name/unit/price, so this never re-prices an existing order."""
    keep, changed = [], 0
    for i, row in enumerate(items):
        row = {**row, "sort_order": (i + 1) * 10}
        item_id = row.pop("id", None)
        obj = pl.items.filter(pk=item_id).first() if item_id else None
        if obj:
            if any(getattr(obj, k) != v for k, v in row.items()):
                for k, v in row.items():
                    setattr(obj, k, v)
                obj.save()
                changed += 1
        else:
            obj = PriceListItem.objects.create(price_list=pl, **row)
            changed += 1
        keep.append(obj.pk)
    removed = pl.items.exclude(pk__in=keep)
    n_removed = removed.count()
    removed.delete()
    if changed or n_removed:
        event(pl, f"Narxlar yangilandi: {changed} qator o'zgardi" + (f", {n_removed} ta o'chirildi" if n_removed else ""),
              actor=actor)


@transaction.atomic
def pricelist_create(*, actor, items: list[dict] | None = None, **fields) -> PriceList:
    pl = PriceList(**fields)
    pl.stamp(actor, created=True)
    _save(pl)
    PriceListItem.objects.bulk_create(
        PriceListItem(price_list=pl, sort_order=(i + 1) * 10, **{k: v for k, v in row.items() if k != "id"})
        for i, row in enumerate(items or []))
    return pl


@transaction.atomic
def pricelist_update(pl: PriceList, *, actor, items: list[dict] | None = None, **fields) -> PriceList:
    for k, v in fields.items():
        setattr(pl, k, v)
    pl.stamp(actor)
    _save(pl)
    if items is not None:
        _sync_items(pl, items, actor=actor)
    return pl


def pricelist_delete(pl: PriceList, *, actor) -> None:
    pl.delete()  # calculations keep their own copies; their link is SET_NULL


# ------------------------------------------------------------------ the workshop's workbook (add-quote-sheet-lines C2)


def sheet_read(upload) -> list[dict]:
    """What the workbook holds: nothing is saved. `exists`: a list of that name is already here."""
    blocks = sheet.read(upload)
    names = sheet.suggested_names(blocks)
    have = {n.lower() for n in PriceList.objects.values_list("name", flat=True)}
    return [{"key": b.key, "sheet": b.sheet, "title": b.title, "name": name, "exists": name.lower() in have,
             "date": b.date.isoformat() if b.date else None, "currency": b.currency,
             "bar_length_m": str(b.bar_length_m) if b.bar_length_m is not None else None, "is_system": b.is_system,
             "lines": [{"name": ln.name, "unit": ln.unit, "price": str(ln.price), "problem": ln.problem}
                       for ln in b.lines]}
            for b, name in zip(blocks, names, strict=True)]


@transaction.atomic
def sheet_load(upload, *, actor, picks: list[dict]) -> list[PriceList]:
    """Create a price list per picked block: [{key, name, currency?}]. Each is inactive and "Sex tasdiqlamagan";
    a line without a price, or priced in the other currency by the look of it, is inactive too."""
    if not picks:
        raise ValidationFailed("Yuklash uchun jadval tanlang", field="picks")
    blocks = {b.key: b for b in sheet.read(upload)}
    out, seen = [], set()
    for i, pick in enumerate(picks):
        block = blocks.get(pick["key"])
        if block is None:
            raise ValidationFailed("Faylda bunday jadval yo'q — faylni qayta tanlang", field=f"picks.{i}.key")
        if pick["key"] in seen:
            raise ValidationFailed(f"«{pick['name']}» ikki marta tanlangan", field=f"picks.{i}.key")
        seen.add(pick["key"])
        name = pick["name"].strip()
        if PriceList.objects.filter(name__iexact=name).exists():
            raise Conflict(f"«{name}» nomli narx ro'yxati bor — boshqa nom yozing", field=f"picks.{i}.name")
        currency = pick.get("currency") or block.currency
        lines = sheet.with_currency(block, currency)
        dated = f", {block.date:%d.%m.%Y}" if block.date else ""
        notes = [f"Jadvaldan yuklangan {timezone.localdate():%d.%m.%Y}: {upload.name} — «{block.sheet}»{dated}."]
        if odd := [ln for ln in lines if ln.problem]:
            notes.append(f"Nofaol qatorlar ({len(odd)}), tekshiring: "
                         + "; ".join(f"{ln.name} — {ln.problem}" for ln in odd) + ".")
        pl = pricelist_create(actor=actor, name=name, currency=Currency(currency).value, bar_length_m=block.bar_length_m,
                              is_active=False, needs_check=True, notes="\n".join(notes),
                              items=[{"name": ln.name, "unit": ln.unit, "price": ln.price, "is_active": not ln.problem}
                                     for ln in lines])
        event(pl, f"Jadvaldan yuklandi: {len(lines)} qator, {len(odd)} tasi nofaol", actor=actor)
        out.append(pl)
    return out
