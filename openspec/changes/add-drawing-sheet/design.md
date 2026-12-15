# Design: add-drawing-sheet

## D1. A sliding opening is one leaf, not a split
`{"sash": {"type": "sliding", "panels": 6, "slide": "center"}}`. Rejected: a `v` split into six cells, because
every split adds an impost to the cut list and the hisob-kitob, and sliding panels have none between them.

Rails: `center` is mirrored from the middle (6 panels → 1 2 3 3 2 1, as in the Newton plan view) and needs an
even count; `left` / `right` put every panel on its own rail. Neighbours on different rails overlap by
`slide_overlap`; the two middle panels of `center` meet on one rail and do not overlap.
Panel width = (opening + 2 × sash overlap + overlaps × `slide_overlap`) / panels.

## D2. `slide_overlap` starts at 0 and says so
We have no confirmed number for Newton. 0 gives panels that only touch, so the editor and the PDF warn while a
sliding drawing uses a system with 0. Rejected: a guessed default such as 30 mm, which would look confirmed.

## D3. PDF on the backend, drawn as vectors (reportlab)
Rejected: the browser's print dialog (not one click, differs per machine, no file for bots or MCP later);
a screenshot or canvas (blurred when zoomed); headless Chromium on the server (heavy for one page).
The PDF is drawn from the stored design and engine output, so it shows what will be cut.
