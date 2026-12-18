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
