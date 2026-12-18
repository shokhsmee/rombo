# Design: add-shop-floor

## D1. The switch: company-wide on/off + a per-user landing flag; access stays with roles
Three questions hide in "a setting for opening the shop floor or not":
1. *Does the company use the shop floor at all?* → `Company.shop_floor_enabled` (Sozlamalar → Kompaniya), off by
   default. Off hides the menu item, the board API answers 403 "Ish doskasi o'chirilgan", and moving a Loyiha to
   production opens no naryad. This is the switch the owner asked for: one place, one click.
2. *Who may use it?* → the role matrix, page `shop_floor`, like every other page. A worker's role gets view +
   update; a master's gets create/delete too.
3. *Who lands on it instead of the office ERP?* → `User.shop_floor_mode`. It is about the person (or the tablet's
   login), not the job title: a master with the same role may want the full ERP on a PC.

Rejected:
- **Per-role "shop floor" flag.** Duplicates the matrix (the role already says the page is allowed) and a user with
  two roles (worker + warehouse) would get a contradictory answer.
- **Only per-user, no company switch.** The owner asked to open/close the feature as a whole; turning it off
  would mean editing every worker.
- **Company switch inside `effective_permissions`** (drop `shop_floor` from everyone's rights when off). Neat for
  the frontend, but `access` would import `company`, against the dependency direction, and a role editor would see
  rights that silently do nothing. The board views check the switch themselves (`ShopFloorEnabled`).

## D2. Unit of work: one naryad per Loyiha, one bosqich per Uchastka
Phase 1 tracks a Loyiha through the line as a batch: quantity = Σ `ProjectItem.quantity` (pieces), a text
snapshot of the items for the card. Each Uchastka reports how many of those pieces it finished.

Rejected for phase 1:
- **A naryad per Loyiha item / per construction.** More precise (a door and a window take different routes), but
  `ProjectItem` rows are re-created on every edit, and constructions belong to `konstruktor`, which other
  sessions are changing. Phase 2 adds routes per product type; per construction can follow once phase 1 is in use.
- **One record per physical piece (serial numbers).** Too much tapping for a PVC line making dozens per day.

## D3. Route = all active Uchastkalar in order
Seeded PVC line: Kesish, Armirlash, Payvandlash, Tozalash, Furnitura, Oynalash, Qadoqlash. The naryad copies the
active stations at opening time, so later station edits do not rewrite running naryads.
Rejected: routes per product type now — no data yet to say which types skip which station (open question).

## D4. Soft flow between stages
A bosqich may start even if the previous stage has reported nothing; the card shows "Oldingi: Kesish 3 / 10" in a
warning tone. Each bosqich caps at the naryad quantity: done + brak ≤ planned.
Rejected: hard gating (done ≤ previous stage's done). Workers forget to press; a hard gate would stop the line
on a missing tap. Phase 2 can turn gating on per Uchastka.

## D5. Buttons and their rules (the state machine)
Operation status: `pending` (Navbatda) → `running` (Jarayonda) ⇄ `paused` (To'xtatilgan) → `done` (Tayyor).
- **Boshlash**: the worker opens a time log. Refused when the worker already has a running job elsewhere
  ("Avval «…» ishini to'xtating"), when nothing is left, or the naryad is done/cancelled. A second worker may join
  a running bosqich (two welders at one machine).
- **To'xtatish** (pause): closes the worker's log with a partial count, brak and a reason (Tanaffus, Material yo'q,
  Uskuna buzildi, Boshqa). The bosqich is `paused` when no one else is still on it. If the counts reach the plan,
  it is `done`.
- **Tugatish** (finish): closes the worker's log with the rest. Done + brak must reach the plan, else 409 "Hali N
  dona qoldi — qisman bo'lsa «To'xtatish»"; the dialog proposes exactly the rest, so one tap finishes. Other
  workers' open logs on that bosqich are closed with zero (their time still counts).
- The worker is `request.user.employee`. A login without an employee card cannot press (409 "Loginingiz xodimga
  bog'lanmagan"). Phase 3 replaces this with a PIN on shared tablets.
- Naryad status follows its bosqichlar: `planned` → `in_progress` on the first start → `done` when all are done
  (a line in the Loyiha's history); `cancelled` by hand (delete) while nothing has started.

## D6. Writes, concurrency and live updates
All writes in `production/services.py`, `@transaction.atomic`, the operation row locked
(`select_for_update`) so two taps on two tablets cannot both take the last piece. Counts on `Operation` are
denormalized sums of its time logs (the board reads one row per card). After commit, `realtime.publish(
{"type": "shop_floor", "operation_id", "work_order_id"})` goes to everyone; `lib/live.ts` invalidates
`["production"]` (debounced). Publishing never fails a press.

## D7. Opening naryads without `projects` importing `production`
`ProductionConfig.ready()` registers a `projects.extensions` status listener (as MRP does): on `→ production`,
when the switch is on and the Loyiha has no live naryad, open one. The hub stays unaware of `production`.
Loyihas already in production when the switch is turned on: "Naryad ochish" lists them
(`GET /production/work-orders/candidates/`).

## D8. Minimal shell
`/shop-floor` lives outside the office `Shell`: `ShopFloorShell` = top bar (Rombo mark, "Ish doskasi", clock,
live dot, user, Chiqish) and the board. A user in shop-floor mode is redirected there from any other route.
Others open it from the sidebar (Ishlab chiqarish → Ish doskasi) and get a "back to ERP" link.
Tablet ergonomics: buttons ≥ 56 px high, numbers via +/− steppers and big inputs (gloves, no keyboard hunting),
light theme by default, no hover-only controls.

## D9. Naming in the code
App `production` (already named in AGENTS.md's dependency line: `projects ← procurement / mrp / production`).
Models in English (`Workstation`, `WorkOrder`, `Operation`, `TimeLog`), labels in Uzbek.
