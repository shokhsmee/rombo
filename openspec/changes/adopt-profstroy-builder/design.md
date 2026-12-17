# Design: adopt-profstroy-builder

## D1. Keep the split tree; extend it (schema 2)
ProfStroy stores vectors, Romchi stores points and areas. Both allow any contour and both need joint
resolution and repair logic. Rombo sells rectangular work with a few arches, so the tree of
`add-window-constructor` D2 stays and grows three things:

```
split.sash        — a divided cell may have a sash: the imposts stand inside it (crossbar in a balcony door);
                    no sash inside a sash, no imposts inside a sliding one
split.dividers    — per gap between parts: "impost" (default) | "shtulp"
sash.handle       — {"at": "middle"} | {"at": 1000}   (mm from the sash bottom; none = middle)
sash.out, sash.net — opens outwards, mosquito net
```

First written as `leaf.sash.cells`. Changed while building: a sash on a split cell says the same, keeps one kind of
path ("root.cells.1.cells.0") and one walk over the tree, and schema 1 refused that combination, so no stored
document has it. Sizes inside a sash still span the whole cell, so the outer dimension lines add up.

`schema: 1` documents have none of these and mean what they meant. Rejected: *a vector model now*; it is the
right base for polygons and facades, which are not planned, and it would re-open every engine test.

## D2. Positions are a way to type, not what is stored
"400 from the right" is turned into part sizes at once; the tree keeps sizes to the axis as before. Rejected:
storing anchors ("this impost is 400 from the right, always"): resizing the frame would then need a rule for
every divider, and the PDF dimension chains would need to show which side each is anchored to.
Exception: a saved template stores **how it equalises** (glass / opening / axis), because that is what makes it
resize correctly; an anchored divider in a template is a later question.

## D3. Equalising runs in the engine
Equal glass needs the profile widths of the system, and those live on the backend (constructor D1: one
engine). `POST …/equalise/ {system_id, design, path, by}` returns the design with new sizes; the editor applies
it as one undo step. Rejected: doing it in TypeScript with the widths the editor already has for drawing —
two places would compute glass.

Equal glass with a sash next to a fixed pane has a choice: equal *glass* (sash cell wider) or equal *light
opening*. Both are offered, as in ProfStroy; "axis" is what "Teng bo'lish" does today.

A part that is itself divided counts by its light opening. By glass it counts only when its panes all span the
part and are equally wide; otherwise there is no single answer and the engine says so (400) instead of guessing.

Equal glass rarely lands on whole millimetres, so sizes are kept to 0.01 mm and the last part takes the rounding.
Rejected: whole millimetres, which leave the panes 1 mm apart and split one glass order row into two.

## D3a. Dividing a part the same way widens its split
Imposts placed one at a time must end up in one row, or they could not be equalised together. So dividing a
column into columns adds parts to the split it stands in instead of nesting a second one. "Birlashtirish" on a cell
therefore takes away one impost (the cell and its neighbour), no longer the whole split.

## D4. A shtulp is a divider type, not a sash type
The two sashes on its sides stay ordinary leaves with their own type and side; the divider between them
produces a shtulp profile piece (role `shtulp`) instead of an impost, and no fixed post in the opening.
Validation: both neighbours must hold a sash, hinges on the outer sides. Only between cells side by side.

Sizes: the two sashes stand `shtulp_gap` apart at the axis and the shtulp is cut to sash height −
`shtulp_deduction`. Both are numbers of the profile system, 0 until the workshop gives them: the sashes then touch and
the shtulp is as long as the sash, i.e. never too short, and the drawing carries a warning. The help of ProfStroy
defines the shtulp by its axis but gives no formula for the gap, so this reading needs a real order to check.

In the editor choosing "Shtulp" hangs both sashes on the outer sides (and gives a cell without a sash one). An edit that
takes one of the sashes away turns the shtulp back into an impost instead of leaving a drawing that cannot be saved.

## D5. Warnings are not errors
ProfStroy warns on hardware limits and lets the order through; the workshop sometimes makes the oversize sash
anyway. The engine returns `warnings: [{path, code, text}]` next to the result; errors (`EngineError`) stay for
designs that cannot be calculated. The PDF prints warnings as it already does for unconfirmed systems.
They are stored with the result: like the cut lengths, they say what was true when the construction was saved.
Limits compare with the sash outer size; 0 = not set. A sliding panel counts as a sash.

## D6. Dialogs on the cell, panel for the result
Today the right column mixes "what is selected" with "what it costs". Selecting a cell will open a small
palette next to it (divide · sash · filling · delete), each opening its dialog; the right column keeps the
live result and the construction's own fields. This is the pattern that needs neither drag precision nor
right-click, so it also works on a tablet (constructor task 3.4).

## D7. Templates are rows, not code
`ConstructionTemplate(name, design, equalise, owner | company-wide, sort)`. The nine built-in ones are seeded as
company templates so the workshop can rename or hide them. Page key: `constructions` (create = may save own;
company-wide needs `profile_systems.update`, the people who own the rules).

## D8. The drawing is the view from inside
Handles are drawn, and they are on the room side; ProfStroy labels its drawings the same way. So "chap" and "o'ng" are
as seen from the room, and the editor and every sheet say "Ichkaridan ko'rinish". Before step 3 nothing said it.
Rejected: a setting for the side. The same drawing read from two sides is how a sash gets made mirrored.

The height is printed for a handle in the middle too, as the number it works out to: the workshop drills to a number.

## D9. Size rows are a way to look, not part of the drawing
The switch is not stored. The editor opens with all sizes, and its PDF has the rows that are on the screen. In the
Loyiha "Chizma PDF" always gives all of them; fewer is a choice in the menu next to it, made each time. Rejected:
remembering the choice, because a sheet without sizes could then reach the workshop unnoticed. The data pages always
have every number.

Text in a cell gives way to what matters more: it is left out when it does not fit or would cover a handle height or a
cell number. A handle height moves along the sash to the nearest free place instead; only where the sash is too small on
paper for any number is it left to the data pages.

Heights and glass sizes on the sheet come from the saved calculation, like its tables. The system's widths may be
corrected later; two different numbers for one handle in one PDF would be worse than an old drawing.

## Risks
| Risk | Mitigation |
|---|---|
| Schema 2 changes old output | golden test: every stored `result` of schema 1 recomputes identically |
| Equal glass disagrees with ProfStroy by a mm | until `add-profile-geometry`, glass comes from one width per profile; say so next to the button while the system is `needs_check` |
| Editor rewrite regresses what works | inspectors move into dialogs one at a time; undo / redo and preview stay as they are |
