# Proposal: add-shop-floor-timer-items-docs

## Why
After phase 1 went live (2026-12-18) the user asked for the board to work more like Odoo's Shop Floor:

1. **Timer** — a running clock on each card that starts at Boshlash, stops at To'xtatish and continues at
   Davom ettirish, so the worker and the master see how long a job has taken.
2. **Item selector** — an order has items 1, 2, 3, 4 (each window / door). The worker marks what was done per item,
   not only a piece count for the whole naryad.
3. **Documentation** — what Odoo calls the worksheet: the worker opens, from the card,
   - the Uchastka's instructions (text written by the master, plus PDF / photos),
   - the drawing of the order's items (Konstruktor drawing and the Loyiha's uploaded chizma files),
   - a short how-to of the board itself for new workers.

The user's answers (2026-12-18): timer on each card; the 1-2-3-4 selector = "which item of the order"; all three
kinds of documentation.

## What changes
- **Timer**: `Operation.seconds_spent` — worker-seconds of closed time logs (two workers for 10 min = 20 min).
  The card shows spent + the running stretches, ticking every second; the worker's own stretch is shown on
  "Mening ishim". The board sends the server time so a tablet with a wrong clock still counts right. The overview
  cell shows the time too.
- **Items**: a naryad gets `WorkOrderItem` rows numbered 1…n — the Loyiha's Konstruktor constructions (name, size,
  count) when it has any, else its item lines (product type, m², quantity). Each bosqich keeps per-item counts
  (`OperationItem`). To'xtatish / Tugatish take optional per-item counts; without them the counts fill items in
  order (old clients and the one-tap finish keep working). Cards show items as chips "1 · 2/3".
- **Instructions**: `Workstation.instructions` (text) and `WorkstationFile` (PDF / image, 25 MB). Shown in a
  "Ko'rsatma" sheet from the card and the station bar; a user with `shop_floor` create edits them there.
- **Drawings**: `GET /production/work-orders/{id}/docs/` returns the items with their construction's design (drawn
  on the tablet with the Konstruktor `WindowDrawing`), and the Loyiha's files; the Chizma PDF and the files
  download through production endpoints, so a worker needs only `shop_floor`, not `projects` / `constructions`.
- **Help**: a "Yordam" sheet in the board frame — what each button does, in the workers' words.
- Existing naryads get their items and spent time by a data migration.
- OpenSpec: `add-shop-floor` (phase 1, shipped) is archived; its later-phase backlog and open questions move here.

## Impact
- Backend: `apps/production` (models, migrations 0003–0004, services, selectors, serializers, views, urls, tests).
  Reads `konstruktor.Construction` and `konstruktor.services.drawing_pdf`, and `projects.ProjectFile` (read only).
- Endpoints: `GET /production/work-orders/{id}/docs/`, `GET …/drawing/`, `GET …/files/{fid}/`;
  `GET|POST /production/workstations/{id}/files/`, `GET|DELETE …/files/{fid}/`; pause / finish accept `items`.
- Frontend: `modules/production` (timer, item chips and steppers, Ko'rsatma / Chizma / Yordam sheets);
  `modules/projects/FileViewer` takes an optional loader so the board can reuse it; Qo'llanma chapter.
- Tables: `production_workorderitem`, `production_operationitem`, `production_workstationfile`; columns
  `production_operation.seconds_spent`, `production_workstation.instructions`, `production_timelog.items`.

## Out of scope (still later)
Naryad record page, queue priority, routes per product type, brak remake, PIN login, offline presses, reports —
see tasks.md.
