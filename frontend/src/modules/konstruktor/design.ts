// The construction design: a frame split into cells by imposts. Same JSON the backend engine reads
// (apps/konstruktor/engine/geometry.py). Only layout lives here; every number shown to the user
// (pieces, glass sizes, price) comes from the engine.

export type Fill = "glass" | "panel" | "lambri";
export type SashType = "turn" | "tilt" | "tilt_turn" | "door" | "sliding";
export type Slide = "center" | "left" | "right";
export type Hinge = "left" | "right" | "top" | "bottom";
/** `panels` and `slide` belong to a sliding sash: equal panels on rails, no impost between them.
 *  `handle.at` is mm from the sash bottom, `out` = opens outwards, `net` = with a mosquito net. */
export type Sash = {
  type: SashType; hinge?: Hinge; panels?: number; slide?: Slide;
  handle?: { at: "middle" | number }; out?: boolean; net?: boolean;
};
/** What stands between two parts. A shtulp closes two sashes onto each other: no fixed post in the opening. */
export type Divider = "impost" | "shtulp";

/** Strips (lamel) of a lambri filling: their width in mm and whether they lie (h) or stand (v). */
export type LambriDir = "h" | "v";
export type Lambri = { width: number; dir: LambriDir };
export const LAMBRI_DEFAULT: Lambri = { width: 100, dir: "h" };
export const LAMBRI_MIN = 50, LAMBRI_MAX = 600;
export const LAMBRI_DIR_LABEL: Record<LambriDir, string> = { h: "Yotiq", v: "Tik" };

/** «Шотланка»: bars inside the glass unit, rows × columns of equal panes; wide or narrow bars (add-quote-sheet-lines D3). */
export type GridKind = "wide" | "narrow";
export type Grid = { rows: number; cols: number; kind?: GridKind };
export const GRID_LABEL: Record<GridKind, string> = { narrow: "Tor", wide: "Keng" };
export const MAX_GRID = 12;

export type Leaf = { fill?: Fill; glass?: number | null; sash?: Sash | null; lambri?: Lambri; grid?: Grid | null };
/** With a `sash` the imposts stand inside that sash (a balcony door with a crossbar); sizes still span the whole cell. */
export type SplitCell = { split: "v" | "h"; sizes: number[]; cells: Cell[]; dividers?: Divider[]; sash?: Sash | null };
export type Cell = Leaf | SplitCell;
/** A window sill: a price-list line and its length in mm; without `length` it is the width + the system's sill
 *  overhang (add-quote-sheet-lines). */
export type Sill = { item: number; length?: number | null };
/** The four sides of the frame. */
export type Side4 = "left" | "right" | "top" | "bottom";
export const SIDES: Side4[] = ["left", "right", "top", "bottom"];
export const SIDE_NAME: Record<Side4, string> = { left: "Chap", right: "O'ng", top: "Yuqori", bottom: "Past" };
/** A joint with the next construction along a side: a flat connector or an adapter pipe (D2). */
export type Join = "connector" | "adapter";
export const JOIN_LABEL: Record<Join, string> = { connector: "Biriktirgich", adapter: "Adapter truba" };
export const MIN_ARCH = 100, MIN_STRAIGHT = 300, MIN_EXT = 10, MAX_EXT = 200;

/** `sill` and `dismantle` (an old window is taken out for this one) belong to the construction as a whole, and so do
 *  Part B's shapes (add-quote-sheet-lines design.md): `arch` — the frame top is a circular segment of rise `h` over the
 *  whole width; `extenders` — mm added outside the frame on a side; `joins`; `threshold` — the bottom frame piece is
 *  a door threshold. */
export type Design = {
  w: number; h: number; root: Cell; sill?: Sill | null; dismantle?: boolean;
  arch?: { h: number } | null; extenders?: Partial<Record<Side4, number>>; joins?: Partial<Record<Side4, Join>>; threshold?: boolean;
};

/** The arch of a design: its radius and where a curve `inset` mm inside the outer one is at x (y down from the top).
 *  Same formulas as `Arch` in the engine. */
