# Tasks: add-shop-floor-stages

## This change
- [x] 1. Proposal, design (D1–D4 with rejected options), spec delta
- [x] 2. Models + migration 0005: `Workstation.start_rule` (seeded rows `free`, new rows `after_previous`),
       `QualityCheckTemplate`, `QualityCheck`; Uchastka `TRACK` + chatter page
- [x] 3. Services: gating in start, hand-over cap in pause / finish, checks copied at opening, template sync (+ copy
       into not-started bosqichlar), record a check (fail needs a note, history event), one-off check, required
       checks block finish, reorder
- [x] 4. Selectors / API: card `ready` / `waiting` / `checks`, ready-only station badge, overview `blocked` and
       `failed`; workstation serializer with `checks`, `files`; `reorder/`, `operations/{id}/checks/`
- [x] 5. API tests: gating refuses start (both rules), cap, free unchanged, checks copied, template reaches pending
       bosqich, measure pass / fail, fail needs note, required blocks finish and completing pause, plain pause ok,
       one-off check rights, settings rights, reorder
- [x] 6. Frontend: Sozlamalar → Bosqichlar list (↑/↓) + form (rule, instructions, files, checklist), card Sifat
       nazorati sheet, dimmed waiting cards, "kutadi" in Umumiy
- [x] 7. Qo'llanma chapter, Yordam line, CHANGELOG
- [x] 8. Backend suite, `tsc -b` + build, browser check (tablet size)

## Later
- [ ] Photo checks (camera on the tablet)
- [ ] Routes per product type (which Uchastkalar a product skips)
- [ ] Gating per item (hand-over per item)
- [ ] Brak → remake into the first stage
- [ ] Naryad record page with its quality history; quality report (fails by Uchastka / check)
