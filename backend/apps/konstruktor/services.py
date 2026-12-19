"""Writes and rules of the window constructor (add-window-constructor).

Chain: construction design → engine (pieces, glass, counts) → per price-list item quantity (bars after
cutting for profiles, m / m² / pcs × factor for the rest) → the Loyiha's hisob-kitob (projects.calc_fill).
"""

import math
from collections import Counter, defaultdict
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Case, CharField, Value, When
from django.utils import timezone

from apps.chatter.services import event
from apps.core.exceptions import Conflict, NotFound, ValidationFailed
from apps.core.models import assign_code
from apps.konstruktor import drawing, engine
from apps.konstruktor.models import (
    BAR_ROLES,
    LENGTH_ROLES,
    Construction,
    Offcut,
    OffcutStatus,
    ProfileSystem,
    ProfileSystemItem,
    ProjectVariantLine,
    Role,
    role_unit,
)
from apps.pricing.models import PriceListItem
from apps.pricing.names import is_metre, match_line, similar_line
from apps.projects import services as project_services
from apps.projects.models import EDITABLE_STATUSES, Project, ProjectStatus, round_sum

ZERO = Decimal("0")
PARAM_FIELDS = ("frame_width", "mullion_width", "sash_width", "weld_allowance", "mullion_allowance",
                "sash_overlap", "glass_deduction_fixed", "glass_deduction_sash", "bead_allowance",
                "slide_overlap", "shtulp_gap", "shtulp_deduction", "sash_min_width", "sash_max_width",
                "sash_min_height", "sash_max_height", "reinforcement_deduction", "sill_overhang")


# ------------------------------------------------------------------ profile systems


def params_of(system: ProfileSystem) -> engine.Params:
    roles = {it.role for it in system.items.all()}
    return engine.Params(**{f: float(getattr(system, f)) for f in PARAM_FIELDS},
                         reinforce=Role.REINFORCEMENT in roles, door_mullion=Role.DOOR_MULLION in roles)


def _check_items(system: ProfileSystem, items: list[dict]) -> None:
    seen, bar_roles = set(), set()
    for i, row in enumerate(items):
        it = row["price_list_item"]
        if it.price_list_id != system.price_list_id:
            raise ValidationFailed(f"«{it.name}» boshqa narx ro'yxatidan — «{system.price_list.name}» dan tanlang",
                                   field=f"items.{i}.price_list_item")
        key = (row["role"], it.pk)
        if key in seen:
            raise ValidationFailed(f"«{it.name}» shu vazifaga ikki marta bog'langan", field=f"items.{i}.role")
        seen.add(key)
        if row["role"] in BAR_ROLES:
            if row["role"] in bar_roles:
                raise ValidationFailed(f"«{Role(row['role']).label}» faqat bitta profilga bog'lanadi",
                                       field=f"items.{i}.role")
            bar_roles.add(row["role"])


def _check_glass(system: ProfileSystem) -> None:
    g = system.default_glass
    if g is not None and g.price_list_id != system.price_list_id:
        raise ValidationFailed("Asosiy oyna shu tizimning narx ro'yxatidan bo'lsin", field="default_glass")


def _check_limits(system: ProfileSystem) -> None:
    for side, what in (("width", "eni"), ("height", "bo'yi")):
        least, most = getattr(system, f"sash_min_{side}"), getattr(system, f"sash_max_{side}")
        if most and least > most:
            raise ValidationFailed(f"Tabaqa {what}: kamida {float(least):g}, ko'pi bilan {float(most):g} — teskari yozilgan",
                                   field=f"sash_max_{side}")


def _save_system(system: ProfileSystem) -> None:
    try:
        with transaction.atomic():
            system.save()
    except IntegrityError as e:
        raise Conflict("Bunday nomli profil tizimi bor", field="name") from e


def _sync_items(system: ProfileSystem, items: list[dict], *, actor) -> None:
    before = {(r.role, r.price_list_item_id, r.factor, r.round_up) for r in system.items.all()}
    system.items.all().delete()
    ProfileSystemItem.objects.bulk_create(
        ProfileSystemItem(system=system, sort_order=(i + 1) * 10, role=r["role"], price_list_item=r["price_list_item"],
                          factor=r.get("factor", Decimal("1")), round_up=r.get("round_up", False))
        for i, r in enumerate(items))
    after = {(r.role, r.price_list_item_id, r.factor, r.round_up) for r in system.items.all()}
    if before != after:
        event(system, f"Bog'lanishlar yangilandi: {len(after)} ta", actor=actor)


@transaction.atomic
def system_create(*, actor, items: list[dict] | None = None, **fields) -> ProfileSystem:
    system = ProfileSystem(**fields)
    _check_glass(system)
    _check_limits(system)
    system.stamp(actor, created=True)
    _save_system(system)
    if items:
        _check_items(system, items)
        _sync_items(system, items, actor=actor)
    return system