export type ArchGeom = { w: number; rise: number; radius: number; y: (x: number, inset?: number) => number };
/** Nothing may sit on top of an arch (D1): drops a top extender and a top joint when the design has one. */
export function clearArchTop(d: Design): Design {
  if (!d.arch) return d;
  const drop = <T extends object>(o: T | undefined) => {
    if (!o || !("top" in o)) return o;
    const { top: _, ...rest } = o as T & { top?: unknown };
    return Object.keys(rest).length ? (rest as T) : undefined;
  };
  return { ...d, extenders: drop(d.extenders), joins: drop(d.joins) };
}

export function archOf(d: Pick<Design, "w" | "arch">): ArchGeom | null {
  const rise = d.arch?.h;
  if (!rise || rise <= 0 || rise > d.w / 2 + 1e-6) return null;
  const radius = (d.w * d.w / 4 + rise * rise) / (2 * rise);
  const y = (x: number, inset = 0) => {
    const r = radius - inset, dx = Math.min(Math.abs(x - d.w / 2), r);
    return radius - Math.sqrt(Math.max(r * r - dx * dx, 0));
  };
  return { w: d.w, rise, radius, y };
}

/** The outline of an arched frame (inset 0) or of its inner edge (inset = frame width), as an SVG path. */
export function archOutline(a: ArchGeom, h: number, inset = 0): string {
  const x1 = inset, x2 = a.w - inset, y = a.y(x1, inset), r = a.radius - inset;
  return `M${x1} ${h - inset}V${y}A${r} ${r} 0 0 1 ${x2} ${y}V${h - inset}Z`;
}

export const isSplit = (c: Cell): c is SplitCell => "split" in c && !!(c as SplitCell).split;

export const MIN_CELL = 150;

export const SASH_LABEL: Record<SashType, string> = {
  turn: "Burilma",
  tilt: "Fortochka",
  tilt_turn: "Burilma-qiyalama",
  door: "Eshik",
  sliding: "Razdvijnoy",
};
export const FILL_LABEL: Record<Fill, string> = { glass: "Oyna", panel: "Panel", lambri: "Lambri" };

/** "root.cells.1.cells.0" ↔ [1, 0] */
export type Path = number[];
export const pathKey = (p: Path) => ["root", ...p.flatMap((i) => ["cells", String(i)])].join(".");

export function cellAt(root: Cell, path: Path): Cell {
  let c = root;
  for (const i of path) c = (c as SplitCell).cells[i];
  return c;
}

/** The cell at `path`, or null when the drawing has none there any more (after an undo, say). */
export function findCell(root: Cell, path: Path): Cell | null {
  let c: Cell | undefined = root;
  for (const i of path) c = c && isSplit(c) ? c.cells[i] : undefined;
  return c ?? null;
}

function replaceAt(root: Cell, path: Path, fn: (c: Cell) => Cell): Cell {
  if (!path.length) return fn(root);
  const s = root as SplitCell;
  const [i, ...rest] = path;
  return { ...s, cells: s.cells.map((c, j) => (j === i ? replaceAt(c, rest, fn) : c)) };
}

export const updateCell = (d: Design, path: Path, fn: (c: Cell) => Cell): Design => ({ ...d, root: tidy(replaceAt(d.root, path, fn)) });

/** Hinges on the left or right: the sashes that can meet at a shtulp. */
export const isSideHung = (s?: Sash | null): s is Sash => !!s && (s.type === "turn" || s.type === "tilt_turn" || s.type === "door");
export const isShtulp = (s: SplitCell, i: number) => s.dividers?.[i] === "shtulp";

