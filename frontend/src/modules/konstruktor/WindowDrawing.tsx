// The construction as the workshop draws it: profile colour, glass openings, sashes with opening marks (the triangle
// points at the hinge side; dashed = opens inwards, solid = outwards), sizes along the edges. Coordinates are mm.
import { useId, type ReactNode, type SVGProps } from "react";

import type { DimRows, EngineResult, EngineWarning } from "./api";
import {
  archOf, archOutline, dimChains, FILL_LABEL, isSideHung, JOIN_LABEL, LAMBRI_DEFAULT, layout, mm, neighbourOf, pathKey, railsOf,
  type ArchGeom, type Chain, type Design, type Dim, type Edge, type Grid, type ImpostLine, type Lambri, type LeafBox, type Path,
  type Sash, type SashBox, type Side4,
} from "./design";

/** `shtulp` = the gap between two sashes that meet at one. */
export type Widths = { frame: number; mullion: number; sash: number; overlap: number; shtulp: number };
export const DEFAULT_WIDTHS: Widths = { frame: 60, mullion: 80, sash: 76, overlap: 8, shtulp: 0 };

/** What the profile on a side takes from a cell. Same rule as `divider_inset` and `sash_edges` in the engine. */
const insetOf = (e: Edge, w: Widths) =>
  (e.by === "frame" ? w.frame : e.by === "impost" ? w.mullion / 2 : w.shtulp / 2 + w.overlap) + (e.inSash ? w.sash - w.overlap : 0);
/** The path itself or anything inside it. */
const under = (key: string, path: string) => key === path || key.startsWith(`${path}.`);

type Props = {
  design: Design;
  widths?: Widths;
  selected?: string | null; // pathKey of a leaf or split
  errorPath?: string | null;
  warnings?: EngineWarning[]; // marked on the cell they are about
  result?: EngineResult; // of this very design: sizes of the glass and panels to print in the cells
  glassNames?: Map<number | undefined, string>;
  dims?: DimRows; // size rows along the edges
  onSelect?: (path: Path, kind: "leaf" | "split") => void;
  onFlip?: (path: Path) => void; // double click on a cell: its sash opens the other way
  onDim?: (dim: Dim, at: DOMRect) => void; // a number on a dimension line was clicked
  editing?: Dim | null; // the number being typed over: it and the part that gives way are marked
  compact?: boolean; // thumbnail: no dimensions, no labels
  className?: string;
};

