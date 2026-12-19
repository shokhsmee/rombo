# Tasks: add-quote-sheet-lines

## Part A — sheet lines
- [x] 1.1 Roles `corners`, `rubber_opening`, `reinforcement`, `door_mullion`, `dismantle`; system fields
      `reinforcement_deduction`, `sill_overhang`; migration
- [x] 1.2 Engine: corner count, opening perimeter, reinforcement pieces, door-impost pieces; tests
- [x] 1.3 Design keys `sill`, `dismantle`; validation; sill line in the price; tests
- [x] 1.4 Raskroy cuts reinforcement and door imposts like other bars
- [x] 1.5 Editor: Podokonnik select + length, Demontaj toggle; system form: new values and roles
- [x] 1.6 Chizma PDF: sill and dismantling in the construction data
- [x] 1.7 Guide chapter + CHANGELOG

## Part B — shapes and joints (design.md D1–D6)
- [x] 2.1 Arched frame: engine (arc pieces, bent beads, imposts to the curve, cells under it), role `arch`; tests
- [x] 2.2 Joints with the next construction (`joins`): bar roles `connector`, `adapter`; tests
- [x] 2.3 Glass grid (`grid` on a glass leaf): roles `grid_wide`, `grid_narrow`, `grid_cross`, `grid_end`, `grid_m2`
- [x] 2.4 Frame extenders (`extenders`, bar role `extender`, result `outer`), door threshold (`threshold`, bar role
      `threshold`); migration 0008
- [x] 2.5 Unmapped arch and grid show under "Narx ro'yxatida bog'lanmagan" instead of vanishing
- [x] 2.6 Editor: Arka / Ostona / per-side extender and joint, Shotlanka on a glass cell, "Arkali" template; sash
      choices off under the arch
- [x] 2.7 Screen drawing and Chizma PDF: arch with clipped cells and rise size, extender bands and overall sizes,
      joint bands, threshold, grid bars; data page table "Arka, kengaytirgich, ulanish, shotlanka"
- [x] 2.8 Guide chapter + CHANGELOG
- [ ] 2.9 Workshop answers to questions 6–11 (design.md); map the roles on Rombo Termo 65 after them

## Part C — sales
- [x] 3.1 Variants in other systems: compare, choose, take back, offer page for the client; tests
- [x] 3.2 Import the xls price lists (inactive, needs check); copy a profile system to another list; tests
- [x] 3.3 Statuses: measured, offer given, partly delivered; tests
- [x] 3.4 Guide chapters + CHANGELOG
- [ ] 3.5 Workshop answers to questions 12–13; their real lists loaded and widths set per system
