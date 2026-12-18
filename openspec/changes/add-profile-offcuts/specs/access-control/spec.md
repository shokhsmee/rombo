## ADDED Requirements

### Requirement: Offcuts page
The registry SHALL have `offcuts` "Profil qoldiqlari" (group "Ombor", all actions). No role gets it by default.

#### Scenario: Keeping without the right
- WHEN a user without `offcuts.create` posts to `/konstruktor/projects/{id}/offcuts/keep/`
- THEN 403
