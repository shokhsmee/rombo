# Tasks: adopt-profstroy-builder

Each step ends usable on its own.

## 1. Typing sizes the ProfStroy way
- [x] 1.1 Divide dialog: one divider at N mm from either side, every N mm, n equal parts (frontend, `design.ts`)
- [x] 1.2 Click a dimension number on the drawing to edit it; highlight the neighbour that gives way
- [x] 1.3 Engine `equalise(design, path, by)` for glass / light opening / axis + endpoint + unit tests
- [x] 1.4 Equalise button on a split and on a dimension chain
- [x] 1.5 Loyiha defaults for a new construction (system, glass, product type of the last one)

Found and fixed on the way: dividing a cell and then undoing left a blank page; resizing a part that holds another
split of the same direction (balcony block) was refused by the engine; changing one outer size rounded the parts of
the other. The frontend has no test runner: `design.ts` was checked by a one-off script (spec scenarios and 7 400
random edits validated by the Python engine), not by a kept test.

## 2. Sash
- [x] 2.1 Schema 2 validation: a sash on a divided cell (D1), `sash.handle`, `sash.out`, `sash.net`; schema 1 golden test
- [x] 2.2 Engine: impost inside a sash (pieces, glass, beads), counts for nets
- [x] 2.3 Sash dialog: type, side, handle height, outwards, net; double-click flips the side
- [x] 2.4 Shtulp divider: role `shtulp`, validation, drawing
- [x] 2.5 `ProfileSystem` min / max sash width and height; engine warnings; shown on the cell and under the drawing
- [ ] 2.6 From the workshop: `shtulp_gap`, `shtulp_deduction`, sash limits per system; price-list rows for the shtulp
      profile and the net (until then the drawing warns and the price lists them as missing)

Done here although planned for step 3: the PDF draws all of the above, prints the warnings and has a "Tabaqalar" table
(size, hinge side, handle height, outwards, net), so nothing entered is lost on the way to the workshop. Opening lines
are dashed for inwards and solid for outwards, in the editor and the PDF.

Checked besides the kept tests: the old and the new engine on 7 400 random schema 1 designs with three sets of widths
(identical), and 6 000 random edits with the new tree operations (accepted by the engine, counts add up, equal glass is
equal, the PDF's openings are the engine's).

## 3. Drawing and PDF
- [x] 3.1 Mitred corners, handle with height, glass name in the cell, view label
- [x] 3.2 Dimension rows switch (all / overall / none), also for the PDF
- [x] 3.3 PDF follows 3.1 (warnings are printed since step 2)
- [ ] 3.4 From the workshop: do they read a drawing from inside (the label now says so), and does the second sash of a
      shtulp pair get a handle? Today both sashes are drawn with one.

## 4. Templates and copies
- [ ] 4.1 `ConstructionTemplate` model, services, API, seed the nine built-in ones
- [ ] 4.2 Template picker: ready / mine / company; "Shablon sifatida saqlash"
- [ ] 4.3 Mirror a construction; copy into another Loyiha

## 5. Editor shell
- [ ] 5.1 Palette on the selected cell with the dialogs of 1–2; right column = result + construction fields
- [ ] 5.2 Tablet check (constructor task 3.4)
- [ ] 5.3 Qo'llanma chapter and screenshots

## Close
- [ ] CHANGELOG, archive, merge deltas into `specs/constructions`