/** A shtulp that lost one of its sashes becomes an impost again, whatever edit took the sash away. */
function tidy(c: Cell): Cell {
  if (!isSplit(c)) return c;
  const cells = c.cells.map(tidy);
  const next = cells.some((x, i) => x !== c.cells[i]) ? { ...c, cells } : c;
  if (!next.dividers) return next;
  const dividers = next.dividers.map((k, i): Divider => (k === "shtulp" && isSideHung(cells[i].sash) && isSideHung(cells[i + 1].sash) ? k : "impost"));
  if (dividers.includes("shtulp")) return dividers.some((k, i) => k !== next.dividers![i]) ? { ...next, dividers } : next;
  const { dividers: _, ...rest } = next;
  return rest;
}

// ------------------------------------------------------------------ the sash

/** The cell whose sash the cell at `path` belongs to: itself, or the divided sash it stands in. */
export function sashOwner(root: Cell, path: Path): Path | null {
  for (let n = path.length; n >= 0; n -= 1) if (cellAt(root, path.slice(0, n)).sash) return path.slice(0, n);
  return null;
}

/** Put a sash on a cell, or take it off (null): the imposts inside it then stand in the frame. */
export function setSash(d: Design, path: Path, sash: Sash | null): Design {
  return updateCell(d, path, (c) => {
    if (sash) return { ...c, sash };
    const { sash: _, ...rest } = c;
    return rest as Cell;
  });
}

/** The same sash with another opening: what both kinds have (side, handle, net, outwards) stays. */
export function sashOfType(s: Sash | null | undefined, type: SashType): Sash {
  if (s?.type === type) return s;
  const net = s?.net ? { net: true } : {};
  if (type === "sliding") return { type, panels: 2, slide: "left", ...net };
  const out = s?.out ? { out: true } : {};
  if (type === "tilt") return { type, hinge: "bottom", ...out, ...net };
  return { type, hinge: s?.hinge === "right" ? "right" : "left", ...(isSideHung(s) && s.handle ? { handle: s.handle } : {}), ...out, ...net };
}

/** Whether the sash at `path` meets another one at a shtulp: its hinges then have to stay on the outer side. */
export function atShtulp(root: Cell, path: Path): boolean {
  const parent = path.length ? cellAt(root, path.slice(0, -1)) : null, i = path[path.length - 1];
  return !!parent && isSplit(parent) && (isShtulp(parent, i - 1) || isShtulp(parent, i));
}

/** Hinges to the other side; a sliding unit opens the other way. Null when there is no other side. */
export function flipSash(d: Design, path: Path): Design | null {
  const s = cellAt(d.root, path).sash;
  if (!s || atShtulp(d.root, path)) return null;
  if (s.type === "sliding") return (s.slide ?? "center") === "center" ? null : setSash(d, path, { ...s, slide: s.slide === "left" ? "right" : "left" });
  if (s.type === "tilt") return setSash(d, path, { ...s, hinge: s.hinge === "top" ? "bottom" : "top" });
  return setSash(d, path, { ...s, hinge: s.hinge === "right" ? "left" : "right" });
}

/** Whether a shtulp can stand between parts i and i + 1: side by side in the frame, and neither sash is already
 *  closed onto another one. A cell that has no sash yet gets one. */
export function canShtulp(d: Design, path: Path, i: number): boolean {
  const s = cellAt(d.root, path);
  if (!isSplit(s) || s.split !== "v" || sashOwner(d.root, path) || isShtulp(s, i - 1) || isShtulp(s, i + 1)) return false;
  return [s.cells[i], s.cells[i + 1]].every((c) => (isSplit(c) ? isSideHung(c.sash) : c.sash?.type !== "sliding"));
}

export function setDivider(d: Design, path: Path, i: number, kind: Divider): Design {
  return updateCell(d, path, (c) => {
    const s = c as SplitCell;
    const dividers = s.cells.slice(1).map((_, k): Divider => (k === i ? kind : s.dividers?.[k] ?? "impost"));
    if (kind === "impost") return { ...s, dividers };
    const hung = (x: Cell, hinge: Hinge, type: SashType): Cell => ({ ...x, sash: { ...(isSideHung(x.sash) ? x.sash : sashOfType(x.sash, type)), hinge } });
    return { ...s, dividers, cells: s.cells.map((x, k) => (k === i ? hung(x, "left", "tilt_turn") : k === i + 1 ? hung(x, "right", "turn") : x)) };
  });
}

