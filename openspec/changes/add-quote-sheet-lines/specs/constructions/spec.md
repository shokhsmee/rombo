## ADDED Requirements

### Requirement: Corner cleats
The engine SHALL count `counts.corners` = 4 for the frame + 4 for every sash (every sliding panel is a sash), and
the role `corners` (pcs) SHALL price it × the construction count.

#### Scenario: Window with one sash
- WHEN a construction has a frame and one tilt-turn sash and count 3
- THEN `counts.corners` is 8 and the `corners` line is 24 pieces

### Requirement: Sash opening seal
The engine SHALL return `lengths_m.rubber_opening`: the perimeter of every opening a sash closes, measured on the
frame side. The role `rubber_opening` (m, with the junk %) SHALL price it.

#### Scenario: Fixed window
- WHEN a construction has no sash
- THEN `lengths_m.rubber_opening` is 0

### Requirement: Steel reinforcement
When a system maps the role `reinforcement`, every frame, sash and impost piece SHALL get a steel piece of its
length minus the system's reinforcement deduction at each end, cut on the reinforcement item's bars in the Raskroy.

#### Scenario: Not mapped
- WHEN the system has no `reinforcement` row
- THEN no reinforcement pieces appear and the price is unchanged

### Requirement: Door impost
When a system maps the role `door_mullion`, imposts inside a construction that has a door sash SHALL be priced and
cut as `door_mullion` instead of `mullion`.

#### Scenario: Balcony door with a transom
- WHEN a door construction has a transom and the system maps `door_mullion` to «Балкон T»
- THEN the transom piece is cut from «Балкон T» bars

### Requirement: Sill and dismantling per construction
A construction design MAY carry `sill: {item, length}` (a price-list line of the system's list, length in mm; by
default the outer width + the system's sill overhang) and `dismantle: true`. The sill SHALL be priced per metre,
or as one piece when its line's unit is a piece; dismantling SHALL be priced by the role `dismantle` per
construction × count.

#### Scenario: Sill 35 cm on a 1400 window
- WHEN a 1400 mm wide construction, count 3, has `sill: {item: «Подокон 35» (m)}` and the overhang is 100
- THEN the sill line is 3 × 1.5 m = 4.5 m of «Подокон 35»

### Requirement: Arched frame
A construction design MAY carry `arch: {h}`: the frame top is a circular segment over the whole width with rise h
(100 mm … half the width, at least 300 mm of straight side). The top frame piece SHALL be the outer arc length + the
weld allowance and the sides the straight part + weld. Leaves under the arch SHALL be priced by their bounding
rectangle and marked `arched`; their top bead SHALL be the inner arc over them. The role `arch` (m) SHALL price the
length of the bent frame top and bent beads. A sash under the arch, or a transom that crosses it, SHALL be refused.

#### Scenario: Arched window with a fixed top
- WHEN a 1400 × 1800 construction has `arch: {h: 400}` and a transom 550 mm from the top
- THEN the top frame piece is 1687.2 + 6 mm, the sides 1406 mm, and the top glass is 1270 × 440 marked arched

#### Scenario: Transom inside the arch
- WHEN the transom of an arched construction is above where the inner curve meets the frame sides
- THEN the design is refused on that transom's cell

### Requirement: Joints, extenders and threshold
A design MAY carry `joins` {side: connector | adapter}, `extenders` {side: 10–200 mm} and `threshold: true`. Each
joint and each extender SHALL be one piece as long as its frame side (bar roles `connector`, `adapter`, `extender`,
cut in the Raskroy); the result SHALL give `outer` = the size with the extenders. A threshold SHALL replace the
bottom frame piece by a `threshold` piece of the width less both frame widths, with two welded corners fewer, and
warn when the construction has no door sash.

#### Scenario: Extender on the left
- WHEN a 1200 × 1400 construction has `extenders: {left: 40}`
- THEN it has a 1400 mm extender piece and `outer` is [1240, 1400]; its area stays 1.68 m²

### Requirement: Glass grid
A glass leaf MAY carry `grid: {rows, cols, kind}` (1–12 each, not 1 × 1, wide | narrow). Per pane the engine SHALL
count bars = (cols − 1) × glass height + (rows − 1) × glass width in `grid_wide` / `grid_narrow` (m), crosses
(rows − 1) × (cols − 1) in `grid_cross`, ends 2 × (rows − 1) + 2 × (cols − 1) in `grid_end`, and the pane area in
`grid_m2`.

#### Scenario: Three rows, two columns
- WHEN an 870 × 1070 glass has `grid: {rows: 3, cols: 2, kind: wide}`
- THEN `grid_wide` is 2.81 m, 2 crosses and 6 ends

### Requirement: Hand-asked lines are not lost
When a construction has an arch or a glass grid and its system maps no row for `arch` / `grid_wide` / `grid_narrow`,
the price summary SHALL list the metres under the unmapped lines, as it does for a mosquito net.

#### Scenario: Arch on Rombo Termo 65 before the workshop answers
- WHEN an arched construction is priced on a system without an `arch` row
- THEN "Arka: egilgan profil va shtapik, metr" appears under the unmapped lines with its metres

