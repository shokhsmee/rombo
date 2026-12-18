## MODIFIED Requirements

### Requirement: Uchastkalar
Workstations SHALL have a name, order, active flag, instructions (text) and files (PDF or image, at most 25 MB).
A fresh database SHALL hold Kesish, Armirlash, Payvandlash, Tozalash, Furnitura, Oynalash, Qadoqlash in that
order. Instructions and files SHALL be changed only with `shop_floor` create and read with `shop_floor` view.

#### Scenario: Seeded line
- WHEN `GET /production/workstations/` runs on a new database
- THEN seven Uchastkalar are listed in line order

#### Scenario: Master writes instructions
- WHEN a user with `shop_floor` create patches Kesish with instructions and uploads `kesish.pdf`
- THEN the board's Kesish entry carries the text and the file, and a worker can download the file

#### Scenario: Worker cannot edit
- WHEN a user with `shop_floor` view and update only uploads a file to an Uchastka
- THEN 403

## ADDED Requirements

### Requirement: Naryad items
A naryad SHALL hold items numbered 1…n, written when it opens: the Loyiha's Konstruktor constructions (name, size,
count) when it has any, else its item lines (product type, m², quantity). The naryad quantity is the sum of the
item quantities, and every bosqich keeps done and brak per item. Board cards SHALL list the items with their own
planned / done / brak / left.

#### Scenario: Items from item lines
- WHEN a Loyiha with Termo 12.5 m² × 4 and a door × 1 moves to production
- THEN the naryad has items 1 (× 4) and 2 (× 1) and quantity 5

#### Scenario: Items from Konstruktor
- WHEN the Loyiha has constructions "Oshxona" × 2 and "Balkon" × 1
- THEN the naryad has items 1 "Oshxona" × 2 and 2 "Balkon" × 1 and quantity 3

### Requirement: Per-item counts
Pause and finish SHALL accept `items: [{item, qty_done, qty_scrap}]`. Each item's done + brak SHALL never exceed its
own quantity (400) and the bosqich totals are their sums. Without `items` the totals fill the items in order, so
the one-tap finish keeps working. The time log keeps the per-item counts of the press.

#### Scenario: Per-item pause
- WHEN the naryad has items 1 (× 4) and 2 (× 1) and the worker pauses with item 2: 1 done
- THEN item 2 is full, item 1 has 4 left, and the bosqich shows 1 done

#### Scenario: Item over its quantity
- WHEN the worker reports 2 done for item 2 (× 1)
- THEN 400 and nothing changes

#### Scenario: One tap finish fills every item
- WHEN a worker finishes Kesish of a 5-piece naryad with qty_done 5 and no items
- THEN every item of Kesish is full

### Requirement: Card timer
Every closed time log SHALL add its duration to the bosqich's time spent. The board SHALL send the server time,
and each card SHALL show a running clock: the time spent plus the open stretches, ticking each second while someone is on it and frozen when paused; "Mening ishim" shows the worker's own
stretch. The overview cell shows the bosqich's time.

#### Scenario: Pause keeps the time
- WHEN a worker starts Kesish, works 10 minutes and pauses
- THEN the card shows 10:00 and stays at 10:00 until someone presses Davom ettirish

#### Scenario: Two workers
- WHEN two workers work on one bosqich for 10 minutes each and pause
- THEN the bosqich's time spent is 20 minutes

### Requirement: Order documents on the card
`GET /production/work-orders/{id}/docs/` (needs `shop_floor` view and the switch) SHALL return the naryad's items
(with the construction's design, result and profile widths when the item is a construction) and the Loyiha's file
names, without prices. `GET …/drawing/[?item=<id>]` SHALL return the Chizma PDF of the naryad's constructions or of
one item, and `GET …/files/{fid}/` one of the Loyiha's files. The tablet draws the construction and opens the files.

#### Scenario: Worker opens the drawing
- WHEN a "Sex ishchisi" (no `projects` or `constructions` right) opens Chizma on a card
- THEN the items with their drawings and the Loyiha's files are shown, and the PDF downloads

#### Scenario: File of another Loyiha
- WHEN `GET /production/work-orders/{id}/files/{fid}/` names a file of another Loyiha
- THEN 404

### Requirement: Board help
The board SHALL have a "Yordam" sheet explaining the Uchastka picker, the card, Boshlash, To'xtatish, Davom
ettirish, Tugatish, the timer, items and documents in short Uzbek sentences.

#### Scenario: New worker
- WHEN a worker taps "Yordam" in the board's frame
- THEN the sheet opens with the steps and closes with one tap
