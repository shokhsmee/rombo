"""Variants of a Loyiha: the same drawings in other profile systems, priced side by side, and choosing one
(add-quote-sheet-lines C1). Writes and rules, like services.py; split out because that file is long."""

import copy
from decimal import Decimal

from django.db import transaction

from apps.chatter.services import event
from apps.core.exceptions import Conflict, DomainError, NotFound, ValidationFailed
from apps.konstruktor import services
from apps.konstruktor.models import Construction, ProfileSystem, ProjectVariant, ProjectVariantLine
from apps.pricing.names import match_line, sill_extra
from apps.projects import services as project_services
from apps.projects.models import Project, ProjectStatus

MAX_VARIANTS = 4
ZERO = Decimal("0")


# ------------------------------------------------------------------ a drawing in another system


def _leaves(cell: dict):
    if cell.get("split"):
        for c in cell.get("cells") or []:
            yield from _leaves(c)
    else:
        yield cell


def _shape(design: dict) -> dict:
    """The design without its price-list lines: equal shapes are the same drawing."""
    d = copy.deepcopy(design)
    d.pop("sill", None)
    for leaf in _leaves(d.get("root") or {}):
        leaf.pop("glass", None)
    return d


class Lists:
    """Lines of the price lists, read once for all constructions and variants of one request."""

    def __init__(self):
        self._active: dict[int, list] = {}
        self._by_id: dict[int, object] = {}

    def active(self, price_list_id: int) -> list:
        if price_list_id not in self._active:
            rows = list(services.PriceListItem.objects.filter(price_list_id=price_list_id, is_active=True))
            self._active[price_list_id] = rows
        return self._active[price_list_id]

    def get(self, item_id: int | None):
        if item_id is None:
            return None
        if item_id not in self._by_id:
            self._by_id[item_id] = services.PriceListItem.objects.filter(pk=item_id).first()
        return self._by_id[item_id]


def translate(design: dict, source: ProfileSystem, target: ProfileSystem, lists: Lists) -> tuple[dict, list[str]]:
    """The design with its glass and sill taken from the target's price list by name, and what had to change."""
    same = source.price_list_id == target.price_list_id
    if same and source.default_glass_id == target.default_glass_id:
        return design, []
    d, notes = copy.deepcopy(design), []
    lines = lists.active(target.price_list_id)
    own = lists.get(target.default_glass_id)
    for leaf in _leaves(d.get("root") or {}):
        if leaf.get("fill", "glass") != "glass":
            continue
        # a cell without its own glass has the system's: compare the same glass, not two different defaults
        old = lists.get(leaf.get("glass") or source.default_glass_id)
        if old is None:
            if leaf.get("glass"):
                notes.append("Tanlangan oyna ro'yxatdan o'chirilgan → " + (f"«{own.name}»" if own else "tanlanmagan"))
            leaf["glass"] = None
            continue
        new = old if same else match_line(old, lines)
        leaf["glass"] = new.pk if new is not None and new.pk != target.default_glass_id else None
        if new is None:
            notes.append(f"Oyna «{old.name}» yo'q → " + (f"«{own.name}»" if own else "tanlanmagan"))
    sill = d.get("sill")
    if sill and not same:
        old = lists.get(sill.get("item"))
        new = match_line(old, lines, any_unit=True) if old else None
        if new is not None:
            sill["item"] = new.pk
            if sill_extra(new.name) != sill_extra(old.name):
                notes.append(f"Podokonnik «{old.name}» → «{new.name}»")
        else:
            d.pop("sill")
            notes.append(f"Podokonnik «{old.name if old else '?'}» yo'q — qo'shilmadi")
    return d, list(dict.fromkeys(notes))


def _known(design: dict, system: ProfileSystem, lists: Lists) -> bool:
    """Every price-list line the design names is still on the system's list."""
    ids = [leaf["glass"] for leaf in _leaves(design.get("root") or {}) if leaf.get("glass")]
    if design.get("sill"):
        ids.append(design["sill"].get("item"))
    return all((it := lists.get(i)) is not None and it.price_list_id == system.price_list_id for i in ids)


def _as_drawn(c: Construction, line: ProjectVariantLine | None, lists: Lists) -> tuple[ProfileSystem, dict | None, list[str]]:
    """(system, design, notes) of a construction in a variant; design None = its own system, as it is stored."""
    if line is None or line.system_id == c.system_id:
        return c.system, None, []
    design, notes = translate(c.design, c.system, line.system, lists)
    kept = line.design
    if kept and _known(kept, line.system, lists):
        if _shape(kept) == _shape(c.design):
            # what the translation had to drop is worth saying only while the kept drawing lacks it too
            return line.system, kept, notes if kept == design else []
        if kept.get("sill") and not c.design.get("sill"):
            design = {**design, "sill": kept["sill"]}  # resized meanwhile; the other list just had no such sill
    return line.system, design, notes