@transaction.atomic
def system_update(system: ProfileSystem, *, actor, items: list[dict] | None = None, **fields) -> ProfileSystem:
    for k, v in fields.items():
        setattr(system, k, v)
    _check_glass(system)
    _check_limits(system)
    system.stamp(actor)
    _save_system(system)
    if items is not None:
        _check_items(system, items)
        _sync_items(system, items, actor=actor)
    return system


@transaction.atomic
def system_copy(source: ProfileSystem, *, actor, price_list, name: str) -> dict:
    """The system's numbers on another price list (add-quote-sheet-lines C2): each mapped line goes to the line of
    the same name there, else to one of the same kind. Returns {system, guessed: [...], missing: [...]}. The copy is
    inactive and unconfirmed: its widths are still the source profile's."""
    if price_list.pk == source.price_list_id:
        raise ValidationFailed("Boshqa narx ro'yxatini tanlang", field="price_list")
    lines = [it for it in price_list.items.all() if it.is_active]
    rows, guessed, missing, used = [], [], [], set()
    for m in source.items.select_related("price_list_item"):
        old, label = m.price_list_item, Role(m.role).label
        new = match_line(old, lines)
        if new is None and (new := similar_line(old, lines)) is not None:
            guessed.append({"role": label, "from": old.name, "to": new.name})
        if new is None or (m.role, new.pk) in used:
            missing.append({"role": label, "from": old.name})
            continue
        used.add((m.role, new.pk))
        rows.append({"role": m.role, "price_list_item": new, "factor": m.factor, "round_up": m.round_up})
    fields = {f: getattr(source, f) for f in (*PARAM_FIELDS, "kerf_mm", "trim_mm", "junk_pct", "offcuts_enabled",
                                              "offcut_min_mm", "bar_length_mm")}
    if missing:
        fields["notes"] = "\n".join([
            f"«{source.name}» dan nusxa: o'lchamlar shu profilniki emas — sex tasdiqlagach faol qiling.",
            "Bog'lanmagan: " + "; ".join(f"{m['role']} — {m['from']}" for m in missing)])
    if price_list.bar_length_m:
        fields["bar_length_mm"] = price_list.bar_length_m * 1000
    else:
        guessed.append({"role": "Ro'yxatda yozilmagan", "from": "Xlist uzunligi", "to": f"{source.bar_length_mm / 1000:g} m"})
    glass = match_line(source.default_glass, lines) if source.default_glass else None
    if glass is None:
        missing.append({"role": "Asosiy oyna", "from": source.default_glass.name if source.default_glass else "—"})
    system = system_create(actor=actor, items=rows, name=name.strip(), price_list=price_list, default_glass=glass,
                           product_type=price_list.product_type or source.product_type, needs_check=True, is_active=False,
                           **{"notes": f"«{source.name}» dan nusxa: o'lchamlar shu profilniki emas — sex tasdiqlagach "
                                       "faol qiling.", **fields})
    event(system, f"«{source.name}» dan nusxa olindi: {len(rows)} ta bog'lanish, {len(missing)} tasi topilmadi", actor=actor)
    return {"system": system, "guessed": guessed, "missing": missing}


def system_delete(system: ProfileSystem, *, actor) -> None:
    if system.constructions.filter(deleted_at__isnull=True).exists():
        raise Conflict("Tizim konstruksiyalarda ishlatilgan — o'chirish o'rniga nofaol qiling")
    system.soft_delete()


# ------------------------------------------------------------------ engine + pricing


def _design_error(e: engine.EngineError) -> ValidationFailed:
    return ValidationFailed(e.message, field=f"design.{e.path}" if e.path else "design")


def evaluate(system: ProfileSystem, design: dict) -> dict:
    """Engine output as stored on a construction. Errors become 400 on `design` with the cell path."""
    try:
        res = engine.calculate(design, params_of(system))
    except engine.EngineError as e:
        raise _design_error(e) from e
    out = res.as_dict()
    capacity = float(system.bar_length_mm) - float(system.trim_mm)
    longest = max((pc for pc in out["pieces"] if pc["length"] > capacity + 1e-6), key=lambda pc: pc["length"], default=None)
    if longest:  # caught here, or the whole project's cutting plan fails later (add-quote-sheet-lines D1)
        raise ValidationFailed(f"«{longest['label']}» {longest['length']:g} mm — xlistdan ({capacity:g} mm) uzun",
                               field="design.arch" if "arka" in longest["label"] else "design")
    if out["sill"] and not PriceListItem.objects.filter(pk=out["sill"]["item"],
                                                         price_list_id=system.price_list_id).exists():
        raise ValidationFailed(f"Podokonnik «{system.price_list.name}» narx ro'yxatidan bo'lsin", field="design.sill")
    default_glass = system.default_glass_id
    for g in out["glass"]:
        g["item"] = g["item"] or default_glass
    return out


def _q(v) -> Decimal:
    return Decimal(str(v))


def _amounts(res: dict) -> dict:
    """{role: quantity per construction} of an engine result, for the roles priced by quantity × factor."""
    return {**res["counts"], **res["lengths_m"], "sash_count": res["counts"]["sash"],
            "mullion_count": res["counts"]["mullion"], "shtulp_count": res["counts"].get("shtulp", 0)}


