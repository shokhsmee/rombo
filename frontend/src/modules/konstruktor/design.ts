// The construction design: a frame split into cells by imposts. Same JSON the backend engine reads
// (apps/konstruktor/engine/geometry.py). Only layout lives here; every number shown to the user
// (pieces, glass sizes, price) comes from the engine.

export type Fill = "glass" | "panel" | "lambri";
export type SashType = "turn" | "tilt" | "tilt_turn" | "door" | "sliding";
export type Slide = "center" | "left" | "right";
export type Hinge = "left" | "right" | "top" | "bottom";
/** `panels` and `slide` belong to a sliding sash: equal panels on rails, no impost between them. */
export type Sash = { type: SashType; hinge?: Hinge; panels?: number; slide?: Slide };

export type Leaf = { fill?: Fill; glass?: number | null; sash?: Sash | null };
export type SplitCell = { split: "v" | "h"; sizes: number[]; cells: Cell[] };
export type Cell = Leaf | SplitCell;
export type Design = { w: number; h: number; root: Cell };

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

export const updateCell = (d: Design, path: Path, fn: (c: Cell) => Cell): Design => ({ ...d, root: replaceAt(d.root, path, fn) });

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

/** Split a leaf into parts of the given sizes; its filling goes to every part, its sash to the first.
 *  Dividing a part of a split the same way adds imposts to that split: all its parts stay one row, so they can be
 *  made equal together and share one dimension line. */
export function divideCell(d: Design, path: Path, dir: "v" | "h", sizes: number[]): { design: Design; path: Path } {
  const leaf = cellAt(d.root, path) as Leaf;
  const base: Leaf = { fill: leaf.fill ?? "glass", glass: leaf.glass ?? null };
  const cells: Leaf[] = sizes.map((_, i) => (i === 0 && leaf.sash ? { ...base, sash: leaf.sash } : { ...base }));
  const parentPath = path.slice(0, -1), k = path[path.length - 1];
  const parent = path.length ? (cellAt(d.root, parentPath) as SplitCell) : null;
  if (parent?.split === dir) {
    const put = <T,>(list: T[], items: T[]) => [...list.slice(0, k), ...items, ...list.slice(k + 1)];
    return { path, design: updateCell(d, parentPath, () => ({ split: dir, sizes: put(parent.sizes, sizes), cells: put<Cell>(parent.cells, cells) })) };
  }
  return { path: [...path, 0], design: updateCell(d, path, () => ({ split: dir, sizes, cells })) };
}

/** Take away the impost between a cell and its neighbour (the one after it, or before for the last): together they
 *  become one cell with this cell's filling. */
export function mergeCell(d: Design, path: Path): { design: Design; path: Path } {
  const parentPath = path.slice(0, -1), i = path[path.length - 1];
  const parent = cellAt(d.root, parentPath) as SplitCell;
  const cell = parent.cells[i];
  const leaf: Leaf = isSplit(cell) ? { fill: "glass" } : { fill: cell.fill ?? "glass", glass: cell.glass ?? null };
  if (parent.cells.length === 2) return { design: updateCell(d, parentPath, () => leaf), path: parentPath };
  const a = Math.min(i, neighbourOf(parent, i));
  const sizes = [...parent.sizes.slice(0, a), mm(parent.sizes[a] + parent.sizes[a + 1]), ...parent.sizes.slice(a + 2)];
  const cells = [...parent.cells.slice(0, a), leaf, ...parent.cells.slice(a + 2)];
  return { design: updateCell(d, parentPath, () => ({ ...parent, sizes, cells })), path: [...parentPath, a] };
}

/** Undo the split that contains the cell at `path`: the parent becomes one leaf again. */
export function mergeParent(d: Design, path: Path): { design: Design; path: Path } {
  const parent = path.slice(0, -1);
  const first = cellAt(d.root, [...parent, 0]);
  const leaf: Leaf = isSplit(first) ? { fill: "glass" } : { fill: first.fill ?? "glass", glass: first.glass ?? null };
  return { design: updateCell(d, parent, () => leaf), path: parent };
}

/** The part that gives way when part i changes: the one after it, or before for the last. */
export const neighbourOf = (s: { sizes: number[] }, i: number) => (i < s.sizes.length - 1 ? i + 1 : i - 1);

/** The largest size part i can take before its neighbour gets too small. */
export const maxPart = (s: SplitCell, i: number) => mm(s.sizes[i] + s.sizes[neighbourOf(s, i)] - MIN_CELL);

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

/** Change part i of a split; its neighbour absorbs the difference. Splits inside both follow. */
export function resizePart(d: Design, splitPath: Path, i: number, size: number): Design {
  const { w, h } = spanOf(d, splitPath);
  return updateCell(d, splitPath, (c) => {
    const s = c as SplitCell;
    const j = neighbourOf(s, i);
    const sizes = [...s.sizes];
    const v = mm(Math.max(MIN_CELL, Math.min(maxPart(s, i), size)));
    sizes[j] = mm(sizes[i] + sizes[j] - v);
    sizes[i] = v;
    return fitCell({ ...s, sizes }, w, h);
  });
}

/** Scale every split so the design fits a new outer size, keeping proportions. */
export const resizeOuter = (d: Design, w: number, h: number): Design => ({ w, h, root: fitCell(d.root, w, h) });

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
export type LeafBox = { path: Path; x: number; y: number; w: number; h: number; cell: Leaf; n: number };
export type ImpostLine = { x1: number; y1: number; x2: number; y2: number; path: Path; index: number; dir: "v" | "h" };

export function layout(d: Design): { leaves: LeafBox[]; imposts: ImpostLine[]; splits: { path: Path; x: number; y: number; w: number; h: number; cell: SplitCell }[] } {
  const leaves: LeafBox[] = [];
  const imposts: ImpostLine[] = [];
  const splits: { path: Path; x: number; y: number; w: number; h: number; cell: SplitCell }[] = [];
  const walk = (c: Cell, path: Path, x: number, y: number, w: number, h: number) => {
    if (!isSplit(c)) {
      leaves.push({ path, x, y, w, h, cell: c, n: leaves.length + 1 });
      return;
    }
    splits.push({ path, x, y, w, h, cell: c });
    let pos = 0;
    c.cells.forEach((child, i) => {
      const s = c.sizes[i];
      if (c.split === "v") walk(child, [...path, i], x + pos, y, s, h);
      else walk(child, [...path, i], x, y + pos, w, s);
      pos += s;
      if (i < c.cells.length - 1) {
        imposts.push(c.split === "v"
          ? { x1: x + pos, y1: y, x2: x + pos, y2: y + h, path, index: i, dir: "v" }
          : { x1: x, y1: y + pos, x2: x + w, y2: y + pos, path, index: i, dir: "h" });
      }
    });
  };
  walk(d.root, [], 0, 0, d.w, d.h);
  return { leaves, imposts, splits };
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
