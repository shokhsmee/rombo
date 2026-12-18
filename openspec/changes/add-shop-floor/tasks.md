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
- [ ] 10. Workshop answers to the open questions (below) before phase 2

## Phase 2 — master's view
- [ ] Naryadlar list + record page (progress, time, scrap per stage/worker, chatter)
- [ ] Queue priority (drag) and "shoshilinch"
- [ ] Routes per product type; gating per Uchastka
- [ ] Brak → remake into the first stage
- [ ] Optional: last stage done → Loyiha "Tayyor"
- [ ] Uchastkalar settings page (today: API + Django admin)

## Phase 3 — station tablet
- [ ] PIN / QR worker identification on a shared tablet login
- [ ] Drawing + Raskroy on the card
- [ ] Offline queue of presses

## Phase 4 — numbers
- [ ] Output, scrap %, downtime by reason, lead time; labour per Loyiha

## Open questions for the workshop
1. One tablet per Uchastka shared by several workers, or a phone/tablet per worker? (decides PIN in phase 3)
2. Is a PIN (or badge QR) needed, or is a login per worker acceptable?
3. Are the seven stations right (Kesish, Armirlash, Payvandlash, Tozalash, Furnitura, Oynalash, Qadoqlash)?
   Is aluminium a separate line? Which product types skip which stations?
4. Count pieces (dona) per stage, or m² for glazing?
5. Should a stage wait for the previous one (hard gate) anywhere?
6. Brak: does a scrapped piece get remade at once (back to Kesish), and who decides?
7. When packing finishes, should the Loyiha become "Tayyor" automatically?
8. Words: "Naryad", "Bosqich", "Uchastka" — the ones the workers use?