def unmapped_there(res: dict, source: ProfileSystem, target: ProfileSystem, count: int) -> list[dict]:
    """What `source` prices for this result and `target` has no row for (hardware, seals, services): without it the
    target's sum is too low. Profiles, glass, net, arch and grid are reported by price_lines itself."""
    have, amounts = {m.role for m in target.items.all()}, _amounts(res)
    asked = {m.role for m in source.items.all()} - have - set(BAR_ROLES) - {
        Role.NET, Role.ARCH, Role.GRID_WIDE, Role.GRID_NARROW}
    return [{"label": f"{Role(r).label} ({target.name})", "qty": str((_q(amounts[r]) * count).quantize(Decimal("0.01"))),
             "unit": "dona" if role_unit(r) == "pcs" else role_unit(r)} for r in sorted(asked) if amounts.get(r)]


def price_lines(entries: list[tuple], stock: dict | None = None) -> dict:
    """entries = [(system, engine result, count[, code])] → what they need, priced from the systems' price lists.

    Profiles of all entries are pooled per price-list item and cut together (design D5); `stock` = {item id:
    [offcut dicts]} are stored offcuts reserved for them, sawn first (add-profile-offcuts D6). Returns
    {lines: [...], cut: {item_id: plan}, unmapped: [...], totals: {currency: sum}, area_m2, count}."""
    entries = [(*e, "")[:4] for e in entries]
    systems = {e[0].pk: e[0] for e in entries}
    maps = defaultdict(list)  # (system id, role) → [ProfileSystemItem]
    for it in ProfileSystemItem.objects.filter(system_id__in=systems).select_related("price_list_item"):
        maps[(it.system_id, it.role)].append(it)

    qty: dict[int, Decimal] = defaultdict(lambda: ZERO)
    why: dict[int, set] = defaultdict(set)
    pieces: dict[int, list] = defaultdict(list)  # price item → pieces to cut
    sills: dict[int, list] = defaultdict(lambda: [ZERO, 0])  # price item → [metres, pieces]
    bar_of: dict[int, ProfileSystem] = {}
    unmapped: dict[str, dict] = {}
    area, count_total = ZERO, 0

    def miss(key, label, amount, unit):
        row = unmapped.setdefault(key, {"label": label, "qty": ZERO, "unit": unit})
        row["qty"] += amount

    for system, res, count, code in entries:
        count_total += count
        area += _q(res["area_m2"]) * count
        sources = _amounts(res)
        # profiles → pieces per mapped item
        for role in BAR_ROLES:
            role_pieces = [p for p in res["pieces"] if p["role"] == role]
            if not role_pieces:
                continue
            mapped = maps.get((system.pk, role))
            if not mapped and role == Role.DOOR_MULLION:  # the role was unmapped after the result was made
                mapped = maps.get((system.pk, Role.MULLION))
            if not mapped:
                miss(f"{system.pk}:{role}", f"{Role(role).label} ({system.name})",
                     _q(sum(p["length"] for p in role_pieces)) / 1000 * count, "m")
                continue
            item = mapped[0].price_list_item
            bar_of[item.pk] = system
            why[item.pk].add(Role(role).label)
            tag = f"{code} · " if code else ""
            for k in range(count):
                n = f" #{k + 1}" if count > 1 else ""
                pieces[item.pk].extend({**p, "label": f"{tag}{p['label']}{n}"} for p in role_pieces)
        # glass per chosen item
        for g in res["glass"]:
            if g["item"]:
                qty[g["item"]] += _q(g["m2"]) * count
                why[g["item"]].add("Oyna")
            else:
                miss(f"{system.pk}:glass", f"Oyna — tanlanmagan ({system.name})", _q(g["m2"]) * count, "m²")
        if res.get("sill"):
            s = sills[res["sill"]["item"]]
            s[0] += _q(res["sill"]["length"]) / 1000 * count
            s[1] += count
        # a net, an arch or a glass grid is asked for by hand, so it must not vanish from the price when the
        # system has no row for it
        for role, unit in ((Role.NET, "dona"), (Role.ARCH, "m"), (Role.GRID_WIDE, "m"), (Role.GRID_NARROW, "m")):
            amount = sources.get(role, 0)
            if amount and not maps.get((system.pk, role)):
                miss(f"{system.pk}:{role}", f"{role.label} ({system.name})", _q(amount) * count, unit)
        # everything else: source quantity × factor
        for (sid, role), mapped in maps.items():
            if sid != system.pk or role in BAR_ROLES:
                continue
            base = _q(sources.get(role, 0)) * count
            if not base:
                continue
            for m in mapped:
                q = base * m.factor
                if role in LENGTH_ROLES:
                    q *= 1 + system.junk_pct / 100
                qty[m.price_list_item_id] += q
                why[m.price_list_item_id].add(Role(role).label)

    cut_plans = {}
    for item_id, ps in pieces.items():
        s = bar_of[item_id]
        try:
            plan = engine.cut(ps, bar_length=float(s.bar_length_mm), kerf=float(s.kerf_mm), trim=float(s.trim_mm),
                              stock=(stock or {}).get(item_id))
        except engine.CutError as e:
            raise ValidationFailed(e.message, field="design") from e
        plan["system_id"] = s.pk
        plan["kerf"], plan["trim"] = float(s.kerf_mm), float(s.trim_mm)
        plan["keep_min"] = float(s.offcut_min_mm) if s.offcuts_enabled else None
        cut_plans[item_id] = plan
        qty[item_id] += plan["count"]

    for it in PriceListItem.objects.filter(pk__in=sills):
        metres, n = sills[it.pk]
        qty[it.pk] += metres if is_metre(it.unit) else n
        why[it.pk].add("Podokonnik")

    rounding = {m.price_list_item_id: m.round_up for ms in maps.values() for m in ms}
    items = {it.pk: it for it in PriceListItem.objects.filter(pk__in=qty).select_related("price_list")}
    lines, totals = [], defaultdict(lambda: ZERO)
    for item_id, q in qty.items():
        it = items.get(item_id)
        if it is None:
            continue
        if rounding.get(item_id):
            q = Decimal(math.ceil(q - Decimal("0.0001")))
        q = q.quantize(Decimal("0.01"))
        s = round_sum(q, it.price)
        totals[it.price_list.currency] += s
        lines.append({"item_id": it.pk, "name": it.name, "unit": it.unit, "price": str(it.price), "qty": str(q),
                      "sum": str(s), "price_list_id": it.price_list_id, "sort_order": it.sort_order,
                      "from": sorted(why[item_id]), "bars": item_id in cut_plans})
    lines.sort(key=lambda r: (r["price_list_id"], r["sort_order"], r["item_id"]))
    return {
        "lines": lines,
        "cut": {str(k): {**v, "item": items[k].name if k in items else ""} for k, v in cut_plans.items()},
        "unmapped": [{**v, "qty": str(v["qty"].quantize(Decimal("0.01")))} for v in unmapped.values()],
        "totals": {k: str(v) for k, v in totals.items()},
        "area_m2": str(area.quantize(Decimal("0.01"))),
        "count": count_total,
    }