/** Span of the cell at `path` (its width and height in mm). */
export function spanOf(d: Design, path: Path): { w: number; h: number } {
  let w = d.w, h = d.h, c = d.root;
  for (const i of path) {
    const s = c as SplitCell;
    if (s.split === "v") w = s.sizes[i]; else h = s.sizes[i];
    c = s.cells[i];
  }
  return { w, h };
}

/** 766.666 → 766.67, 940 → 940: sizes are kept to a hundredth of a mm (equal glass needs it). */
export const mm = (v: number) => Number(v.toFixed(2));

/** Even parts that add up exactly to `span` (the last one takes the rounding). */
export function evenSizes(span: number, n: number): number[] {
  const part = Math.round(span / n);
  return Array.from({ length: n }, (_, i) => (i === n - 1 ? mm(span - part * (n - 1)) : part));
}

/** One divider at `at` mm from the start (left / top) or the end of the cell. */
export function sizesAt(span: number, at: number, from: "start" | "end"): number[] {
  return from === "start" ? [mm(at), mm(span - at)] : [mm(span - at), mm(at)];
}

/** A divider every `step` mm from the start or the end; what is left over is the last part. */
export function sizesEvery(span: number, step: number, from: "start" | "end"): number[] {
  if (!(step >= MIN_CELL)) return [];
  const n = Math.floor(span / step + 1e-6);
  const rest = mm(span - n * step);
  const sizes = [...Array.from({ length: n }, () => mm(step)), ...(rest > 0 ? [rest] : [])];
  return from === "start" ? sizes : sizes.reverse();
}

/** Split a leaf into parts of the given sizes; its filling goes to every part. With `inSash` the imposts stand
 *  inside the leaf's sash; otherwise in the frame, and the sash goes to the first part (the last one when it meets a
 *  shtulp there).
 *  Dividing a part of a split the same way adds imposts to that split: all its parts stay one row, so they can be
 *  made equal together and share one dimension line. */
export function divideCell(d: Design, path: Path, dir: "v" | "h", sizes: number[], inSash = false): { design: Design; path: Path } {
  const leaf = cellAt(d.root, path) as Leaf;
  const base: Leaf = fillingOf(leaf);
  if (inSash && leaf.sash) {
    return { path: [...path, 0], design: updateCell(d, path, () => ({ split: dir, sizes, cells: sizes.map(() => ({ ...base })), sash: leaf.sash })) };
  }
  const parentPath = path.slice(0, -1), k = path[path.length - 1];
  const parent = path.length ? (cellAt(d.root, parentPath) as SplitCell) : null;
  const at = parent?.split === dir && isShtulp(parent, k) ? sizes.length - 1 : 0;
  const cells: Leaf[] = sizes.map((_, i) => (i === at && leaf.sash ? { ...base, sash: leaf.sash } : { ...base }));
  if (parent?.split === dir) {
    const put = <T,>(list: T[], items: T[]) => [...list.slice(0, k), ...items, ...list.slice(k + 1)];
    const dividers = parent.dividers && [...parent.dividers.slice(0, k), ...sizes.slice(1).map((): Divider => "impost"), ...parent.dividers.slice(k)];
    return { path: [...parentPath, k + at], design: updateCell(d, parentPath, () => ({
      ...parent, sizes: put(parent.sizes, sizes), cells: put<Cell>(parent.cells, cells), ...(dividers ? { dividers } : {}) })) };
  }
  return { path: [...path, 0], design: updateCell(d, path, () => ({ split: dir, sizes, cells })) };
}

/** What fills a leaf, without its sash: what its parts get when it is divided, or a merged cell keeps. */
function fillingOf(leaf: Leaf): Leaf {
  const base: Leaf = { fill: leaf.fill ?? "glass", glass: leaf.glass ?? null };
  return leaf.fill === "lambri" && leaf.lambri ? { ...base, lambri: leaf.lambri } : base;
}

