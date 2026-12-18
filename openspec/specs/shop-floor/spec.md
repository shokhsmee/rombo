# shop-floor Specification

## Purpose
Ish doskasi: the production workers' tablet board — Uchastkalar, naryadlar (one per Loyiha), their
bosqichlar and the workers' Boshlash / To'xtatish / Tugatish presses with time logs (add-shop-floor).

## Requirements

### Requirement: Shop-floor switch
`Company.shop_floor_enabled` (default off) SHALL open or close the shop floor for the whole company. While it is
off the board and operation endpoints SHALL answer 403 "Ish doskasi o'chirilgan", and no naryad SHALL be opened
automatically. `/auth/me/` SHALL report `shop_floor_enabled`.

#### Scenario: Switch off
- WHEN the switch is off and a worker with `shop_floor` view opens `GET /production/board/`
- THEN 403 with message "Ish doskasi o'chirilgan"

#### Scenario: Switch on
- WHEN an administrator sets `shop_floor_enabled` true on `PATCH /company/`
- THEN the same request answers 200 with the Uchastkalar

### Requirement: Shop-floor mode per user
`User.shop_floor_mode` SHALL mark users who land on the Ish doskasi in a minimal shell instead of the office ERP.
It is editable on the user form and reported by `/auth/me/`, which also gives the user's employee.

#### Scenario: Worker lands on the board
- WHEN a user with `shop_floor_mode` on, page `shop_floor` allowed and the switch on signs in
- THEN the app opens `/shop-floor` without the sidebar, and other routes redirect there

#### Scenario: Mode without the switch
- WHEN the same user signs in while the switch is off
- THEN the app shows the office shell as usual and no Ish doskasi item

### Requirement: Uchastkalar
Workstations SHALL have a name, order and active flag. A fresh database SHALL hold Kesish, Armirlash,
Payvandlash, Tozalash, Furnitura, Oynalash, Qadoqlash in that order.

#### Scenario: Seeded line
- WHEN `GET /production/workstations/` runs on a new database
- THEN seven Uchastkalar are listed in line order

### Requirement: Naryad
A naryad `NR-NNNNN` SHALL belong to one Loyiha, with quantity = Σ item pieces, a text snapshot of the items, and
one bosqich per active Uchastka in order, each planned for the naryad quantity. A Loyiha has at most one live
(not cancelled) naryad. It SHALL open automatically when the Loyiha moves to `production` while the switch is on,
and by hand (`POST /production/work-orders/ {project_id}`, needs `shop_floor` create) for a Loyiha in
`production`. `candidates/` lists Loyihas in production without a live naryad.

#### Scenario: Auto-open on production
- WHEN the switch is on and a confirmed Loyiha with Termo 12.5 m² × 4 and a door × 1 moves to production
- THEN a naryad for 5 pieces exists with seven bosqichlar planned for 5

#### Scenario: No naryad while off
- WHEN the switch is off and a Loyiha moves to production
- THEN no naryad is opened and the Loyiha is listed in `candidates/` after the switch is turned on

#### Scenario: Second naryad refused
- WHEN a naryad is opened by hand for a Loyiha that already has a live one
- THEN 409

### Requirement: Board
`GET /production/board/?workstation=<id>` SHALL return the Uchastkalar with queue counts, the current worker
(the user's employee), the worker's running jobs, and the queue of the chosen Uchastka: bosqichlar not done of
naryads not done or cancelled, by Loyiha deadline (none last) then naryad. Each card carries the Loyiha code and
name, items, planned / done / brak / left, the previous stage's done count, and who is working on it. No prices.

#### Scenario: Queue by deadline
- WHEN Loyiha A (deadline 20.12) and B (deadline 15.12) both have naryads
- THEN the Kesish queue lists B before A

### Requirement: Start, pause, finish
`POST /production/operations/{id}/start|pause|finish/` (needs `shop_floor` update) SHALL write through the
service, keep a time log per worker and update counts:
- start opens the worker's log; refused (409) when the worker already runs another job, the login has no employee,
  nothing is left, or the naryad is done or cancelled; a second worker may join a running bosqich.
- pause `{qty_done, qty_scrap, reason}` closes the worker's log with the counts; the bosqich is paused when nobody
  else is on it, done when the counts reach the plan.
- finish `{qty_done, qty_scrap}` closes the worker's log and the bosqich; done + brak must equal the plan,
  else 409 "Hali N dona qoldi"; other open logs on it are closed with zero.
- done + brak SHALL never exceed the plan (400).
- The naryad is in progress after the first start and done when every bosqich is done, with an event on the
  Loyiha's history.

#### Scenario: One tap finish
- WHEN a worker started Kesish of a 5-piece naryad and finishes with qty_done 5
- THEN Kesish is done with 5 done, the log has start and end times, and the next stage still waits

#### Scenario: Partial pause
- WHEN the worker pauses with qty_done 3, qty_scrap 1, reason "material"
- THEN Kesish is paused with 3 done, 1 brak, 1 left

#### Scenario: Finish short
- WHEN the worker finishes with 2 of the 5 pieces reported
- THEN 409 "Hali 3 dona qoldi"

#### Scenario: Two jobs at once
- WHEN a worker running Kesish of naryad A presses Boshlash on Kesish of naryad B
- THEN 409 and nothing changes

#### Scenario: Last stage closes the naryad
- WHEN Qadoqlash, the last bosqich, is finished
- THEN the naryad is done and the Loyiha's history says "Naryad NR-00001 bajarildi"

### Requirement: Live board
Every start, pause, finish, naryad opening or cancelling SHALL publish `{"type": "shop_floor"}` on `/ws/live/`
after the transaction commits; open boards refresh without reloading.

#### Scenario: Two tablets
- WHEN a worker presses Boshlash on the Kesish tablet
- THEN the master's board shows the card as Jarayonda within a second
