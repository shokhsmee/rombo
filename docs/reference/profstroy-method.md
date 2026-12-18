# ProfStroy 4 method (what the konstruktor learns from it)

ПрофСтрой 4 (ПрофСегмент) is the window program most CIS workshops calculate with. This page restates, in our
own words, how it lets a user draw and how it turns the drawing into sizes. Source: the vendor's public online
help, `https://profsegment.ru/files/help4v/help4v.htm` (pages "Оформление заказов", "Конструктив" and its
children, "Каталоги → Список проектов → Проект", "Настройки → Графические настройки"), read 2026-12-18.
We reuse the method. We do not copy their icons, texts, report templates or profile databases, and the name
"ПрофСтрой" does not appear in Rombo's UI.

Companion page: `romchi-formulas.md` (the chain and quantities we already took from Romchi).

## 1. Order → product → element

- A **project** (order) has four tabs: main, **products** (drawn constructions, each with a number, count,
  sizes, thumbnail), **extras** (sills, flashings, slopes, connectors: not drawn, tagged with a product number or
  0 for the whole order) and **works** (delivery, installation).
- Two ways in from the project list: "new project" (header first) and "new product" (creates a temporary
  project and goes **straight to the drawing**). A temporary project gets its real number when its status changes.
- **Defaults cascade**: project (profile system, filling, three colours: base / inside / outside) → new-product
  dialog (pre-filled, changeable for this product only) → system rules (which profile article goes on which side,
  allowed hardware, default handle) → one element overridden by hand.
- States lock in steps: calculated → ready (products and extras locked) → in production (everything locked) →
  finished.

## 2. Starting a product

One dialog: profile system (tree), blank frame or a **typical product** from that system's library, **contour
shape** (rectangle, arch, segment, circle, pentagon, two triangles, two trapezoids, polygon), width, height,
"smaller" height (arch / trapezoid), count, colours, view (from inside / outside / opening side).
A second tab enters bare glass units as a table (article, w, h, count).

## 3. The builder: select, then act

Canvas in the middle, tools on the left, a docked panel on the right with the live price, count, colours, and
the properties of whatever is selected. No element tree. A click selects a profile or a filling; Shift or a
crossing rectangle selects several. The status bar names the selection ("frame profile, L = 1000, 45° × 45°, #3").

| Step | Command | What the dialog asks |
|---|---|---|
| Divide | select a filling → divide vertically / horizontally | size (default: half); measured **from the left corner / right corner / origin**, of the **frame or of the opening**; or a **step** repeated; or a table of several steps (axis to axis, or all from one base); what to set: **impost / crossbar / glazing bar / shtulp** |
| Equalise | select cells → equalise | what becomes equal: **visible light openings / filling sizes / sash sizes / axes**; along the width or the height |
| Sash | select a filling → set sash | hardware set (it carries the opening type: turn, tilt, tilt-turn, sliding), opening side, **handle height** (middle / fixed / at N mm), handle and hinge article |
| Filling | select a filling → properties | filling article (glass unit formula, sandwich…) |
| Extras in the product | mosquito net, glazing-bar grid (cells h × v), slopes calculator, free text labels | |
| Frame work | add a box next to a selected frame side (1–32, gap), split a frame in two, convert a side to an arc (radius or rise), move a profile by length / angle | |

Positions are always to the divider **axis**; frame sizes are **outer** sizes. Glass size is never typed: it is
derived and printed in the cell. Dividing in thirds by axis gives unequal glass, which is why equalising by
light opening is the most used fix-up. A sash may hold its own impost (balcony door with a crossbar); sashes
nest. Double-click on a sash flips its opening side.

Fast paths: typical products (they store their equalise rule, so a template resizes correctly), copy products
between projects, count per product, undo / redo, hotkeys for divide, sash, equalise, calculate.

## 4. What the drawing shows

- Opening marks: lines from the hinge side meeting at the handle side; tilt adds a second triangle meeting at the top.
- Handle glyph on the sash with a boxed height callout; mitred corners drawn as mitres.
- In each cell: glass size and its formula ("415 × 1290 / СПД 40 (4-14-4-14-4)").
- Dimension chains below and to the right, switchable: none / from one base / one line / several lines / overall only.
  Optional: handle, impost inside a sash, sash sizes, hinges.