export function WindowDrawing({ design, widths = DEFAULT_WIDTHS, selected, errorPath, warnings = [], result, glassNames, dims = "all", onSelect, onFlip, onDim, editing, compact, className = "" }: Props) {
  const { leaves, imposts, sashes } = layout(design);
  const { w, h } = design;
  const id = useId().replace(/:/g, "");
  const big = Math.max(w, h);
  const font = Math.max(big / 30, 34);
  const arch = archOf(design);
  // what stands outside the frame: extenders, then a joint band (not to scale)
  const joinBand = font * 0.8;
  const ext = (side: Side4) => design.extenders?.[side] ?? 0;
  const out = (side: Side4) => ext(side) + (design.joins?.[side] ? joinBand : 0);
  const wide = !!(ext("left") || ext("right")), tall = !!(ext("top") || ext("bottom"));
  const bare = compact || dims === "none"; // no size rows at all
  const pad = bare ? big * 0.03 : font * (dims === "all" ? 4.2 : 2.6);
  const across = dims === "all" ? dimChains(design, "v") : NO_CHAINS;
  const down = dims === "all" ? dimChains(design, "h") : NO_CHAINS;
  const padBottom = (bare ? pad : font * (2.6 + 1.6 * (across.rows + (wide ? 1 : 0))));
  const padRight = (bare ? pad : font * (2.6 + 1.9 * (down.rows + (tall ? 1 : 0))));
  // sliding panels are also shown from above, each on its rail
  const sliding = compact ? [] : leaves.filter((l) => l.cell.sash?.type === "sliding");
  const railStep = font * 0.55;
  const bands = sliding.map((l) => (Math.max(...railsOf(l.cell.sash!)) + 1) * railStep);
  const padTop = (sliding.length ? font + bands.reduce((a, b) => a + b, 0) : pad) + out("top");
  const [l0, r0, b0] = [pad + out("left"), padRight + out("right"), padBottom + out("bottom")];
  const vb = `${-l0} ${-padTop} ${w + l0 + r0} ${h + padTop + b0}`;
  const yDims = h + out("bottom"), xDims = w + out("right"); // the size rows start outside what stands around the frame
  const dimProps = (dim: Dim, state?: DimState) => ({ font, state, onClick: onDim ? (at: DOMRect) => onDim(dim, at) : undefined });
  // the warning sign of a divided sash stands on the first of its cells
  const warningOf = (n: number) => warnings.find((v) => leaves.find((l) => under(pathKey(l.path), v.path))?.n === n);
  // handle heights keep clear of the cell numbers and marks, and what fills a cell keeps clear of all of them
  const hung = [...sashes.map((s) => ({ sash: s.sash, ...framedSash(s, widths) })),
    ...leaves.flatMap((l) => (l.cell.sash && l.cell.sash.type !== "sliding" ? [{ sash: l.cell.sash, ...leafBoxes(l, widths) }] : []))];
  const taken: Rect[] = compact ? [] : [
    ...leaves.map((l) => { const { x, y } = leafBoxes(l, widths).inner; return { x, y, w: font * (warningOf(l.n) ? 3.4 : 1.6), h: font * 1.65 }; }),
    ...hung.filter((b) => b.sash.net).map(({ inner: i }) => ({ x: i.x + i.w - font * 1.3, y: i.y, w: font * 1.3, h: font * 1.1 })),
  ];
  const notes = compact ? [] : hung.flatMap((b) => handleNote(b.sash, b.outer, b.inner, font, taken) ?? []);
  // a message about a divided sash is about all its cells
  const failed = (key: string) => !!errorPath && (key === errorPath || (sashes.some((s) => pathKey(s.path) === errorPath) && under(key, errorPath)));
  const line = big * 0.0025;

  return (
    <svg viewBox={vb} className={`select-none ${className}`} role={onSelect || onDim ? "group" : "img"} aria-label={`Konstruksiya ${w} × ${h} mm`}>
      <defs>
        <pattern id="offcut" width={40} height={40} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1={0} y1={0} x2={0} y2={40} className="stroke-line-strong" strokeWidth={8} />
        </pattern>
        <pattern id="net" width={26} height={26} patternUnits="userSpaceOnUse">
          <path d="M0 0H26M0 0V26" className="fill-none stroke-ink/25" strokeWidth={3} />
        </pattern>
      </defs>

      {sliding.map((l, i) => (
        <PlanView key={pathKey(l.path)} leaf={l} step={railStep} y={-padTop + font * 0.5 + bands.slice(0, i).reduce((a, b) => a + b, 0)} />
      ))}

      <Outside design={design} arch={arch} band={joinBand} font={font} stroke={line} compact={compact} hatch={`${id}-join`} />

      {/* the profile: everything that is not an opening */}
      {arch ? (
        <>
          <clipPath id={`${id}-arch`}><path d={archOutline(arch, h, widths.frame)} /></clipPath>
          <path d={archOutline(arch, h)} className="fill-surface stroke-ink" strokeWidth={big * 0.004} />
          <path d={archOutline(arch, h, widths.frame)} className="fill-none stroke-line-strong" strokeWidth={big * 0.002} />
          {!design.threshold && (
            <path className="pointer-events-none fill-none stroke-ink/50" strokeWidth={line * 0.7}
              d={`M0 ${h}L${widths.frame} ${h - widths.frame}M${w} ${h}L${w - widths.frame} ${h - widths.frame}`} />
          )}
        </>
      ) : (
        <>
          <rect x={0} y={0} width={w} height={h} rx={big * 0.004} className="fill-surface stroke-ink" strokeWidth={big * 0.004} />
          <rect x={widths.frame} y={widths.frame} width={w - 2 * widths.frame} height={h - 2 * widths.frame}
            className="fill-none stroke-line-strong" strokeWidth={big * 0.002} />
          <Mitres outer={{ x: 0, y: 0, w, h }} inner={{ x: widths.frame, y: widths.frame, w: w - 2 * widths.frame, h: h - 2 * widths.frame }}
            stroke={line * 0.7} bottom={!design.threshold} />
        </>
      )}
      {design.threshold && <Threshold w={w} h={h} frame={widths.frame} font={font} stroke={line} compact={compact} />}

      {sashes.map((s) => {
        const { outer: o, inner } = framedSash(s, widths);
        return (
          <g key={pathKey(s.path)}>
            <rect x={o.x} y={o.y} width={o.w} height={o.h} className="fill-surface stroke-ink" strokeWidth={line} />
            <Mitres outer={o} inner={inner} stroke={line * 0.7} />
          </g>
        );
      })}

      <g clipPath={arch ? `url(#${id}-arch)` : undefined}>
        {leaves.map((leaf) => (
          <LeafShape key={pathKey(leaf.path)} leaf={leaf} design={design} widths={widths} font={font} compact={compact} arch={arch}
            selected={selected === pathKey(leaf.path)} error={failed(pathKey(leaf.path))} warning={warningOf(leaf.n)}
            onSelect={onSelect} onFlip={onFlip} />
        ))}
      </g>

      {/* a divided sash opens as one: its marks, handle and net lie over its cells */}
      {sashes.map((s) => (
        <g key={pathKey(s.path)} className="pointer-events-none">
          <SashMarks sash={s.sash} {...framedSash(s, widths)} sb={widths.sash} stroke={line} font={font} compact={compact} />
        </g>
      ))}

      {/* after the opening lines, so they do not run through the text */}
      {!compact && result && leaves.map((l) => <PaneLabels key={pathKey(l.path)} leaf={l} widths={widths} result={result} names={glassNames} taken={[...taken, ...notes]} font={font} />)}
      {notes.map((note, i) => (
        <g key={i} className="pointer-events-none">
          <rect x={note.x} y={note.y} width={note.w} height={note.h} className="fill-surface stroke-muted" strokeWidth={line * 0.6} />
          <text x={note.x + note.w / 2} y={note.y + note.h / 2} textAnchor="middle" dominantBaseline="central" style={{ fontSize: font * 0.72 }} className="fill-ink">{note.text}</text>
        </g>
      ))}

      <g clipPath={arch ? `url(#${id}-arch)` : undefined}>
        {imposts.map((m, i) => (
          <DividerShape key={i} line={m} widths={widths} least={big * 0.02} stroke={line} selected={selected === pathKey(m.path)} onSelect={onSelect} />
        ))}
      </g>

      {editing?.kind === "part" && <EditedParts design={design} dim={editing} />}

      {!bare && (
        <g style={{ fontSize: font }}>
          {arch && <DimV y1={0} y2={arch.rise} x={-font * 1.9 - out("left")} label={arch.rise} font={font} />}
          {wide && <DimH x1={-ext("left")} x2={w + ext("right")} y={yDims + font * 1.4 + font * 1.6 * (across.rows + 1)} label={w + ext("left") + ext("right")} font={font} strong />}
          {tall && <DimV y1={-ext("top")} y2={h + ext("bottom")} x={xDims + font * 1.6 + font * 1.9 * (down.rows + 1)} label={h + ext("top") + ext("bottom")} font={font} strong />}
          <DimH x1={0} x2={w} y={yDims + font * 1.4 + font * 1.6 * across.rows} label={w} strong
            {...dimProps({ kind: "outer", dir: "v" }, editing?.kind === "outer" && editing.dir === "v" ? "edit" : undefined)} />
          <DimV y1={0} y2={h} x={xDims + font * 1.6 + font * 1.9 * down.rows} label={h} strong
            {...dimProps({ kind: "outer", dir: "h" }, editing?.kind === "outer" && editing.dir === "h" ? "edit" : undefined)} />
          {across.chains.flatMap((c, i) => spans(c).map(([a, b], j) => (
            <DimH key={`v${i}-${j}`} x1={a} x2={b} y={yDims + font * 1.4 + font * 1.6 * c.row} label={c.sizes[j]}
              {...(c.paths.length ? dimProps({ kind: "part", dir: "v", paths: c.paths, index: j }, stateOf(c, "v", j, editing)) : { font })} />)))}
          {down.chains.flatMap((c, i) => spans(c).map(([a, b], j) => (
            <DimV key={`h${i}-${j}`} y1={a} y2={b} x={xDims + font * 1.6 + font * 1.9 * c.row} label={c.sizes[j]}
              {...(c.paths.length ? dimProps({ kind: "part", dir: "h", paths: c.paths, index: j }, stateOf(c, "h", j, editing)) : { font })} />)))}
        </g>
      )}
    </svg>
  );
}

