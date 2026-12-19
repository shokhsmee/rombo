"""Comparing price-list line names typed by hand in different lists (add-quote-sheet-lines C1, C2).

The workshop writes the same thing as «Подокон 35», «подокон 35» and «под оконник 35», «Балкон T» with a Latin or
a Cyrillic T, «Стекло пакет пепель» and «Стеклопакет пепел»."""

import re

# Latin letters that look like Cyrillic ones, after lower()
_LOOKALIKE = str.maketrans("abcehkmoptxy", "авсенкмортху") | str.maketrans({"ё": "е", "ъ": "", "ь": ""})
_NOISE = re.compile(r"[\W_]+")

METRE_UNITS = {"м", "m", "метр", "metr", "пм", "п.м", "п/м", "pm", "мт"}
M2_UNITS = {"м2", "m2", "м²", "m²", "мкв", "квм", "кв.м", "кв", "м.кв"}


def name_key(name: str) -> str:
    """The same key for names that differ only in case, spaces, punctuation, look-alike letters or ь."""
    return _NOISE.sub("", name.lower().translate(_LOOKALIKE))


def is_metre(unit: str) -> bool:
    """A line sold by the metre ("м", "п.м") rather than as a piece ("шт")."""
    return unit.strip().lower().rstrip(".") in METRE_UNITS


def unit_kind(unit: str) -> str:
    """"m" | "m2" | "pcs": lines may stand in for each other only within one kind."""
    if is_metre(unit):
        return "m"
    return "m2" if unit.lower().replace(" ", "").rstrip(".") in M2_UNITS else "pcs"


def sill_key(name: str) -> tuple[str, bool] | None:
    """(width in cm, oval) of a window-sill line, None when the name is not one."""
    key = name_key(name)
    m = re.match(r"подокон(?:ник)?(\d{2})(?!\d)", key)
    return (m.group(1), "овал" in key) if m else None


def sill_extra(name: str) -> str:
    """What a sill's name says after its width («LAM», «овал»); "" for anything else."""
    m = re.match(r"подокон(?:ник)?\d{2}(?!\d)", key := name_key(name))
    return key[m.end():] if m else ""


def match_line(item, candidates: list, *, any_unit: bool = False):
    """The line of `candidates` that means the same as `item` (both PriceListItem-like), or None.
    A sill prefers its own unit kind but, with `any_unit`, takes the other one when the list has only that."""
    kind = unit_kind(item.unit)
    sill = sill_key(item.name)
    key = name_key(item.name)
    same = [c for c in candidates if (sill_key(c.name) == sill if sill else name_key(c.name) == key)
            and (any_unit or unit_kind(c.unit) == kind)]
    # «Подокон 35» is not «Подокон 35 LAM»: the same name wins, then the same addition, then the plainest one
    return min(same, key=lambda c: (unit_kind(c.unit) != kind, name_key(c.name) != key,
                                    sill_extra(c.name) != sill_extra(item.name), len(name_key(c.name))), default=None)


# Lines that do the same job under different names: a profile system copied onto another price list tries the same
# name first, then the first line of the same group
GROUPS = [re.compile(p) for p in (
    r"lка", r"zка", r"тка", r"балконz", r"балконт", r"штапик", r"металлбалкон", r"металл", r"соединителимпост", r"шту[лп]{2}",
    r"фурнитура(?:оконная)?пво", r"фурнитура(?:оконная)?обы?ч", r"фурнитура(?:от)?форточки", r"замок|ручказамок",
    r"петля(?!болшая|обычная)", r"елка", r"резинабосмаа?001", r"резинабосмаа?002", r"резинабосмаа?003", r"резинабосмаа?005",
    r"ламбри", r"транспорт", r"сам[ао]рез", r"пена", r"услуги", r"демонтаж", r"арка", r"(?:маскит\w*)?сетка",
    r"(?:адоптор|адаптор)труба", r"(?:соединител)?лапша", r"шпингалет|внутреннийшпингалет",
)]


def _group(key: str) -> int | None:
    return next((i for i, g in enumerate(GROUPS) if g.match(key)), None)


def similar_line(item, candidates: list):
    """A line of the same kind of thing and unit as `item` (a guess to be checked), or None."""
    group, kind = _group(name_key(item.name)), unit_kind(item.unit)
    if group is None:
        return None
    found = [c for c in candidates if _group(name_key(c.name)) == group and unit_kind(c.unit) == kind]
    return min(found, key=lambda c: len(name_key(c.name)), default=None)  # «T-ка» before «T-ка эконом»
