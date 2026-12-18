# Change: add-section-sizes-and-lambri  (status: implemented, not archived)

Continues `add-window-constructor` / `add-drawing-sheet` (Konstruktor, step 3 of `adopt-profstroy-builder`).

## Why
The user (2026-12-18), in their words: "for every selected section, adding sizes in millimetres on this section
alone, because now I can't, even myself can't find for one section, adding sizes", and "more features for adding
lambri section sizes: not only panel or window size, also lambri widths or something like this, data also".

Today a selected cell only shows its size as text. Its width or height can be changed only by finding the right
number in a size row on the drawing, or the split it belongs to — the user could not find it. A lambri cell is
only an area (m²): the workshop has to work out by hand how many strips (lamel) of which width and length it takes.

## What changes
- **Section size**: the selected cell's panel gets "Eni" and "Bo'yi" inputs (mm, to the impost axis, as on the
  size rows). Typing one resizes that cell inside the nearest split across that direction; a neighbour takes up the
  difference — the next one by default, or the one on the other side when the user picks it. A cell with no split
  across that direction spans the whole frame: its input is the outer size. The engine and the price follow.
- **Lambri data**: a lambri cell carries `lambri: {width, dir}` — strip width 50–600 mm (100 by default) and the
  direction the strips run (`h` lying, `v` standing). The engine returns, for each lambri filling, the strip count,
  the strip length and the width of the last (cut) strip, and totals `counts.lambri_strips` and `lengths_m.lambri`.
- **Profile system roles**: `lambri_strips` (Lambri lamellari, dona) and `lambri` (Lambri lamellari uzunligi, m,
  with the system's junk %), next to the existing `lambri_m2`.
- **Editor**: width input and direction in the cell panel; strips drawn to scale; "Lambri 100 · 7 ta" in the cell;
  a lambri row in the "Oynalar" tab.
- **Chizma PDF**: strips drawn to scale in the direction set; the filling table names the width; a "Lambri" table
  (cell, width, direction, strip length, count, last strip).

## Impact
- Apps: `konstruktor` (engine, models, drawing PDF), frontend `modules/konstruktor`.
- Migration `0005`: role choices only. No new table or column.
- Endpoints: unchanged; the design JSON gains an optional key, the engine output gains keys.
- Existing constructions: stored results unchanged. A lambri cell without `lambri` is read as 100 mm, lying.

## Out of scope
- Cutting lambri strips on stock lengths (raskroy for lambri bars): needs a stock length per lambri item.
- Different strip widths inside one cell.
