# Design: add-shop-floor-stages

The user said "just do it", so every choice below is the recommended default, written down so it can be changed.

## D1. The rule lives on the Uchastka and is read live
`Workstation.start_rule ∈ {free, after_previous, after_previous_done}`; a bosqich's rule is its Uchastka's rule at
the moment of the press or the read.
- New Uchastkalar default to `after_previous` (the usual line: welding cannot start before cutting has handed over
  frames). The migration adds the column with `free` for the seven seeded rows, then changes the default, so live
  naryads behave as today until the master switches a rule on.
- "Previous" = the nearest earlier bosqich of the same naryad (by `sequence`) whose Uchastka is still active.
  A bosqich of a switched-off Uchastka never blocks the line.
- Ready:
  - no previous bosqich, or the previous one is done → ready (a done previous with brak still opens the gate:
    the remake flow is later, and a gate that never opens is worse);
  - `free` → ready;
  - `after_previous` → ready while `prev.qty_done > this.qty_done + this.qty_scrap` (pieces are waiting);
  - `after_previous_done` → only when the previous bosqich is done.
- `after_previous` also caps a press: done + brak of one To'xtatish / Tugatish ≤ the pieces waiting
  (`prev.qty_done − this.qty_done − this.qty_scrap`), 400 "Oldingi bosqichdan N dona keldi". Without the cap a
  worker could start on two frames and "finish" five. The cap is on the totals, not per item (items are counted
  per bosqich, not handed over per item).
- Workers already on a bosqich keep working when it becomes "not ready" (they used up the waiting pieces); they can
  pause; nobody new can start.

Rejected:
- *Snapshot of the rule on each Operation* — the master switching gating on expects it to apply to the orders on
  the floor now, not to the next ones.
- *A rule per pair of Uchastkalar / a dependency graph (Odoo's "blocked by" per work order)* — the line is
  linear; one rule per stage covers "second appears after first", and a graph needs a routing editor nobody asked
  for yet.
- *Gating per item* — needs a hand-over per item; the counts are per bosqich today.

## D2. A waiting card is shown dimmed, below the ready ones
Options were: show only when pieces are waiting; hide; or show dimmed with "Kutilmoqda: Kesish 2/5".
Chosen: **dimmed, after the ready cards**, with the reason and no Boshlash button (a disabled "Kutilmoqda" tap).
- The worker sees what is coming (plan material, sharpen the saw) and why an order is not startable, instead of
  wondering where it went; the master answering "where is my order" sees the same thing.
- Ready work stays on top, so the first card is always the one to start; the station badge counts ready cards
  only (a dot shows waiting ones), so "3" still means "3 things you can do now".
- Hiding would make the queue jump and hide blocked work from the master on the tablet.
The service is still the authority: Boshlash on a waiting bosqich answers 409 with the same text. The Umumiy
matrix shows such a cell as "kutadi".

## D3. Quality checks copy templates, Odoo-style
`QualityCheckTemplate (workstation, title, kind, unit, min_value, max_value, required, sort_order)` and
`QualityCheck (operation, template?, title, kind, unit, min_value, max_value, required, sort_order, result,
value, note, checked_by, checked_at)`.
- Copied when the naryad opens (like the items, design D2 of phase 2): the check keeps the text and limits it was
  done against, so editing a template never rewrites history; the template FK is `SET_NULL`.
- A template added later is copied into bosqichlar of live naryads that have not started (pending, nothing done)
  — otherwise the master sets up a checklist today and nothing on the floor shows it. Editing or deleting a
  template does not touch existing checks.
- Kinds: `check` → the worker taps Ha (pass) or Yo'q (fail); `measure` → the worker enters a number; pass when
  inside [min, max] (either bound may be empty), else fail.
- Result `""` (open) / `pass` / `fail`. A fail needs a note (400 on `note`). It is written to the Loyiha's history
  ("NR-00001 · Payvandlash: sifat — «Diagonal» 4 mm (ruxsat 0–2): izoh") and the Umumiy cell shows a red mark, so
  the master sees it without opening the card.
- A check may be re-recorded until its bosqich is done (re-measure after a fix); after that 409.
- Who: `checked_by` is the user (the master may check without being an employee); needs `shop_floor` update, no
  open time log (the master checks a card without "starting" it).
- Tugatish is refused (409 "Sifat nazorati to'liq emas: Diagonal, Rezina") while a **required** check is open.
  A failed check with its note does not block: the worker reported it, the master decides (Odoo's alert model).
  A To'xtatish whose counts would complete the bosqich is a finish and gets the same 409; a plain pause needs no
  checks.
- One-off check on one naryad's bosqich (`POST /operations/{id}/checks/`, `shop_floor` create): the master adds
  "Mijoz rangini tekshiring" to this order only. Small, so included.

Rejected:
- *Checks per piece or per item* (Odoo's per-quantity checks) — 40 pieces × 4 checks = 160 taps; per bosqich is
  what a workshop fills in. Per item later if asked.
- *Photo checks now* — needs camera capture, storage and a viewer on the card; later, the `kind` field leaves room.
- *Failed check blocks Tugatish* — the worker would be stuck until the master comes; the note + history entry gets
  the master's attention without stopping the line.
- *Live link to templates (no copy)* — a changed tolerance would silently change finished orders' records.

## D4. Settings page reuses `shop_floor`
`/settings/workstations` and `/settings/workstations/:id` need `shop_floor` view; saving needs `shop_floor`
create (the master's right, as for instructions in phase 2); delete needs `shop_floor` delete. No new page key:
a separate key would let someone configure stations without seeing the board, which nobody needs, and every role
would have to be re-granted.
- Order: ↑ / ↓ on the list (`POST /workstations/reorder/ {ids}` writes 10, 20, 30…). Drag-and-drop rejected for
  now — the line has ~7 rows, two buttons are enough and work on a tablet. Order and active apply to naryads
  opened afterwards (a naryad's route is its bosqichlar at opening); the start rule and checks of not-started
  bosqichlar apply at once (D1, D3).
- The checklist is a nested list on the Uchastka form, saved with it (`checks: [...]`, rows matched by `id`,
  missing rows deleted), like the Profil tizimi price mapping.
- The Uchastka gets `TRACK` (name, order, active, start rule) and a chatter; template changes are one event.