def preview(*, system: ProfileSystem, design: dict, count: int = 1) -> dict:
    res = evaluate(system, design)
    summary = price_lines([(system, res, count)])
    return {"result": res, **summary, "offcuts": offcut_hint(summary)}


def equalise(*, system: ProfileSystem, design: dict, path: str, by: str) -> dict:
    """The design with the parts of the split at `path` equal by glass, light opening or axis. Saves nothing."""
    try:
        return {"design": engine.equalise(design, path, by, params_of(system))}
    except engine.EngineError as e:
        raise _design_error(e) from e


# ------------------------------------------------------------------ constructions


def _check_editable(project) -> None:
    if project.status not in EDITABLE_STATUSES:
        raise Conflict(f"Loyiha «{ProjectStatus(project.status).label}» bosqichida — konstruksiyalar qulflangan")


def _size_label(res: dict) -> str:
    cells = len(res["cells"])
    return f"{res['w']:g} × {res['h']:g}" + (f", {cells} katak" if cells > 1 else "")


def _apply(c: Construction) -> None:
    if not c.system.is_active and c._state.adding:
        raise ValidationFailed("Profil tizimi nofaol", field="system")
    c.result = evaluate(c.system, c.design)
    c.area_m2 = _q(c.result["area_m2"])
    c.size_label = _size_label(c.result)
    if c.product_type_id is None:
        c.product_type_id = c.system.product_type_id
    if c.product_type_id is None:
        raise ValidationFailed("Buyurtma turini tanlang", field="product_type")


def sync_items(project, *, actor) -> None:
    """The Loyiha's lines (type · m² · count) follow its constructions (design D6)."""
    groups: dict[int, list] = {}
    for c in project.constructions.filter(deleted_at__isnull=True).select_related("product_type"):
        g = groups.setdefault(c.product_type_id, [c.product_type, ZERO, 0])
        g[1] += c.area_m2 * c.count
        g[2] += c.count
    items = [{"product_type": pt, "area_m2": area.quantize(Decimal("0.01")), "quantity": n}
             for pt, area, n in groups.values()]
    project_services.items_replace(project, actor=actor, items=items)


@transaction.atomic
def construction_create(*, actor, project, **fields) -> Construction:
    _check_editable(project)
    c = Construction(project=project, **fields)
    if not c.sort_order:
        last = project.constructions.order_by("-sort_order").values_list("sort_order", flat=True).first()
        c.sort_order = (last or 0) + 10
    _apply(c)
    c.stamp(actor, created=True)
    c.save()
    assign_code(c, "KS")
    if not c.name:
        c.name = f"Konstruksiya {project.constructions.filter(deleted_at__isnull=True).count()}"
        c.save(update_fields=["name"])
    event(project, f"Konstruksiya qo'shildi: {c.code} {c.size_label} × {c.count}", actor=actor)
    sync_items(project, actor=actor)
    return c


