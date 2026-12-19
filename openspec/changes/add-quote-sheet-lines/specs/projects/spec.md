## MODIFIED Requirements

### Requirement: Status workflow
Allowed moves SHALL be:

| From | To |
|---|---|
| draft | measured, offered, confirmed, cancelled |
| measured | offered, confirmed, draft, cancelled |
| offered | confirmed, measured, draft, cancelled |
| confirmed | procurement, production, draft, cancelled |
| procurement | production, cancelled |
| production | ready |
| ready | part_delivered, delivered |
| part_delivered | delivered |
| delivered | closed |
| cancelled | draft |
| closed | — |

`measured` ("O'lchov olindi"), `offered` ("Taklif berildi") and `part_delivered` ("Qisman yetkazildi") may be skipped.
Before `confirmed` a Loyiha is not a sale in any figure; `confirmed` … `part_delivered` are orders in hand.
`POST /projects/{id}/status/ {status, comment}`. Detail returns `allowed_statuses`. The row is locked
(`select_for_update`) during the check. The move `confirmed → procurement` is also made by the system when
the first purchase order holding the Loyiha's lines is sent (see `procurement`).

#### Scenario: Invalid jump
- WHEN draft → ready
- THEN 400 on field `status`

#### Scenario: Cancel needs a reason
- WHEN → cancelled without comment
- THEN 400 on field `comment`

#### Scenario: First order sent
- WHEN a `confirmed` Loyiha's lines are on an order that is sent
- THEN the Loyiha is `procurement`

#### Scenario: Offer before the sale
- WHEN a Loyiha is `offered`
- THEN its lines, drawings and hisob-kitob are editable and the dashboard does not count it as a sale

#### Scenario: Straight to confirmed
- WHEN a draft is confirmed without `measured` or `offered`
- THEN it is allowed, and its materials are frozen as from any pre-sale status
