// The sash of a cell: how it opens, hinge side, handle height, outwards, mosquito net. The type and side pickers are
// also in the right column; the dialog has everything, with the drawing next to it, and applies it as one step.
import { DoorOpen } from "lucide-react";
import { useState } from "react";

import { Button, Dialog, Input, Segmented, Toggle } from "@/components/ui";
import { toNum } from "@/lib/format";

import {
  atShtulp, cellAt, isSideHung, isSplit, MIN_CELL, mm, SASH_LABEL, sashOfType, setSash, spanOf,
  type Design, type Path, type Sash, type SashType, type Slide,
} from "./design";
import { WindowDrawing, type Widths } from "./WindowDrawing";

const OPTIONS: { value: SashType | "fixed"; label: string }[] = [
  { value: "fixed", label: "Qo'zg'almas" },
  ...(["turn", "tilt_turn", "tilt", "door", "sliding"] as const).map((value) => ({ value, label: SASH_LABEL[value] })),
];

/** `divided` = the sash holds imposts, so it cannot slide. */
/** `arched`: the cell lies under the arch, where no sash can stand (add-quote-sheet-lines D1). */
export function SashTypePicker({ sash, onChange, divided, arched }: {
  sash: Sash | null; onChange: (s: Sash | null) => void; divided: boolean; arched?: boolean;
}) {
  const current = sash?.type ?? "fixed";
  return (
    <div className="grid grid-cols-3 gap-1.5">
      {OPTIONS.map((o) => {
        const underArch = !!arched && o.value !== "fixed";
        const off = (divided && o.value === "sliding") || underArch;
        return (
          <button key={o.value} type="button" aria-pressed={current === o.value} disabled={off}
            title={underArch ? "Arka ostida tabaqa bo'lmaydi" : off ? "Ichida impost bor tabaqa surilmaydi" : o.label}
            onClick={() => onChange(o.value === "fixed" ? null : sashOfType(sash, o.value))}
            className={`press grid place-items-center gap-1 rounded-lg border p-1.5 text-2xs disabled:cursor-not-allowed disabled:opacity-40 ${current === o.value ? "border-accent bg-accent-soft text-accent-ink" : "border-line text-muted hover:border-line-strong"}`}>
            <SashIcon type={o.value} />
            <span className="leading-tight">{o.label}</span>
          </button>
        );
      })}
    </div>
  );
}

/** Hinge side, or the panels and direction of a sliding unit. `width` = of the cell. */
export function SashSide({ sash, onChange, width, shtulp }: { sash: Sash; onChange: (s: Sash) => void; width: number; shtulp: boolean }) {
  if (sash.type === "sliding") {
    const n = sash.panels ?? 2;
    return (
      <div className="grid gap-2 text-sm">
        <div className="flex items-center gap-2">
          <span className="w-24 text-muted">Tabaqalar</span>
          <Segmented size="sm" value={String(n)} onChange={(v) => onChange(slides(sash, Number(v), sash.slide ?? "center"))}
            options={[2, 3, 4, 5, 6, 7, 8].filter((k) => k === n || width / k >= MIN_CELL).map((k) => ({ value: String(k), label: String(k) }))} />
        </div>
        <div className="flex items-center gap-2">
          <span className="w-24 text-muted">Ochilishi</span>
          <Segmented size="sm" value={sash.slide ?? "center"} onChange={(slide: Slide) => onChange(slides(sash, n, slide))}
            options={[{ value: "left", label: "Chapga" }, ...(n % 2 === 0 ? [{ value: "center" as const, label: "Markazdan" }] : []), { value: "right", label: "O'ngga" }]} />
        </div>
        <p className="text-xs text-muted tabular">Har tabaqa {mm(width / n)} mm, orasida impost yo'q.</p>
      </div>
    );
  }
  if (shtulp) return <p className="text-xs text-muted">Shtulp bor: luplar tashqi tomonda qoladi.</p>;
  return (
    <div className="flex items-center gap-2 text-sm">
      <span className="text-muted">Lup tomoni</span>
      {sash.type === "tilt" ? (
        <Segmented size="sm" value={sash.hinge === "top" ? "top" : "bottom"} onChange={(hinge) => onChange({ ...sash, hinge })}
          options={[{ value: "bottom", label: "Pastda" }, { value: "top", label: "Tepada" }]} />
      ) : (
        <Segmented size="sm" value={sash.hinge === "right" ? "right" : "left"} onChange={(hinge) => onChange({ ...sash, hinge })}
          options={[{ value: "left", label: "Chap" }, { value: "right", label: "O'ng" }]} />
      )}
    </div>
  );
}

/** An odd number of panels cannot open from the centre. */
const slides = (s: Sash, panels: number, slide: Slide): Sash => ({ ...s, panels, slide: slide === "center" && panels % 2 ? "left" : slide });

/** What the pickers do not show: "ruchka 1000 mm · tashqariga · moskit to'r". */
export const sashSummary = (s: Sash) => [
  isSideHung(s) && (typeof s.handle?.at === "number" ? `ruchka ${mm(s.handle.at)} mm` : "ruchka o'rtada"),
  s.out && "tashqariga", s.net && "moskit to'r",
].filter(Boolean).join(" · ");

