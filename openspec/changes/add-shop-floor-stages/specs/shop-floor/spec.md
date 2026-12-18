## MODIFIED Requirements

### Requirement: Uchastkalar
Workstations SHALL have a name, order, active flag, start rule, instructions (text), files (PDF or image, at most
25 MB) and a quality checklist. A fresh database SHALL hold Kesish, Armirlash, Payvandlash, Tozalash, Furnitura,
Oynalash, Qadoqlash in that order. They SHALL be listed and read with `shop_floor` view and created, changed and
reordered with `shop_floor` create, on the page Sozlamalar → Bosqichlar (`/settings/workstations`). Order and
active apply to naryads opened afterwards.

#### Scenario: Seeded line
- WHEN `GET /production/workstations/` runs on a new database
- THEN seven Uchastkalar are listed in line order, each with start rule `free`

#### Scenario: New Uchastka waits by default
- WHEN a user with `shop_floor` create posts an Uchastka "Laminatsiya" without a start rule
- THEN it is saved with start rule `after_previous`

#### Scenario: Worker cannot change the line
- WHEN a user with `shop_floor` view and update only patches an Uchastka or posts `reorder/`
- THEN 403

#### Scenario: Reorder
- WHEN the master posts `reorder/` with the ids of Armirlash, Kesish, …
- THEN the list comes back with Armirlash first, and the next naryad's first bosqich is Armirlash

#### Scenario: Master writes instructions
- WHEN a user with `shop_floor` create patches Kesish with instructions and uploads `kesish.pdf`
- THEN the board's Kesish entry carries the text and the file, and a worker can download the file

### Requirement: Board
`GET /production/board/?workstation=<id>` SHALL return the Uchastkalar with the count of ready and waiting cards,
the current worker (the user's employee), the worker's running jobs, and the queue of the chosen Uchastka:
bosqichlar not done of naryads not done or cancelled — ready ones first, then waiting ones, each by Loyiha
deadline (none last) then naryad. Each card carries the Loyiha code and name, items, planned / done / brak / left,
the previous stage's done count, whether it is ready and why not, its quality checks, and who is working on it.
The overview SHALL mark waiting bosqichlar and those with a failed check. No prices.

#### Scenario: Queue by deadline
- WHEN Loyiha A (deadline 20.12) and B (deadline 15.12) both have naryads
- THEN the Kesish queue lists B before A

#### Scenario: Waiting card
- WHEN Armirlash has rule `after_previous` and Kesish of a 5-piece naryad has done 2 of which Armirlash used 2
- THEN the Armirlash card is not ready with "Kutilmoqda: Kesish 2/5", listed after the ready cards, and the
  overview cell is marked waiting

### Requirement: Start, pause, finish
`POST /production/operations/{id}/start|pause|finish/` (needs `shop_floor` update) SHALL write through the
service, keep a time log per worker and update counts:
- start opens the worker's log; refused (409) when the worker already runs another job, the login has no employee,
  nothing is left, the naryad is done or cancelled, or the bosqich is waiting (start rule); a second worker may
  join a running bosqich.
- pause `{qty_done, qty_scrap, reason}` closes the worker's log with the counts; the bosqich is paused when nobody
  else is on it, done when the counts reach the plan.
- finish `{qty_done, qty_scrap}` closes the worker's log and the bosqich; done + brak must equal the plan,
  else 409 "Hali N dona qoldi"; other open logs on it are closed with zero.
- done + brak SHALL never exceed the plan (400), nor, under `after_previous`, the pieces handed over and not yet
  used (400 "Oldingi bosqichdan N dona keldi").
- finishing a bosqich — by finish or by a pause that reaches the plan — SHALL be refused (409 "Sifat nazorati
  to'liq emas: …") while a required quality check of it is open.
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

## ADDED Requirements

### Requirement: Start rule
Each Uchastka SHALL have a start rule: `free` (startable at once), `after_previous` (startable while the previous
bosqich of the naryad has handed over pieces this one has not used: `prev.qty_done > done + brak`) or
`after_previous_done` (startable once the previous bosqich is done). The previous bosqich is the nearest earlier one
whose Uchastka is active; a bosqich with no previous one, or whose previous one is done, is always startable. The
rule is read when the press happens, so changing it applies to naryads already on the floor. New Uchastkalar
default to `after_previous`; Uchastkalar existing before this change keep `free`.

#### Scenario: Free stage starts at once
- WHEN Armirlash has rule `free` and Kesish has done nothing
- THEN a worker can start Armirlash

#### Scenario: Waits for pieces
- WHEN Armirlash has rule `after_previous` and Kesish has done nothing
- THEN Boshlash on Armirlash answers 409 "Kutilmoqda: Kesish 0/5"
- AND after Kesish pauses with 2 done, Armirlash starts

#### Scenario: Press capped by hand-over
- WHEN Kesish handed over 2 pieces and the Armirlash worker pauses with qty_done 3
- THEN 400 "Oldingi bosqichdan 2 dona keldi"

#### Scenario: Waits for the whole previous stage
- WHEN Armirlash has rule `after_previous_done` and Kesish has done 4 of 5
- THEN Boshlash on Armirlash answers 409; after Kesish is done it starts

### Requirement: Quality checklist
Each Uchastka SHALL have a checklist of templates: title, kind (`check` = yes / no, `measure` = number with unit
and optional min / max), required flag, order; edited with the Uchastka (`checks` on its endpoint). When a naryad
opens, every bosqich SHALL get a copy of its Uchastka's templates as quality checks. A template added later SHALL be
copied into bosqichlar of live naryads that have not started; editing or deleting a template SHALL NOT change
existing checks. A user with `shop_floor` create MAY add a one-off check to one bosqich.

#### Scenario: Checks copied on opening
- WHEN Kesish has templates "Uzunlik" (measure, mm, 0–1, required) and "Burchak 45°" (check) and a naryad opens
- THEN its Kesish bosqich has two open checks with those titles, limits and flags

#### Scenario: Template reaches waiting orders
- WHEN the master adds a template to Payvandlash while a naryad's Payvandlash bosqich has not started
- THEN that bosqich gets the new check; a bosqich already started does not

#### Scenario: One-off check
- WHEN a user with `shop_floor` create posts a check "Rangini tekshiring" to one bosqich
- THEN only that bosqich has it; a worker without create gets 403

### Requirement: Recording a check
`POST /production/operations/{id}/checks/{cid}/ {result | value, note}` (needs `shop_floor` update) SHALL record a
check: `check` kind takes `pass` or `fail`; `measure` kind takes a value and passes when it is inside min / max.
A failed check SHALL need a note (400) and SHALL be written to the Loyiha's history. Who and when are kept. A check
can be recorded again until its bosqich is done (409 after). Required checks that are open SHALL block finishing
the bosqich; a failed check with its note does not block, and a pause that does not complete the bosqich needs no
checks.

#### Scenario: Measure fails
- WHEN the worker enters 4 for "Diagonal farqi" (mm, 0–2) without a note
- THEN 400 on `note`; with a note the check is failed, the card shows it red and the Loyiha history mentions it

#### Scenario: Required check blocks Tugatish
- WHEN a required check is open and the worker presses Tugatish with all pieces
- THEN 409 "Sifat nazorati to'liq emas: Diagonal farqi" and nothing changes

#### Scenario: Pause does not need checks
- WHEN the same worker pauses with 2 of 5 done
- THEN the pause is saved
