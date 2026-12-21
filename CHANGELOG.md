# Changelog

Newest first. Each entry: date · change-id (if any) · what · why (one line).

## 2026-12-22
- New brand mark (ADR 0016): the soft "A", black on white, replaces the three-squares mark in the app (sidebar,
  login, shop floor, print pages), the browser tab icon (`favicon.ico`/`.png`) and the installed-app icon
  (`manifest.webmanifest`, `icon-192/512.png`, `apple-touch-icon.png`); `public/brand/*.svg` updated. Why: owner's choice.

## 2026-12-21
- fix (no behaviour change): list pages no longer run queries per row — Yetkazib beruvchilar balances in one batch
  (`accounting.selectors.partner_balances`, 106 → 8 queries), Pul so'rovlari "to'langan" from one prefetch (list only;
  122 → 3), Jurnal document labels one query per document type (`document_labels`, 196 → 6 at size 200). Results
  checked equal to the per-row code on every record of the 3-month demo data. Why: "production freezes" report;
  profiling showed the API itself is fast (all pages < 250 ms) and the freeze is packet loss on the network route
  from the server back to the user's ISP (server answers every SYN, ~70 % of answers never arrive).

## 2026-12-19
- `add-quote-sheet-lines` Part C (design.md C1–C3): sales. **Variants** — a Loyiha's constructions priced in up to 4
  other profile systems side by side (total, per m², difference, what was replaced or is not priced), "Tanlash" puts
  one on the constructions and keeps the old state to take back; "Taklif" print page for the client
  (`/konstruktor/projects/{id}/variants/`, `/print/projects/{id}/variants`). **Price lists from the workshop's
  workbook** — Narxlar → "Jadvaldan yuklash" reads every price table of an .xls/.xlsx (`/pricing/sheet/read|load/`);
  lists come in inactive, `needs_check`, with lines that have no price or the other currency's price off. **Copy a
  profile system** to another price list (`/konstruktor/systems/{id}/copy/`), inactive, naming what was guessed or not
  found. **Statuses** "O'lchov olindi", "Taklif berildi" (editable, not a sale) and "Qisman yetkazildi", all optional.
  Also: refilling the hisob-kitob zeroes drawing lines on a list no construction uses any more (they were counted
  twice after a system change), and the Loyiha amount converts calculations in mixed currencies. New dependency
  `xlrd`. Migrations pricing.0003, projects.0007, konstruktor.0009. Why: the workshop's sheet compares 3–5 systems
  for one client, and the user asked for Part C.
- `add-quote-sheet-lines` Part B (design.md D1–D6): the old program's shapes and the quote sheet's lines for them.
  **Arch** `arch: {h}` — the frame top is a circular segment (100 mm … half the width); top frame piece = outer arc
  + weld, sides = straight part, beads under it bent, vertical imposts to the curve, cells under it priced by their
  rectangle (`arched`), no sash under it, a transom may not cross it; role `arch` (m, bent profile + beads).
  **Joints** `joins: {side: connector | adapter}` and **extenders** `extenders: {side: mm}` — one piece per side, cut
  in the Raskroy (bar roles `connector`, `adapter`, `extender`), result `outer` with the extenders. **Threshold**
  `threshold: true` — bottom frame piece → `threshold` (width − 2 frame widths), 2 corners fewer, warned without a
  door. **Шотланка** `grid: {rows, cols, kind}` on a glass leaf — `grid_wide` / `grid_narrow` (m), `grid_cross`,
  `grid_end`, `grid_m2`. Arch and grid show under the unmapped lines until the system maps them. Editor controls,
  "Arkali" template, screen + Chizma PDF drawing (clipped arch, rise size, bands, overall size, grid bars) and a data
  table. Saving refuses any piece longer than the system's bar (a big arch), naming it. Migration
  konstruktor.0008 (role choices only); older results unchanged. Nothing is mapped on Rombo
  Termo 65 until the workshop answers questions 6–11. Why: the user asked for Part B of the quote sheet.
- `fix(konstruktor)`: on wide screens (xl) the construction editor's drawing stays pinned under the top bar while the
  Katak / Hisob / Konstruksiya panels scroll past it, and the drawing shrinks to fit the screen height, so the sizes,
  the drawing and its warnings stay in view together. Narrower screens keep the single column as before.

