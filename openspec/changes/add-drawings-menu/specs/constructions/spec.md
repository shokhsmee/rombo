## ADDED Requirements

### Requirement: Drawings list
The system SHALL list the constructions of all Loyihas on one page (`/drawings`, page `constructions`): thumbnail,
code, name, Loyiha code and client, size, area, count, profile system, last change. `GET /konstruktor/constructions/`
SHALL return for each row `project: {id, code, name, status, client}`, search (`q`) by construction code and
name, Loyiha code and name and client name, filter by `project` and `system`, and sort by `updated_at`, `code`,
`area_m2`.

#### Scenario: Search by client
- WHEN Loyiha "Uy derazalari" of client "Sardor Karimov" has a construction and another client's Loyiha has one
- THEN `GET /konstruktor/constructions/?q=Sardor` returns only the first, with `project.client.name` "Sardor Karimov"

#### Scenario: No right to see constructions
- WHEN a user without `constructions.view` opens the list
- THEN 403

### Requirement: New drawing from the menu
From the drawings page a user SHALL start a drawing either for an existing Loyiha in an editable status or for a
new Loyiha created in the same dialog from a name and a client. Creating the Loyiha needs `projects.create`.

#### Scenario: Existing Loyiha
- WHEN the user picks Loyiha LY-26-00012 (draft) in "Yangi chizma"
- THEN the construction editor opens for that Loyiha with the template picker

#### Scenario: Locked Loyiha is not offered
- WHEN a Loyiha is in `production`
- THEN it is not in the picker (and a construction for it is refused with 409, as before)

#### Scenario: New Loyiha
- WHEN the user types the name "Chilonzor, 3 xonali" and picks client "Sardor Karimov"
- THEN a draft Loyiha is created and the construction editor opens for it
