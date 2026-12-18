# Change: add-shop-floor  (status: phase 1 implemented — 2026-12-18; phases 2–4 proposed)

## Why
The factory floor is invisible to the ERP. A Loyiha goes "Ishlab chiqarishda" and the next thing the program
hears is "Tayyor", typed by an office user. Nobody can answer "where is MJ-00123 now?", "what does the welding
station do next?" or "how much scrap did we make this week?" without walking into the workshop.

The user (2026-12-18): build a shop-floor screen for the production workers, helpful for a manufacturing
company, with a setting that opens the shop floor or keeps it closed; Uzbek name like "doska".

## What exists today (read before planning)
- **No work orders, operations or workstations.** Production is tracked only by the Loyiha status
  (`draft → confirmed → procurement → production → ready → delivered → closed`, `projects.TRANSITIONS`).
- **MRP** (`apps/mrp`): BOMs (Tarkib), the Loyiha's frozen material list, the net-requirements plan, and
  one-step stock moves: materials to production (Dt 2010), finished goods in (2810), delivery (9110).
- **Konstruktor** (`apps/konstruktor`): drawings of each Loyiha, the Raskroy (cut plan) and its print sheet,
  profile offcuts. A drawn Loyiha's `ProjectItem`s are derived from its constructions.
- **Workers**: `employees.Employee` (department, position, optional `user` login). Users get pages through roles
  (`access.registry` + `RolePermission`).
- **Realtime**: `apps.core.realtime.publish()` → `/ws/live/` → `lib/live.ts` refreshes React Query keys.

## Name
**"Ish doskasi"** — the menu item and the page title. It is short, says "work board" in plain Uzbek and matches
the user's "doska". Alternatives considered: "Sex doskasi" (good, but "sex" also reads as the building),
"Sex ekrani" (sounds like a TV), "Ish navbati" (only the queue, not the buttons). Inside the page:
**Naryad** = work order (the word the workshop already uses), **Bosqich** = operation, **Uchastka** =
workstation. To be confirmed with the workshop (see open questions).

## What changes — in phases

### Phase 1 — the smallest useful slice (this change, implemented)
- **Switch** (Sozlamalar → Kompaniya → "Ish doskasi"): `Company.shop_floor_enabled`, **off by default**.
  Off → the menu item is hidden, the page shows "o'chirilgan", the board API answers 403, and no naryad is opened.
- **Shop-floor mode per user** (Sozlamalar → Foydalanuvchilar → "Ish doskasi rejimi"): `User.shop_floor_mode`.
  With the switch on and the `shop_floor` page allowed, the user lands straight on `/shop-floor` in a minimal
  full-screen shell (logo, clock, name, live dot, exit) — no sidebar, no other pages.
- **Uchastkalar** (workstations): table `production.Workstation`, seeded with the PVC line
  Kesish → Armirlash → Payvandlash → Tozalash → Furnitura → Oynalash → Qadoqlash.
- **Naryad** (`production.WorkOrder`, `NR-00001`): one per Loyiha, quantity = Σ item pieces, a snapshot of the
  items ("Termo 12.5 m² × 4"), the Loyiha's deadline. Opened **automatically** when a Loyiha moves to
  "Ishlab chiqarishda" (while the switch is on), or by hand ("Naryad ochish") for Loyihas already in production.
  It gets one **Bosqich** (`production.Operation`) per active Uchastka, in order.
- **Ish doskasi page** (`/shop-floor`, tablet-first): pick the Uchastka (the tablet remembers it), see its queue
  ordered by deadline as big cards (Loyiha code and name, items — no prices, progress `6 / 10`, previous stage's count,
  who is working). Big buttons: **Boshlash**, **To'xtatish** (with quick reasons and a partial count),
  **Tugatish** (count done and brak/scrap, defaulting to "all the rest"). "Mening ishim" shows the worker's
  running job on top.
- **Every press** goes through `production/services.py`, writes a **time log** (`production.TimeLog`: worker,
  start, end, done, scrap, pause reason) and publishes `{"type": "shop_floor"}` on `/ws/live/`, so every open
  board and tablet refreshes within a second.
- When the last stage is finished the naryad is "Tayyor" and the Loyiha's history says so.
- Page key `shop_floor` "Ish doskasi" (group "Ishlab chiqarish"): view = see the board, update = press the
  buttons, create = open a naryad, delete = cancel one. Seed role **"Sex ishchisi"** (view + update);
  Administrator gets all.

### Phase 2 — the master's view (next)
- "Naryadlar" list + record page (RecordPage, chatter): progress per stage, time per stage and worker, scrap.
- Priority: the master drags the queue order; "urgent" flag.
- Route per product type (a door skips Armirlash; aluminium has its own line); stage gating per Uchastka
  (hard "wait for the previous stage" where the workshop wants it).
- Brak → "qayta ishlash": scrapped pieces re-enter the first stage as a remake.
- Option: the last stage finished moves the Loyiha to "Tayyor" (asked, not assumed).

### Phase 3 — the tablet at the station
- Shared tablet: one login per Uchastka, workers identify with a 4-digit PIN or their badge QR
  (`Employee.pin_hash`); the log is the worker's, not the tablet's.
- The construction drawing and the Raskroy bars of this Loyiha on the card (Konstruktor print sheet, read-only).
- Offline tolerance: presses queue in the browser when Wi-Fi drops and replay in order.

### Phase 4 — numbers
- Dashboard: output per day per Uchastka, scrap %, downtime by pause reason, lead time per Loyiha.
- Labour per Loyiha from time logs (piece-rate pay is a separate question for accounting).

## Impact (phase 1)
- New app `apps/production` (after `mrp` in INSTALLED_APPS): models `Workstation`, `WorkOrder`, `Operation`,
  `TimeLog`; services; selectors; API; tests; migrations `0001_initial`, `0002_seed_stations_and_role`.
- `company`: `Company.shop_floor_enabled` (migration `0004_shop_floor_enabled`).
- `users`: `User.shop_floor_mode` (migration `0002_shop_floor_mode`); `/auth/me/` adds `shop_floor_mode`,
  `shop_floor_enabled`, `employee`.
- `access.registry`: page `shop_floor`. `core seed`: role "Sex ishchisi", Administrator gets `shop_floor`.
- `chatter`: `production.workorder` → `shop_floor`.
- Endpoints: `GET /production/board/`, `POST /production/operations/{id}/start|pause|finish/`,
  `GET/POST/DELETE /production/work-orders/`, `GET /production/work-orders/candidates/`,
  `GET/POST/PATCH /production/workstations/`.
- Frontend: `modules/production/` (`api.ts`, `ShopFloorPage.tsx`, `ShopFloorShell`), route `/shop-floor`, menu item,
  `lib/live.ts` refresh, Company and User form toggles, Qo'llanma line.
- Existing data: nothing changes until the switch is turned on.

## Out of scope (phase 1)
- Stock moves from the floor (materials issue, finished goods in) — MRP's one-step moves stay where they are.
- Pay, piece rates, attendance.
- Moving the Loyiha status automatically.