## 2026-12-18
- `add-shop-floor-stages`: Ish doskasi bosqichlari, like Odoo's routing + Quality Control Points. **Settings page**
  Sozlamalar → Ishlab chiqarish → Bosqichlar (`/settings/workstations`, `shop_floor` view to see, create to change):
  line order with ↑/↓ (`POST /production/workstations/reorder/`), and a form per Uchastka with name, order, active,
  start rule, instructions + files and the checklist; the Uchastka has a chatter. **Start rule** (blockers)
  `Workstation.start_rule`: `free` (as before; the seven seeded stations keep it), `after_previous` (default for new
  ones: starts while the previous bosqich has handed over unused pieces, and a press may count no more than arrived),
  `after_previous_done`; Boshlash on a waiting bosqich is 409 "Kutilmoqda: Kesish 2/5", the card is dimmed below the
  ready ones, the station badge counts ready work, the Umumiy matrix says "kutadi". **Sifat nazorati**:
  `QualityCheckTemplate` per Uchastka (ha / yo'q or a measure with unit and min / max, required flag) copied into
  `QualityCheck` rows when a naryad opens (new templates also reach bosqichlar not started); the card's sheet records
  them, a fail needs a note and goes to the Loyiha's history, and Tugatish is 409 "Sifat nazorati to'liq emas: …"
  while a required check is open; the master can add a one-off check to one bosqich. Migration 0005.
  Why: the user asked for named, configured stages, "second stage after the first" blockers and Odoo-style checklists.
- `add-shop-floor-timer-items-docs`: Ish doskasi, like Odoo's Shop Floor. **Timer**: each card shows the time spent on
  the bosqich (worker-seconds of closed time logs, `Operation.seconds_spent`) plus the running stretches, ticking each
  second from the server's clock; "siz" = the worker's own stretch; the Umumiy matrix shows it per cell. **Items**:
  a naryad holds items 1…n (the Loyiha's Konstruktor constructions, else its item lines); every bosqich counts per item,
  To'xtatish / Tugatish take per-item counts (without them the totals fill items in order), the card shows chips
  "1 · Oshxona 0/2". **Documents**: "Chizma" draws the item (Konstruktor drawing, PDF) and lists the Loyiha's files
  through `/production/work-orders/{id}/docs|drawing|files/` (a worker needs no Loyiha right; no prices);
  "Ko'rsatma" = the Uchastka's instructions (text + PDF / photos), written on the board by `shop_floor` create;
  "Yordam" explains the buttons. Old naryads get items and time by migration 0004. `add-shop-floor` archived.
  Why: the user asked for a timer, an item picker (1, 2, 3, 4) and worksheet-style documentation on the board.
- `add-quote-sheet-lines` (Part A): the konstruktor now counts the quote sheet's lines that it used to leave to hand —
  roles **Burchaklar (yolka)** (4 per frame and per sash), **O'rta rezina** (opening perimeter, m), **Armatura**
  (steel inside frame/sash/impost/shtulp, cut in the Raskroy, system value «Armatura ayirmasi»), **Eshik imposti**
  (impost bars of a door block) and **Demontaj** (per construction); in the editor a **Podokonnik** line (price-list
  item + length, default width + «Podokonnik ustamasi», priced per metre or per piece by its unit) and a **Demontaj**
  switch; both in the Chizma PDF. Nothing changes until a system maps the new roles. Why: the RAMA sheet and the
  workshop's video price these lines; the ERP did not, so estimates were short.
- `add-shop-floor` (phase 1): new page **Ish doskasi** (`/shop-floor`, page key `shop_floor`) — a tablet board for
  production workers. A Loyiha moving to "Ishlab chiqarishda" opens a naryad `NR-00001` (its pieces, one bosqich per
  Uchastka: Kesish … Qadoqlash); the worker picks the Uchastka, sees its queue by deadline and presses Boshlash /
  To'xtatish (reason, partial count, brak) / Tugatish; each press is a time log and refreshes every open board over
  `/ws/live/`. Switch in Sozlamalar → Kompaniya (off by default); "Faqat Ish doskasi" on a user lands them on the
  board in a minimal frame. New role "Sex ishchisi". Why: the ERP knew nothing between "production" and "ready".
- Raskroy print: "Chop etish" opens `/print/projects/{id}/cut-plan`, an A4 sheet without the app's menu and header:
  a summary table per profile, then every bar drawn as outlined boxes (SVG) with the lengths, the hatched leftover,
  a tick box for the workshop and, under each bar, which construction each piece is for. Why: the browser print of
  the screen page carried the app chrome and lost the piece colours and separators, so the bars were unreadable.
- `add-profile-offcuts`: Raskroy leftovers can go to stock. Per profile system (Sozlamalar → Profil tizimlari →
  "Qoldiqlar": on/off, shortest length kept) the Raskroy of a Loyiha in production lists leftovers as
  "profile · length × count"; the manager ticks them, sets how many and a name (default the profile name) →
  "Omborga olish" (QL-00001 per piece). A later Loyiha's Raskroy offers free offcuts of its profiles that at least one
  of its pieces fits (shorter ones are not shown); "Ishlatish" reserves one and the cut saws from it first, so fewer
  new bars are priced. The editor shows a hint only. New page Ombor → "Profil qoldiqlari" (page key `offcuts`).
  Why: kept pieces were on the rack but unknown to the program, so new bars were bought for short parts.
- `add-section-sizes-and-lambri`: the selected cell's panel has "Eni" / "Bo'yi" inputs (mm, to the impost axis);
  the neighbour on the side picked gives way, or the frame size changes when no split crosses the cell. A lambri
  cell carries its strip (lamel) width 50–600 mm and direction (yotiq / tik): the engine counts strips, their
  length and the last strip's cut width (roles `lambri_strips`, `lambri`; migration 0005, choices only); the
  editor and the Chizma PDF draw the strips to scale, and the PDF lists them. Why: the user could not size one
  section, and lambri was only an area.
- `add-drawings-menu`: sidebar → Savdo → "Chizmalar" (/drawings) lists the constructions of every Loyiha
  (thumbnail, Loyiha and client, size, m², system; search, system filter). "Yangi chizma" starts a drawing for an
  existing editable Loyiha or opens a draft Loyiha (name + client) in the same dialog. Construction rows in the
  API carry their Loyiha. Why: a drawing could only be reached from inside a Loyiha card.
- `adopt-profstroy-builder`, step 1 (typing sizes):
  - Any number on a dimension line of the drawing can be clicked and typed over; the part that gives way is marked.
  - "Aniq o'lcham bilan…" divides a cell at N mm from either side, every N mm, or into n equal parts.
  - "Teng bo'lish" by glass, by light opening or by axis: `POST /konstruktor/constructions/equalise/`.
  - A new construction starts with the system, glass and product type of the Loyiha's last one. Choosing a system
    with another price list clears glass picked from the old list (it was priced silently before).
  - "Qo'shni katak bilan birlashtirish" takes away one impost, not the whole row.
  - Fixed: undo right after dividing a cell blanked the page and lost the drawing; resizing a part of a balcony
    block was refused because the windows inside did not follow.
  - Why: equal parts to the impost axis give unequal glass, and exact sizes took several steps in a side panel.
- `adopt-profstroy-builder`, step 2 (the sash):
  - An impost can stand inside a sash (balcony door with a crossbar): "Bo'lish" asks "Romda" or "Tabaqa ichida".
  - "Tabaqa sozlamalari…": handle height (middle or mm from the bottom), opens outwards, mosquito net. A double click
    on a cell moves the hinges to the other side.
  - Shtulp between two sashes: no fixed post, its own profile in the cut list. New roles `shtulp`, `shtulp_count`, `net`.
  - Profile system: sash limits (min / max width and height), `shtulp_gap`, `shtulp_deduction`. A sash outside the
    limits is marked on the drawing, listed under it and printed on the PDF; saving is not stopped.
  - Chizma PDF: a table of sashes. Opening lines are now dashed for inwards and solid for outwards.
  - Constructions saved earlier keep their numbers: a test compares the engine with its output before this change.
  - Why: balcony doors and two-leaf windows without a post could not be drawn, and handle heights went by phone.
- `adopt-profstroy-builder`, step 3 (the drawing and the PDF):
  - Mitred corners, the handle with its height, cut size and name of the glass or panel in each cell. Both the editor
    and the PDF now say "Ichkaridan ko'rinish": left and right are as seen from the room.
  - "O'lchamlar": Hammasi / Umumiy / Yo'q. The PDF takes it as `?dims=all|overall|none`; in a Loyiha it is the menu
    next to "Chizma PDF".
  - The mosquito net mark "M" moved to the upper right corner on the PDF, where the editor has it.
  - Why: the sheet had no handles, glass had to be looked up by cell number, and nothing said which side it shows.
- `docs/reference/profstroy-method.md`: how ProfStroy 4 lets a user draw and how it derives sizes, restated for
  the konstruktor. Why: the next builder change is modelled on it.
- fix(platform) — Live updates (`/ws/live/`) on Redis: the channel layer's read timeout is now 15 s (connect 5 s).
  Why: redis-py 8's default 5 s read timeout equals channels_redis's 5 s blocking read, so an idle socket died
  with `TimeoutError: Timeout reading from 127.0.0.1:6379` (thousands a day in production) and missed events
  until the browser reconnected. Celery is not affected (kombu sets no read timeout, polls every 1 s).
- fix(telegram) — The Telegram listener's loop for the web app's calls had the same fault: a 10 s BLPOP with a
  5 s read timeout. It now reads for 15 s and logs a Redis error and goes on instead of dying.
  Why: the loop died silently after 5 s idle, its alive key expired, and the web app then opened a second
  connection with the same session, which the listener exists to prevent.

## 2026-12-16
- `add-drawing-sheet`:
  - Konstruktor draws sliding (razdvijnoy) openings: 2–8 panels from the centre, left or right, with a plan view; the
    engine gives their cut lengths, glass, beads and rail. New profile-system number `slide_overlap` and roles.
  - "Chizma PDF" for a Loyiha or one construction: drawings to scale with sizes and a title block, then bars per
    profile, cut list, glass and other materials, without prices. New dependency `reportlab`.
  - Size rows on the editor drawing no longer overlap when two splits sit side by side or above each other.
  - Why: a real Newton order could not be drawn, and drawings could not leave the program.

## 2026-11-20
- `add-user-guide`: Qo'llanma (/guide) — 37 chapters with 136 annotated screenshots: the Loyiha from draft to
  closing, Chizmalar (Konstruktor), CRM, Servis, Ta'minot, Ishlab chiqarish, Ombor, Kassa, Buxgalteriya, Xodimlar,
  Sozlamalar; each user sees the chapters of pages they may open. Pictures from local demo data via
  `scripts/guide_shots.py`. Telegram, telephony, company requisites and Claude tokens are left out (real data).
  Why: staff learned the system only by asking colleagues.
- `simplify-sidebar`: sidebar groups fold (one open at a time, the current page's group opens by itself);
  Sozlamalar and Tizim moved behind one "Sozlamalar" item that opens a page of cards. ~12 lines instead of ~40.
  Why: the menu was too long to scan.

## 2026-11-11
- `add-window-constructor`:
  - Konstruktor: a Loyiha's windows, doors and balcony blocks are drawn in the browser (templates, outer size,
    imposts, glass / panel / lambri, turn, tilt-turn, fortochka, door) with sizes and opening marks on the drawing.
  - Engine (Python, backend): cut lengths of frame, sash, impost and bead, glass sizes, rubber metres, hardware
    counts; live price while drawing. Formulas reused from the Romchi 2.0 logic handed over by the Romchi team.
  - Raskroy: all profiles of the Loyiha cut together onto 6.5 m bars (best fit, 5 mm saw) — bar count, plan per bar.
  - "Hisob-kitobga o'tkazish" fills the calculation (lines marked "chizmadan"; typed lines are kept); Loyiha items
    follow the constructions; MRP needs the exact materials of drawn Loyihas.
  - Profil tizimlari (Sozlamalar): workshop rules as numbers plus the map to price-list lines; "Rombo Termo 65"
    seeded and marked "sex tasdiqlamagan" until the workshop confirms it. ADR 0015 (proposed).
  - Why: sales typed 15–40 quantities per Loyiha by hand from a drawing; mistakes went into price, purchasing and the workshop.

## 2026-11-10
- `add-claude-mcp`:
  - Claude (MCP) endpoint `/api/v1/mcp/`: personal tokens (read / write, expiry, revoke), connect from claude.ai,
    Claude Desktop or Claude Code; Claude acts as the user through the real API, with the user's permissions.
  - Specs in the app: `manage.py specs_sync` copies `openspec/` into the DB; Tizim → Spetsifikatsiyalar; MCP spec tools.
  - Takliflar (fix ideas, TK-0001): filed from Claude or by hand, new → accepted → done / rejected, proposal.md draft.
  - Pages `mcp`, `specs`, `fix_ideas`; role "MCP tahlilchi"; Administrator gets all three. ADR 0014.
  - Why: staff want Claude to work in the ERP for them, and admins want it to check the system against the specs.
- OpenSpec sync: a scenario for every requirement, `add-service-maintenance` archived and merged into
  `specs/maintenance`, a test that fails on unmerged deltas. Why: `openspec validate` rejected the specs.

## 2026-11-07
- `add-service-maintenance`:
  - Servis module: masters (Ustalar) and service requests (Servis arizalari) with a status flow new → assigned →
    accepted → in progress → done → closed, warranty from the client's Loyiha, photos, report, rating.
  - Mijoz bot + Mini App: clients share their phone, leave a request with photos and location, follow it, rate it.
  - Usta bot + Mini App: masters get jobs with accept / decline, then start and finish them with a report.
  - Webhook or `manage.py service_bots` (polling); Mini Apps signed in by Telegram initData.
  - Why: after-sales calls were handled by phone and word of mouth, with no record of who fixed what.

## 2026-11-02
- fix(references) — A unit made inactive stays valid on products that already use it: they still save and
  their receipts still convert; only new choices are refused. Why: deactivating "m" blocked every product kept
  in metres.
- fix(tests) — On PostgreSQL each test restarts sequences after the table's last row, not at 1. Why: rows a
  migration seeds (units, references) collided with the next insert, so the unit and reference tests failed.
- `add-units-of-measure`:
  - Units-of-measure registry (Ma'lumotnomalar → O'lchov birliklari) with categories, ratios and aliases
    (шт → dona, м → m).
  - A product has a stock unit (locked once stock exists) and a purchase unit with a factor ("1 dona = 6.5 m"),
    replacing "Xarid karrasi".
  - Goods receipts convert to stock units: 10 bars = 65 m, not 10 m. A unit that doesn't convert is refused.
  - MRP counts orders and requests in stock units and asks for whole bars.
  - Why: audit #25, and price-list items (шт, м) and stock products (dona, m) had no link between their units.
- chore(deploy) — Production runs Redis (`redis-server`, localhost only), `rombo-erp-worker` (Celery worker +
  beat) and `rombo-erp-telegram` next to `rombo-erp`; unit files in `deploy/`. Why: scheduled jobs and live
  updates had nothing running them in production. The server (France) can't reach cbu.uz, so the USD rate
  job logs a timeout there; rates are entered by hand until a route from Uzbekistan exists.
- feat(accounting) — `CBU_RATES_AUTO` switches the automatic Central Bank rate off (false on production). The
  kurs page then says to enter the rate by hand and warns when today's USD rate is missing. Why: the
  production server can't reach cbu.uz; the old hint promised an automatic rate that never came.

## 2026-11-01
- `fix-writable-workflow-fields`:
  - Document status and workflow stamps can no longer be set by PATCH. A draft receipt could be made "posted"
    with no entry or stock; draft orders could skip the kassa gate; requests could skip approval.
  - Only a superuser grants or manages superusers.
  - A receipt can't list one order line twice or change its order.
  - Every row lock is `of=("self",)`: on PostgreSQL, posting kassa orders, receipts and stock moves failed
    with 500.
  - Why: audit 2026-11-01 (`docs/audit/2026-11-01-full-test.md`) and the first full test run on PostgreSQL.
- `add-celery-redis-docker`:
  - Celery + Redis run the scheduled jobs (CRM every minute, Central Bank USD rate at 09:10 / 18:10).
    `crm_worker` stays as the no-Redis fallback.
  - Docker images and `docker-compose.yml` for the whole stack.
  - Why: no retries or isolation in the old loop, no scheduler for the rate, same setup in dev and prod (ADR 0013).
- fix(projects):
  - The list shows "Jami summa" (order + service), the same as the card; its "Qarz" has a currency. The
    printed hisob-kitob's deal sum includes service, so "Остаток" adds up.
  - A typed avans can't exceed the total.
  - The avans from kassa is labelled "To'langan", and the ledger line "Faktura bo'yicha qoldiq".
  - Bulk "Bekor qilish" asks for the reason (bulk cancel always failed).
  - Why: audit #9–#12, #20, where the list, card and print showed different numbers.
- fix(kassa) — The summary's "this month" uses the Tashkent date. Why: a test that hardcoded October dates
  failed from 1 November.
- chore — Local dev database moved from SQLite to PostgreSQL 16 (`DATABASE_URL` in `backend/.env`). Tests restart
  PostgreSQL sequences before each test (`conftest._numbering_from_one`), so codes start at 00001 as on SQLite.
  Why: SQLite hides row-lock bugs that production (PostgreSQL) hits.

## 2026-10-31
- feat(auth) — Login page is a Rombo brand page: a dark panel with the red mark glowing over a window-frame
  lattice, ROMBO wordmark and tagline, no feature text; a minimal form with icons, eye toggle and Caps Lock
  warning. Why: the old right panel turned light blue with white text in dark mode and said too much.
- feat(projects) — Chizma files open in a viewer on the Loyiha card: images (click to zoom) and PDF (the
  browser's PDF viewer), ‹ › and arrow keys between files, "Yangi oynada ochish" and download; DWG / DXF /
  ZIP still download. Why: every drawing had to be downloaded to be seen.
- `guard-usd-rate` — A Loyiha's USD rate must be 1 000 – 50 000 so'm (API 400 and a form message), so a typo
  like 119 990 for 11 999 can't turn 48 000 000 so'm into 400$; contract amounts no longer break inside a
  number. LY-26-00008's rate corrected to 11 999.
- fix(projects) — Contract payment row: "Umumiy summa" is the Loyiha total (goods + services), and "Qoldiq" is
  total − advance, so the row always adds up (it showed the goods amount only: 40 000 000 − 48 000 000 = 0).
- brand — The Rombo mark in the ERP (sidebar, login, favicon) is brand red (`--color-brand`, light and dark
  steps); the interface accent stays blue.
- brand — The Rombo mark from the company's printed documents (three squares + a slanted block, "фабрика
  сборки окон и дверей") replaces the generic blue diamond: sidebar, login page, favicon, every printed
  document (hisob-kitob, contract, purchase order, PKO / RKO, reconciliation act), README and docs. One
  source: `components/Brand.tsx` and `frontend/public/brand/`.
- fix(accounting) — Hisob-faktura totals (Summa / QQS / Jami / Avans hisobga olinadi) span the whole footer
  row, one line each with the currency, instead of wrapping inside the narrow sum column.
- `simplify-production-moves` — Loyiha card menu "Ishlab chiqarish" with three one-step dialogs:
  1) Materiallarni berish — all remaining materials listed with quantity = min(remaining, stock), ticked,
  editable, extra products addable, one button posts them all; 2) Tayyor mahsulotni qabul qilish — cost from
  the Loyiha's 2010 split by count; 3) Mijozga yetkazish — finished goods in stock pre-filled. Failed lines
  are listed, the rest go through. Why: issuing one product at a time through the move form was slow and
  unclear.
- fix(ui) — Picker lists (`EntitySelect`) open at page level, so a table, scroll box or dialog around the
  field no longer cuts them off; they open upwards when there is no room below. Why: on the Loyiha
  "Materiallar" table only the first product was visible.
- `add-bom`, `add-project-materials`, `add-mrp` — Ishlab chiqarish: BOMs (Tarkib, `BM-`) per finished or
  semi-finished product with per-piece / per-m² quantities and waste, multi-level explosion, cycle check,
  versions when a confirmed Loyiha uses the BOM, planned cost per piece and per m²; BOM-lines Excel import.
  Products get the `yarim` category and a purchase multiple. A Loyiha item points to a product; its
  Materiallar (need / issued / remaining / requested / stock) freeze on confirm and drive "BOM'dan
  hisob-kitobga", a product-linked purchase request and draft chiqim moves. The MRP page nets open needs
  against stock, open orders and requests, rounds to the purchase multiple, serves the earliest deadline
  first and creates purchase requests; dashboard shows the shortage count. New app `mrp` (ADR 0012).
  Why: quantities were typed by hand at every step and purchasing ignored stock.
- `add-dashboard-analytics` — Bosh sahifa shows one section per module the user may open: Savdo,
  CRM, Ta'minot, Moliya, Buxgalteriya, Ombor, Xodimlar — KPI tiles that open the filtered list, 12-month bar
  charts with tooltips, legend and a table view, and ranked lists (top clients and suppliers, stock by
  category, idle stock, lead stages, departments). `GET /dashboard/` reads the ledger and documents only.
  Why: the director answered "how are we doing" by opening six pages.
- `add-list-tools` — Every list page gets an Excel menu (export the filter or the selected rows), row
  checkboxes and a batch bar (post, delete drafts, submit, approve / reject, cancel with a reason, change
  Loyiha status, archive, (de)activate). Excel import with a template and a dry-run check for Loyihalar,
  Mijozlar, Yetkazib beruvchilar, Xodimlar, Mahsulotlar, Ombor harakatlari and kassa orders; each row goes
  through the list's serializer and service (ADR 0011). Qoldiqlar exports too. Why: Excel copies were
  retyped, and documents were posted one by one.
- `improve-product-selection` — Purchase lines can be linked to a warehouse product: typing a line name
  on the request or order suggests products with code, category and stock, and the link carries to the
  order and the KR. A draft KR shows where each line will post (chosen, from the order, found by name, or
  a new product with a category select), so a wrong category guess is fixed before posting. Chiqim,
  yetkazish and ko'chirish pickers list only what the chosen warehouse holds, with the quantity.
  Why: buyers could not pick the product they buy, and finished goods were hard to find for delivery.
- `add-inventory` — Ombor: every movement of stock is one row of one table (`StockMove`, `OM-`): kirim
  (written by posting a KR, into the receipt's warehouse), chiqim to a Loyiha (Dt 2010 Kt 1010), ishlab
  chiqarish (Dt 2810 Kt 2010, valued at the Loyiha's work in progress), yetkazish (Dt 9110 Kt 2810),
  ko'chirish between warehouses and tuzatish (surplus 9390 / shortage 9430). Stock on hand and value are
  sums over posted rows at weighted average cost; no negative stock; cancel = storno. Products (`MH-`,
  created by the first KR that brings them), warehouses, "Qoldiqlar" page, KPI row, Loyiha card "Ombor"
  button and actions, KR warehouse picker. Form rows no longer overflow with long picker values. ADR 0010.
  Why: one place where kirim, chiqim and yetkazish live with products and amounts, agreeing with 1010 / 2810.

## 2026-10-30
- `add-breadcrumb-trail` — Odoo-style breadcrumbs across apps: following links from a Loyiha to its
  request, order, money request and RKO keeps a clickable trail at the top; a crumb or browser back returns
  and shortens it; the pager swaps the last crumb; the sidebar starts over. Why: the way back was lost
  between apps.
- `add-purchase-approvals-and-money-requests` — Multi-level approval of purchase requests: ordered steps,
  each decided by members of a role (Sozlamalar → Tasdiqlash bosqichlari), every decision stored and shown on
  the request; no steps = the old single approval. Money requests (Pul so'rovi `PS-`) in kassa: the buyer
  asks from the order ("Pul so'rash"), kassa approves or rejects, "Pul berish" opens a linked RKO and the
  request becomes paid when posted chiqims reach the amount. A purchase order is sent only after kassa
  approves its money (409 otherwise). "Xaridga yuborish" on the Loyiha card drafts a request from its
  hisob-kitob. Kassa now sits under procurement (ADR 0009). Dialogs scroll inside and keep their buttons
  on screen. Why: control before money leaves, and one click from the order to purchasing.
- `fix-currency-display` — Money on a USD Loyiha reads in USD first: the Buxgalteriya block shows
  "8 500 USD · 101 447 500 so'm" (converted at the Loyiha's `usd_rate`, else today's rate; `project_money`
  returns `currency`, `rate`, `*_cur`), every figure carries its currency, and `fmtMoney` keeps the decimal
  comma ("5 986,38 USD" was rendered "5 986 38 USD"). "To'lov qo'shish" opens the kirim on an account in the
  Loyiha currency with the contract rate, or converts to so'm and says so. `seed_kassa` adds "Valyuta kassasi"
  (USD, 5020). Why: a dollar order next to so'm ledger figures read as two different debts.
- `add-quick-create-client` — Mijoz picker on the Loyiha form creates clients inline, Odoo-style: typing an
  unknown name offers "«name» yaratish" (bare individual client) and "Yaratish va to'ldirish…" (popup with
  kind, name, phone, region, address, STIR); the new client is selected and its phone copied. `EntitySelect`
  gained `onCreate` / `onCreateEdit` for any picker. Why: sales left the order form to create the caller.
- `add-kassa` — Moliya: kassa and bank accounts (`CashAccount`, balance = ledger balance), one cash-order
  document for PKO / RKO / bank kirim / payment orders / transfers (`PKO-`, `RKO-`, `BK-`, `BT-`, `OT-`
  sequences), seeded payment purposes that decide the posting (customer → 4010 then 6310, supplier → 6010
  then 4310, expenses, salary, employee advance, founder loan, taxes), no overdraft, cancel = reversal,
  cash book per account and day, printable PKO / RKO forms. Loyiha `advance_amount` / `advance_date` are
  derived from posted customer payments once there is one; card gets "To'lovlar" and "To'lov qo'shish".
  Pages `kassa`, `cash_orders`, `cash_book`; role "Kassir". Why: money for orders was a typed number;
  now every so'm in and out is a document and a posting.
- `add-procurement` — Ta'minot: suppliers are clients of kind `supplier` with bank requisites and purchase
  terms (ADR 0008); purchase request `XS-` (from the hisob-kitob; submit → approve / reject, auto-approve for
  approvers), purchase order `XB-` per supplier with USD/UZS prices and rate, **send** step (print / email /
  other, who-when-how in chatter, lines locked after sending, first send moves a confirmed Loyiha to
  `procurement`), goods receipt `KR-` with partial receipts that posts `Dt 1010 / Dt 4410  Kt 6010` and eats
  the prepayment; order print page; Loyiha card "Xaridlar" block. Pages `procurement`, `purchase_approve`,
  `purchase_orders`, `goods_receipts`, `suppliers`. Why: AKFA orders lived in Excel and Telegram.
- `add-accounting` — Buxgalteriya: double-entry ledger on the NSBU 21 chart of accounts (seeded subset,
  accounts addressed by roles so a renumbering is a settings change — ADR 0007), immutable journal entries
  `BX-` with reversals, lock date and VAT settings on Company, exchange rates (manual + `fetch_cbu_rates`),
  customer / supplier invoices `HF-` posting revenue / expenses with VAT and automatic advance offsets,
  FX differences on settlement, reports (trial balance, account card, solishtirma dalolatnoma with print),
  balances as selectors for every other module, Loyiha money block and "Hisob-faktura chiqarish".
  Pages `accounting`, `accounts`, `invoices`, `accounting_reports`; role "Buxgalter".
  Why: one source of truth for every balance the ERP shows; the accountant stops keeping 1C on the side.
- Leaf apps add blocks to the Loyiha detail through `projects/extensions.register_detail_block` from their
  `AppConfig.ready()`, so `projects` never imports them (ADR 0004).
- `projects` and `clients` specs: requirements without scenarios got one (archive validation).

## 2026-10-29
- `add-crm-full-parity` — The rest of uzbridge's CRM: lead sources (website / ad forms, Yuboraman, amoCRM deals →
  leads), UTeL and Moi Zvonki (webhooks, history pull, Moi Zvonki click-to-call), call recordings copied to Google
  Drive, custom lead fields, tags, lost reasons per pipeline, editable task types, card setup, duplicates + merge,
  auto-assignment, bulk actions, board filters with presets, CRM and call analytics, notifications, live updates over
  WebSocket (Channels; `runserver` serves it), Telegram (employees' own accounts, chats, chat → client / lead),
  `crm_worker` and `telegram_listen` processes. Secrets in the DB are Fernet-encrypted (`FIELD_ENCRYPTION_KEY`; SIP
  passwords migrated). AI call analysis left out by the product owner's decision. Why: the user asked for uzbridge's
  CRM end to end.
- Fix: a Django `Http404` / `PermissionDenied` in an API view answered 500; now 404 / 403 in the error format.
- `add-calculation-and-contract` — Hisob-kitob on the Loyiha from price lists (Narxlar; Termo 306J seeded):
  snapshot prices, half-up line rounding (sample = 1 080), order amount derived from it with the USD rate.
  Printable hisob-kitob (sales sheet layout) and shartnoma (company sample text) to PDF. Company requisites,
  contract spec fields, client passport. Process map in docs/process-map.md.
  Why: the client's price comes from this sheet; one source for price, contract, and later the material list.
- `add-crm-telephony` — CRM ported from uzbridge: Voronka (kanban + list, editable stages), Lid card with
  tasks and chatter, "Loyiha ochish" turns a lead into a Mijoz + Loyiha. Telephony: PBX webhook (any
  IP-PBX), call log with stats, calls matched to leads/clients by number and written to their history, missed
  call → lead + call-back task, live call popup, browser softphone (JsSIP 3.10.1), per-user extensions.
  New "CRM" menu group. Why: leads and calls had no trace before the order; uzbridge already had it working.
- `add-client-map` — Clients have a map point (latitude/longitude, tracked in chatter); new CRM →
  "Mijozlar xaritasi" (`/crm/map`, page `client_map`): Leaflet + OSM opening on Samarqand, pins by kind or
  segment, grouped bubbles, popups with a link to the card, filters, list ↔ map in sync; `GET /clients/map/`.
  Client card gets a "Lokatsiya" pin picker that also reads pasted "lat, lng" / Google / Yandex / OSM links.
  Kind switch on the client card no longer widens the page at 375 px.
  Why: sales and installers plan visits by area; points come from Telegram links today.
- `add-loyiha-card-fields` — Loyiha card has every field of the sales order card: service/advance amounts
  with computed debt, sale date, phone, partner, sales channel, brand/product, location, mosquito net,
  dismantling, order lines (type · m² · count) with totals, drawings. Lock now covers only production fields.
  New Sozlamalar → Ma'lumotnomalar (channels, order types, brands, segments); client segment.
  Why: sales keeps the whole order in one card instead of Excel; MRP will read the lines.
- `add-chatter-and-uzbridge-design` — Chatter: every tracked record has a history (create, field changes,
  notes) with author and time; Loyiha status history moved into it (old rows migrated).
  Why: one place to answer "who changed what and why", same as uzbridge/Odoo.
- `add-chatter-and-uzbridge-design` — Frontend rebuilt on Tailwind v4 + lucide with uzbridge's tokens and
  kit; record pages get record pager, action bar with status track, smart buttons and a chatter column;
  light/dark theme. Why: first UI was too plain; uzbridge is the house style (ADR 0006).

## 2026-10-28
- `bootstrap-foundation` — Django + DRF backend: auth (JWT + revocation), roles × page CRUD
  permissions, users, employees, clients, Loyihalar with status workflow and history.
  Why: foundation for procurement and MRP; every document must hang off a Loyiha.
- `bootstrap-foundation` — React + Mantine frontend: login, permission-filtered navigation,
  list/form views with search and filters, role matrix, user access preview.
- Backend rebuilt from FastAPI prototype to Django + DRF. Why: product owner's choice; admin,
  migrations and conventions for a long-lived ERP (ADR 0001).
- Client name now requires ≥ 2 characters (found by tests).
