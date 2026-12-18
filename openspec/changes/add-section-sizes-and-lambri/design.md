# Design: add-section-sizes-and-lambri

## D1. A section size is a split part, typed from the cell
A cell has no size of its own in the design: its width is a part of the nearest `v` split above it, or the frame.
So "Eni" on a cell edits `sizes[i]` of that split (same as `resizePart`, which the size rows already use), and the
splits inside both parts are rescaled. Rejected: storing a size on the leaf — two truths for one number.

Which neighbour gives way: the next one (as the size rows do), or the previous one when the user picks it, for a
cell that has both. Rejected: spreading the difference over all other parts — then sizes the user typed before
move without being touched.

## D2. Lambri is data on the leaf, counted by the engine
`{"fill": "lambri", "lambri": {"width": 100, "dir": "h"}}`. The engine counts on the filling size it already
gives for panels (the opening, or the sash's inner opening; no deduction):
strips = ⌈across / width⌉, length = along, last = across − (strips − 1) × width; `h` → along = width of the
filling. Rejected: a system-wide strip width — one order mixes 100 and 250 mm lambri.

## D3. Strips are priced as pieces and metres, not cut on bars
Two roles: `lambri_strips` (pcs) and `lambri` (m, + junk %). Rejected for now: strips as a bar role in the
raskroy — a lambri plank (3 or 6 m) is not the profile bar length, so it needs a stock length per item first.
