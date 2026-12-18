## ADDED Requirements

### Requirement: Section size
The editor SHALL let the user type the width and the height (mm, to the impost axis) of the selected cell. The value
SHALL change the cell's part in the nearest split across that direction; one neighbour in that split SHALL take
the difference (the next part by default, the previous one when chosen), and no part may go below 150 mm. A cell
with no split across that direction SHALL change the outer size.

#### Scenario: Middle column of three
- WHEN the frame is 2000 wide with columns 650 / 700 / 650 and the user types width 800 on the middle cell
- THEN the columns are 650 / 800 / 550 and the engine result follows

#### Scenario: The other neighbour gives way
- WHEN the same, with the left neighbour chosen
- THEN the columns are 550 / 800 / 650

#### Scenario: No split across
- WHEN the cell spans the whole width and the user types 1500
- THEN the outer width is 1500 and the splits inside keep their proportions

### Requirement: Lambri strips
A `lambri` leaf MAY carry `lambri: {width, dir}`: width 50–600 mm (default 100), `dir` `h` (strips lying) or `v`
(standing; default `h`). For each lambri filling the engine SHALL return `lambri: {width, dir, strips, length, last}`
where strips = ⌈across ÷ width⌉, length is the filling size along the strips and last is the width of the last
strip; and the totals `counts.lambri_strips` and `lengths_m.lambri`. Roles `lambri_strips` (pcs) and `lambri` (m,
with the junk %) SHALL price them. The drawing PDF SHALL draw the strips to scale and list them.

#### Scenario: Lying strips
- WHEN a fixed lambri cell has a filling of 880 × 640 mm and `lambri` is `{width: 100, dir: "h"}`
- THEN it has 7 strips of 880 mm, the last one 40 mm wide, and `lengths_m.lambri` is 6.16

#### Scenario: Bad width
- WHEN `lambri.width` is 20
- THEN 400 on that cell: "Lambri eni 50–600 mm bo'lsin"

#### Scenario: Old lambri cell
- WHEN a lambri cell has no `lambri`
- THEN it is counted as 100 mm strips lying
