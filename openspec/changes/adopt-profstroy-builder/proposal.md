# Change: adopt-profstroy-builder  (status: in progress — steps 1–3 of 5 built 2026-12-18)

Method notes: `docs/reference/profstroy-method.md` (ProfStroy 4), `docs/reference/romchi-formulas.md` (Romchi).
Continues `add-window-constructor`. Decisions: `design.md`. Checklist: `tasks.md`.

## Why
The konstruktor draws by "pick a template, split a cell into 2 / 3 / 4 equal parts, fix the sizes in a side
panel". Workshops that calculate in ProfStroy, and dealers who draw in Romchi, work differently and faster:
they say where a divider goes ("400 from the right"), equalise what the eye sees (glass, not axes), type on the
dimension line, and set the handle and hardware with the sash. Things they draw daily cannot be drawn here at
all: a balcony door with a crossbar in the sash, a shtulp pair, a handle height, a mosquito net.

What we have, against the two programs:

| | ProfStroy 4 | Romchi 2 | Rombo today |
|---|---|---|---|
| Start | system → blank / typical product → shape, w, h, count | blank / saved / ready templates | 9 fixed templates |
| Divider | position from left / right of frame or opening, step, several at once; impost / shtulp / glazing bar | drag a divider tool onto a field | n equal parts, then sizes in a panel |
| Equalise | light opening / glass / sash / axis | one tap on the chain | axis only |
| Sizes | dialogs; frame = outer, divider = axis, glass derived | tap the number on the dimension line | inputs in a panel |
| Sash | hardware set, side, handle height, handle, hinges; sash may hold an impost | drag an opening glyph; long-press for handle, hinges, net | type + hinge side |
| Shapes | arch, trapezoid, triangle, polygon | arch, triangle, trapezoid, circle | rectangle |
| Several frames | add a box to a frame side, connector | several frames per order ("kuplaj") | one frame |
| Extras | order tab: sills, flashings, slopes, nets, tagged by product | windowsill, net in settings | typed calc lines |
| Problems | marked on the drawing; hardware size / weight limits | — | geometry errors only |
| Sizes engine | W, edge-to-axis, flange N, gap, sash overlap, impost entry | parent / inner width | one width per profile + deductions |

## What changes (this change: the builder)
1. **Divide dialog** on a selected cell: vertical / horizontal; one divider at N mm **from the left / right
   (top / bottom)** of the cell, or **every N mm**, or **n equal parts**; divider type **impost** or **shtulp**
   (two sashes meeting, no fixed post). Sizes stay to the divider axis.
2. **Equalise** selected neighbours or a whole chain by **glass**, by **light opening** or by **axis**.
3. **Type on the drawing**: click a number on a dimension line, type, Enter; the neighbour that gives way is
   highlighted. The outer size is edited the same way (parts scale as today).
4. **Sash dialog**: opening type and side as today, plus **handle height** (middle / N mm from the sash
   bottom), **opens outwards**, **mosquito net**. Double-click a sash flips its side.
5. **Impost inside a sash**: a sash may be split (balcony door: glass above, panel below).
6. **Saved templates** ("Mening shablonlarim"): any construction can be saved as a template with a name; the
   picker shows ready ones, then the user's and the company's. A template keeps its equalise rule, so it
   resizes the way it was drawn.
7. **Loyiha defaults**: a new construction starts with the profile system, glass and product type of the
   Loyiha's last construction, not the first system in the list.
8. **Drawing**: mitred frame and sash corners, handle with its height, glass size and glass name in the cell,
   "ichkaridan ko'rinish" label; a switch for dimension rows (all / overall only / none). Same on the PDF.
9. **Warnings on the cell**: sash smaller or larger than the system allows (new per-system min / max sash
   width and height), shown on the drawing and listed under it; they warn, they do not block saving.
10. **Mirror** a construction; **copy** a construction into another Loyiha.

## Later, each its own change
- `add-profile-geometry`: flange `N`, glass gap, impost entry per system (and per profile where it differs),
  so sash and glass use different reference lines. Blocked on the workshop's numbers (task 0.2 of the constructor).
- `add-order-extras`: sills, flashings, slopes, connectors as order lines tagged with a construction.
- `add-material-rules`: step / range / weight conditions on role lines; hardware by sash size.
- `add-shapes-and-joined-frames`: arch, trapezoid, triangle; a second frame joined to a frame side.
- Not planned: free polygons, slanted imposts, bay planes, post-and-rail facades, CNC export.

## Impact
- Apps: `konstruktor` (engine schema 2, validation, services, PDF). Migration: `ConstructionTemplate`;
  `ProfileSystem` min / max sash sizes. Stored designs of schema 1 are read as they are.
- Endpoints: `/konstruktor/templates/` (CRUD), `POST /konstruktor/constructions/{id}/copy/ {project_id}`,
  `POST /konstruktor/constructions/equalise/` (the engine does it: it knows the profile widths).
- Frontend: `design.ts`, `WindowDrawing.tsx`, the editor's inspectors become dialogs on the cell.
- Existing constructions: same pieces and glass as before (golden test on stored results).
