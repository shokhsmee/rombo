# Tasks: add-drawings-menu

- [x] 1. API: `project` block on construction rows, search over Loyiha and client, ordering fields; tests
- [x] 2. `DrawingsListPage`: table with thumbnail, search, system filter, row → editor
- [x] 3. `NewDrawingDialog`: existing Loyiha (editable only) / new Loyiha (name + client, create by typing)
- [x] 4. Sidebar item "Chizmalar" in Savdo, route `/drawings`, editor crumb follows `state.from`
- [x] 5. Qo'llanma: the konstruktor chapter mentions the menu (no new screenshot yet)
- [x] 6. Checked in the browser on the local database; CHANGELOG line
- [ ] 7. Owner decides D1 (drawing without a Loyiha); if yes, a follow-up change
- [ ] 8. Qo'llanma screenshot of the Chizmalar page (`scripts/guide/konstruktor.py`)
- [ ] 9. Archive together with `add-window-constructor` (its `constructions` spec is not merged yet)

Seen while checking, not part of this change: a list whose request fails (500) shows the "no records" text
instead of an error. It hid a missing local migration (`konstruktor.0003`) during the check.
