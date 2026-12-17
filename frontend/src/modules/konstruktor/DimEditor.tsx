// Typing over a number on the drawing: a small box next to it with the new size, what gives way, and "Teng bo'lish".
import { useEffect, useRef, useState } from "react";

import { Button, Input } from "@/components/ui";
import { toNum } from "@/lib/format";

import type { EqualiseBy } from "./api";
import { cellAt, maxPart, MIN_CELL, mm, neighbourOf, resizeOuter, resizePart, type Design, type Dim, type SplitCell } from "./design";

const OUTER = { min: 300, max: 6000 };
const BOX = { w: 256, h: 215 };
/** Where the clicked number is, relative to the drawing's frame. */
export type Anchor = { x: number; top: number; bottom: number; frameWidth: number; fitsBelow: boolean };

/** Measures the clicked number against the frame the editor sits in. */
export function anchorOf(target: DOMRect, frame: DOMRect): Anchor {
  return {
    x: target.left + target.width / 2 - frame.left, top: target.top - frame.top, bottom: target.bottom - frame.top,
    frameWidth: frame.width, fitsBelow: target.bottom + BOX.h < window.innerHeight,
  };
}

export function DimEditor({ design, dim, anchor, busy, onApply, onEqualise, onClose }: {
  design: Design; dim: Dim; anchor: Anchor; busy: boolean;
  onApply: (fn: (d: Design) => Design) => void; onEqualise: (by: EqualiseBy) => void; onClose: () => void;
}) {
  const split = dim.kind === "part" ? (cellAt(design.root, dim.paths[0]) as SplitCell) : null;
  const value = dim.kind === "part" ? split!.sizes[dim.index] : design[dim.dir === "v" ? "w" : "h"];
  const [text, setText] = useState(String(mm(value)));
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const down = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) onClose(); };
    // the drawing moves when the width changes; a height change alone is the on-screen keyboard opening
    const width = window.innerWidth;
    const resize = () => { if (window.innerWidth !== width) onClose(); };
    document.addEventListener("mousedown", down);
    window.addEventListener("resize", resize);
    return () => { document.removeEventListener("mousedown", down); window.removeEventListener("resize", resize); };
  }, [onClose]);

  const min = dim.kind === "part" ? MIN_CELL : OUTER.min;
  const max = dim.kind === "part" ? maxPart(split!, dim.index) : OUTER.max;
  const typed = dim.kind === "part" ? mm(toNum(text)) : Math.round(toNum(text));
  const ok = typed >= min && typed <= max;
  const apply = () => {
    if (!ok) return;
    if (typed !== mm(value)) {
      onApply((d) => (dim.kind === "part" ? dim.paths.reduce((acc, p) => resizePart(acc, p, dim.index, typed), d)
        : dim.dir === "v" ? resizeOuter(d, typed, d.h) : resizeOuter(d, d.w, typed)));
    }
    onClose();
  };

  const part = dim.dir === "v" ? "ustun" : "qator";
  const j = dim.kind === "part" ? neighbourOf(split!, dim.index) : 0;
  const left = Math.max(8, Math.min(anchor.x - BOX.w / 2, anchor.frameWidth - BOX.w - 8));
  return (
    <div ref={box} role="dialog" aria-label="O'lchamni o'zgartirish" onClick={(e) => e.stopPropagation()}
      onKeyDown={(e) => { if (e.key === "Escape") { e.stopPropagation(); onClose(); } }}
      className="pop anim-pop absolute z-30 grid gap-2 p-3 text-left"
      style={{ width: BOX.w, left, ...(anchor.fitsBelow ? { top: anchor.bottom + 6 } : { top: anchor.top - 6, transform: "translateY(-100%)" }) }}>
      <span className="text-sm font-medium">
        {dim.kind === "outer" ? (dim.dir === "v" ? "Eni, tashqi" : "Bo'yi, tashqi") : `${dim.index + 1}-${part}${dim.dir === "v" ? " eni" : " bo'yi"}`}, mm
      </span>
      <div className="flex gap-2">
        <Input autoFocus inputMode="decimal" aria-label="O'lcham, mm" className="text-right tabular" value={text} error={ok ? undefined : "x"}
          onFocus={(e) => e.target.select()} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") apply(); }} />
        <Button onClick={apply} disabled={!ok}>OK</Button>
      </div>
      {!ok ? <span className="text-xs font-medium text-bad">{min}–{max} mm oralig'ida bo'lsin</span>
        : split ? (
          <span className="text-xs text-warn tabular">
            {j + 1}-{part} moslashadi: {mm(split.sizes[j])}{typed !== mm(value) && <> → <b>{mm(value + split.sizes[j] - typed)}</b></>}
          </span>
        ) : <span className="text-xs text-muted">Ichidagi qismlar nisbatan moslashadi.</span>}
      {dim.kind === "part" && (
        <>
          {dim.paths.length > 1 && <span className="text-xs text-muted">Bir chiziqdagi {dim.paths.length} ta bo'linma birga o'zgaradi.</span>}
          <EqualiseButtons busy={busy} onPick={onEqualise} />
        </>
      )}
    </div>
  );
}

const BY: { by: EqualiseBy; label: string; title: string }[] = [
  { by: "glass", label: "Oyna", title: "Oynalar (yoki panellar) bir xil bo'ladi" },
  { by: "opening", label: "Yorug' joy", title: "Profillar orasidagi ochiq joy bir xil bo'ladi" },
  { by: "axis", label: "O'q", title: "Impost o'qlari orasi bir xil bo'ladi" },
];

/** What becomes equal. The engine computes it: it knows how much each profile takes. */
export function EqualiseButtons({ busy, onPick }: { busy: boolean; onPick: (by: EqualiseBy) => void }) {
  return (
    <div className="grid gap-1">
      <span className="text-xs text-muted">Teng bo'lish</span>
      <div className="flex gap-1.5">
        {BY.map((b) => (
          <Button key={b.by} size="sm" variant="ghost" className="flex-1 px-2" title={b.title} disabled={busy} onClick={() => onPick(b.by)}>{b.label}</Button>
        ))}
      </div>
    </div>
  );
}
