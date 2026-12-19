"""Reading the workshop's price workbook (add-quote-sheet-lines C2): .xls / .xlsx → the price blocks in it.

A tab holds one or more blocks side by side: a title, a header row (№ · Наименование · Ед.изм. · Кол-во · Цена ·
Сумма), ~40 lines, a footer with «Дата: …». Some tabs have no text above the names column, so a block is found by
its «Цена» and «Ед.изм.» headers. Nothing here writes."""

import datetime as dt
import io
import re
import zipfile
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from apps.core.exceptions import ValidationFailed
from apps.pricing.names import name_key

MAX_BYTES = 10 * 1024 * 1024
MAX_UNPACKED = 50 * 1024 * 1024  # an .xlsx is a zip: a small one may unpack to gigabytes
MAX_SHEETS, MAX_ROWS, MAX_COLS = 60, 2000, 200
MAX_LINES = 150  # one block
MAX_PRICE = Decimal("999999999999.99")
UZS_FROM = Decimal("1000")  # no profile bar costs 1000 $, none costs less than 1000 so'm
ODD_USD, ODD_UZS = Decimal("1000"), Decimal("500")

_DATE = re.compile(r"(\d{1,2})[.,/](\d{1,2})[.,/](\d{4})")
_BAR = re.compile(r"(\d(?:[.,]\d{1,2})?)\s*[мm](?![\w²])", re.IGNORECASE)


@dataclass
class Line:
    name: str
    unit: str
    price: Decimal
    problem: str = ""  # "" = fine; else why it loads inactive


@dataclass
class Block:
    key: str  # "<tab index>:<header row>:<names column>", stable for one file
    sheet: str
    title: str
    date: dt.date | None
    currency: str
    bar_length_m: Decimal | None
    is_system: bool  # has the frame and sash bars: a price list one can draw with
    lines: list[Line] = field(default_factory=list)


def _grids(data: bytes, name: str) -> list[tuple[str, list[list]]]:
    """[(tab, rows of cells)] from either format."""
    if data[:4] == b"\xd0\xcf\x11\xe0":  # the old binary format, whatever the extension says
        import xlrd

        def value(s, r, c):
            # xlrd gives error cells (#N/A), dates and booleans as plain numbers: none of them is a price
            return s.cell_value(r, c) if s.cell_type(r, c) in (xlrd.XL_CELL_TEXT, xlrd.XL_CELL_NUMBER) else ""

        book = xlrd.open_workbook(file_contents=data, on_demand=True)
        return [(s.name, [[value(s, r, c) for c in range(min(s.ncols, MAX_COLS))]
                          for r in range(min(s.nrows, MAX_ROWS))]) for s in map(book.sheet_by_index, range(min(book.nsheets, MAX_SHEETS)))]
    from openpyxl import load_workbook

    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
            raise ValidationFailed("Jadval juda katta — faqat narxlar varaqlarini qoldiring", field="file")

    book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    return [(ws.title, [["" if v is None else v for v in row]
                        for row in ws.iter_rows(max_row=MAX_ROWS, max_col=MAX_COLS, values_only=True)])
            for ws in book.worksheets[:MAX_SHEETS]]


def _text(v) -> str:
    return " ".join(str(v).split()) if v not in (None, "") else ""


def _number(v) -> Decimal | None:
    """16.5 · "16,5" · "168,000,000" · "1 200" → Decimal; anything else → None."""
    if isinstance(v, bool):
        return None
    s = re.sub(r"[\s\u00a0]", "", str(v)) if v not in (None, "") else ""
    if re.fullmatch(r"\d{1,3}(,\d{3}){2,}(\.\d+)?", s) or re.fullmatch(r"\d{1,3}(,\d{3})+\.\d+", s):
        s = s.replace(",", "")
    s = s.replace(",", ".")
    try:
        d = Decimal(s)
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def _cell(rows, r: int, c: int):
    return rows[r][c] if 0 <= r < len(rows) and 0 <= c < len(rows[r]) else ""


def _title(rows, r: int, c0: int, c1: int) -> str:
    """The nearest text above the header, over the block's own columns."""
    for rr in range(r - 1, max(-1, r - 4), -1):
        texts = [t for c in range(c0, c1 + 1) if len(t := _text(_cell(rows, rr, c))) >= 4 and _number(t) is None]
        if texts:
            return max(texts, key=len)
    return ""


def _headers(row: list) -> list[tuple[int, int, int]]:
    """(names column, unit column, price column) of every block whose header is this row."""
    keys = [name_key(_text(v)) if isinstance(v, str) else "" for v in row]
    out = []
    for c, k in enumerate(keys):
        if not k.startswith("едизм"):
            continue
        price = next((p for p in range(c + 1, min(len(keys), c + 5)) if keys[p] == "цена"), None)
        if price is not None and c > 0:
            out.append((c - 1, c, price))
    return out


def _date(rows, r0: int, r1: int, c0: int, c1: int) -> dt.date | None:
    for r in range(r0, r1):
        for c in range(c0, c1 + 1):
            t = _text(_cell(rows, r, c))
            if t.lower().startswith("дата") and (m := _DATE.search(t)):
                try:
                    return dt.date(int(m[3]), int(m[2]), int(m[1]))
                except ValueError:
                    return None
    return None


