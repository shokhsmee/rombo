# ADR 0016 — The Rombo mark is the soft "A", black on white

- Status: accepted
- Date: 2026-12-22
- Relates to: ADR 0006 (house style); replaces the three-squares mark described in AGENTS.md §3

## Context
The owner chose a new mark: a slanted capsule joined by a curved neck to a ball, reading as a soft "A",
black on a white background. The company may also be renamed (names starting with A are being considered).
Only a raster (PNG, ~280 px) of the mark exists so far; no vector file yet.

## Decision
1. The mark is one image, `frontend/public/brand/rombo-mark.png` (black, transparent background), with a white
   copy `rombo-mark-white.png`. They are made from the owner's image without redrawing: largest shape kept,
   cropped square, darkness → transparency.
2. `BrandMark` (components/Brand.tsx) shows that PNG as a CSS mask over `currentColor`, so callers keep
   choosing the colour: `text-ink` in the app (black on white, light in the dark theme), white on dark panels,
   black on print pages. The mark is no longer red.
3. Browser and installed-app icons: `favicon.ico` (16–64), `favicon.png`, `apple-touch-icon.png`,
   `icon-192/512.png` (black mark on white) and `manifest.webmanifest`. `favicon.svg` is removed.
4. `public/brand/*.svg` keep their names for README/email use and embed the PNG.

## Rejected
- *Trace the image into an SVG path ourselves* — the mark must come from its designer; a hand trace drifts from
  the original. When the designer's SVG arrives it replaces the PNG in the same places (no code change in callers).
- *Keep the red mark colour* — the owner asked for black on white.

## Open
- The licence / designer's vector file for the mark is the owner's to obtain.
