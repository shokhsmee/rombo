## ADDED Requirements

### Requirement: Divide by position
The editor SHALL divide a leaf cell vertically or horizontally by one divider at a distance from either side of
the cell, by a repeated step, or into n equal parts. Sizes are stored to the divider axis; every resulting part
SHALL be at least 150 mm. Dividing a part of a split in that split's own direction SHALL add parts to the same split.

#### Scenario: One impost after another
- WHEN a 1200 mm wide cell is divided "400 from the right" and then its 800 mm part is divided into 2
- THEN it is one split of three parts, 400, 400 and 400

#### Scenario: From the right
- WHEN a 1200 mm wide cell is divided vertically "400 from the right"
- THEN the parts are 800 and 400

#### Scenario: Step
- WHEN a 2000 mm wide cell is divided "every 600"
- THEN the parts are 600, 600, 600 and 200

#### Scenario: Too close to the edge
- WHEN a 1200 mm wide cell is divided "100 from the left"
- THEN the dialog refuses with "kamida 150 mm"

### Requirement: Type on the drawing
In an editable construction every number on a dimension line SHALL be typed over in place: the outer width and
height, and each part of a split. A part changes together with the part after it (before it, for the last one); both
SHALL be marked on the drawing while typing. Splits inside a resized part keep their proportions. Splits that share
one dimension line change together.

#### Scenario: Wider door in a balcony block
- WHEN 750 is typed over with 800 in a 2100 mm block of a door and a part holding two 675 mm windows
- THEN the parts are 800 and 1300, the windows inside are 650 and 650, and the construction can be saved

#### Scenario: Locked Loyiha
- WHEN the Loyiha is in production
- THEN the numbers on the drawing cannot be clicked

### Requirement: Equalise
`POST /konstruktor/constructions/equalise/ {system_id, design, path, by}` SHALL return `{design}` with the part
sizes of the split at `path` ("root.cells.1") changed so that the parts are equal by `glass` (or panel), by `opening`
(light opening) or by `axis`, keeping their sum. Splits inside the parts keep their proportions. Needs
`constructions.view`; nothing is saved.

#### Scenario: Equal glass in three fixed parts
- WHEN a 2000 mm frame with two imposts (frame width 60, mullion width 80) is equalised by `glass`
- THEN the three glass panes have the same width and the outer parts are wider than the middle one by 20 mm

#### Scenario: Equal by axis
- WHEN the same frame is equalised by `axis`
- THEN the parts are 667, 667 and 666

#### Scenario: A part with several panes side by side
- WHEN a door next to a part holding two windows side by side is equalised by `glass`
- THEN 400 on that part: "Qism ichida har xil oynalar bor — yorug' joy bo'yicha tenglang"

### Requirement: Sash details
A sash SHALL also hold a handle height (`middle` or mm from the sash bottom), "opens outwards", "mosquito net",
and optionally its own split (an impost inside the sash); a sash inside a sash, an impost inside a sliding sash and a
handle above the sash are refused. The engine SHALL add the inner impost's piece and count nets per sash. A net that
the system has no price-list row for SHALL be listed as missing from the price. The drawing PDF SHALL list every sash
with its size, hinge side, handle height, direction and net.

#### Scenario: Balcony door with a crossbar
- WHEN a door sash 750 × 2150 is split horizontally into 1400 (glass) and 750 (panel)
- THEN the result has one sash, one impost piece inside it, one glass pane and one panel

#### Scenario: Sash in a sash
- WHEN a cell inside a sash gets a sash
- THEN 400 on that cell: "Tabaqa ichida tabaqa bo'lmaydi"

#### Scenario: Open the other way
- WHEN a sash on the drawing is double-clicked in an editable construction
- THEN its hinges move to the other side; a sash that meets another at a shtulp stays as it is

#### Scenario: Older constructions
- WHEN a construction drawn before these details existed is calculated again
- THEN its pieces, glass and counts are the same as before

### Requirement: Shtulp divider
A divider between two parts SHALL be an impost (default) or a shtulp. A shtulp needs a sash on both sides with
hinges on the outer sides, side by side; it produces a piece of role `shtulp` and no impost. The distance between the
two sashes and what the shtulp is shorter than the sash by are numbers of the profile system; while the distance is
0 the result SHALL carry a warning.

#### Scenario: Fixed pane next to a shtulp
- WHEN the divider between a fixed pane and a sash is set to shtulp
- THEN 400: "Shtulpning ikki tomonida tabaqa bo'lsin"

#### Scenario: Two sashes without a post
- WHEN a 1300 mm frame (frame width 60, sash overlap 8) of two equal parts is divided by a shtulp with a 12 mm gap
- THEN both sashes are 592 mm wide, there is one shtulp piece and no impost piece

### Requirement: Sash size warnings
A profile system SHALL hold minimum and maximum sash width and height (0 = no limit; a maximum below its minimum is
refused). The engine SHALL return a warning with the cell's path for a sash outside them; saving is not refused. The
editor SHALL mark the cell and list the warnings under the drawing, and the drawing PDF SHALL print them.

#### Scenario: Oversize sash
- WHEN a tilt-turn sash 1500 × 2400 is drawn on a system whose maximum sash is 1000 × 2200
- THEN the preview succeeds and `warnings` names that cell and both exceeded sizes

### Requirement: Reading the drawing
The drawing in the editor and on the PDF SHALL be the view from inside and say so ("Ichkaridan ko'rinish"). It SHALL show
the mitred corners of frame and sashes, the handle of every hung sash with its height in mm from the sash bottom, and in
each cell the cut size and the name of its filling where they fit.

#### Scenario: Handle in the middle
- WHEN a turn sash 1359 mm high has its handle in the middle
- THEN the drawing shows the handle opposite the hinges with "679.5"

#### Scenario: No room for the text
- WHEN a cell is too small for its glass size, or the size would cover a handle height
- THEN the drawing leaves the size out and the data pages still have it

#### Scenario: System corrected after saving
- WHEN the widths of a profile system change after a construction was saved
- THEN the handle height on its sheet is still the one in the table of sashes on the same PDF

### Requirement: Size rows
The user SHALL choose which size rows the drawing shows: every part, the outer size only, or none. The choice is not
stored. `GET /konstruktor/projects/{id}/drawing/` SHALL take it as `dims` = `all` (default), `overall` or `none`.

#### Scenario: A sheet for the client
- WHEN "Faqat umumiy o'lcham" is chosen next to "Chizma PDF" in a Loyiha
- THEN the sheet shows only the outer width and height, and the data pages are unchanged

#### Scenario: Unknown value
- WHEN `dims` is anything else
- THEN 400 on `dims`

### Requirement: Construction templates
The system SHALL keep named construction templates (design + how it equalises), each either a user's own or
company-wide. A new construction SHALL start from a blank frame, a ready template, the user's or a company
template, resized to the typed outer size by the template's equalise rule.

#### Scenario: Save as template
- WHEN a user saves construction KS-00012 as template "Oshxona derazasi"
- THEN it is offered to that user in the picker and not to others

### Requirement: Defaults from the Loyiha
A new construction SHALL start with the profile system, glass and product type of the Loyiha's most recently
changed construction, or the system's own defaults when the Loyiha has none. Choosing a system with another price list SHALL
clear the glass chosen in the cells.

#### Scenario: Second window of a Loyiha
- WHEN a Loyiha's only construction uses system "Newton 65" and a new one is started
- THEN the new construction starts on "Newton 65"