/** The leaf with another filling: lambri gets its strips (the last ones used, or 100 mm lying), others lose them. */
export function withFill(leaf: Leaf, fill: Fill, last: Lambri = LAMBRI_DEFAULT): Leaf {
  const { lambri, grid, ...rest } = leaf;
  if (fill === "glass" && grid) return { ...rest, fill, grid };
  return fill === "lambri" ? { ...rest, fill, lambri: lambri ?? last } : { ...rest, fill };
}

/** A split that became one cell again keeps the sash it stood in. */
const inSameSash = (leaf: Leaf, s: SplitCell): Leaf => (s.sash ? { ...leaf, sash: s.sash } : leaf);

/** Take away the impost between a cell and its neighbour (the one after it, or before for the last): together they
 *  become one cell with this cell's filling. */
export function mergeCell(d: Design, path: Path): { design: Design; path: Path } {
  const parentPath = path.slice(0, -1), i = path[path.length - 1];
  const parent = cellAt(d.root, parentPath) as SplitCell;
  const cell = parent.cells[i];
  const leaf: Leaf = isSplit(cell) ? { fill: "glass" } : fillingOf(cell);
  if (parent.cells.length === 2) return { design: updateCell(d, parentPath, () => inSameSash(leaf, parent)), path: parentPath };
  const a = Math.min(i, neighbourOf(parent, i));
  const sizes = [...parent.sizes.slice(0, a), mm(parent.sizes[a] + parent.sizes[a + 1]), ...parent.sizes.slice(a + 2)];
  const cells = [...parent.cells.slice(0, a), leaf, ...parent.cells.slice(a + 2)];
  const dividers = parent.dividers && parent.dividers.filter((_, k) => k !== a);
  return { design: updateCell(d, parentPath, () => ({ ...parent, sizes, cells, ...(dividers ? { dividers } : {}) })), path: [...parentPath, a] };
}

/** Undo the split that contains the cell at `path`: the parent becomes one leaf again. */
export function mergeParent(d: Design, path: Path): { design: Design; path: Path } {
  const parent = path.slice(0, -1);
  const first = cellAt(d.root, [...parent, 0]);
  const leaf: Leaf = isSplit(first) ? { fill: "glass" } : fillingOf(first);
  return { design: updateCell(d, parent, (c) => inSameSash(leaf, c as SplitCell)), path: parent };
}

/** The part that gives way when part i changes: the one after it, or before for the last. */
export const neighbourOf = (s: { sizes: number[] }, i: number) => (i < s.sizes.length - 1 ? i + 1 : i - 1);

/** The largest size part i can take before its neighbour (j, the next one by default) gets too small. */
export const maxPart = (s: SplitCell, i: number, j = neighbourOf(s, i)) => mm(s.sizes[i] + s.sizes[j] - MIN_CELL);

/** Scale the splits inside a cell to its new size, keeping proportions. A split that already fits is not touched, so
 *  parts made equal by glass stay equal when only the other dimension changes. */
export function fitCell(c: Cell, w: number, h: number): Cell {
  if (!isSplit(c)) return c;
  const span = c.split === "v" ? w : h;
  const old = c.sizes.reduce((a, b) => a + b, 0) || 1;
  let sizes = c.sizes;
  if (Math.abs(old - span) > 0.005) {
    sizes = c.sizes.map((s) => Math.round((s / old) * span));
    sizes[sizes.length - 1] = mm(span - sizes.slice(0, -1).reduce((a, b) => a + b, 0));
    if (sizes.some((s) => s <= 0)) sizes = evenSizes(span, c.sizes.length);
  }
  return { ...c, sizes, cells: c.cells.map((x, i) => (c.split === "v" ? fitCell(x, sizes[i], h) : fitCell(x, w, sizes[i]))) };
}

