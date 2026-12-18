# Proposal: add-shop-floor-stages

## Why
The user, after phase 2 of the Ish doskasi (dictated, 2026-12-18): "Now you generate a stage, but we should add the
stages with names and configurations. And orders are appearing all stages at once. But there would be kind of
cases like second stage would be appear after first stage is completed. We should add this kind of blockers also,
and for all stages add checklist for datas like Sifat nazorati at Odoo … Just do it."

Today:
- Uchastkalar (stages) can be changed only through the API, Django admin or the Ko'rsatma sheet on the board.
- Every bosqich of a naryad is on its Uchastka's queue as soon as the naryad opens: Payvandlash sees an order that
  Kesish has not cut yet, and a worker may "finish" pieces that never reached him.
- There is no quality control: nothing asks the worker to measure the diagonal or check the seal before Tugatish.

This closes two items of the phase-2 backlog ("gating per Uchastka", "Uchastkalar settings page") and adds Odoo's
Quality Control Points in a shop-sized form.

## What changes
- **Settings page** Sozlamalar → Ishlab chiqarish → **Bosqichlar (Uchastkalar)** (`/settings/workstations`): list
  in line order with ↑/↓ reordering, and a form per Uchastka: name, order, active, start rule, instructions and
  files (phase 2), and the Sifat nazorati checklist. Seen with `shop_floor` view, changed with `shop_floor`
  create (no new page key). The Uchastka gets a chatter and tracked fields.
- **Start rule (blockers)** `Workstation.start_rule`:
  - `free` — the bosqich can start at once (phase-1 behaviour);
  - `after_previous` — it can start only while the previous bosqich has handed over pieces this one has not
    used yet; a press may count no more pieces than have arrived;
  - `after_previous_done` — it can start only once the previous bosqich is done.

  New Uchastkalar default to `after_previous`; the seven seeded ones stay `free` (migration), so live behaviour
  changes only when the master switches a rule on. The backend refuses Boshlash with 409 "Kutilmoqda: Kesish 2/5".
  The board shows a waiting card dimmed under the ready ones with the reason, the station badge counts only ready
  work, and the Umumiy matrix marks such cells "kutadi".
- **Sifat nazorati (quality checks)**:
  - `QualityCheckTemplate` per Uchastka: title, kind (`check` = ha / yo'q, `measure` = number with unit and
    min / max), required flag, order. Edited on the Uchastka form.
  - When a naryad opens every bosqich copies its Uchastka's templates into `QualityCheck` rows (result, value,
    note, who, when). Templates added later reach bosqichlar of live naryads that have not started yet.
  - The card shows "Sifat nazorati 2/4"; its sheet lets the worker tick checks and enter measures; a measure
    outside min / max fails and shows red. A failed check needs a note, and is written to the Loyiha's history
    so the master sees it; the Umumiy cell shows a red mark.
  - Tugatish (and a To'xtatish that would complete the bosqich) is refused with 409 "Sifat nazorati to'liq emas:
    …" while a required check is open. A plain pause does not need the checks.
  - The master (`shop_floor` create) may add a one-off check to one naryad's bosqich from the card.
- Existing naryads: no checks are created by the migration (no templates exist yet); rules default to `free`.

## Impact
- Backend: `apps/production` — models (`Workstation.start_rule`, `QualityCheckTemplate`, `QualityCheck`),
  migration 0005, services (gating, checks, template sync, reorder), selectors (board readiness, checks on cards,
  overview), serializers, views, admin, tests; `apps/chatter/views.CHATTER_PAGES` gets `production.workstation`.
- Endpoints: `GET|POST|PATCH|DELETE /production/workstations/` now carry `start_rule`, `checks`, `files`;
  `POST /production/workstations/reorder/`; `POST /production/operations/{id}/checks/` (add one, `shop_floor`
  create) and `POST /production/operations/{id}/checks/{cid}/` (record, `shop_floor` update).
- Frontend: `modules/production` — `WorkstationsListPage`, `WorkstationFormPage`, `QualitySheet`, gating on the
  board; route + Sozlamalar card; Qo'llanma chapter.
- Tables: `production_qualitychecktemplate`, `production_qualitycheck`; column `production_workstation.start_rule`.

## Out of scope (later)
Photo checks, routes per product type (which Uchastkalar a product skips), per-item gating, brak remake, a
naryad record page with the quality history — see tasks.md.
