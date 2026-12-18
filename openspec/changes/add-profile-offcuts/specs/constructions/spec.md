## ADDED Requirements

### Requirement: Offcut setting
A profile system SHALL have `offcuts_enabled` (default false) and `offcut_min_mm` (default 500). Leftovers of a
system with the setting off, or shorter than its minimum, SHALL NOT be offered for keeping.

#### Scenario: Setting off
- WHEN the system of every construction has `offcuts_enabled` false
- THEN the summary's `offcuts.keepable` is empty

### Requirement: Keeping leftovers
`POST /konstruktor/projects/{id}/offcuts/keep/` with `[{item, length_mm, qty, name}]` SHALL create `qty` offcuts
(`QL-00001`…) with that profile, length and name (default the profile's price-list name), source = the Loyiha.
Allowed only when the Loyiha is in production or later; per (Loyiha, profile, length) the kept count SHALL NOT
exceed the leftovers of that length in its cut plan. Needs `offcuts.create`.

#### Scenario: Keep two of three
- WHEN the plan has three 1240 mm leftovers of "L -ka" and the manager keeps 2 with an empty name
- THEN two free offcuts "L -ka" 1240 mm exist and `keepable` shows that group with 1 left

#### Scenario: Draft Loyiha
- WHEN the Loyiha is a draft
- THEN 409 and nothing is kept

#### Scenario: Keeping more than there is
- WHEN 4 are asked for a group of 3
- THEN 400 on `qty`

### Requirement: Offering offcuts
The summary of a Loyiha SHALL list under `offcuts.offered`, per profile it cuts, the free offcuts of that profile
from other Loyihas whose length is at least the shortest piece of that profile; shorter offcuts SHALL NOT be listed.
The editor preview SHALL return the same for one drawing as a hint. Nothing is reserved on its own.

#### Scenario: Too short
- WHEN a free 700 mm offcut exists and the shortest piece of its profile in the Loyiha is 900 mm
- THEN it is not offered

### Requirement: Using an offcut
`POST …/offcuts/{oid}/reserve/` SHALL reserve a free offcut for the Loyiha (before production; `offcuts.update`).
The Loyiha's cut plan SHALL saw pieces from its reserved offcuts before opening new bars; `count` (and the
hisob-kitob) counts new bars only. `…/release/` frees it again. An offcut reserved for a Loyiha in production or
later is `used`; for a cancelled one, `free`.

#### Scenario: One bar fewer
- WHEN the plan needs 2 bars and a reserved 2000 mm offcut takes the 1800 mm piece that opened the second bar
- THEN `count` is 1 and one bar carries the offcut's code

#### Scenario: Reserved twice
- WHEN an offcut reserved for one Loyiha is reserved for another
- THEN 409

### Requirement: Offcuts list
`/konstruktor/offcuts/` SHALL list offcuts with status `free | reserved | used | written_off`, filters by status
and profile, create by hand (`offcuts.create`), rename and write off (`offcuts.update`).

#### Scenario: Write off
- WHEN a free offcut is written off
- THEN its status is `written_off` and it is no longer offered