def _hand_lines(design: dict) -> tuple:
    """The price-list lines chosen on the drawing: (sill, glasses)."""
    glasses, stack = set(), [design.get("root") or {}]
    while stack:
        cell = stack.pop()
        stack += cell.get("cells") or []
        if cell.get("glass"):
            glasses.add(cell["glass"])
    return design.get("sill") or None, glasses


@transaction.atomic
def construction_update(c: Construction, *, actor, **fields) -> Construction:
    _check_editable(c.project)
    fields.pop("project", None)
    before = (c.system_id, c.product_type_id, _hand_lines(c.design))
    for k, v in fields.items():
        setattr(c, k, v)
    _apply(c)
    c.stamp(actor)
    c.save()
    if (c.system_id, c.product_type_id, _hand_lines(c.design)) != before:
        # a glass or sill changed by hand wins over the one a variant remembers (C1); {} = "was drawn in this system"
        ProjectVariantLine.objects.filter(construction=c, design__isnull=False).update(design={}, product_type=None)
    sync_items(c.project, actor=actor)
    return c


@transaction.atomic
def construction_duplicate(c: Construction, *, actor) -> Construction:
    return construction_create(actor=actor, project=c.project, system=c.system, product_type=c.product_type,
                               name=f"{c.name} (nusxa)"[:150], count=c.count, design=c.design, notes=c.notes,
                               sort_order=c.sort_order + 1)


@transaction.atomic
def construction_delete(c: Construction, *, actor) -> None:
    _check_editable(c.project)
    c.soft_delete()
    event(c.project, f"Konstruksiya o'chirildi: {c.code}", actor=actor)
    sync_items(c.project, actor=actor)


# ------------------------------------------------------------------ the Loyiha as a whole


def project_entries(project) -> list[tuple[ProfileSystem, dict, int]]:
    return [(c.system, c.result, c.count, c.code)
            for c in project.constructions.filter(deleted_at__isnull=True).select_related("system")]


def project_price_lines(project) -> dict:
    """price_lines of the Loyiha with the offcuts reserved for it."""
    return price_lines(project_entries(project), stock=reserved_stock(project))


def project_summary(project) -> dict:
    summary = project_price_lines(project)
    summary["offcuts"] = offcuts_block(project, summary)
    return summary


def drawing_pdf(project, *, construction_id: int | None = None, dims: str = "all") -> tuple[str, bytes]:
    """(file name, PDF) with the drawings and the workshop data of the Loyiha, or of one construction.
    `dims`: the size rows on the drawings (drawing.DIMS)."""
    if dims not in drawing.DIMS:
        raise ValidationFailed(f"O'lchamlar: {', '.join(drawing.DIMS)}", field="dims")
    rows = list(project.constructions.filter(deleted_at__isnull=True).select_related("system"))
    if construction_id is not None:
        rows = [c for c in rows if c.pk == construction_id]
        if not rows:
            raise NotFound("Konstruksiya topilmadi")
    if not rows:
        raise ValidationFailed("Loyihada konstruksiya yo'q")
    glass_ids = {g["item"] for c in rows for g in c.result["glass"] if g["item"]}
    glass_names = dict(PriceListItem.objects.filter(pk__in=glass_ids).values_list("pk", "name"))
    sill_ids = {c.result["sill"]["item"] for c in rows if c.result.get("sill")}
    sill_names = dict(PriceListItem.objects.filter(pk__in=sill_ids).values_list("pk", "name"))
    systems = {c.system_id: c.system for c in rows}
    sliding = {c.system_id for c in rows if c.result["counts"].get("sliding")}
    warnings = [f"«{s.name}» o'lchamlarini sex hali tasdiqlamagan — kesishdan oldin tekshiring."
                for s in systems.values() if s.needs_check]
    warnings += [f"«{s.name}»: razdvijnoy ustamasi 0 — tabaqa eni tabaqalar ustma-ust tushmasdan hisoblangan."
                 for pk, s in systems.items() if pk in sliding and not s.slide_overlap]
    # the engine's own, as they were when the construction was saved (older results have none)
    warnings += dict.fromkeys(f"{c.code}: {w['text']}." for c in rows for w in c.result.get("warnings", []))
    area = sum((c.area_m2 * c.count for c in rows), ZERO)
    data = drawing.SheetData(
        number=project.code if construction_id is None else f"{project.code} · {rows[0].code}",
        title=[("Loyiha", project.code), ("Mijoz", project.client.name), ("Manzil", project.object_address),
               ("Sana", f"{timezone.localdate():%d.%m.%Y}"), ("Sotuvchi", str(project.manager or "")),
               ("M²", f"{area:.2f}"), ("Tizim", ", ".join(s.name for s in systems.values()))],
        specs=[("Oyna", project.glass or ", ".join(glass_names.values())), ("Profil rangi", project.profile_color),
               ("Shotlandka", project.shotlandka),
               # not kept in the Loyiha: empty lines to fill by hand
               ("Perfougol", ""), ("Rels", ""), ("Lift", ""), ("Etaj", "")],
        items=[drawing.Item(code=c.code, name=c.name, count=c.count, system=c.system.name, design=c.design,
                            result=c.result, params=params_of(c.system)) for c in rows],
        summary=(project_price_lines(project) if construction_id is None
                 else price_lines([(c.system, c.result, c.count, c.code) for c in rows])),
        glass_names=glass_names, sill_names=sill_names, warnings=warnings, dims=dims)
    name = f"Chizma-{project.code}" + (f"-{rows[0].code}" if construction_id is not None else "")
    return f"{name}.pdf", drawing.build_pdf(data)


