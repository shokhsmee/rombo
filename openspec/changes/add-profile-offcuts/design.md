# Design: add-profile-offcuts

## D1. Profile offcuts only
Asked 2026-12-18: (a) bar leftovers from the cut list or (b) unsold whole windows. The answer was "selectable for
each, show quantity with size" plus a setting to turn it on — the shape of the Raskroy leftovers. (b) is out of
scope and can follow with its own proposal.

## D2. Own register, one row per piece — not inventory products
`konstruktor.Offcut`: profile (`pricing.PriceListItem`, the same key the cut plan groups by), name, length,
source Loyiha, reserved-for Loyiha, written-off time. One row per physical piece, so reserving, using and writing
off is per piece and "× 3" is a count of rows.
Rejected: an `inventory.Product` per profile and length (hundreds of products, stock counts in pieces lose the
length the cut plan needs); a row with a quantity (reserving 1 of 3 would split rows).
Rejected: a stock move per offcut — no cost to move (see proposal, out of scope); can be added later.

## D3. The switch lives on the profile system
`offcuts_enabled` + `offcut_min_mm` next to bar length, kerf and end trim. What is worth keeping depends on the
profile (a 400 mm bead is junk, a 400 mm frame piece may not be). Rejected: one switch in Kompaniya — simpler, but
it cannot hold a per-profile minimum, and a series the workshop does not rack would still prompt.

## D4. Keep only when the cut is final
Keeping is allowed from "Ishlab chiqarishda" on (production, ready, delivered, closed): the design is locked and
the Raskroy is what the workshop sawed. Rejected: any status — a draft can still change, and kept pieces would no
longer match its plan. No piece is kept twice: per (Loyiha, profile, length) the kept count never exceeds the
leftovers of that length in the plan.

## D5. Reserve by hand, status derived — no hook in `projects`
Reserving sets `reserved_for`. Status is computed: written off → `written_off`; reserved for a Loyiha in
production or later → `used`; reserved for a cancelled Loyiha → `free` again; reserved otherwise → `reserved`;
else `free`. So `projects` (the hub) needs no call into `konstruktor` when a status changes.
Reserve / release only while the target Loyiha is before production (draft, confirmed, procurement).
Rejected: auto-using the best offcuts in every plan — it would change bar counts and prices of Loyihas nobody
touched, and the user asked for an offer.

## D6. Cutting from offcuts first
`engine.cut(pieces, …, stock=[{id, length, name}])` opens one bar per reserved offcut (its own length, no end
trim, kerf as usual) before any new bar, then best-fit decreasing as today. `count` stays the number of **new**
bars (what is bought and priced); bars from stock carry `offcut: {id, code, name}` and `stock_used` counts them.
A reserved offcut that no piece fits stays empty and the Raskroy says so ("ishlatilmayapti — bo'shating").
Offer rule: an offcut is offered when length ≥ the shortest piece of that profile in the Loyiha; shorter → not
offered (user: "if the size is bigger than this product, don't offer").
Each offer carries `saves`: how many new bars fewer the plan needs with it reserved too, so the manager sees
"−1 xlist" or "xlist kamaymaydi" (it fits, but best-fit still opens as many bars) before ticking.

## D7. Who decides
Page `offcuts` (group "Ombor"): `view` sees the list and the Raskroy blocks; `create` keeps leftovers and adds
pieces by hand — this is "the manager" of the request; `update` reserves, releases, renames, writes off.
Roles get nothing by default; the admin grants it in Rollar va ruxsatlar.