# ------------------------------------------------------------------ reading: the comparison


def _constructions(project) -> list[Construction]:
    return list(project.constructions.filter(deleted_at__isnull=True)
                .select_related("system__price_list", "system__default_glass").prefetch_related("system__items"))


def _variants(project):
    return project.variants.prefetch_related("lines__system__price_list", "lines__system__items")


def _typed_lines(project) -> list[tuple]:
    """[(price item id, currency, quantity, sum)] of the hisob-kitob lines a refill leaves alone: typed by hand, or on a calc
    whose price list was deleted. They are in the Loyiha's amount whatever variant is chosen."""
    return [(ln.item_id, calc.currency, ln.qty, ln.line_sum) for calc in project.calcs.prefetch_related("lines")
            for ln in calc.lines.all() if ln.qty and (ln.source == "manual" or calc.price_list_id is None)]


def _row(project, rows: list[tuple], stock: dict, typed: list[tuple]) -> dict:
    """One column of the comparison. rows = [(construction, system, design, notes)]; design None = as stored. Its
    total is what the Loyiha's amount becomes when the column is chosen: the drawings and the hand-typed lines."""
    entries, errors, notes, items, missing = [], [], [], [], []
    for c, system, design, why in rows:
        items.append({"construction_id": c.pk, "code": c.code, "name": c.name, "count": c.count,
                      "system_id": system.pk, "system": system.name})
        notes += [f"{c.code}: {n}" for n in why]
        if design is not None and system.deleted_at:
            errors.append({"construction_id": c.pk, "code": c.code, "text": f"«{system.name}» tizimi o'chirilgan"})
            continue
        try:
            result = c.result if design is None else services.evaluate(system, design)
        except DomainError as e:
            errors.append({"construction_id": c.pk, "code": c.code, "text": e.message})
            continue
        entries.append((system, result, c.count, c.code))
        if design is not None:
            missing += services.unmapped_there(result, c.system, system, c.count)
    systems = {s.pk: s for _, s, _, _ in rows}
    out = {"items": items, "systems": [s.name for s in systems.values()], "notes": notes, "errors": errors,
           "needs_check": [s.name for s in systems.values() if s.needs_check or s.price_list.needs_check],
           "total": None, "per_m2": None, "totals": {}, "area_m2": None, "lines": [], "unmapped": [],
           "typed": {}}
    if errors or not entries:
        return out
    try:
        priced = services.price_lines(entries, stock=stock)
    except DomainError as e:  # the pooled cutting plan
        return {**out, "errors": [{"construction_id": None, "code": "", "text": e.message}]}
    if free := [ln["name"] for ln in priced["lines"] if not Decimal(ln["price"])]:
        notes.append("Narxi 0: " + ", ".join(free))
    totals, hand = {k: Decimal(v) for k, v in priced["totals"].items()}, {}
    drawn = {ln["item_id"]: (Decimal(ln["qty"]), Decimal(ln["sum"])) for ln in priced["lines"]}
    for item_id, currency, qty, amount in typed:
        dq, ds = drawn.get(item_id, (None, ZERO))
        if dq == qty:
            continue  # calc_fill takes such a line for the drawing's own
        # a typed quantity stands instead of the drawing's, so only the difference comes on top
        hand[currency] = hand.get(currency, ZERO) + amount - ds
    for currency, amount in hand.items():
        totals[currency] = totals.get(currency, ZERO) + amount
    unmapped = {m["label"]: m for m in missing}  # one row per role; the same role of two constructions adds up
    for label, m in unmapped.items():
        unmapped[label] = {**m, "qty": str(sum(Decimal(x["qty"]) for x in missing if x["label"] == label))}
    total = project_services.in_project_currency(project, totals)
    area = Decimal(priced["area_m2"])
    per = (total / area).quantize(Decimal("1") if project.currency == "UZS" else Decimal("0.01")) if total and area else None
    return {**out, "total": str(total) if total is not None else None, "per_m2": str(per) if per is not None else None,
            "totals": {k: str(v) for k, v in totals.items()}, "typed": {k: str(v) for k, v in hand.items() if v},
            "area_m2": priced["area_m2"], "lines": priced["lines"], "unmapped": [*priced["unmapped"], *unmapped.values()]}