type Rect = { x: number; y: number; w: number; h: number };

const NO_CHAINS: ReturnType<typeof dimChains> = { chains: [], rows: 0 };

const shrink = (r: Rect, by: number): Rect => ({ x: r.x + by, y: r.y + by, w: Math.max(r.w - 2 * by, 1), h: Math.max(r.h - 2 * by, 1) });

/** A sash that holds imposts: its outer size and the opening inside it. */
function framedSash(s: SashBox, widths: Widths): { outer: Rect; inner: Rect } {
  const [l, t, r, b] = s.edges.map((e) => insetOf(e, widths) - widths.overlap);
  const outer = { x: s.x + l, y: s.y + t, w: Math.max(s.w - l - r, 1), h: Math.max(s.h - t - b, 1) };
  return { outer, inner: shrink(outer, widths.sash) };
}

/** The light opening of the profiles around a cell, its own sash when it has one, and what is filled. */
function leafBoxes(leaf: LeafBox, widths: Widths): { opening: Rect; outer: Rect; inner: Rect; sb: number } {
  const [l, t, r, b] = leaf.edges.map((e) => insetOf(e, widths));
  const opening = { x: leaf.x + l, y: leaf.y + t, w: Math.max(leaf.w - l - r, 1), h: Math.max(leaf.h - t - b, 1) };
  const hung = !!leaf.cell.sash && leaf.cell.sash.type !== "sliding";
  const outer = hung ? shrink(opening, -widths.overlap) : opening;
  const sb = hung ? Math.min(widths.sash, outer.w / 3, outer.h / 3) : 0;
  return { opening, outer, inner: shrink(outer, sb), sb };
}

/** The 45° joints of a frame or a sash. */
function Mitres({ outer: o, inner: i, stroke, bottom = true }: { outer: Rect; inner: Rect; stroke: number; bottom?: boolean }) {
  const low = bottom ? ` M${o.x} ${o.y + o.h} L${i.x} ${i.y + i.h} M${o.x + o.w} ${o.y + o.h} L${i.x + i.w} ${i.y + i.h}` : "";
  return (
    <path className="pointer-events-none fill-none stroke-ink/50" strokeWidth={stroke}
      d={`M${o.x} ${o.y} L${i.x} ${i.y} M${o.x + o.w} ${o.y} L${i.x + i.w} ${i.y}${low}`} />
  );
}

/** Frame extenders as bands outside the frame, with their width; a joint with the next construction as a hatched band
 *  beyond them (add-quote-sheet-lines D2, D4). */
