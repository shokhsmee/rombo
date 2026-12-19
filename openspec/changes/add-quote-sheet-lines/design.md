# Design: add-quote-sheet-lines — Part B (shapes and joints)

Part A needed no design note: it only counted what the drawing already had. Part B adds shapes the old program
draws (`IMG_1083.MOV`: the frame dialog has an arch height, an extender (РАС) per side and a threshold (ПОР); the
impost dialog has an adapter type) and the sheet lines that price them (`RAMA_…xls`: «арка» m, «адаптор труба»,
«Соединитель», the «Шотланка» block, «декоративный порог»).

Every key below is optional on the design document, so a saved construction means what it meant and prices the
same. Every new role is unmapped on Rombo Termo 65 until the workshop confirms it (as in Part A): until then a new
bar role shows under "Narx ro'yxatida yo'q" with its metres, a new count role is simply not priced.

## D1 Arched frame — `arch: {h}`
The top of the frame is a circular segment over the whole width: rise `h` (100 mm … half the width, and the
straight sides keep at least 300 mm). `h` = w / 2 is a half circle. The outer size stays w × the full height.

- **Frame pieces.** Top = the outer arc length + the weld allowance at both ends (cut straight from a bar, bent in
  the workshop); sides = the straight part (height − rise) + weld; bottom as before.
- **«Арка» line.** New role `arch` (m): the length of every bent piece — the frame top and the top bead of each
  cell under the arch. Bending is priced per metre on the sheet.
- **Cells under the arch.** A leaf whose top is the frame lies under the arch. Its glass and panel are cut from
  the bounding rectangle (the glass is ordered as a rectangle and cut to the template), so `w × h` and m² are of
  that rectangle; the result marks it `arched: true`. Its top bead is the inner arc over the cell, its side beads
  are as long as the arc lets them be at each side.
- **Imposts.** A vertical impost that reaches the arch is as long as the inner arc allows at its axis (its top
  end is cut to the curve). A horizontal impost must lie at or below the spring line (rise from the top): a
  transom that would cross the arch is refused.
- **No sash under the arch** (refused). An arched sash needs a bent sash and a template the workshop has not shown.
- Construction area stays w × h (services per m² are priced on the rectangle, as on the sheet).
- Not with a top extender or a top joint.

Rejected: an arch only over one cell (ProfStroy can do it; nobody on the sheet asks for it); pricing the glass by
its real area (glass is bought as rectangles — question 7).

## D2 Joints with the next construction — `joins: {side: "connector" | "adapter"}`
Two frames standing side by side (or one on top of the other) are joined along a side: a flat connector
(«Соединитель», "лапша") or an adapter pipe («адаптор труба», also used at a corner). Each side may have one; the
piece is as long as that side and is cut in the Raskroy (bar roles `connector`, `adapter`).
A joint is put on ONE of the two constructions it joins (the guide says so); the engine cannot see the neighbour.

Rejected: a "group" record that links two constructions and draws them as one — more model and UI than the sheet
needs; the price only needs the length. The combined drawing can come later on top of the same `joins`.

## D3 Glass grid «Шотланка» — `grid: {rows, cols, kind}` on a glass leaf
Bars inside the glass unit dividing it into rows × columns (1–12 each, not 1 × 1); `kind` wide | narrow.
Per pane (every sliding panel too): bars = (cols − 1) × glass height + (rows − 1) × glass width → roles
`grid_wide` / `grid_narrow` (m); crosses («плюсь», «крестик») = (rows − 1) × (cols − 1) → `grid_cross` (pcs);
ends («финиш») = 2 × (rows − 1) + 2 × (cols − 1) → `grid_end` (pcs); the panes' area → `grid_m2` (m², «услуги»).
Under the arch the glass rectangle is used. «Цветок» (decorations) stay a manual line.

