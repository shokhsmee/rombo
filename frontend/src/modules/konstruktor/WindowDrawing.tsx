// The construction as the workshop draws it: profile colour, glass openings, sashes with opening marks
// (the triangle points at the hinge side), sizes along the edges. Coordinates are millimetres.
import type { ReactNode, SVGProps } from "react";

import type { EngineCell } from "./api";
import {
  dimChains, layout, mm, neighbourOf, pathKey, railsOf, type Chain, type Design, type Dim, type LeafBox, type Path, type Sash,
} from "./design";

export type Widths = { frame: number; mullion: number; sash: number; overlap: number };
export const DEFAULT_WIDTHS: Widths = { frame: 60, mullion: 80, sash: 76, overlap: 8 };

type Props = {
  design: Design;
  widths?: Widths;
  selected?: string | null; // pathKey of a leaf or split
  errorPath?: string | null;
  cells?: EngineCell[]; // engine output: glass sizes to print in the cells
  onSelect?: (path: Path, kind: "leaf" | "split") => void;
  onDim?: (dim: Dim, at: DOMRect) => void; // a number on a dimension line was clicked
  editing?: Dim | null; // the number being typed over: it and the part that gives way are marked
  compact?: boolean; // thumbnail: no dimensions, no labels
  className?: string;
};