function Outside({ design, arch, band, font, stroke, compact, hatch }: {
  design: Design; arch: ArchGeom | null; band: number; font: number; stroke: number; compact?: boolean; hatch: string;
}) {
  const { w, h } = design;
  const e = (s: Side4) => design.extenders?.[s] ?? 0;
  const top = arch ? arch.rise : 0; // the sides of an arched frame run straight from the spring line
  const boxes: Record<Side4, Rect> = {
    left: { x: -e("left"), y: top, w: e("left"), h: h - top }, right: { x: w, y: top, w: e("right"), h: h - top },
    top: { x: -e("left"), y: -e("top"), w: w + e("left") + e("right"), h: e("top") },
    bottom: { x: -e("left"), y: h, w: w + e("left") + e("right"), h: e("bottom") },
  };
  const joint = (s: Side4): Rect => {
    const b = boxes[s];
    if (s === "left") return { x: b.x - band, y: b.y, w: band, h: b.h };
    if (s === "right") return { x: b.x + b.w, y: b.y, w: band, h: b.h };
    if (s === "top") return { x: b.x, y: b.y - band, w: b.w, h: band };
    return { x: b.x, y: b.y + b.h, w: b.w, h: band };
  };
  const fs = font * 0.55;
  const label = (r: Rect, text: string, size: number) => {
    const upright = r.h > r.w;
    if (compact || textWidth(text, size) > (upright ? r.h : r.w) * 0.9 || size > (upright ? r.w : r.h) * 1.1) return null;
    const cx = r.x + r.w / 2, cy = r.y + r.h / 2;
    return (
      <text x={cx} y={cy} textAnchor="middle" dominantBaseline="central" style={{ fontSize: size }} className="fill-ink"
        transform={upright ? `rotate(-90 ${cx} ${cy})` : undefined}>{text}</text>
    );
  };
  return (
    <g className="pointer-events-none">
      <defs>
        <pattern id={hatch} width={30} height={30} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1={0} y1={0} x2={0} y2={30} className="stroke-muted" strokeWidth={6} />
        </pattern>
      </defs>
      {(["left", "right", "top", "bottom"] as Side4[]).filter((s) => e(s)).map((s) => (
        <g key={s}>
          <rect {...rectProps(boxes[s])} className="fill-sunk stroke-ink" strokeWidth={stroke * 0.8} />
          {label(boxes[s], `+${mm(e(s))}`, Math.min(fs, e(s) * 0.7))}
        </g>
      ))}
      {(["left", "right", "top", "bottom"] as Side4[]).filter((s) => design.joins?.[s]).map((s) => {
        const r = joint(s);
        return (
          <g key={`j-${s}`}>
            <rect {...rectProps(r)} fill={`url(#${hatch})`} className="stroke-muted" strokeWidth={stroke * 0.8} />
            {label(r, JOIN_LABEL[design.joins![s]!], fs)}
          </g>
        );
      })}
    </g>
  );
}

const rectProps = (r: Rect) => ({ x: r.x, y: r.y, width: Math.max(r.w, 0), height: Math.max(r.h, 0) });

/** A door threshold instead of the bottom frame piece: a low strip between the jambs. */
function Threshold({ w, h, frame, font, stroke, compact }: { w: number; h: number; frame: number; font: number; stroke: number; compact?: boolean }) {
  const r = { x: frame, y: h - frame, w: w - 2 * frame, h: frame };
  const size = Math.min(font * 0.5, frame * 0.6);
  return (
    <g className="pointer-events-none">
      <rect {...rectProps(r)} className="fill-sunk stroke-ink" strokeWidth={stroke} />
      {!compact && textWidth("OSTONA", size) < r.w && (
        <text x={w / 2} y={h - frame / 2} textAnchor="middle" dominantBaseline="central" style={{ fontSize: size }} className="fill-muted">OSTONA</text>
      )}
    </g>
  );
}

/** «Шотланка»: bars dividing the glass into rows × columns, thick for the wide kind. */
function GridBars({ box, grid, stroke }: { box: Rect; grid: Grid; stroke: number }) {
  const d = [
    ...Array.from({ length: grid.cols - 1 }, (_, k) => `M${box.x + (box.w * (k + 1)) / grid.cols} ${box.y}V${box.y + box.h}`),
    ...Array.from({ length: grid.rows - 1 }, (_, k) => `M${box.x} ${box.y + (box.h * (k + 1)) / grid.rows}H${box.x + box.w}`),
  ].join("");
  return <path d={d} className="pointer-events-none fill-none stroke-ink/55" strokeWidth={stroke * (grid.kind === "wide" ? 3.2 : 1.8)} />;
}

/** Width of a text: a little generous, the drawing has no way to measure it. */
const textWidth = (text: string, size: number) => text.length * size * 0.55;

const meets = (a: Rect, b: Rect) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** The handle height next to the handle: mm from the sash bottom, at the nearest place clear of `taken`.
 *  Null when it has no height or there is no room. */
function handleNote(sash: Sash, outer: Rect, inner: Rect, font: number, taken: Rect[]): (Rect & { text: string }) | null {
  if (!isSideHung(sash)) return null;
  const at = typeof sash.handle?.at === "number" ? sash.handle.at : outer.h / 2;
  const text = String(Number(at.toFixed(1))), size = font * 0.72;
  const w = textWidth(text, size) + size * 0.75, h = size * 1.35, gap = font * 0.25;
  if (w + 2 * gap > inner.w || h + 2 * gap > inner.h) return null;
  const top = inner.y + gap, low = inner.y + inner.h - h - gap;
  const y = Math.max(top, Math.min(outer.y + outer.h - at - h / 2, low));
  const x = sash.hinge === "right" ? inner.x + gap : inner.x + inner.w - w - gap;
  for (let k = 0; k < 16; k += 1) {
    for (const at of [y - k * font * 0.2, y + k * font * 0.2]) {
      const box = { x, y: at, w, h, text };
      if (at >= top && at <= low && !taken.some((t) => meets(box, t))) return box;
    }
  }
  return null;
}