## D4 Frame extenders — `extenders: {left, right, top, bottom}` (mm)
A profile on the outside of the frame side that fills the opening («РАС»). The drawn w × h is the frame; each
extender adds its width outside (10–200 mm), so the result gives `outer` = the size with extenders. Each is one
piece as long as its frame side (bar role `extender`). Areas and the cells do not change.

Rejected: entering the opening size and making the frame smaller — every size in the split tree would have to be
re-based; the workshop can enter the frame size (question 9).

## D5 Door threshold — `threshold: true`
The bottom frame piece becomes a threshold (bar role `threshold`): w − 2 × frame width, butt-joined between the
jambs, so it has no weld allowance and the frame has 2 welded corners, not 4. The cells keep the frame width at the
bottom (question 10). Without a door sash it is allowed but warned.

## D6 Drawing
Screen and Chizma PDF draw the arch (outer and inner curve, cells and imposts clipped to it), extenders as bands
outside the frame with their width, the threshold as a low band, joints as a hatched band on their side with
"Ulagich" / "Adapter", and the grid as thin (narrow) or thick (wide) bars over the glass.

## Limits found in review (kept on purpose)
- **Bar length.** A big arch's bent top or bead can be longer than the system's bar (a 6000 mm half circle is a
  9.4 m arc). Saving refuses any piece longer than bar − trim, with the piece's name, so one construction can't break
  the cutting plan of its whole project. Splitting a long arch into joined pieces waits for question 6.
- **Equal sizes.** «Teng bo'lish» does not know about the arch: under it, it splits by straight height. A result
  that puts a transom above the spring is refused by the engine like a hand-typed one.
- **Short side beads.** When an arched pane's opening starts at the spring, the side under the curve is shorter than
  20 mm and no straight bead is cut there; the bent one holds the pane.
- **Threshold jambs** get the weld allowance at the top end only.

## Open questions for the workshop (added to the Part A list)
6. Arch: is the frame top bent from one piece, and is a bead under the arch bent too (both priced as «арка» m)?
7. Arched glass: priced by the rectangle it is cut from, or by its real area?
8. Joints: «Соединитель» sold by the piece (bar) or by kg? Where does the adapter pipe go — only at corners?
9. Extenders: is the size on the order the frame or the opening? Which widths does each system have?
10. Threshold: its height instead of the frame width at the bottom? Does a threshold door keep the bottom rubber?
11. Шотланка: is «услуги» priced per m² of the gridded glass or of the whole construction?

# Part C (sales)

The sheet's side tables show how sales compares today: "пвх6000+термо 5700 / энгелберг+термо 5700",
"Энг+колен+термо / Термо 306+колен / Термо лам+колен" — one order, the same windows, a few sets of systems, one price
each. A set may mix systems (PVC windows with aluminium doors), so a variant is not simply "one other system".

## C1 Variants — `ProjectVariant` + `ProjectVariantLine`
A Loyiha keeps up to 4 variants beside its present state ("Hozirgi"). A variant has a name and lines
`construction → system`; a construction without a line (or one drawn later) keeps its own system. Nothing about the
price is stored: every variant is cut and priced when it is opened, by the same engine and `price_lines` as the
Loyiha, with the offcuts reserved for it. A variant the engine refuses for one construction (a sash outside the bar, a
size too small) shows that reason and no total; it can't be chosen.

- **Glass and sill go by name.** A design holds price-list ids, and each system has its own list. `translate()` finds
  the line with the same name in the other list (`pricing.names.name_key`: case, spaces, Latin look-alike letters and ь
  ignored; a sill by its width, «Подокон 35» = «под оконник 35»). No such glass → the other system's own glass; no such
  sill → no sill. Each replacement is written on the variant ("Almashdi: …"), because it changes the price.
- **One currency.** Lists are in USD or so'm: totals are shown in the Loyiha's currency with its `usd_rate`. Without a
  rate the sums stay apart and nothing is compared.
- **Choosing** ("Tanlash", before Xaridda only) puts the systems and translated designs on the constructions, recuts
  them, and, if the Loyiha already has a hisob-kitob, refills it. The variant then holds what was there before, with
  the designs as they were, so the client can change their mind and get the same glass and sill back.