@transaction.atomic
def fill_calc(project, *, actor, current_prices: bool = False) -> list:
    """"Hisob-kitobga o'tkazish": one calc per price list of the constructions' systems, created when the
    Loyiha has none for it, its quantities set from the pooled cut plan (projects.calc_fill). `current_prices`: its drawing lines are
    also priced from the list as it is now."""
    entries = project_entries(project)
    if not entries:
        raise ValidationFailed("Loyihada konstruksiya yo'q")
    summary = price_lines(entries, stock=reserved_stock(project))
    by_list: dict[int, dict] = defaultdict(dict)
    items = {it.pk: it for it in PriceListItem.objects.filter(pk__in=[ln["item_id"] for ln in summary["lines"]])}
    for ln in summary["lines"]:
        by_list[ln["price_list_id"]][items[ln["item_id"]]] = Decimal(ln["qty"])
    lists = {e[0].price_list_id: e[0].price_list for e in entries}
    calcs = []
    for pl_id, pl in lists.items():
        calc = project.calcs.filter(price_list_id=pl_id).order_by("-id").first()
        if calc is None:
            calc = project_services.calc_create(project, actor=actor, price_list=pl)
        calcs.append(project_services.calc_fill(calc, actor=actor, quantities=by_list.get(pl_id, {}),
                                                 current_prices=current_prices))
    # drawing lines of a list no construction uses any more would be counted on top (add-quote-sheet-lines C1);
    # a calc whose price list was deleted can't be told apart, so it is left alone
    for calc in project.calcs.exclude(price_list_id__in=lists).filter(price_list__isnull=False):
        if calc.lines.filter(source="chizma", qty__gt=0).exists():
            project_services.calc_fill(calc, actor=actor, quantities={})
    return calcs


# ------------------------------------------------------------------ profile offcuts (add-profile-offcuts)

PS = ProjectStatus
KEEP_STATUSES = {PS.PRODUCTION, PS.READY, PS.PART_DELIVERED, PS.DELIVERED, PS.CLOSED}  # the cut is final (D4); reserved → used (D5)
RESERVE_STATUSES = EDITABLE_STATUSES | {PS.PROCUREMENT}  # before production


def offcut_status(o: Offcut) -> str:
    """D5, the same rule as offcuts_qs()'s annotation."""
    if o.written_off_at:
        return OffcutStatus.WRITTEN_OFF
    p = o.reserved_for
    if p is None or p.deleted_at or p.status == PS.CANCELLED:
        return OffcutStatus.FREE
    return OffcutStatus.USED if p.status in KEEP_STATUSES else OffcutStatus.RESERVED


def offcuts_qs():
    return Offcut.objects.select_related("item", "source_project", "reserved_for").annotate(status=Case(
        When(written_off_at__isnull=False, then=Value(OffcutStatus.WRITTEN_OFF)),
        When(reserved_for__isnull=True, then=Value(OffcutStatus.FREE)),
        When(reserved_for__deleted_at__isnull=False, then=Value(OffcutStatus.FREE)),
        When(reserved_for__status=PS.CANCELLED, then=Value(OffcutStatus.FREE)),
        When(reserved_for__status__in=KEEP_STATUSES, then=Value(OffcutStatus.USED)),
        default=Value(OffcutStatus.RESERVED), output_field=CharField()))


def _stock_row(o: Offcut) -> dict:
    return {"id": o.pk, "code": o.code, "name": o.name, "length": float(o.length_mm)}


def reserved_stock(project) -> dict:
    """{price-list item id: [offcut]} reserved for the Loyiha and not written off — sawn first in its plan."""
    out: dict[int, list] = defaultdict(list)
    for o in Offcut.objects.filter(reserved_for=project, written_off_at__isnull=True).order_by("id"):
        out[o.item_id].append(_stock_row(o))
    return dict(out)


def _shortest(plan: dict) -> float:
    return min((p["length"] for b in plan["bars"] for p in b["pieces"]), default=0)


def _fitting(item_ids_shortest: dict, *, exclude_project=None) -> list[Offcut]:
    """Free offcuts of these profiles at least as long as the shortest piece (shorter: not offered, D6)."""
    if not item_ids_shortest:
        return []
    qs = offcuts_qs().filter(status=OffcutStatus.FREE, item_id__in=item_ids_shortest)
    if exclude_project is not None:
        qs = qs.exclude(source_project=exclude_project)
    return [o for o in qs.order_by("item_id", "length_mm", "id")
            if float(o.length_mm) + 1e-6 >= item_ids_shortest[o.item_id]]


