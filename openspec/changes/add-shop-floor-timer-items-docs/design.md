# Design: add-shop-floor-timer-items-docs

## D1. Timer = stored seconds + open stretches
`Operation.seconds_spent` is the sum of closed `TimeLog` durations, added when a log closes (pause, finish, or
closed by someone else's finish). The card's clock = `seconds_spent` + Σ(now − since) of its open logs; the board
response carries `now` (server time) and the tablet keeps the offset to its own clock.
Rejected:
- *Summing logs on every board read* — fine today, grows with history; the stored field costs one update per press.
- *Wall-clock time of the bosqich (first start → finish)* — counts nights and weekends; useless for labour.
- *A separate Timer model* (Odoo's productivity lines) — `TimeLog` already is one.

Two workers on one bosqich count twice (worker-time) — that is the labour the phase-4 reports need. The worker's
own stretch is shown separately on "Mening ishim".

## D2. Items = snapshot at opening, Konstruktor first
`WorkOrderItem (no, label, size_label, qty, construction?)` is written when the naryad opens:
- the Loyiha's constructions (not deleted, in their order): label = name or code + product type, size, `count`;
- else its item lines: "Termo 12.5 m²" × quantity.
`WorkOrder.qty` = Σ item qty (unchanged rule when there are no constructions).
Rejected:
- *Live link to ProjectItem* — the Loyiha's lines may be edited while the order is on the line; the workshop works
  from what was released. The construction FK is `SET_NULL`, so the drawing still opens while it exists.
- *One row per physical piece (serials)* — 40-piece orders would mean 40 taps; counts per item are enough.

## D3. Per-item counts, optional in the API
`OperationItem (operation, item, qty_done, qty_scrap)`; `Operation.qty_done/qty_scrap` stay as their sums (every
existing reader keeps working). Pause / finish accept `items: [{item, qty_done, qty_scrap}]`:
- given → each item ≤ its own left, totals = the sums;
- not given → the totals fill items in order (done first, then brak), so the one-tap finish and old clients work.
`TimeLog.items` keeps the per-item counts of that press for the history.

## D4. Documentation lives where it belongs
- Instructions belong to the Uchastka (same for every order): `Workstation.instructions` + `WorkstationFile`.
  Edited from the board by `shop_floor` create (the master), not in a settings page — the master is at the tablet.
- Drawings belong to the order: read through production endpoints that check `shop_floor` view and the switch,
  so a worker role needs no `projects` / `constructions` rights (no prices leak: the docs endpoint returns
  design, sizes and file names only).
- Production reads `konstruktor` (model + `drawing_pdf`) and `projects.ProjectFile`; both are reads, no writes.
  The direction stays leaf → hub; konstruktor never imports production.
Rejected: *per-item instructions* (no one would write them per order), *Odoo-style worksheet steps with
check-boxes* (later, if the workshop asks).

## D5. Drawing on the tablet = SVG, PDF as a button
The tablet draws the construction with Konstruktor's `WindowDrawing` (SVG, scales, works offline from the cached
response, no PDF viewer needed on Android). "PDF" downloads the same Chizma PDF the office prints.
