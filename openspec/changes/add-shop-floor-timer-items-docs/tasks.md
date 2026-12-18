# Tasks: add-shop-floor-timer-items-docs

## This change
- [x] 1. User's answers: timer on each card; 1-2-3-4 = items of the order; instructions + drawing + help
- [x] 2. Archive `add-shop-floor` (phase 1); move its backlog and open questions here
- [x] 3. Models + migrations: `seconds_spent`, `instructions`, `WorkOrderItem`, `OperationItem`, `WorkstationFile`,
       `TimeLog.items`; data migration for live naryads
- [x] 4. Services: items at opening, per-item counts in pause / finish, time spent on close, station files
- [x] 5. Selectors / API: board (now, items, time, instructions), docs, drawing PDF, files; station files
- [x] 6. API tests (items from lines and constructions, per-item counts, time, docs rights, station files)
- [x] 7. Frontend: card timer, item chips + per-item steppers, Ko'rsatma / Chizma / Yordam sheets, overview time
- [x] 8. Qo'llanma chapter, CHANGELOG
- [x] 9. Backend suite, `tsc -b` + build, browser check (tablet size)

## Later (from add-shop-floor)
### Master's view
- [ ] Naryadlar list + record page (progress, time, scrap per stage/worker, chatter)
- [ ] Queue priority (drag) and "shoshilinch"
- [ ] Routes per product type; gating per Uchastka
- [ ] Brak → remake into the first stage
- [ ] Optional: last stage done → Loyiha "Tayyor"
- [ ] Uchastkalar settings page (today: API + Django admin; instructions on the board)

### Station tablet
- [ ] PIN / QR worker identification on a shared tablet login
- [ ] Raskroy (cut plan) of the bosqich on the card
- [ ] Offline queue of presses

### Numbers
- [ ] Output, scrap %, downtime by reason, lead time; labour per Loyiha (from `seconds_spent` / time logs)

## Open questions for the workshop
1. One tablet per Uchastka shared by several workers, or a phone/tablet per worker? (decides PIN)
2. Is a PIN (or badge QR) needed, or is a login per worker acceptable?
3. Are the seven stations right? Is aluminium a separate line? Which product types skip which stations?
4. Count pieces (dona) per stage, or m² for glazing?
5. Should a stage wait for the previous one (hard gate) anywhere?
6. Brak: does a scrapped piece get remade at once (back to Kesish), and who decides?
7. When packing finishes, should the Loyiha become "Tayyor" automatically?
8. Words: "Naryad", "Bosqich", "Uchastka" — the ones the workers use?
