# Change: add-quote-sheet-lines  (status: Parts A and B deployed 2026-12-18, Part C built — design.md)

Continues `adopt-profstroy-builder` / `add-window-constructor`. Source: the workshop's own quote sheets and a video of
how they draw an order today (2026-12-18).

## Why
The user (2026-12-18), in their words: "In Excel, they have prices, they have price lists, and videos learn so deep,
because here show how to draw, and by that for our system we add additionals and corrections."

The files:
- `RAMA_…(2).xls` (from Ramazon, sales): 17 tabs, ~30 profile systems. Each tab is the commercial offer
  (коммерческое предложение) template: the same ~41 lines for every system — profiles in bars (L, Z, T, Балкон T/Z,
  штапик, штульп), PVC steel «Металл», «Ёлка+клей», seals per metre, hardware sets, glass per m², саморез, транспорт,
  пена, услуги per m², подоконник 20–60 cm (per piece and per metre), демонтаж, арка (m), сетка, адаптор труба,
  соединитель (kg). Extra blocks compare one order in several systems ("Энг+колен+термо" vs "Термо 306+колен" vs
  "Бенкам 65") and price «Шотланка» (a decorative grid in the glass).
- `IMG_1083.MOV`: the workshop draws a paper order in their old program: window 1400×1800 ×3 (transom 550 from the
  top, both rows split in two, one tilt-turn sash), aluminium door 1500×2800 ×2 (transom, two door sashes on a
  shtulp), "Стеклопакет белый", "Подоконник 35 см". The frame dialog also has an arch height, per-side frame
  extenders (РАС) and a door threshold (ПОР); the impost dialog has types НОРМАЛЬНЫЙ / МНИМЫЙ / АДАПТОР.
- `video_2026-12-18_19-10-51.mp4`: a silent screen recording scrolling the same xls.

Our konstruktor already draws all of the video's order (transom by size, equal split, tilt-turn, door sashes on a
shtulp, quantity) and fills most profile, seal, hardware, glass and per-m² lines. Measured against the quote sheet,
these lines are still filled by hand, or cannot be priced at all:

| Sheet line | Today | Why it matters |
|---|---|---|
| Ёлка+клей (corner cleats) | not counted | every aluminium frame and sash corner; on Rombo Termo 65 it is in the price list but unmapped |
| Резина A005 (middle seal) | not counted | in the Termo 65 price list, unmapped |
| Металл (PVC steel) | no role | every PVC system on the sheet (Akfa 7000, Engelberg, Rombo Plast, Quatro, Trio) |
| Подоконник 25/30/35/40 | no place to say it | the paper order asks for "Подоконник 35 см" |
| Демонтаж | no place to say it | per old window taken out |
| Балкон T (door impost) | imposts always take the window T | a door's crossbar is the heavier profile |
| Арка | no arched frame | old program has it; priced per metre |
| Адаптор труба / Соединитель | no joint between constructions | two frames coupled side by side |
| Шотланка | no glass grid | its own block on the sheet |
| Variants | one system per construction | the sheet compares 3–5 systems for one client |

## What changes — in three parts, built one at a time

### Part A — fill the remaining sheet lines (no new geometry)
- **Corners** role `corners` (dona): 4 per frame + 4 per sash (each sliding panel is a sash), × count.
- **Sash opening seal** role `rubber_opening` (m): the frame's rebate around every sash opening.
- **Reinforcement** role `reinforcement` (xlist, cut in the Raskroy): one steel piece inside every frame, sash and
  impost piece, shorter by a new system value "Armatura ayirmasi" (mm, each end). Off when the role is not mapped.
- **Door impost** role `door_mullion` (xlist): imposts inside a construction that has a door sash use it; without
  the role they stay `mullion`.
- **Sill** per construction: `sill: {item, length}` — the price-list line (one of the system's sill lines) and its
  length, by default the construction width + a new system value "Podokonnik ustamasi" (mm). Priced per metre, or
  1 piece when the line's unit is a piece. Editor: "Podokonnik" select + length; shown on the Chizma.
- **Dismantling** per construction: `dismantle: true` → role `dismantle` (per construction, × count).

### Part B — new shapes and joints (engine + drawing)
Arched frame (arch height; bent top piece; «Арка» per metre), coupling two constructions (adapter pipe /
connector, joint length), glass grid «Шотланка» (rows × columns, wide/narrow, metres, crosses), frame extenders per
side and a door threshold. Each gets its own design note before building.

### Part C — sales
Variants (price a Loyiha's constructions in 2–4 other systems side by side; the client picks one), loading the
other systems' price lists from the xls (inactive, "Sex tasdiqlamagan" until checked; colour variants such as
Белый / LAM / 306G as separate lists), statuses "O'lchov olindi" / "Taklif berildi" / "Qisman yetkazildi".

## Impact (Part A)
- Apps: `konstruktor` (engine, models, services, drawing PDF), frontend `modules/konstruktor`.
- Migration: role choices + two system fields (`reinforcement_deduction`, `sill_overhang`), defaults 0 / 100.
- Endpoints unchanged; the design JSON gains optional `sill` and `dismantle`; the engine output gains counts/lengths.
- Existing constructions: same result until their system maps the new roles and they are saved again (a system
  change never re-cuts a drawn construction, as before); Rombo Termo 65 gets «Елка+клей» →
  `corners` and «Резина A005» → `rubber_opening` only after the workshop confirms the counts.

## Impact (Part C)
- Apps: `konstruktor` (variants, system copy), `pricing` (workbook reader, `needs_check`), `projects` (statuses, mixed
  currency amount), `dashboard`, `mrp`; frontend `konstruktor`, `pricing`, `projects`, guide.
- Migrations pricing.0003, projects.0007, konstruktor.0009 (additive). New dependency `xlrd` (reads .xls).
- The dashboard's "top clients" counts sales only (drafts and offers were in it before).

## Open questions for the workshop
1. Ёлка+клей: per corner of frames and sashes only, or also per impost end?
2. A005: around each sash opening, or along every impost too?
3. Sill length: construction width + how much? Do they sell sills cut to length (m) or whole (piece)?
4. Is «Балкон T» the impost of a balcony door, and «Балкон Z» its sash (now mapped to `door_sash`)?
5. Which systems on the sheet are still sold, and are the 2026 prices current?
