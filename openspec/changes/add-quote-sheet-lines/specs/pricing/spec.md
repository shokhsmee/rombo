## ADDED Requirements

### Requirement: Price lists from the workshop's workbook
`POST /pricing/sheet/read/` (.xls / .xlsx, needs `pricing` create) SHALL return every price table of the workbook with
its sheet, title, date, currency, bar length and lines, saving nothing. `POST /pricing/sheet/load/ {file, picks}` SHALL
create one list per picked table, all or none. A loaded list SHALL be inactive and `needs_check` ("Sex tasdiqlamagan"). A
line without a price, with an ambiguous one ("1,200"), or whose price looks like the other currency, SHALL be loaded inactive and named in the notes.

#### Scenario: A so'm price in a USD table
- WHEN a USD table has «арка» at 50 000
- THEN the line is loaded inactive with the reason in the list's notes

#### Scenario: Oversized workbook
- WHEN an .xlsx unpacks to more than 50 MB
- THEN 400 on `file` before it is read

#### Scenario: Name taken
- WHEN one of two picks has the name of an existing list
- THEN 409 on that pick and neither list is created

### Requirement: Unconfirmed price list
A price list SHALL have `needs_check`, shown on the list and the card, changeable with `pricing` update.

#### Scenario: Confirmed by the workshop
- WHEN a user turns it off
- THEN variants no longer warn about that list and the change is in the history