/** Cut size and name of what fills the cell, at its foot: in every panel of a sliding one. */
function PaneLabels({ leaf, widths, result, names, taken, font }: {
  leaf: LeafBox; widths: Widths; result: EngineResult; names?: Map<number | undefined, string>; taken: Rect[]; font: number;
}) {
  const glass = result.glass.find((g) => g.cell === leaf.n), panel = result.fills.find((g) => g.cell === leaf.n);
  const pane = glass ?? panel;
  const fill = leaf.cell.fill ?? "glass";
  if (!pane) return null;
  const { opening, inner } = leafBoxes(leaf, widths);
  const n = leaf.cell.sash?.type === "sliding" ? leaf.cell.sash.panels ?? 2 : 1;
  const boxes = n === 1 ? [inner] : Array.from({ length: n }, (_, i) => slidingPanel(opening, i, n, widths.sash).inner);
  const size = `${mm(pane.w)} × ${mm(pane.h)}`;
  const strips = panel?.lambri;
  const name = glass && !names?.size ? "" : (glass && names?.get(glass.item ?? undefined))
    || (strips ? `Lambri ${mm(strips.width)} · ${strips.strips} ta` : FILL_LABEL[fill]);
  const fs = font * 0.72;
  return (
    <g className="pointer-events-none" style={{ fontSize: fs }}>
      {boxes.map((b, i) => {
        const room = b.w - fs * 0.6;
        if (textWidth(size, fs) > room || b.h < fs * (n > 1 ? 8 : 4.5)) return null; // a sliding one has its arrow in the middle
        const letters = Math.floor(room / textWidth("a", fs));
        const short = name.length > letters ? `${name.slice(0, letters - 1).trimEnd()}…` : name;
        const w = Math.max(textWidth(size, fs), textWidth(short, fs)), h = fs * (short ? 2.5 : 1.3);
        const box = { x: b.x + (b.w - w) / 2, y: b.y + b.h - h - fs * 0.35, w, h };
        if (taken.some((t) => meets(box, t))) return null;
        return (
          <g key={i} textAnchor="middle">
            <rect x={box.x} y={box.y} width={w} height={h} className={fill === "glass" ? "fill-info-soft" : "fill-sunk"} />
            <text x={b.x + b.w / 2} y={box.y + fs} className="fill-ink font-medium">{size}</text>
            {short && <text x={b.x + b.w / 2} y={box.y + fs * 2.2} className="fill-muted">{short}</text>}
          </g>
        );
      })}
    </g>
  );
}

/** Panel i of n equal ones: its outer size and its filling. */
function slidingPanel(o: Rect, i: number, n: number, sash: number): { outer: Rect; inner: Rect } {
  const w = o.w / n;
  const outer = { x: o.x + i * w, y: o.y, w, h: o.h };
  return { outer, inner: shrink(outer, Math.min(sash, w / 4, o.h / 4)) };
}

/** An impost is the bare profile between two cells and only shows when pointed at; a shtulp is a strip over both sashes. */
function DividerShape({ line: m, widths, least, stroke, selected, onSelect }: {
  line: ImpostLine; widths: Widths; least: number; stroke: number; selected: boolean; onSelect?: Props["onSelect"];
}) {
  const shtulp = m.kind === "shtulp";
  const thick = shtulp ? Math.max(widths.shtulp, widths.sash * 0.45) : Math.max(widths.mullion, least);
  const [a, b] = m.ends.map((e) => insetOf(e, widths) - (shtulp ? widths.overlap : 0));
  const box = m.dir === "v" ? { x: m.x1 - thick / 2, y: m.y1 + a, width: thick, height: Math.max(m.y2 - m.y1 - a - b, 1) }
    : { x: m.x1 + a, y: m.y1 - thick / 2, width: Math.max(m.x2 - m.x1 - a - b, 1), height: thick };
  const idle = shtulp ? "fill-surface hover:fill-accent/40" : "fill-transparent hover:fill-accent/40";
  return (
    <rect {...box} strokeWidth={shtulp ? stroke : undefined}
      className={`${onSelect ? "cursor-pointer" : ""} ${shtulp ? "stroke-ink" : ""} ${selected ? "fill-accent" : idle}`}
      onClick={onSelect ? (e) => { e.stopPropagation(); onSelect(m.path, "split"); } : undefined}>
      <title>{`${shtulp ? "Shtulp" : "Impost"} — bosib qismlar o'lchamini o'zgartiring`}</title>
    </rect>
  );
}

/** [from, to] of every part of a chain. */
function spans(c: Chain): [number, number][] {
  let pos = c.start;
  return c.sizes.map((size) => [pos, (pos += size)]);
}

type DimState = "edit" | "gives";
type DimProps = { label: number; font: number; strong?: boolean; state?: DimState; onClick?: (at: DOMRect) => void };

