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
- [ ] 2.1 Schema 2 validation: `sash.cells`, `sash.handle`, `sash.out`, `sash.net`; schema 1 golden test
- [ ] 2.2 Engine: impost inside a sash (pieces, glass, beads), counts for nets
- [ ] 2.3 Sash dialog: type, side, handle height, outwards, net; double-click flips the side
- [ ] 2.4 Shtulp divider: role `shtulp`, validation, drawing
- [ ] 2.5 `ProfileSystem` min / max sash width and height; engine warnings; shown on the cell and under the drawing

## 3. Drawing and PDF
- [ ] 3.1 Mitred corners, handle with height, glass name in the cell, view label
- [ ] 3.2 Dimension rows switch (all / overall / none), also for the PDF
- [ ] 3.3 PDF follows 3.1; warnings printed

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
