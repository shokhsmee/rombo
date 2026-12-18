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