/** `path` = the cell that holds the sash; `sashHeight` = its outer height from the engine, when known. */
export function SashDialog({ design, path, widths, sashHeight, onClose, onApply }: {
  design: Design; path: Path; widths: Widths; sashHeight?: number; onClose: () => void; onApply: (s: Sash | null) => void;
}) {
  const cell = cellAt(design.root, path);
  const [sash, setDraft] = useState<Sash | null>(cell.sash ?? null);
  const [at, setAt] = useState(typeof sash?.handle?.at === "number" ? String(mm(sash.handle.at)) : "");
  const [typed, setTyped] = useState(at !== ""); // the handle stands at a typed height, not in the middle
  const span = spanOf(design, path);
  const tall = Math.floor(sashHeight ?? span.h);

  const hung = isSideHung(sash);
  const height = toNum(at);
  const bad = hung && typed && !(height > 0 && height < tall);
  const result = sash && withHandle(sash, hung && typed && !bad ? mm(height) : null);
  const apply = () => { if (!bad) onApply(result); };

  return (
    <Dialog open onClose={onClose} title="Tabaqa" width="max-w-2xl"
      footer={<><Button variant="ghost" onClick={onClose}>Bekor qilish</Button><Button onClick={apply} disabled={bad}>Qo'llash</Button></>}>
      <div className="grid gap-5 sm:grid-cols-[minmax(0,1fr)_240px]">
        <div className="grid content-start gap-4">
          <SashTypePicker sash={sash} onChange={setDraft} divided={isSplit(cell)} />
          {sash && <SashSide sash={sash} onChange={setDraft} width={span.w} shtulp={hung && atShtulp(design.root, path)} />}
          {hung && (
            <div className="grid justify-items-start gap-1.5">
              <span className="text-sm font-medium">Ruchka balandligi</span>
              <div className="flex flex-wrap items-center gap-2">
                <Segmented value={typed ? "at" : "middle"} onChange={(v) => { setTyped(v === "at"); if (!at) setAt(String(Math.round(tall / 2))); }}
                  options={[{ value: "middle", label: "O'rtada" }, { value: "at", label: "Pastdan" }]} />
                {typed && (
                  <>
                    <div className="w-24">
                      <Input autoFocus inputMode="decimal" aria-label="Ruchka balandligi, mm" className="text-right tabular" value={at}
                        error={bad ? "bad" : undefined} onFocus={(e) => e.target.select()} onChange={(e) => setAt(e.target.value)}
                        onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); apply(); } }} />
                    </div>
                    <span className="text-xs text-muted">mm</span>
                  </>
                )}
              </div>
              {typed && (
                <p className={`text-xs ${bad ? "font-medium text-bad" : "text-muted"}`}>
                  Tabaqa pastidan. Tabaqa bo'yi {tall} mm{bad && " — shundan kichik son yozing"}.
                </p>
              )}
            </div>
          )}
          {sash && (
            <div className="flex flex-wrap gap-x-6 gap-y-3">
              {sash.type !== "sliding" && <Toggle label="Tashqariga ochiladi" checked={!!sash.out} onChange={(on) => setDraft(flag(sash, "out", on))} />}
              <Toggle label="Moskit to'r" checked={!!sash.net} onChange={(on) => setDraft(flag(sash, "net", on))} />
            </div>
          )}
          {!sash && <p className="text-xs text-muted">{isSplit(cell) ? "Tabaqa olinadi, ichidagi impostlar romda qoladi." : "Oyna romga qo'yiladi, ochilmaydi."}</p>}
        </div>
        <div className="grid place-items-center rounded-xl border border-line bg-ground/60 p-2">
          <WindowDrawing design={setSash(design, path, result)} widths={widths} className="h-64 w-full" />
        </div>
      </div>
    </Dialog>
  );
}

/** A flag that is off is left out, so a plain sash is stored the way it always was. */
function flag(s: Sash, key: "out" | "net", on: boolean): Sash {
  const { [key]: _, ...rest } = s;
  return on ? { ...rest, [key]: true } : rest;
}

/** null = the middle, which is also what a sash without `handle` means. */
function withHandle(s: Sash, at: number | null): Sash {
  const { handle: _, ...rest } = s;
  return at === null ? rest : { ...rest, handle: { at } };
}

/** Tiny pictograms of the opening types (same convention as the drawing). */
function SashIcon({ type }: { type: SashType | "fixed" }) {
  const common = "fill-none stroke-current";
  if (type === "door") return <DoorOpen className="size-6" strokeWidth={1.5} />;
  return (
    <svg viewBox="0 0 24 24" className="size-6">
      <rect x={4} y={3} width={16} height={18} rx={1} className={common} strokeWidth={1.5} />
      {(type === "turn" || type === "tilt_turn") && <path d="M20 3 L4 12 L20 21" className={common} strokeWidth={1.2} />}
      {(type === "tilt" || type === "tilt_turn") && <path d="M4 3 L12 21 L20 3" className={common} strokeWidth={1.2} strokeDasharray={type === "tilt" ? "2 1.5" : undefined} />}
      {type === "sliding" && <path d="M12 3v18M6 12h4M8 10l-2 2 2 2M18 12h-4M16 10l2 2-2 2" className={common} strokeWidth={1.2} />}
      {type === "fixed" && <path d="M8 8h8M8 12h8M8 16h8" className="stroke-current opacity-30" strokeWidth={1} />}
    </svg>
  );
}
