# Change: add-profile-offcuts  (status: implemented — agreed with the user 2026-12-18)

## Why
Every Loyiha's Raskroy ends each profile bar with a leftover ("qoldiq", e.g. 1240 mm of the frame profile).
Today the program forgets it: the workshop keeps good pieces on a rack, but nobody knows they are there, so a
later order buys a new 6.5 m bar for a 900 mm impost that a stored piece could give.

The user (2026-12-18): when we get a scrap, ask the manager whether to keep it in stock; if yes, save it with a
name (default: the product name); later drawings offer what can be used; a stored piece shorter than what is
needed is not offered. Each scrap is chosen on its own, shown as quantity × size, and a setting turns this on —
when it is off, leftovers are simply left (as today).

## What changes
- **Setting** (Sozlamalar → Profil tizimlari → section "Qoldiqlar"): `offcuts_enabled` (off by default) and
  `offcut_min_mm` (default 500) — shorter leftovers are scrap and never asked about.
- **Saving** (Loyiha → Raskroy, once the Loyiha is "Ishlab chiqarishda" or later): leftovers of systems with the
  setting on, at least `offcut_min_mm` long, grouped per profile and length: "L -ka · 1240 mm × 3". The manager
  ticks the groups to keep, sets how many (0…3) and the name (default the profile's name) → "Omborga olish".
  Each kept piece becomes one **profile offcut** `QL-00001`. A leftover already kept is not offered again.
- **Offering** (Raskroy of another Loyiha, before production): per profile, the free offcuts of the same profile
  that at least one piece of this Loyiha fits into. The manager ticks "Ishlatish" → the offcut is reserved for this
  Loyiha and the cut plan saws pieces from it first, so fewer new bars go to the hisob-kitob. Nothing is reserved
  on its own. Shorter offcuts are not shown.
- **Editor hint**: the result panel of a drawing says "Omborda mos qoldiq: L -ka 1240 mm × 2" when its pieces fit
  free offcuts, with a link to the Raskroy where the choice is made. It changes nothing.
- **Page "Profil qoldiqlari"** (Ombor): list with status (bo'sh / band / ishlatilgan / hisobdan chiqarilgan),
  profile, length, where it came from and where it went; add a piece by hand, rename, free a reservation,
  write off.

## Impact
- Apps: `konstruktor` (model `Offcut`, engine `cut(stock=…)`, services, API), `access` (page `offcuts`),
  `mrp` (the live need of a drawn Loyiha counts new bars only, after its reserved offcuts).
- Migration `konstruktor 0006_profile_offcuts`: `ProfileSystem.offcuts_enabled`, `offcut_min_mm`; table `Offcut`.
- Endpoints: `GET/POST/PATCH /konstruktor/offcuts/`, `POST /konstruktor/offcuts/{id}/write-off/`,
  `GET /konstruktor/offcuts/profiles/`, `POST /konstruktor/projects/{id}/offcuts/keep/`, `POST /konstruktor/projects/{id}/offcuts/{oid}/reserve/`,
  `…/release/`. `GET /konstruktor/projects/{id}/summary/` gains `offcuts` (keepable, offered, reserved);
  bars in `cut` gain `offcut` when sawn from a stored piece; preview gains `offcuts` hint.
- Pages: Raskroy (two blocks), drawing editor (hint), profile system form (section), new list page + menu item.
- Existing Loyihas: unchanged until someone reserves an offcut for them (`offcuts_enabled` is off everywhere).

## Out of scope
- Whole windows / doors left unsold (option "b" of the question) — a later change if wanted.
- Money: offcuts carry no cost and make no stock move or journal entry (the bar was paid by the first Loyiha).
- Other materials (glass, rubber, sheets).
