# Tasks: add-shop-floor

## Phase 1 (this change)
- [x] 1. Read production/MRP/konstruktor/access; summary in proposal.md
- [x] 2. Proposal, design, spec deltas
- [x] 3. `Company.shop_floor_enabled`, `User.shop_floor_mode` + migrations; `/auth/me/` fields
- [x] 4. App `production`: models, seed migration (Uchastkalar, role "Sex ishchisi"), page `shop_floor`
- [x] 5. Services: open naryad (auto on → production, by hand), start / pause / finish, cancel; realtime publish
- [x] 6. API: board, operation actions, work orders + candidates, workstations; switch check
- [x] 7. API tests (switch off, permissions, start/pause/finish rules, two workers, auto-open, live publish)
- [x] 8. Frontend: `modules/production` (Ish doskasi page, minimal shell, landing redirect), menu, live refresh,
       Company + User toggles, Qo'llanma
- [x] 9. Backend suite, `tsc -b` + build, browser check (tablet size), CHANGELOG
- [x] 10. Phase 2+ backlog and the workshop questions moved to `add-shop-floor-timer-items-docs`