def _read_block(tab: int, sheet: str, rows, r: int, cols: tuple[int, int, int]) -> Block | None:
    name_c, unit_c, price_c = cols
    raw, blanks, end = [], 0, len(rows)
    for rr in range(r + 1, min(len(rows), r + 1 + MAX_LINES)):
        name, unit = _text(_cell(rows, rr, name_c)), _text(_cell(rows, rr, unit_c))
        low = name.lower()
        if low.startswith(("дата", "сумма сделки", "сумма аванса", "итог")):
            end = rr
            break
        if any(abs(u - unit_c) <= 1 for _, u, _ in _headers(rows[rr])):  # the next block below; ones beside don't count
            end = rr
            break
        if not name or _number(name) is not None or _DATE.fullmatch(name):
            blanks += 1
            if blanks > 3:
                end = rr
                break
            continue
        blanks = 0
        raw.append((name, unit, _cell(rows, rr, price_c)))
    if not raw:
        return None
    keys = [name_key(n) for n, _, _ in raw]
    bars = [p for (n, _, v), k in zip(raw, keys, strict=True)
            if re.match(r"(lка|zка|тка|рама)", k) and (p := _number(v)) is not None and p > 0]
    sample = bars or [p for _, _, v in raw if (p := _number(v)) is not None and p > 0]
    if not sample:
        return None
    currency = "UZS" if sorted(sample)[len(sample) // 2] >= UZS_FROM else "USD"
    title = _title(rows, r, max(0, name_c - 1), price_c + 1)
    bar = None
    for m in _BAR.finditer(title):
        length = Decimal(m[1].replace(",", "."))
        bar = length if 3 <= length <= 8 else bar
    block = Block(key=f"{tab}:{r + 1}:{name_c + 1}", sheet=sheet.strip(), title=title[:150],
                  date=_date(rows, r + 1, min(len(rows), end + 6), max(0, name_c - 1), price_c + 1), currency=currency,
                  bar_length_m=bar, is_system=any(k.startswith("lка") for k in keys) and any(k.startswith("zка") for k in keys))
    for name, unit, value in raw:
        block.lines.append(_line(name, unit, value, currency))
    return block


def _line(name: str, unit: str, value, currency: str) -> Line:
    price, problem = _number(value), ""
    if isinstance(value, str) and re.fullmatch(r"[1-9]\d{0,2},\d{3}", value.strip()):
        price, problem = price or Decimal("0"), "narxi noaniq: " + value.strip()  # 1,200 = 1.2 or 1200
    elif price is None or price == 0:
        price, problem = Decimal("0"), "narxi yo'q"
    elif price < 0 or price > MAX_PRICE:
        price, problem = Decimal("0"), "narxi noto'g'ri"
    elif currency == "USD" and price >= ODD_USD:
        problem = "narxi so'mda yozilganga o'xshaydi"
    elif currency == "UZS" and price < ODD_UZS:
        problem = "narxi dollarda yozilganga o'xshaydi"
    return Line(name=name[:200], unit=(unit or "шт")[:20], price=price.quantize(Decimal("0.01")), problem=problem)


def read(upload) -> list[Block]:
    """The price blocks of an uploaded workbook, in file order. 400 on `file` when it can't be read."""
    if upload is None:
        raise ValidationFailed("Jadval faylini tanlang (.xls yoki .xlsx)", field="file")
    if upload.size > MAX_BYTES:
        raise ValidationFailed("Fayl 10 MB dan katta", field="file")
    upload.seek(0)
    try:
        grids = _grids(upload.read(), upload.name)
    except ValidationFailed:
        raise
    except Exception as e:  # a broken or foreign file: both readers raise many kinds
        raise ValidationFailed("Faylni o'qib bo'lmadi — .xls yoki .xlsx jadval bo'lsin", field="file") from e
    out = []
    for tab, (sheet, rows) in enumerate(grids):
        for r, row in enumerate(rows):
            for cols in _headers(row):
                b = _read_block(tab, sheet, rows, r, cols)
                if b is not None:
                    out.append(b)
    if not out:
        raise ValidationFailed("Faylda narx jadvali topilmadi (№ · Ед.изм. · Цена ustunlari)", field="file")
    return out


def suggested_names(blocks: list[Block]) -> list[str]:
    """A name per block, unique within the file: the title, and the date or the tab when two share one."""
    out: list[str] = []
    for b in blocks:
        base = b.title or b.sheet
        options = [base, *([f"{base} ({b.date:%d.%m.%Y})"] if b.date else []), f"{base} ({b.sheet})", f"{base} ({b.sheet}, {b.key})"]
        taken = {n.lower() for n in out}
        out.append(next((n for n in options if n[:150].lower() not in taken), options[-1])[:150])
    return out


def with_currency(block: Block, currency: str) -> list[Line]:
    """The block's lines checked against a currency chosen by hand instead of the guess."""
    if currency == block.currency:
        return block.lines
    return [ln if ln.problem.startswith("narxi noaniq") else _line(ln.name, ln.unit, ln.price, currency) for ln in block.lines]