/** Change part i of a split; its neighbour (j, the next one by default) absorbs the difference. Splits inside both follow. */
export function resizePart(d: Design, splitPath: Path, i: number, size: number, giver?: number): Design {
  const { w, h } = spanOf(d, splitPath);
  return updateCell(d, splitPath, (c) => {
    const s = c as SplitCell;
    const j = giver !== undefined && Math.abs(giver - i) === 1 && giver >= 0 && giver < s.sizes.length ? giver : neighbourOf(s, i);
    const sizes = [...s.sizes];
    const v = mm(Math.max(MIN_CELL, Math.min(maxPart(s, i, j), size)));
    sizes[j] = mm(sizes[i] + sizes[j] - v);
    sizes[i] = v;
    return fitCell({ ...s, sizes }, w, h);
  });
}

/** Where the width (v) or the height (h) of the cell at `path` is set: part `index` of the nearest split across that
 *  direction above it (or itself). Null when none is: the cell then spans the whole frame that way. */
export type SectionAxis = { split: Path; index: number; before: boolean; after: boolean };
export function sectionAxis(d: Design, path: Path, dir: "v" | "h"): SectionAxis | null {
  for (let n = path.length; n > 0; n -= 1) {
    const parent = cellAt(d.root, path.slice(0, n - 1)) as SplitCell;
    if (parent.split === dir) {
      const index = path[n - 1];
      return { split: path.slice(0, n - 1), index, before: index > 0, after: index < parent.sizes.length - 1 };
    }
  }
  return null;
}

/** Type the width (v) or height (h) of one cell: its part of the nearest split across gives way on one side —
 *  `from` "before" = the previous part, otherwise the next one (or the previous one for the last). Without such a
 *  split the outer size changes. */
export function resizeSection(d: Design, path: Path, dir: "v" | "h", size: number, from?: "before" | "after"): Design {
  const at = sectionAxis(d, path, dir);
  if (!at) return dir === "v" ? resizeOuter(d, Math.round(size), d.h) : resizeOuter(d, d.w, Math.round(size));
  const giver = from === "before" && at.before ? at.index - 1 : from === "after" && at.after ? at.index + 1 : undefined;
  return resizePart(d, at.split, at.index, size, giver);
}

/** The largest size the cell can take that way (null: it is the outer size, 300–6000). */
export function sectionMax(d: Design, path: Path, dir: "v" | "h", from?: "before" | "after"): number | null {
  const at = sectionAxis(d, path, dir);
  if (!at) return null;
  const s = cellAt(d.root, at.split) as SplitCell;
  const j = from === "before" && at.before ? at.index - 1 : from === "after" && at.after ? at.index + 1 : neighbourOf(s, at.index);
  return maxPart(s, at.index, j);
}

/** Scale every split so the design fits a new outer size, keeping proportions. */
export const resizeOuter = (d: Design, w: number, h: number): Design => ({ ...d, w, h, root: fitCell(d.root, w, h) });

/** Put one glass (or the system's own: null) into every glazed cell. */
export function withGlass(d: Design, glass: number | null): Design {
  const walk = (c: Cell): Cell => {
    if (isSplit(c)) return { ...c, cells: c.cells.map(walk) };
    const same = (c.glass ?? null) === glass;
    return same || (glass && (c.fill ?? "glass") !== "glass") ? c : { ...c, glass };
  };
  return { ...d, root: walk(d.root) };
}

/** The glass most cells of a design have; null = the system's own. */
export function mainGlass(d: Design): number | null {
  const count = new Map<number | null, number>();
  layout(d).leaves.filter((l) => (l.cell.fill ?? "glass") === "glass")
    .forEach((l) => count.set(l.cell.glass ?? null, (count.get(l.cell.glass ?? null) ?? 0) + 1));
  return [...count].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;
}

/** Every leaf with its rectangle (mm from the top-left outer corner) — for drawing and hit-testing. */
type Box = { path: Path; x: number; y: number; w: number; h: number };
/** What a cell meets on one side; `inSash` = the cell stands inside a divided sash, whose profile is there too. */
export type Edge = { by: "frame" | Divider; inSash: boolean };
export type Edges = [left: Edge, top: Edge, right: Edge, bottom: Edge];
export type LeafBox = Box & { cell: Leaf; n: number; edges: Edges; inSash: boolean };
/** A sash that holds imposts of its own. */
export type SashBox = Box & { sash: Sash; edges: Edges };
export type ImpostLine = { x1: number; y1: number; x2: number; y2: number; path: Path; index: number; dir: "v" | "h"; kind: Divider; ends: [Edge, Edge] };

