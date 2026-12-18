# Change: add-drawings-menu  (status: proposed)

Continues `add-window-constructor`. Method notes: `docs/reference/profstroy-method.md` §1.

## Why
A drawing can be reached only from inside a Loyiha card ("Chizmalar — konstruktor" block). Whoever draws has to
find or create the Loyiha first, then scroll to the block. There is no place that shows what has been drawn,
and no way to say "I want to draw" from the menu. ProfStroy has both entries on its order list: "new order"
and "new product", which opens a temporary order and goes straight to the drawing.

## What changes
- **Sidebar → Savdo → "Chizmalar"** (`/drawings`, page `constructions`): every construction of every Loyiha
  as a table: thumbnail, code and name, Loyiha (code, client), size, m², count, profile system, last change.
  Search by construction code / name, Loyiha code / name, client name. Filter by profile system.
  A row opens the editor.
- **"Yangi chizma"** on that page, one dialog, two ways:
  - *Mavjud loyiha*: pick a Loyiha that is still editable (draft / confirmed) → the editor opens for it.
  - *Yangi loyiha*: name + client (search or create by typing) → the Loyiha is created as a draft and the editor
    opens. Needs `projects.create`; without it this tab is hidden.
- The editor's "back" crumb returns to where the user came from (Chizmalar or the Loyiha).
- API: `GET /konstruktor/constructions/` rows carry the Loyiha (`project: {id, code, name, status, client}`),
  search covers the Loyiha and its client, sorting by `updated_at`, `code`, `area_m2`.

## Out of scope
- A drawing without any Loyiha (a loose sketch, attached later). Open question for the owner; see `design.md` D1.
- The builder itself (divide dialog, equalise, handle height…): change `adopt-profstroy-builder`.

## Impact
- Apps: `konstruktor` (serializer, viewset search / ordering). No migration, no new page key.
- Frontend: `modules/konstruktor/DrawingsListPage.tsx`, `NewDrawingDialog.tsx`, `nav.ts`, `App.tsx`, the
  editor's crumb, the Qo'llanma chapter.
- Permissions: unchanged. The list needs `constructions.view`; creating a Loyiha from the dialog needs
  `projects.create` as it does today.