def _blocked(constructions: list, by_c: dict) -> list[str]:
    """Names of the systems that were switched off since the variant was made. One the drawing was in before may
    always be taken back."""
    return sorted({ln.system.name for c in constructions if (ln := by_c.get(c.pk)) and ln.system_id != c.system_id
                   and ln.design is None and not ln.system.is_active})


def comparison(project) -> dict:
    """"Hozirgi" and every variant, priced now, in the Loyiha's currency."""
    constructions = _constructions(project)
    stock, lists, typed = services.reserved_stock(project), Lists(), _typed_lines(project)
    current = {"id": None, "name": "Hozirgi", **_row(project, [(c, c.system, None, []) for c in constructions], stock, typed)}
    out = []
    for v in _variants(project):
        by_c = {ln.construction_id: ln for ln in v.lines.all()}
        row = _row(project, [(c, *_as_drawn(c, by_c.get(c.pk), lists)) for c in constructions], stock, typed)
        row["notes"] += [f"«{n}» tizimi nofaol — tanlab bo'lmaydi" for n in _blocked(constructions, by_c)]
        diff = (Decimal(row["total"]) - Decimal(current["total"])
                if row["total"] is not None and current["total"] is not None else None)
        out.append({"id": v.pk, "name": v.name, "diff": str(diff) if diff is not None else None, **row})
    return {"currency": project.currency, "usd_rate": str(project.usd_rate) if project.usd_rate else None,
            "locked": project.status not in services.EDITABLE_STATUSES, "max": MAX_VARIANTS,
            "current": current, "variants": out}


# ------------------------------------------------------------------ writing


def _locked(project) -> Project:
    project = Project.objects.select_for_update().get(pk=project.pk)
    services._check_editable(project)
    return project


def _check_lines(project, rows: list[dict]) -> list[dict]:
    """rows = [{construction, system}]: the Loyiha's own constructions, each once, in active systems; a row that
    keeps the construction's system is dropped."""
    if not _constructions(project):
        raise ValidationFailed("Avval konstruksiya chizing — variant shulardan hisoblanadi", field="lines")
    out, seen = [], set()
    for i, r in enumerate(rows):
        c, system = r["construction"], r["system"]
        if c.project_id != project.pk or c.deleted_at:
            raise ValidationFailed("Konstruksiya bu loyihada yo'q", field=f"lines.{i}.construction")
        if c.pk in seen:
            raise ValidationFailed(f"{c.code} ikki marta yozilgan", field=f"lines.{i}.construction")
        seen.add(c.pk)
        if system.pk == c.system_id:
            continue
        if not system.is_active or system.deleted_at:
            raise ValidationFailed(f"«{system.name}» tizimi nofaol", field=f"lines.{i}.system")
        out.append(r)
    if not out:
        raise ValidationFailed("Kamida bitta konstruksiyaga boshqa tizim tanlang", field="lines")
    return out


def _default_name(rows: list[dict]) -> str:
    return " + ".join(dict.fromkeys(r["system"].name for r in rows))[:150]


def variant_of(project, variant_id: int) -> ProjectVariant:
    v = _variants(project).filter(pk=variant_id).first()
    if v is None:
        raise NotFound("Variant topilmadi")
    return v


def _set_lines(variant: ProjectVariant, rows: list[dict]) -> None:
    variant.lines.all().delete()
    ProjectVariantLine.objects.bulk_create(
        ProjectVariantLine(variant=variant, construction=r["construction"], system=r["system"], design=r.get("design"),
                           product_type=r.get("product_type"))
        for r in rows)


@transaction.atomic
def variant_create(project, *, actor, lines: list[dict], name: str = "") -> ProjectVariant:
    project = _locked(project)
    if project.variants.count() >= MAX_VARIANTS:
        raise Conflict(f"Ko'pi bilan {MAX_VARIANTS} ta variant — keraksizini o'chiring")
    rows = _check_lines(project, lines)
    v = ProjectVariant(project=project, name=name.strip() or _default_name(rows))
    v.stamp(actor, created=True)
    v.save()
    _set_lines(v, rows)
    event(project, f"Variant qo'shildi: {v.name}", actor=actor)
    return v


@transaction.atomic
def variant_update(project, variant_id: int, *, actor, lines: list[dict] | None = None, name: str | None = None) -> ProjectVariant:
    project = _locked(project)
    v = variant_of(project, variant_id)
    if lines is not None:
        rows = _check_lines(project, lines)
        kept = {(ln.construction_id, ln.system_id): {"design": ln.design, "product_type": ln.product_type}
                for ln in v.lines.all()}
        _set_lines(v, [{**r, **kept.get((r["construction"].pk, r["system"].pk), {})} for r in rows])
    if name is not None:
        v.name = name.strip() or v.name
    v.stamp(actor)
    v.save()
    return v