/** The number being typed over, or the one that changes with it. */
function stateOf(c: Chain, dir: "v" | "h", j: number, editing?: Dim | null): DimState | undefined {
  if (editing?.kind !== "part" || editing.dir !== dir || pathKey(editing.paths[0]) !== pathKey(c.paths[0])) return undefined;
  if (editing.index === j) return "edit";
  return neighbourOf(c, editing.index) === j ? "gives" : undefined;
}

/** The part being typed over (accent) and the neighbour that gives way (warn), over the drawing. */
function EditedParts({ design, dim }: { design: Design; dim: Extract<Dim, { kind: "part" }> }) {
  const keys = dim.paths.map(pathKey);
  return (
    <g className="pointer-events-none">
      {layout(design).splits.filter((s) => keys.includes(pathKey(s.path))).flatMap((s) =>
        [dim.index, neighbourOf(s.cell, dim.index)].map((i, k) => {
          const pos = s.cell.sizes.slice(0, i).reduce((a, b) => a + b, 0), size = s.cell.sizes[i];
          return (
            <rect key={`${pathKey(s.path)}-${i}`} className={k ? "fill-warn/20" : "fill-accent/20"}
              x={dim.dir === "v" ? s.x + pos : s.x} y={dim.dir === "v" ? s.y : s.y + pos}
              width={dim.dir === "v" ? size : s.w} height={dim.dir === "v" ? s.h : size} />
          );
        }))}
    </g>
  );
}

const DIM_TONE: Record<DimState, string> = { edit: "fill-accent stroke-accent", gives: "fill-warn stroke-warn" };

/** One dimension line with its number. The number is a button when it can be typed over. */
function DimGroup({ label, font, strong, state, onClick, box, text, children }: DimProps & {
  box: { x: number; y: number; width: number; height: number }; text: SVGProps<SVGTextElement>; children: ReactNode;
}) {
  const tone = state ? DIM_TONE[state] : "fill-muted stroke-muted";
  const open = (el: Element) => onClick?.(el.getBoundingClientRect());
  const number = (
    <text {...text} textAnchor="middle" stroke="none"
      className={`${state ? "font-semibold" : strong ? "fill-ink font-semibold" : ""} ${onClick && !state ? "group-hover:fill-accent" : ""}`}>{mm(label)}</text>
  );
  return (
    <g strokeWidth={font * 0.05} className={tone}>
      {children}
      {!onClick ? number : (
        <g role="button" tabIndex={0} aria-label={`${mm(label)} mm — o'zgartirish`} className="group cursor-pointer"
          onClick={(e) => { e.stopPropagation(); open(e.currentTarget); }}
          onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(e.currentTarget); } }}>
          <rect {...box} rx={font * 0.15} stroke="none" className="fill-transparent group-hover:fill-accent/10" />
          {number}
        </g>
      )}
    </g>
  );
}

/** Room a number takes along its line: digits plus a little, so it is easy to hit. */
const labelLength = (label: number, font: number) => (String(mm(label)).length * 0.6 + 0.8) * font;

function DimH({ x1, x2, y, ...rest }: DimProps & { x1: number; x2: number; y: number }) {
  const { font, label } = rest;
  const t = font * 0.25, cx = (x1 + x2) / 2, len = labelLength(label, font);
  return (
    <DimGroup {...rest} text={{ x: cx, y: y - font * 0.3 }} box={{ x: cx - len / 2, y: y - font * 1.25, width: len, height: font * 1.25 }}>
      <line x1={x1} y1={y} x2={x2} y2={y} />
      <line x1={x1} y1={y - t} x2={x1} y2={y + t} />
      <line x1={x2} y1={y - t} x2={x2} y2={y + t} />
    </DimGroup>
  );
}

function DimV({ y1, y2, x, ...rest }: DimProps & { y1: number; y2: number; x: number }) {
  const { font, label } = rest;
  const t = font * 0.25, cy = (y1 + y2) / 2, len = labelLength(label, font);
  return (
    <DimGroup {...rest} box={{ x, y: cy - len / 2, width: font * 1.1, height: len }}
      text={{ x: x + font * 0.35, y: cy, dominantBaseline: "middle", transform: `rotate(90 ${x + font * 0.35} ${cy})` }}>
      <line x1={x} y1={y1} x2={x} y2={y2} />
      <line x1={x - t} y1={y1} x2={x + t} y2={y1} />
      <line x1={x - t} y1={y2} x2={x + t} y2={y2} />
    </DimGroup>
  );
}