export function WindowDrawing({ design, widths = DEFAULT_WIDTHS, selected, errorPath, cells, onSelect, onDim, editing, compact, className = "" }: Props) {
  const { leaves, imposts } = layout(design);
  const { w, h } = design;
  const big = Math.max(w, h);
  const font = Math.max(big / 30, 34);
  const pad = compact ? big * 0.03 : font * 4.2;
  const across = dimChains(design, "v");
  const down = dimChains(design, "h");
  const padBottom = compact ? pad : font * (2.6 + 1.6 * across.rows);
  const padRight = compact ? pad : font * (2.6 + 1.9 * down.rows);
  // sliding panels are also shown from above, each on its rail
  const sliding = compact ? [] : leaves.filter((l) => l.cell.sash?.type === "sliding");
  const railStep = font * 0.55;
  const bands = sliding.map((l) => (Math.max(...railsOf(l.cell.sash!)) + 1) * railStep);
  const padTop = sliding.length ? font + bands.reduce((a, b) => a + b, 0) : pad;
  const vb = `${-pad} ${-padTop} ${w + pad + padRight} ${h + padTop + padBottom}`;
  const dimProps = (dim: Dim, state?: DimState) => ({ font, state, onClick: onDim ? (at: DOMRect) => onDim(dim, at) : undefined });
  const engineCell = (n: number) => cells?.find((c) => c.n === n);

  return (
    <svg viewBox={vb} className={`select-none ${className}`} role={onSelect || onDim ? "group" : "img"} aria-label={`Konstruksiya ${w} × ${h} mm`}>
      <defs>
        <pattern id="lambri" width={60} height={60} patternUnits="userSpaceOnUse">
          <line x1={0} y1={0} x2={60} y2={0} className="stroke-line-strong" strokeWidth={6} />
        </pattern>
        <pattern id="offcut" width={40} height={40} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1={0} y1={0} x2={0} y2={40} className="stroke-line-strong" strokeWidth={8} />
        </pattern>
      </defs>

      {sliding.map((l, i) => (
        <PlanView key={pathKey(l.path)} leaf={l} step={railStep} y={-padTop + font * 0.5 + bands.slice(0, i).reduce((a, b) => a + b, 0)} />
      ))}

      {/* the profile: everything that is not an opening */}
      <rect x={0} y={0} width={w} height={h} rx={big * 0.004} className="fill-surface stroke-ink" strokeWidth={big * 0.004} />
      <rect x={widths.frame} y={widths.frame} width={w - 2 * widths.frame} height={h - 2 * widths.frame}
        className="fill-none stroke-line-strong" strokeWidth={big * 0.002} />

      {leaves.map((leaf) => (
        <LeafShape key={pathKey(leaf.path)} leaf={leaf} design={design} widths={widths} font={font} compact={compact}
          selected={selected === pathKey(leaf.path)} error={errorPath === pathKey(leaf.path)}
          engine={engineCell(leaf.n)} onSelect={onSelect} />
      ))}

      {imposts.map((m, i) => {
        const key = pathKey(m.path);
        const sel = selected === key;
        const thick = Math.max(widths.mullion, big * 0.02);
        return (
          <rect key={i}
            x={m.dir === "v" ? m.x1 - thick / 2 : m.x1 + (m.x1 === 0 ? widths.frame : widths.mullion / 2)}
            y={m.dir === "h" ? m.y1 - thick / 2 : m.y1 + (m.y1 === 0 ? widths.frame : widths.mullion / 2)}
            width={m.dir === "v" ? thick : Math.max(m.x2 - m.x1 - (m.x1 === 0 ? widths.frame : widths.mullion / 2) - (m.x2 === w ? widths.frame : widths.mullion / 2), 1)}
            height={m.dir === "h" ? thick : Math.max(m.y2 - m.y1 - (m.y1 === 0 ? widths.frame : widths.mullion / 2) - (m.y2 === h ? widths.frame : widths.mullion / 2), 1)}
            className={`${onSelect ? "cursor-pointer" : ""} ${sel ? "fill-accent" : "fill-transparent hover:fill-accent/40"}`}
            onClick={onSelect ? (e) => { e.stopPropagation(); onSelect(m.path, "split"); } : undefined}>
            <title>Impost — bosib qismlar o'lchamini o'zgartiring</title>
          </rect>
        );
      })}

      {editing?.kind === "part" && <EditedParts design={design} dim={editing} />}

      {!compact && (
        <g style={{ fontSize: font }}>
          <DimH x1={0} x2={w} y={h + font * 1.4 + font * 1.6 * across.rows} label={w} strong
            {...dimProps({ kind: "outer", dir: "v" }, editing?.kind === "outer" && editing.dir === "v" ? "edit" : undefined)} />
          <DimV y1={0} y2={h} x={w + font * 1.6 + font * 1.9 * down.rows} label={h} strong
            {...dimProps({ kind: "outer", dir: "h" }, editing?.kind === "outer" && editing.dir === "h" ? "edit" : undefined)} />
          {across.chains.flatMap((c, i) => spans(c).map(([a, b], j) => (
            <DimH key={`v${i}-${j}`} x1={a} x2={b} y={h + font * 1.4 + font * 1.6 * c.row} label={c.sizes[j]}
              {...(c.paths.length ? dimProps({ kind: "part", dir: "v", paths: c.paths, index: j }, stateOf(c, "v", j, editing)) : { font })} />)))}
          {down.chains.flatMap((c, i) => spans(c).map(([a, b], j) => (
            <DimV key={`h${i}-${j}`} y1={a} y2={b} x={w + font * 1.6 + font * 1.9 * c.row} label={c.sizes[j]}
              {...(c.paths.length ? dimProps({ kind: "part", dir: "h", paths: c.paths, index: j }, stateOf(c, "h", j, editing)) : { font })} />)))}
        </g>
      )}
    </svg>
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

function LeafShape({ leaf, design, widths, font, compact, selected, error, engine, onSelect }: {
  leaf: LeafBox; design: Design; widths: Widths; font: number; compact?: boolean; selected: boolean; error: boolean;
  engine?: EngineCell; onSelect?: Props["onSelect"];
}) {
  const inset = (outer: boolean) => (outer ? widths.frame : widths.mullion / 2);
  const l = inset(leaf.x === 0), t = inset(leaf.y === 0);
  const r = inset(Math.abs(leaf.x + leaf.w - design.w) < 0.5), b = inset(Math.abs(leaf.y + leaf.h - design.h) < 0.5);
  // light opening of the frame / imposts around the cell
  const ox = leaf.x + l, oy = leaf.y + t, ow = Math.max(leaf.w - l - r, 1), oh = Math.max(leaf.h - t - b, 1);
  const slides = leaf.cell.sash?.type === "sliding" ? leaf.cell.sash : null;
  const sash = slides ? null : leaf.cell.sash;
  const so = sash ? widths.overlap : 0;
  const sx = ox - so, sy = oy - so, sw = ow + 2 * so, sh = oh + 2 * so; // sash outer
  const sb = sash ? Math.min(widths.sash, sw / 3, sh / 3) : 0;
  const gx = sx + sb, gy = sy + sb, gw = Math.max(sw - 2 * sb, 1), gh = Math.max(sh - 2 * sb, 1); // filling
  const fill = leaf.cell.fill ?? "glass";
  const stroke = Math.max(design.w, design.h) * 0.0025;
  const fillClass = fill === "glass" ? "fill-info-soft" : fill === "panel" ? "fill-sunk" : "fill-[url(#lambri)]";

  return (
    <g className={onSelect ? "cursor-pointer" : ""} onClick={onSelect ? (e) => { e.stopPropagation(); onSelect(leaf.path, "leaf"); } : undefined}>
      <rect x={ox} y={oy} width={ow} height={oh} className="fill-ground" />
      {sash && <rect x={sx} y={sy} width={sw} height={sh} className="fill-surface stroke-ink" strokeWidth={stroke} />}
      {slides ? <SlidingPanels n={slides.panels ?? 2} x={ox} y={oy} w={ow} h={oh} sb={widths.sash} stroke={stroke} fillClass={fillClass} />
        : <rect x={gx} y={gy} width={gw} height={gh} className={`${fillClass} stroke-line-strong`} strokeWidth={stroke * 0.6} />}
      {!slides && fill === "lambri" && <rect x={gx} y={gy} width={gw} height={gh} className="fill-sunk/40" />}
      {!slides && fill === "glass" && !compact && (
        <line x1={gx + gw * 0.62} y1={gy + gh * 0.12} x2={gx + gw * 0.82} y2={gy + gh * 0.32} className="stroke-surface" strokeWidth={stroke * 2} strokeLinecap="round" />
      )}
      {sash && <OpeningMarks sash={sash} x={gx} y={gy} w={gw} h={gh} stroke={stroke} />}
      {sash && <Handle sash={sash} x={sx} y={sy} w={sw} h={sh} sb={sb} />}
      {(selected || error) && (
        <rect x={leaf.x + l / 2} y={leaf.y + t / 2} width={leaf.w - (l + r) / 2} height={leaf.h - (t + b) / 2}
          className={`fill-none ${error ? "stroke-bad" : "stroke-accent"}`} strokeWidth={stroke * 3} strokeDasharray={error ? `${stroke * 6} ${stroke * 4}` : undefined} />
      )}
      {!compact && (
        <g style={{ fontSize: font * 0.78 }}>
          <circle cx={gx + font * 0.9} cy={gy + font * 0.9} r={font * 0.62} className={selected ? "fill-accent" : "fill-ink/70"} />
          <text x={gx + font * 0.9} y={gy + font * 0.9} textAnchor="middle" dominantBaseline="central" className="fill-on-ink font-semibold">{leaf.n}</text>
          {engine?.glass && gw > font * 5 && gh > font * 2.4 && (
            <text x={gx + gw / 2} y={gy + gh - font * 0.7} textAnchor="middle" className="fill-muted">
              {Math.round(engine.glass[0])} × {Math.round(engine.glass[1])}
            </text>
          )}
        </g>
      )}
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
    <g className="stroke-ink/60" strokeWidth={stroke} strokeDasharray={sash.type === "tilt_turn" ? undefined : `${stroke * 5} ${stroke * 3}`}>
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
  return <rect x={hx} y={y + h / 2 - sb * 1.2} width={sb * 0.5} height={sb * 2.4} rx={sb * 0.2} className="fill-ink/70" />;
}

/** Equal panels side by side with a double arrow: they slide, nothing stands between them. */
function SlidingPanels({ n, x, y, w, h, sb, stroke, fillClass }: {
  n: number; x: number; y: number; w: number; h: number; sb: number; stroke: number; fillClass: string;
}) {
  const pw = w / n;
  const b = Math.min(sb, pw / 4, h / 4);
  const a = Math.min((pw - 2 * b) * 0.32, h * 0.1);
  return (
    <>
      {Array.from({ length: n }, (_, i) => {
        const px = x + i * pw, cx = px + pw / 2, cy = y + h / 2;
        return (
          <g key={i}>
            <rect x={px} y={y} width={pw} height={h} className="fill-surface stroke-ink" strokeWidth={stroke} />
            <rect x={px + b} y={y + b} width={pw - 2 * b} height={h - 2 * b} className={`${fillClass} stroke-line-strong`} strokeWidth={stroke * 0.6} />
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
