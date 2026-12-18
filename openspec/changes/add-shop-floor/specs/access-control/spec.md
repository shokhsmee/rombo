## ADDED Requirements

### Requirement: Shop-floor page
The registry SHALL have `shop_floor` "Ish doskasi" (group "Ishlab chiqarish", all actions): view sees the board,
update presses Boshlash / To'xtatish / Tugatish, create opens a naryad, delete cancels one. The seeded role
"Sex ishchisi" SHALL have view + update; Administrator SHALL have all actions (existing databases get both through
a migration).

#### Scenario: Pressing without the right
- WHEN a user with `shop_floor` view only posts to `/production/operations/{id}/start/`
- THEN 403

#### Scenario: Worker role
- WHEN `seed` runs on a new database
- THEN the role "Sex ishchisi" exists with `shop_floor` view and update and no other page