function LeafShape({ leaf, design, widths, font, compact, arch, selected, error, warning, onSelect, onFlip }: {
  leaf: LeafBox; design: Design; widths: Widths; font: number; compact?: boolean; arch?: ArchGeom | null; selected: boolean; error: boolean;
  warning?: EngineWarning; onSelect?: Props["onSelect"]; onFlip?: Props["onFlip"];
}) {
  const [l, t, r, b] = leaf.edges.map((e) => insetOf(e, widths));
  const { opening: o, outer, inner, sb } = leafBoxes(leaf, widths);
  const { x: gx, y: gy, w: gw, h: gh } = inner; // filling
  const slides = leaf.cell.sash?.type === "sliding" ? leaf.cell.sash : null;
  const sash = slides ? null : leaf.cell.sash;
  const fill = leaf.cell.fill ?? "glass";
  const stroke = Math.max(design.w, design.h) * 0.0025;
  const fillClass = fill === "glass" ? "fill-info-soft" : "fill-sunk";
  const lambri = fill === "lambri" ? leaf.cell.lambri ?? LAMBRI_DEFAULT : null;
  const grid = fill === "glass" && leaf.cell.grid && leaf.cell.grid.rows * leaf.cell.grid.cols > 1 ? leaf.cell.grid : null;
  // under the arch the number goes below the curve
  const ly = arch && leaf.y < 0.01 ? Math.max(gy, arch.y(gx, widths.frame) + font * 0.3, arch.y(gx + font * 1.6, widths.frame) + font * 0.3) : gy;

  return (
    <g className={onSelect ? "cursor-pointer" : ""} onClick={onSelect ? (e) => { e.stopPropagation(); onSelect(leaf.path, "leaf"); } : undefined}
      onDoubleClick={onFlip ? (e) => { e.stopPropagation(); onFlip(leaf.path); } : undefined}>
      <rect x={o.x} y={o.y} width={o.w} height={o.h} className="fill-ground" />
      {sash && <rect x={outer.x} y={outer.y} width={outer.w} height={outer.h} className="fill-surface stroke-ink" strokeWidth={stroke} />}
      {sash && <Mitres outer={outer} inner={inner} stroke={stroke * 0.7} />}
      {slides ? <SlidingPanels n={slides.panels ?? 2} opening={o} sb={widths.sash} stroke={stroke} fillClass={fillClass} lambri={lambri} grid={grid} />
        : <rect x={gx} y={gy} width={gw} height={gh} className={`${fillClass} stroke-line-strong`} strokeWidth={stroke * 0.6} />}
      {!slides && lambri && <LambriStrips box={inner} lambri={lambri} stroke={stroke} />}
      {!slides && grid && <GridBars box={inner} grid={grid} stroke={stroke} />}
      {!slides && fill === "glass" && !compact && (
        <line x1={gx + gw * 0.62} y1={gy + gh * 0.12} x2={gx + gw * 0.82} y2={gy + gh * 0.32} className="stroke-surface" strokeWidth={stroke * 2} strokeLinecap="round" />
      )}
      {sash && (
        <SashMarks sash={sash} outer={outer} inner={inner} sb={sb} stroke={stroke} font={font} compact={compact} />
      )}
      {slides?.net && <Net {...o} font={font} compact={compact} />}
      {(selected || error) && (
        <rect x={leaf.x + l / 2} y={leaf.y + t / 2} width={leaf.w - (l + r) / 2} height={leaf.h - (t + b) / 2}
          className={`fill-none ${error ? "stroke-bad" : "stroke-accent"}`} strokeWidth={stroke * 3} strokeDasharray={error ? `${stroke * 6} ${stroke * 4}` : undefined} />
      )}
      {!compact && (
        <g style={{ fontSize: font * 0.78 }}>
          <circle cx={gx + font * 0.9} cy={ly + font * 0.9} r={font * 0.62} className={selected ? "fill-accent" : "fill-ink/70"} />
          <text x={gx + font * 0.9} y={ly + font * 0.9} textAnchor="middle" dominantBaseline="central" className="fill-on-ink font-semibold">{leaf.n}</text>
          {warning && (
            <g>
              <title>{warning.text}</title>
              <path d={`M${gx + font * 2.5} ${ly + font * 0.25} l${font * 0.75} ${font * 1.3} h${-font * 1.5} z`}
                className="fill-warn stroke-warn" strokeWidth={font * 0.12} strokeLinejoin="round" />
              <text x={gx + font * 2.5} y={ly + font * 1.13} textAnchor="middle" dominantBaseline="central" className="fill-surface font-bold">!</text>
            </g>
          )}
        </g>
      )}
    </g>
  );
}

/** How a sash opens, where its handle is and whether it has a net: over its filling, whole or divided. */
function SashMarks({ sash, outer, inner, sb, stroke, font, compact }: {
  sash: Sash; outer: Rect; inner: Rect; sb: number; stroke: number; font: number; compact?: boolean;
}) {
  return (
    <>
      {sash.net && <Net {...inner} font={font} compact={compact} />}
      <OpeningMarks sash={sash} {...inner} stroke={stroke} />
      <Handle sash={sash} {...outer} sb={sb} />
    </>
  );
}

function Net({ x, y, w, h, font, compact }: Rect & { font: number; compact?: boolean }) {
  return (
    <g className="pointer-events-none">
      <rect x={x} y={y} width={w} height={h} className="fill-[url(#net)]" />
      {!compact && <text x={x + w - font * 0.4} y={y + font} textAnchor="end" style={{ fontSize: font * 0.85 }} className="fill-ink font-semibold">M</text>}
    </g>
  );
}