- "View from inside" label; mosquito net as hatch + "M"; sliding: a plan view of the rails above the product.
- Problems are drawn **on the canvas where they are**: red circle at a joint with no rule, yellow oval on a
  side whose filling has no rule. Hardware limits (max width, height, half-perimeter, weight, or an allowed
  w × h polygon) warn on calculate.

## 5. Sizes: four system constants and four numbers per profile

Every profile is a vector with a width. Frame and sash vectors lie on the **outer edge**; impost and shtulp
vectors lie on the **axis**. Per profile article: `W` visible width, `B` edge-to-axis (0 for frame / sash, W/2
for a symmetric impost), `N` overlap flange (наплав), `F` hardware groove. Per system: **weld allowance**
(per end), **N**, **sash overlap** (нахлёст: how far the sash covers the profile it closes on), **impost
entry** (заход: how far the impost end passes the rebate). Per filling group: **gap** (glass edge to rebate).

| Size | Rule | Stated in the help? |
|---|---|---|
| Welded piece | sketch length + 2 × weld allowance (1000 → 1005 at 2.5) | yes |
| Glass | span between vectors − Σ per side `(W − B) − N + gap` | numbers yes (31, 53, 19.5 with gap 8); the formula is our reading and reproduces all three |
| Bead | glass + 2 × gap (rebate to rebate); cut by bisector for PVC, one side shortened for aluminium | yes |
| Sash outer | opening between vectors − Σ per side `(W − B) − sash overlap` | definition yes, formula inferred: check on a real order |
| Impost | span − Σ distance to the rebate + 2 × impost entry; or an explicit "size from the axis" per joint (1000 − 2 × 30 = 940) | definition yes, formula inferred |
| Butt (L) joint | explicit allowance or truncation per joint (1000 − 2·30 − 2·25 = 890) | yes |

Anything that does not follow the constants gets an explicit size on the joint, which wins.

**Difference from our engine today.** `ProfileSystem.frame_width` (and `mullion_width / 2`) is one number used
for both the sash reference (the visible edge, `W`) and the glass reference (the rebate, `W − N`). ProfStroy
keeps them apart with `N` and `gap`. With one number, either the sash or the fixed glass is off by about `N`
unless a deduction absorbs it, and our deductions cannot be negative. To settle with the workshop's numbers.

**Shtulp.** The help gives its vector (on the axis) but no rule for the distance between the two sashes or for its cut
length. Ours are two numbers per system, `shtulp_gap` and `shtulp_deduction` (our reading; check on a real order).

## 6. Rules attach materials to the drawing

Nothing but frame, sash, impost and filling is drawn. Everything else arrives by rules, each a list of
conditions plus lines with quantity logic:

| Rule set | Hangs on | Gives |
|---|---|---|
| Joints | a pair of profile articles × joint type (adjoining, mitre, L, T) | cut geometry, connectors, screws |
| Compositions | one profile article (or a series) | reinforcement, sill profile, drainage caps, seals; flags default / mandatory / one-of-a-group |
| Filling groups | profile group × filling thickness | bead, glazing seals, setting blocks, per side |
| Hardware sets | chosen per sash | parts by sash size, weight range, handle height |
| Kits | added by hand to the order | sill + caps, flashing; formulas on length / count |

Quantity vocabulary shared by all lines: fixed count, **step + count per step + threshold**, coefficient,
± correction in mm, fixed length, round to even / up, once per element, cut angles. Rounding of consumables to
pack size happens at order level. Each calculated line remembers which rule produced it.

Ours today: `ProfileSystemItem` role × factor. It covers "per m", "per m²", "per sash", "per impost end" and
nothing conditional (no step logic, no size or weight ranges, no thickness-dependent bead).

## 7. Cutting and price

- Bars: blade width, end trim per bar, **usable offcut per article**, bar length per article, pair cuts,
  several orders cut together, "approve" writes off bars and stores offcuts. Sheets (glass, panels) nest in 2-D.
- Price mode per order: whole bars / bars with offcut valuation / net length + waste % / flat price list.
  Live price in the builder on every edit.

## 8. Not available publicly

Rendered layouts of their print forms, video transcripts, any Akfa / Imzo / Engelberg / Newton database.
Our profile numbers still have to come from the workshop.
