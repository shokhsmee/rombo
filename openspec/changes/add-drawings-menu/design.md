# Design: add-drawings-menu

## D1. Every drawing still belongs to a Loyiha
**Chosen: the menu creates or picks a Loyiha first, then draws.** A draft Loyiha needs only a name and a client,
and the client can be created by typing a name in the same dialog, so the way from the menu to the canvas is
one dialog. This is what ProfStroy does ("new product" opens a temporary order, then the drawing).

Rejected for now: *a drawing with no Loyiha* (`Construction.project` nullable, attach later). It gives a
pure price calculator ("how much is 1300 × 1400?") with no client typed. It also touches everything that
assumes a Loyiha: derived order lines, the lock by Loyiha status, chatter events, the cut plan and the PDF
title block, MRP. It can be added on top of this change without redoing it. Needs the owner's yes.

Rejected: *a separate "Chizma" document between the Loyiha and its constructions* (CH-00001 holding several
constructions). The Loyiha already is that container; a second one would give two places to look.

## D2. A table, not a card wall
The Loyiha card shows its few constructions as cards. The menu page will hold hundreds, needs paging, sorting
and search, and every other list in Rombo is `DataTable` + `Toolbar`. The thumbnail is a column.

## D3. No new page key
`constructions` already means "may see / draw constructions". A second key for the same data would let the
menu and the Loyiha block disagree.

## D4. Where "back" goes
The editor route stays `/projects/:id/constructions/:cid` (links in chatter, guide and PDFs keep working).
The list passes `state.from = "drawings"`; the crumb shows "Chizmalar" then, otherwise "Loyihalar".