/** Lines meet at the hinge side (European convention): turn → side, tilt → bottom (or top for top-hung). */
function OpeningMarks({ sash, x, y, w, h, stroke }: { sash: Sash; x: number; y: number; w: number; h: number; stroke: number }) {
  const lines: [number, number, number, number][] = [];
  const turn = sash.type === "turn" || sash.type === "tilt_turn" || sash.type === "door";
  const tilt = sash.type === "tilt" || sash.type === "tilt_turn";
  if (turn) {
    const hingeLeft = sash.hinge !== "right";
    const apexX = hingeLeft ? x : x + w, farX = hingeLeft ? x + w : x;
    lines.push([farX, y, apexX, y + h / 2], [farX, y + h, apexX, y + h / 2]);
  }
  if (tilt) {
    const top = sash.type === "tilt" && sash.hinge === "top";
    const apexY = top ? y : y + h, farY = top ? y + h : y;
    lines.push([x, farY, x + w / 2, apexY], [x + w, farY, x + w / 2, apexY]);
  }
  return (
    <g className="stroke-ink/60" strokeWidth={stroke} strokeDasharray={sash.out ? undefined : `${stroke * 5} ${stroke * 3}`}>
      {lines.map(([a, b, c, d], i) => <line key={i} x1={a} y1={b} x2={c} y2={d} />)}
    </g>
  );
}

function Handle({ sash, x, y, w, h, sb }: { sash: Sash; x: number; y: number; w: number; h: number; sb: number }) {
  if (sash.type === "tilt") {
    const top = sash.hinge === "top";
    return <rect x={x + w / 2 - sb * 0.8} y={top ? y + h - sb * 0.7 : y + sb * 0.2} width={sb * 1.6} height={sb * 0.5} rx={sb * 0.2} className="fill-ink/70" />;
  }
  const left = sash.hinge === "right"; // the handle sits opposite the hinges
  const hx = left ? x + sb * 0.25 : x + w - sb * 0.75;
  const at = sash.handle?.at ?? "middle"; // mm from the sash bottom
  const cy = at === "middle" ? y + h / 2 : y + h - at;
  return <rect x={hx} y={Math.max(y, Math.min(cy - sb * 1.2, y + h - sb * 2.4))} width={sb * 0.5} height={sb * 2.4} rx={sb * 0.2} className="fill-ink/70" />;
}

/** Equal panels side by side with a double arrow: they slide, nothing stands between them. */
/** The strips of a lambri filling to scale, from the bottom (lying) or the left (standing): the last one, cut
 *  narrower, ends up at the top or on the right — as in the Chizma PDF. */
function LambriStrips({ box, lambri, stroke }: { box: Rect; lambri: Lambri; stroke: number }) {
  const step = Math.max(lambri.width, 1);
  const across = lambri.dir === "v" ? box.w : box.h;
  const at = Array.from({ length: Math.max(Math.ceil(across / step - 1e-6) - 1, 0) }, (_, k) => (k + 1) * step);
  return (
    <path className="pointer-events-none fill-none stroke-line-strong" strokeWidth={stroke * 0.8}
      d={at.map((p) => (lambri.dir === "v" ? `M${box.x + p} ${box.y}V${box.y + box.h}` : `M${box.x} ${box.y + box.h - p}H${box.x + box.w}`)).join("")} />
  );
}

function SlidingPanels({ n, opening, sb, stroke, fillClass, lambri, grid }: {
  n: number; opening: Rect; sb: number; stroke: number; fillClass: string; lambri: Lambri | null; grid?: Grid | null;
}) {
  return (
    <>
      {Array.from({ length: n }, (_, i) => {
        const { outer: p, inner } = slidingPanel(opening, i, n, sb);
        const cx = p.x + p.w / 2, cy = p.y + p.h / 2, a = Math.min(inner.w * 0.32, p.h * 0.1);
        return (
          <g key={i}>
            <rect x={p.x} y={p.y} width={p.w} height={p.h} className="fill-surface stroke-ink" strokeWidth={stroke} />
            <Mitres outer={p} inner={inner} stroke={stroke * 0.7} />
            <rect x={inner.x} y={inner.y} width={inner.w} height={inner.h} className={`${fillClass} stroke-line-strong`} strokeWidth={stroke * 0.6} />
            {lambri && <LambriStrips box={inner} lambri={lambri} stroke={stroke} />}
            {grid && <GridBars box={inner} grid={grid} stroke={stroke} />}
            <path d={`M${cx - a} ${cy} H${cx + a} M${cx - a * 0.6} ${cy - a * 0.35} L${cx - a} ${cy} L${cx - a * 0.6} ${cy + a * 0.35} M${cx + a * 0.6} ${cy - a * 0.35} L${cx + a} ${cy} L${cx + a * 0.6} ${cy + a * 0.35}`}
              className="fill-none stroke-ink/70" strokeWidth={stroke * 1.6} strokeLinecap="round" strokeLinejoin="round" />
          </g>
        );
      })}
    </>
  );
}

/** The sliding panels from above, each on its rail (thickness is not to scale). */
function PlanView({ leaf, y, step }: { leaf: LeafBox; y: number; step: number }) {
  const rails = railsOf(leaf.cell.sash!);
  const pw = leaf.w / rails.length;
  return (
    <g className="fill-surface stroke-ink" strokeWidth={step * 0.1}>
      {rails.map((rail, i) => {
        const before = i > 0 && rails[i - 1] !== rail ? step * 0.4 : 0;
        const after = i < rails.length - 1 && rails[i + 1] !== rail ? step * 0.4 : 0;
        return <rect key={i} x={leaf.x + i * pw - before} y={y + (rail - 1) * step} width={pw + before + after} height={step * 0.75} />;
      })}
    </g>
  );
}