- **Old hisob-kitob.** `fill_calc` now also sets to 0 the drawing lines of calcs whose price list no construction uses
  any more; before, a Loyiha moved to another system counted both lists. Lines typed by hand stay.
- **The total shown is the amount after choosing.** Hand-typed hisob-kitob lines are in every column ("Shundan qo'lda
  yozilgan"), and choosing takes today's list prices for the drawing lines. Without a needed USD rate choosing is
  refused when there is a hisob-kitob: the amount would silently stay the old system's.
- **Nothing cheap by omission.** What the present system prices and the other one does not map (hardware, seals) is
  listed and marks the variant "Narxi to'liq emas"; it is not "Eng arzon" and not on the client's paper unless ticked.
- **Hands win.** A glass or sill changed after choosing clears the kept drawing, so taking back does not undo it. A sill
  the other list lacked comes back, also after a resize.
- Choosing also frees offcuts reserved for a profile no longer cut, and on a confirmed Loyiha reminds to recompute the
  frozen materials. A system switched off can only be taken back, not newly chosen.

Rejected: storing the variant's price (it would disagree with the price list without saying so; the hisob-kitob is the
snapshot); a copy of the Loyiha per variant (three orders for one client in every report); only "one system for all"
(the sheet's own examples mix systems).

## C2 Price lists from the workshop's file
Narxlar → "Jadvaldan yuklash": the .xls/.xlsx is read on the server and nothing is saved. Each block with a header row
(№ · Ед.изм. · Кол-во · Цена) is shown with its tab, title, date, currency, bar length and lines; the user ticks the
ones to load and may rename them. The second call sends the file again with the ticks, so the server never trusts
prices from the browser.

- Loaded lists are **inactive** and marked **"Sex tasdiqlamagan"** (`PriceList.needs_check`). Each colour is its own
  list because each is its own block (Белый / LAM / 306G).
- Currency is a guess from the L / Z / T prices (above 1000 → so'm), shown and changeable.
- The file mixes currencies inside a block (a USD block with «арка» 50 000) and has empty prices. Such lines load
  **inactive** with a warning instead of entering a hisob-kitob as 50 000 dollars.
- An existing name is refused: loading never changes a list in use.

A price list alone can't be drawn with; it needs a profile system. "Boshqa narx ro'yxatiga nusxa" on a profile system
copies its numbers and finds each mapped line in the new list by name, then by kind («Петля дверная 3ска» →
«Петля дверная»). What was guessed and what was not found is listed. The copy is inactive and unconfirmed: its widths
are those of another profile until the workshop gives the real ones.

Rejected: a migration that loads the file (its prices are from 2022–2026, and the workshop has not said which are
current — question 5); matching lines to roles with no system to copy from.

## C3 Statuses
`measured` "O'lchov olindi" and `offered` "Taklif berildi" between Qoralama and Tasdiqlangan; `part_delivered` "Qisman
yetkazildi" between Tayyor and Yetkazildi. All three may be skipped, so today's path still works.

| From | To |
|---|---|
| draft | measured, offered, confirmed, cancelled |
| measured | offered, confirmed, draft, cancelled |
| offered | confirmed, measured, draft, cancelled |
| ready | part_delivered, delivered |
| part_delivered | delivered |

- `measured` / `offered` are **not sales yet**: everything stays editable, they are left out of sales figures and of the
  MRP, and materials freeze when the Loyiha is confirmed from any of the three.
- `part_delivered` is still an open order: overdue, in the pipeline and in the MRP like `ready`; its offcuts count as used.

Rejected: setting "Qisman yetkazildi" from stock deliveries (the first delivery move doesn't say whether the order is
complete when items are not stocked products; can follow once workshops use the moves).

## Open questions for the workshop (Part C)
12. Which of the file's lists are current, and which widths (rom, impost, tabaqa) does each system have?
13. Does a client's offer show the price per m² too, or only the total per variant?