@transaction.atomic
def variant_delete(project, variant_id: int, *, actor) -> None:
    project = _locked(project)
    v = variant_of(project, variant_id)
    name = v.name
    v.delete()
    event(project, f"Variant o'chirildi: {name}", actor=actor)


def _release_offcuts(project, *, actor) -> list[str]:
    """Offcuts reserved for a profile that is no longer cut: kept reserved, production would mark them used."""
    cut = {int(k) for k in services.project_price_lines(project)["cut"]}
    gone = [o for o in services.Offcut.objects.filter(reserved_for=project, written_off_at__isnull=True)
            if o.item_id not in cut]
    for o in gone:
        services.offcut_release(project, o.pk, actor=actor)
    return [f"Qoldiqlar bo'shatildi: {', '.join(o.code for o in gone)}"] if gone else []


def _check_amount(project, calcs: list) -> list[str]:
    """The Loyiha's amount must be the chosen variant's: without a needed USD rate it would silently stay the old."""
    totals: dict[str, Decimal] = {}
    for calc in project.calcs.prefetch_related("lines"):
        totals[calc.currency] = totals.get(calc.currency, ZERO) + calc.total
    if project_services.in_project_currency(project, totals) is None:
        raise ValidationFailed("Avval loyihaga USD kursini yozing — summa boshqa valyutaga o'tadi", field="usd_rate")
    repriced = sum(c.repriced for c in calcs)
    return [f"Hisob-kitobda {repriced} ta narx bugungi ro'yxatdan yangilandi"] if repriced else []


@transaction.atomic
def variant_choose(project, variant_id: int, *, actor) -> dict:
    """The client took this one: its systems go on the constructions, the hisob-kitob (when there is one) is
    refilled, and the variant now holds what was there before, so it can be taken back."""
    project = _locked(project)
    v = variant_of(project, variant_id)
    by_c = {ln.construction_id: ln for ln in v.lines.all()}
    lists, before, notes, old_names = Lists(), [], [], []
    for c in _constructions(project):
        old_names.append(c.system.name)
        line = by_c.get(c.pk)
        if line is None or line.system_id == c.system_id:
            continue
        if line.system.deleted_at or (not line.system.is_active and line.design is None):
            raise Conflict(f"«{line.system.name}» tizimi nofaol — avval faol qiling")
        system, design, why = _as_drawn(c, line, lists)
        before.append({"construction": c, "system": c.system, "design": c.design, "product_type": c.product_type})
        notes += [f"{c.code}: {n}" for n in why]
        own_type = c.product_type_id == c.system.product_type_id
        c.system, c.design = system, design
        if line.design and line.product_type_id:
            c.product_type = line.product_type
        elif own_type and system.product_type_id:
            c.product_type = system.product_type
        try:
            services._apply(c)
        except ValidationFailed as e:
            raise ValidationFailed(f"{c.code}: {e.message}", field=e.field) from e
        c.stamp(actor)
        c.save()
    if not before:
        raise Conflict("Bu variant hozirgi holat bilan bir xil")
    for other in project.variants.exclude(pk=v.pk).prefetch_related("lines"):
        # where another variant said nothing, it meant the system the construction had until now
        have = {ln.construction_id for ln in other.lines.all()}
        ProjectVariantLine.objects.bulk_create(ProjectVariantLine(variant=other, **b) for b in before
                                               if b["construction"].pk not in have)
    chosen = v.name
    v.name = " + ".join(dict.fromkeys(old_names))[:150]
    v.stamp(actor)
    v.save()
    _set_lines(v, before)
    services.sync_items(project, actor=actor)
    notes += _release_offcuts(project, actor=actor)
    calcs = services.fill_calc(project, actor=actor, current_prices=True) if project.calcs.exists() else []
    if calcs:
        notes += _check_amount(project, calcs)
    if project.status == ProjectStatus.CONFIRMED:
        notes.append("Loyiha tasdiqlangan: Materiallar ro'yxati eski tizimniki — «Qayta hisoblash» ni bosing")
    event(project, f"Variant tanlandi: {chosen} (oldingi: {v.name})" + (". " + "; ".join(notes) if notes else ""), actor=actor)
    manual = sorted({c.title for c in project.calcs.exclude(pk__in=[c.pk for c in calcs])
                     if any(ln.qty for ln in c.lines.all())}) if calcs else []
    return {"variant": v, "notes": notes, "calcs": calcs, "other_calcs": manual}
