# Change: add-drawing-sheet  (status: implemented, waiting for the workshop's sliding numbers)

Continues `add-window-constructor` (its tasks 4.4 "Prints" and the sliding part of phase 6).

## Why
A real order came as a one-page PDF (Newton, 15.12.2026): three sliding openings 5640 / 4600 / 4370 × 4450,
each with three fixed panes on top and six sliding panels below, plus a title block (client, address, m²,
system, glass, profile colour). Rombo could not draw a sliding opening, and a finished drawing could not leave
the program: sales redrew it elsewhere, and bar counts ("12 L, 3 T, 15 shtapik, 6 m") were typed in Telegram.

## What changes
- **Sliding (razdvijnoy) opening**: a cell may hold 2–8 equal sliding panels without imposts between them,
  opening from the centre, to the left or to the right. The engine gives their cut lengths, glass, beads, rail.
- **Profile system**: `slide_overlap` (how much neighbouring panels cover each other, mm) and three roles:
  `sliding_sash` (bars), `sliding` (per panel), `rail` (m).
- **Editor**: "Razdvijnoy" opening, panel count and direction, plan view above the drawing, two templates.
- **Chizma PDF**: one file per Loyiha or per construction. Page 1+: the drawings to one scale with sizes and a
  title block. Then the data: constructions, bars per profile, cut list, glass sizes, other materials.
  No prices, so it can go to the client, the workshop or the painter.

## Impact
- Apps: `konstruktor` only. Migration `0003`: `ProfileSystem.slide_overlap`, role choices.
- Endpoint: `GET /konstruktor/projects/{id}/drawing/?construction={id}` → `application/pdf`.
- New backend dependency: `reportlab`. Fonts: DejaVu Sans Condensed (Cyrillic + Uzbek), in the app folder.
- Existing constructions: unchanged output.

## Out of scope
- DXF / DWG export.
- Title-block fields the Loyiha does not have (perfougol, rels, lift, etaj): printed as empty lines to fill by hand.