export function layout(d: Design): { leaves: LeafBox[]; imposts: ImpostLine[]; sashes: SashBox[]; splits: (Box & { cell: SplitCell })[] } {
  const leaves: LeafBox[] = [];
  const imposts: ImpostLine[] = [];
  const sashes: SashBox[] = [];
  const splits: (Box & { cell: SplitCell })[] = [];
  const walk = (c: Cell, path: Path, x: number, y: number, w: number, h: number, outer: Edges, inSash: boolean) => {
    if (!isSplit(c)) {
      leaves.push({ path, x, y, w, h, cell: c, n: leaves.length + 1, edges: outer, inSash });
      return;
    }
    splits.push({ path, x, y, w, h, cell: c });
    if (c.sash) sashes.push({ path, x, y, w, h, sash: c.sash, edges: outer });
    const inner = inSash || !!c.sash;
    const [left, top, right, bottom] = c.sash ? outer.map((e): Edge => ({ ...e, inSash: true })) as Edges : outer;
    const kind = (i: number): Divider => (isShtulp(c, i) ? "shtulp" : "impost");
    const gap = (i: number): Edge => ({ by: kind(i), inSash: false });
    let pos = 0;
    c.cells.forEach((child, i) => {
      const s = c.sizes[i];
      const before = i > 0 ? gap(i - 1) : null, after = i < c.cells.length - 1 ? gap(i) : null;
      if (c.split === "v") walk(child, [...path, i], x + pos, y, s, h, [before ?? left, top, after ?? right, bottom], inner);
      else walk(child, [...path, i], x, y + pos, w, s, [left, before ?? top, right, after ?? bottom], inner);
      pos += s;
      if (i < c.cells.length - 1) {
        imposts.push(c.split === "v"
          ? { x1: x + pos, y1: y, x2: x + pos, y2: y + h, path, index: i, dir: "v", kind: kind(i), ends: [top, bottom] }
          : { x1: x, y1: y + pos, x2: x + w, y2: y + pos, path, index: i, dir: "h", kind: kind(i), ends: [left, right] });
      }
    });
  };
  const frame: Edge = { by: "frame", inSash: false };
  walk(d.root, [], 0, 0, d.w, d.h, [frame, frame, frame, frame], false);
  return { leaves, imposts, sashes, splits };
}

/** A row of sizes along the width (v) or the height (h). Chains that would run into each other get their own row.
 *  `paths` = the splits it stands for: aligned splits share one line. Empty for sliding panels, which are always equal. */
export type Chain = { start: number; sizes: number[]; row: number; paths: Path[] };

/** A number on the drawing that can be typed over: the outer size, or one part of a split (or of several aligned). */
export type Dim = { kind: "outer"; dir: "v" | "h" } | { kind: "part"; dir: "v" | "h"; paths: Path[]; index: number };

