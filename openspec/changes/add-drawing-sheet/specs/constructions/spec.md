## ADDED Requirements

### Requirement: Sliding opening
A leaf cell SHALL accept a sash of type `sliding` with `panels` (2–8, each ≥ 150 mm wide) and `slide`
(`center | left | right`; `center` needs an even count). The engine SHALL return four `sliding_sash` pieces, one
filling and its beads per panel, the panel count and the rail length (rails × clear width), and no impost between panels.
Panel width is (opening + 2 × sash overlap + overlapping joints × `slide_overlap`) / panels.

#### Scenario: Newton opening
- WHEN a 5640 × 4450 frame has a 1450 row of three fixed panes over a 3000 row with 6 panels sliding from the centre
- THEN there are 3 imposts (1 horizontal, 2 vertical), 24 `sliding_sash` pieces, 9 glass panes and 3 rails

#### Scenario: Odd count from the centre
- WHEN `panels` is 5 and `slide` is `center`
- THEN 400 on that cell

### Requirement: Drawing PDF
`GET /konstruktor/projects/{id}/drawing/` SHALL return a PDF of all constructions of the Loyiha, or of the one given
in `construction`: drawings to one scale per page with sizes and a title block, then the data pages
(constructions, bars per profile, cut list, glass, other materials) without prices. Needs `constructions.view`.

#### Scenario: Nothing drawn
- WHEN the Loyiha has no constructions
- THEN 400 "Loyihada konstruksiya yo'q"

#### Scenario: Construction of another Loyiha
- WHEN `construction` belongs to another Loyiha
- THEN 404