def _offcut_out(o: Offcut) -> dict:
    return {"id": o.pk, "code": o.code, "name": o.name, "item": o.item_id, "item_name": o.item.name,
            "length_mm": float(o.length_mm),
            "source": o.source_project.code if o.source_project_id and o.source_project else ""}


def _bars_saved(plan: dict, stock: list, o: Offcut) -> int:
    """How many new bars fewer the plan needs with this offcut reserved too (0: it fits but saves no bar)."""
    pieces = [p for b in plan["bars"] for p in b["pieces"]]
    with_it = engine.cut(pieces, bar_length=plan["bar_length"], kerf=plan.get("kerf", 0), trim=plan.get("trim", 0),
                         stock=[*stock, _stock_row(o)])
    return plan["count"] - with_it["count"]


def offcuts_block(project, summary: dict) -> dict:
    """What the Raskroy shows: leftovers that may be kept, free offcuts on offer, the ones reserved here."""
    plans = {int(k): v for k, v in summary["cut"].items()}
    kept = Counter((o.item_id, int(o.length_mm)) for o in Offcut.objects.filter(source_project=project))
    keepable = []
    for item_id, plan in plans.items():
        least = plan.get("keep_min")
        if least is None:
            continue
        lengths = Counter(int(math.floor(b["offcut"] + 1e-6)) for b in plan["bars"] if b["offcut"] + 1e-6 >= least)
        for length, n in sorted(lengths.items(), reverse=True):
            done = min(kept[(item_id, length)], n)
            keepable.append({"item": item_id, "item_name": plan["item"], "length_mm": length, "count": n,
                             "kept": done, "left": n - done})
    offered = []
    if project.status in RESERVE_STATUSES:
        stock = reserved_stock(project)
        for o in _fitting({k: _shortest(p) for k, p in plans.items()}, exclude_project=project):
            offered.append({**_offcut_out(o), "saves": _bars_saved(plans[o.item_id], stock.get(o.item_id, []), o)})
    unused = {i for p in plans.values() for i in p.get("stock_unused", [])}
    reserved = [{**_offcut_out(o), "in_plan": o.pk not in unused}
                for o in Offcut.objects.filter(reserved_for=project, written_off_at__isnull=True)
                .select_related("item", "source_project").order_by("item_id", "length_mm", "id")]
    return {"keep_open": project.status in KEEP_STATUSES, "reserve_open": project.status in RESERVE_STATUSES,
            "keepable": keepable, "offered": offered, "reserved": reserved}


def offcut_hint(summary: dict) -> list[dict]:
    """Editor hint: free offcuts the drawing's pieces fit, per profile and length (changes nothing)."""
    plans = {int(k): v for k, v in summary["cut"].items()}
    groups: Counter = Counter()
    names = {}
    for o in _fitting({k: _shortest(p) for k, p in plans.items()}):
        groups[(o.item_id, float(o.length_mm))] += 1
        names[o.item_id] = o.item.name
    return [{"item": i, "item_name": names[i], "length_mm": ln, "count": n}
            for (i, ln), n in sorted(groups.items(), key=lambda kv: (kv[0][0], -kv[0][1]))]


def _locked_project(project) -> Project:
    return Project.objects.select_for_update().get(pk=project.pk)


@transaction.atomic
def offcuts_keep(project, *, actor, rows: list[dict]) -> list[Offcut]:
    """Keep leftovers of the Loyiha's final cut as offcuts: [{item, length_mm, qty, name}] (D4)."""
    project = _locked_project(project)
    if project.status not in KEEP_STATUSES:
        raise Conflict("Qoldiqlar loyiha «Ishlab chiqarishda» bosqichiga o'tgach omborga olinadi")
    if not rows:
        raise ValidationFailed("Hech narsa tanlanmagan", field="rows")
    groups = {(g["item"], g["length_mm"]): g for g in offcuts_block(project, project_price_lines(project))["keepable"]}
    asked: Counter = Counter()
    created = []
    for i, row in enumerate(rows):
        key = (row["item"], int(row["length_mm"]))
        g = groups.get(key)
        if g is None:
            raise ValidationFailed("Bu loyihada bunday qoldiq yo'q", field=f"rows.{i}.length_mm")
        asked[key] += row["qty"]
        if asked[key] > g["left"]:
            raise ValidationFailed(f"Ko'pi bilan {g['left']} ta", field=f"rows.{i}.qty")
        name = (row.get("name") or "").strip() or g["item_name"]
        for _ in range(row["qty"]):
            o = Offcut(item_id=g["item"], name=name, length_mm=Decimal(key[1]), source_project=project)
            o.stamp(actor, created=True)
            o.save()
            assign_code(o, "QL")
            created.append(o)
    if created:
        event(project, f"Omborga {len(created)} ta profil qoldig'i olindi: "
                       + ", ".join(f"{o.code} {o.name} {int(o.length_mm)} mm" for o in created), actor=actor)
    return created


def _project_offcut(project, offcut_id) -> Offcut:
    o = Offcut.objects.select_for_update().filter(pk=offcut_id).first()
    if o is None:
        raise NotFound("Qoldiq topilmadi")
    return o