export function dimChains(d: Design, dir: "v" | "h"): { chains: Chain[]; rows: number } {
  const { leaves, splits } = layout(d);
  const raw: Omit<Chain, "row">[] = splits.filter((s) => s.cell.split === dir)
    .map((s) => ({ start: dir === "v" ? s.x : s.y, sizes: s.cell.sizes, paths: [s.path] }));
  if (dir === "v") {
    leaves.filter((l) => l.cell.sash?.type === "sliding").forEach((l) => {
      const n = l.cell.sash!.panels ?? 2;
      raw.push({ start: l.x, sizes: Array.from({ length: n }, () => l.w / n), paths: [] });
    });
  }
  const len = (c: { sizes: number[] }) => c.sizes.reduce((a, b) => a + b, 0);
  const chains: Chain[] = [];
  let rows = 0;
  const merged: typeof raw = [];
  for (const c of raw) {
    const same = merged.find((o) => Math.abs(o.start - c.start) < 0.5 && o.sizes.length === c.sizes.length
      && o.sizes.every((s, j) => Math.abs(s - c.sizes[j]) < 0.5));
    if (same) same.paths = [...same.paths, ...c.paths];
    else merged.push(c);
  }
  merged
    .sort((a, b) => len(a) - len(b) || a.start - b.start)
    .forEach((c) => {
      let row = 0;
      while (chains.some((o) => o.row === row && c.start < o.start + len(o) - 0.5 && o.start < c.start + len(c) - 0.5)) row += 1;
      rows = Math.max(rows, row + 1);
      chains.push({ ...c, row });
    });
  return { chains, rows };
}

/** The rail of each sliding panel, left to right. Same rule as `rails()` in the engine. */
export function railsOf(sash: Sash): number[] {
  const n = sash.panels ?? 2;
  if ((sash.slide ?? "center") === "center") return Array.from({ length: n }, (_, i) => Math.min(i, n - 1 - i) + 1);
  return Array.from({ length: n }, (_, i) => (sash.slide === "left" ? i + 1 : n - i));
}

export const hasSliding = (d: Design) => layout(d).leaves.some((l) => l.cell.sash?.type === "sliding");

// ------------------------------------------------------------------ templates

const g = (sash?: Sash): Leaf => (sash ? { fill: "glass", sash } : { fill: "glass" });
const tt = (hinge: Hinge = "left"): Sash => ({ type: "tilt_turn", hinge });

export type Template = { key: string; label: string; design: Design };

export const TEMPLATES: Template[] = [
  { key: "fixed", label: "Gluxoy", design: { w: 1000, h: 1400, root: g() } },
  { key: "single", label: "Bir tabaqa", design: { w: 700, h: 1400, root: g(tt()) } },
  { key: "two", label: "Ikki qism", design: { w: 1300, h: 1400, root: { split: "v", sizes: [650, 650], cells: [g(), g(tt())] } } },
  { key: "three", label: "Uch qism", design: { w: 2000, h: 1400, root: { split: "v", sizes: [650, 700, 650], cells: [g(tt("left")), g(), g(tt("right"))] } } },
  { key: "arched", label: "Arkali", design: { w: 1400, h: 1800, arch: { h: 400 }, root: { split: "h", sizes: [550, 1250], cells: [g(), { split: "v", sizes: [700, 700], cells: [g(), g(tt())] }] } } },
  { key: "transom", label: "Fortochkali", design: { w: 1300, h: 1600, root: { split: "h", sizes: [400, 1200], cells: [g({ type: "tilt", hinge: "bottom" }), { split: "v", sizes: [650, 650], cells: [g(), g(tt())] }] } } },
  { key: "balcony", label: "Balkon bloki", design: { w: 2100, h: 2150, root: { split: "v", sizes: [750, 1350], cells: [
    { fill: "glass", sash: { type: "door", hinge: "left" } },
    { split: "h", sizes: [1400, 750], cells: [{ split: "v", sizes: [675, 675], cells: [g(), g(tt())] }, { fill: "panel" }] }] } } },
  { key: "sliding", label: "Razdvijnoy", design: { w: 3600, h: 2400, root: g({ type: "sliding", panels: 4, slide: "center" }) } },
  { key: "sliding_top", label: "Razdvijnoy, tepasi gluxoy", design: { w: 5640, h: 4450, root: { split: "h", sizes: [1450, 3000], cells: [
    { split: "v", sizes: [1880, 1880, 1880], cells: [g(), g(), g()] }, g({ type: "sliding", panels: 6, slide: "center" })] } } },
  { key: "door", label: "Eshik", design: { w: 900, h: 2100, root: { fill: "panel", sash: { type: "door", hinge: "left" } } } },
];

export const defaultDesign = (): Design => structuredClone(TEMPLATES[2].design);
