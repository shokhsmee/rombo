// "Aniq o'lcham bilan bo'lish": imposts by distance from either side, by a repeated step, or n equal parts.
import { useState, type KeyboardEvent } from "react";

import { Button, Dialog, ErrorNote, Field, Input, Segmented } from "@/components/ui";
import { toNum } from "@/lib/format";

import { divideCell, evenSizes, MIN_CELL, mm, sizesAt, sizesEvery, spanOf, type Design, type Path, type Sash } from "./design";
import { WindowDrawing, type Widths } from "./WindowDrawing";

type Mode = "at" | "every" | "equal";
const MAX_PARTS = 12;

export function DivideDialog({ design, path, widths, sash, inSash: initial, onClose, onDivide }: {
  design: Design; path: Path; widths: Widths; sash?: Sash | null; inSash: boolean; onClose: () => void;
  onDivide: (dir: "v" | "h", sizes: number[], inSash: boolean) => void;
}) {
  const span = spanOf(design, path);
  const [inSash, setInSash] = useState(initial);
  const [dir, setDir] = useState<"v" | "h">(span.w >= 2 * MIN_CELL ? "v" : "h");
  const [mode, setMode] = useState<Mode>("at");
  const [from, setFrom] = useState<"start" | "end">("start");
  const [at, setAt] = useState<string | null>(null); // null = the middle, whatever the direction
  const [step, setStep] = useState("600");
  const [parts, setParts] = useState("3");

  const total = dir === "v" ? span.w : span.h;
  const atText = at ?? String(mm(total / 2));
  const sizes = mode === "at" ? sizesAt(total, toNum(atText), from)
    : mode === "every" ? sizesEvery(total, toNum(step), from)
      : Number.isInteger(toNum(parts)) && toNum(parts) >= 2 && toNum(parts) <= MAX_PARTS ? evenSizes(total, toNum(parts)) : [];
  const error = problem(mode, sizes, total, mode === "every" ? toNum(step) : 0);
  const divide = () => { if (!error) onDivide(dir, sizes, inSash); };
  const enter = (e: KeyboardEvent) => { if (e.key === "Enter") { e.preventDefault(); divide(); } };

  const sides = dir === "v" ? ["Chapdan", "O'ngdan"] : ["Tepadan", "Pastdan"];
  const side = (
    <Segmented value={from} onChange={setFrom} options={[{ value: "start", label: sides[0] }, { value: "end", label: sides[1] }]} />
  );

  return (
    <Dialog open onClose={onClose} title="Katakni bo'lish" width="max-w-2xl"
      footer={<><Button variant="ghost" onClick={onClose}>Bekor qilish</Button><Button onClick={divide} disabled={!!error}>Bo'lish</Button></>}>
      <div className="grid gap-5 sm:grid-cols-[minmax(0,1fr)_240px]">
        <div className="grid content-start gap-4">
          {sash && sash.type !== "sliding" && <WhereToDivide value={inSash} onChange={setInSash} />}
          <div className="grid justify-items-start gap-1.5">
            <span className="text-sm font-medium">Impost</span>
            <Segmented value={dir} onChange={setDir} options={[{ value: "v", label: "Vertikal" }, { value: "h", label: "Gorizontal" }]} />
          </div>
          <div className="grid justify-items-start gap-1.5">
            <span className="text-sm font-medium">Qanday</span>
            <Segmented value={mode} onChange={setMode}
              options={[{ value: "at", label: "Masofada" }, { value: "every", label: "Qadam bilan" }, { value: "equal", label: "Teng" }]} />
          </div>

          {mode === "at" && (
            <div className="flex flex-wrap items-end gap-3">
              <Field label="Masofa, mm" className="w-32">
                <Input autoFocus inputMode="decimal" className="text-right tabular" value={atText} onFocus={(e) => e.target.select()}
                  onChange={(e) => setAt(e.target.value)} onKeyDown={enter} />
              </Field>
              {side}
            </div>
          )}
          {mode === "every" && (
            <div className="flex flex-wrap items-end gap-3">
              <Field label="Har necha mm" className="w-32">
                <Input autoFocus inputMode="decimal" className="text-right tabular" value={step} onFocus={(e) => e.target.select()}
                  onChange={(e) => setStep(e.target.value)} onKeyDown={enter} />
              </Field>
              {side}
            </div>
          )}
          {mode === "equal" && (
            <Field label="Nechta qism" className="w-32">
              <Input autoFocus inputMode="numeric" className="text-right tabular" value={parts} onFocus={(e) => e.target.select()}
                onChange={(e) => setParts(e.target.value)} onKeyDown={enter} />
            </Field>
          )}

          {error ? <ErrorNote error={error} /> : <p className="text-sm tabular">Qismlar: <b className="font-semibold">{sizes.join(" + ")}</b> mm</p>}
          <p className="text-xs text-muted">
            O'lcham katak chetidan impost o'qigacha ({mm(total)} mm ichida).{sash && !inSash && " Tabaqa bitta qismda qoladi."}
          </p>
        </div>
        <div className="grid place-items-center rounded-xl border border-line bg-ground/60 p-2">
          <WindowDrawing design={error ? design : divideCell(design, path, dir, sizes, inSash).design} widths={widths} className="h-56 w-full" />
        </div>
      </div>
    </Dialog>
  );
}

/** A cell with a sash can be divided two ways: a post in the frame, or a crossbar in the sash itself. */
export function WhereToDivide({ value, onChange, size = "md" }: { value: boolean; onChange: (inSash: boolean) => void; size?: "md" | "sm" }) {
  return (
    <div className="grid justify-items-start gap-1.5">
      {size === "md" && <span className="text-sm font-medium">Qayerda</span>}
      <Segmented size={size} value={value ? "sash" : "frame"} onChange={(v) => onChange(v === "sash")}
        options={[{ value: "frame", label: "Romda" }, { value: "sash", label: "Tabaqa ichida" }]} />
    </div>
  );
}

function problem(mode: Mode, sizes: number[], total: number, step: number): string | null {
  if (mode === "every") {
    if (!(step >= MIN_CELL)) return `Qadam kamida ${MIN_CELL} mm bo'lsin`;
    if (step >= total) return `Qadam ${mm(total)} mm dan kichik bo'lsin`;
  }
  if (mode === "equal" && !sizes.length) return `2 dan ${MAX_PARTS} gacha son yozing`;
  if (sizes.some((s) => !Number.isFinite(s))) return "Masofani yozing";
  const small = Math.min(...sizes);
  return small < MIN_CELL ? `Qism ${small} mm chiqadi — kamida ${MIN_CELL} mm bo'lsin` : null;
}