@transaction.atomic
def offcut_reserve(project, offcut_id: int, *, actor) -> Offcut:
    """"Ishlatish": the offcut is cut first in this Loyiha's plan (D5, D6). Only what fits is allowed."""
    project = _locked_project(project)
    if project.status not in RESERVE_STATUSES:
        raise Conflict(f"Loyiha «{PS(project.status).label}» bosqichida — qoldiq tanlab bo'lmaydi")
    o = _project_offcut(project, offcut_id)
    status = offcut_status(o)
    if o.reserved_for_id == project.pk and status == OffcutStatus.RESERVED:
        return o
    if status != OffcutStatus.FREE:
        where = f" ({o.reserved_for.code})" if status in (OffcutStatus.RESERVED, OffcutStatus.USED) else ""
        raise Conflict(f"{o.code} — {OffcutStatus(status).label.lower()}{where}")
    plan = project_price_lines(project)["cut"].get(str(o.item_id))
    if plan is None:
        raise ValidationFailed(f"Loyihada «{o.item.name}» kesilmaydi", field="offcut")
    shortest = _shortest(plan)
    if float(o.length_mm) + 1e-6 < shortest:
        raise ValidationFailed(f"Qoldiq {float(o.length_mm):g} mm — loyihadagi eng qisqa detal {shortest:g} mm",
                               field="offcut")
    o.reserved_for = project
    o.stamp(actor)
    o.save(update_fields=["reserved_for", "updated_by", "updated_at"])
    event(project, f"Qoldiq band qilindi: {o.code} {o.name} {float(o.length_mm):g} mm", actor=actor)
    return o


@transaction.atomic
def offcut_release(project, offcut_id: int, *, actor) -> Offcut:
    project = _locked_project(project)
    o = _project_offcut(project, offcut_id)
    if o.reserved_for_id != project.pk:
        raise Conflict(f"{o.code} bu loyihaga band qilinmagan")
    if project.status not in RESERVE_STATUSES:
        raise Conflict(f"Loyiha «{PS(project.status).label}» bosqichida — qoldiq ishlatilgan")
    o.reserved_for = None
    o.stamp(actor)
    o.save(update_fields=["reserved_for", "updated_by", "updated_at"])
    event(project, f"Qoldiq bo'shatildi: {o.code} {o.name} {float(o.length_mm):g} mm", actor=actor)
    return o


def offcut_profiles() -> list[dict]:
    rows = (ProfileSystemItem.objects.filter(role__in=BAR_ROLES, system__deleted_at__isnull=True)
            .select_related("price_list_item__price_list", "system").order_by("price_list_item__name", "system__name"))
    out: dict[int, dict] = {}
    for r in rows:
        it = r.price_list_item
        row = out.setdefault(it.pk, {"id": it.pk, "name": it.name, "price_list": it.price_list.name, "systems": []})
        if r.system.name not in row["systems"]:
            row["systems"].append(r.system.name)
    return list(out.values())


def _check_bar_item(item) -> None:
    if not ProfileSystemItem.objects.filter(price_list_item=item, role__in=BAR_ROLES).exists():
        raise ValidationFailed(f"«{item.name}» hech bir profil tizimida xlist bilan kesilmaydi", field="item")


@transaction.atomic
def offcut_create(*, actor, item, length_mm, name: str = "", notes: str = "") -> Offcut:
    """A piece added by hand (already on the rack)."""
    _check_bar_item(item)
    o = Offcut(item=item, length_mm=length_mm, name=(name or "").strip() or item.name, notes=notes)
    o.stamp(actor, created=True)
    o.save()
    assign_code(o, "QL")
    return o


@transaction.atomic
def offcut_update(o: Offcut, *, actor, **fields) -> Offcut:
    if "item" in fields and fields["item"].pk != o.item_id:
        raise ValidationFailed("Profilni o'zgartirib bo'lmaydi — yangi qoldiq qo'shing", field="item")
    fields.pop("item", None)
    if "length_mm" in fields and fields["length_mm"] != o.length_mm and offcut_status(o) != OffcutStatus.FREE:
        raise Conflict("Faqat bo'sh qoldiqning uzunligi o'zgaradi")
    if "name" in fields:
        fields["name"] = (fields["name"] or "").strip() or o.item.name
    for k, v in fields.items():
        setattr(o, k, v)
    o.stamp(actor)
    o.save()
    return o


@transaction.atomic
def offcut_write_off(o: Offcut, *, actor) -> Offcut:
    status = offcut_status(o)
    if status != OffcutStatus.FREE:
        raise Conflict(f"{o.code} — {OffcutStatus(status).label.lower()}: avval bo'shating")
    o.written_off_at = timezone.now()
    o.stamp(actor)
    o.save(update_fields=["written_off_at", "updated_by", "updated_at"])
    return o


def offcut_delete(o: Offcut, *, actor) -> None:
    if offcut_status(o) != OffcutStatus.FREE:
        raise Conflict(f"{o.code} bo'sh emas — o'chirib bo'lmaydi")
    o.soft_delete()
