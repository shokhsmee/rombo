// "Jadvaldan yuklash": the workshop's workbook → price lists (add-quote-sheet-lines C2). The file is read first and
// nothing is saved; the picked blocks become inactive lists marked "Sex tasdiqlamagan".
import { ChevronDown, ChevronRight, CircleAlert, FileSpreadsheet } from "lucide-react";
import { useRef, useState } from "react";

import { Button, Checkbox, Dialog, ErrorNote, Input, Pill, Select } from "@/components/ui";
import { apiError } from "@/lib/api";
import { fmtDate, fmtMoney } from "@/lib/format";
import { notifyOk } from "@/lib/notify";

import { useLoadSheet, useReadSheet, type SheetBlock } from "./api";

type Row = { on: boolean; name: string; currency: "UZS" | "USD" };

export function SheetLoadDialog({ onClose }: { onClose: () => void }) {
  const read = useReadSheet();
  const load = useLoadSheet();
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [rows, setRows] = useState<Record<string, Row>>({});
  const [open, setOpen] = useState<string | null>(null);
  const [others, setOthers] = useState(false);
  const blocks = read.data ?? [];
  const systems = blocks.filter((b) => b.is_system);
  const shown = others ? blocks : systems;
  // a hidden block is never loaded, even if it was ticked before
  const picks = shown.filter((b) => rows[b.key]?.on).map((b) => ({ key: b.key, name: rows[b.key].name.trim(), currency: rows[b.key].currency }));
  const set = (key: string, patch: Partial<Row>) => setRows({ ...rows, [key]: { ...rows[key], ...patch } });

  const choose = (f: File | undefined) => {
    if (!f) return;
    setFile(f);
    setOpen(null);
    load.reset();
    read.mutate(f, {
      onSuccess: (bs) => {
        setRows(Object.fromEntries(bs.map((b) => [b.key, { on: false, name: b.name, currency: b.currency }])));
        setOthers(!bs.some((b) => b.is_system));
      },
    });
  };
  const err = load.error ? apiError(load.error) : null;
  const badPick = err?.field?.startsWith("picks.") ? picks[Number(err.field.split(".")[1])]?.key : null;

  return (
    <Dialog open onClose={onClose} title="Jadvaldan yuklash" width="max-w-3xl"
      footer={<>
        <Button variant="ghost" onClick={onClose}>Yopish</Button>
        <Button disabled={!file || !picks.length || picks.some((p) => p.name.length < 2)} busy={load.isPending}
          onClick={() => load.mutate({ file: file!, picks }, {
            onSuccess: (made) => { notifyOk(`${made.length} ta narx ro'yxati yuklandi — nofaol, tekshirib faol qiling`); onClose(); },
          })}>
          Yuklash{picks.length > 0 && ` (${picks.length})`}
        </Button>
      </>}>
      <p className="text-sm text-muted">
        Sexning hisob jadvali (.xls, .xlsx). Ichidagi har bir narx jadvali alohida ro'yxat bo'ladi: nofaol va «Sex tasdiqlamagan» belgisi bilan.
      </p>
      <input ref={input} type="file" accept=".xls,.xlsx" className="hidden" aria-label="Jadval fayli"
        onChange={(e) => { choose(e.target.files?.[0]); e.target.value = ""; }} />
      <div className="flex flex-wrap items-center gap-3">
        <Button variant="soft" busy={read.isPending} onClick={() => input.current?.click()}>
          <FileSpreadsheet className="size-4" strokeWidth={1.75} /> {file ? "Boshqa fayl" : "Fayl tanlash"}
        </Button>
        {file && <span className="min-w-0 truncate text-sm text-muted">{file.name}</span>}
        {blocks.length > systems.length && systems.length > 0 && (
          <label className="ml-auto flex items-center gap-2 text-sm">
            <Checkbox checked={others} onChange={setOthers} label="Profil tizimi bo'lmaganlari ham" /> Boshqa jadvallar ham ({blocks.length - systems.length})
          </label>
        )}
      </div>
      <ErrorNote error={read.isError ? apiError(read.error).message : err?.message} />

      {shown.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-line">
          {shown.map((b) => {
            const r = rows[b.key];
            if (!r) return null;
            const odd = b.lines.filter((l) => l.problem).length;
            return (
              <div key={b.key} className={`border-b border-line last:border-0 ${badPick === b.key ? "bg-bad-soft" : ""}`}>
                <div className="flex flex-wrap items-center gap-2 px-3 py-2">
                  <Checkbox checked={r.on} onChange={(on) => set(b.key, { on })} label={`${b.title || b.sheet} ni yuklash`} />
                  <Input className="w-64 min-w-0 flex-1" aria-label="Ro'yxat nomi" value={r.name} maxLength={150} onChange={(e) => set(b.key, { name: e.target.value })} />
                  <Select className="w-24" aria-label="Valyuta" value={r.currency} onChange={(e) => set(b.key, { currency: e.target.value as "UZS" | "USD" })}>
                    <option value="USD">USD</option><option value="UZS">so'm</option>
                  </Select>
                  <span className="w-24 text-right text-xs tabular text-muted">{b.date ? fmtDate(b.date) : "sanasiz"}</span>
                  <button type="button" aria-expanded={open === b.key} onClick={() => setOpen(open === b.key ? null : b.key)}
                    className="inline-flex items-center gap-1 rounded-lg px-1.5 py-1 text-xs text-accent-ink hover:bg-sunk">
                    {open === b.key ? <ChevronDown className="size-3.5" /> : <ChevronRight className="size-3.5" />} {b.lines.length} qator
                  </button>
                </div>
                <div className="flex flex-wrap items-center gap-2 px-3 pb-2 pl-10 text-xs text-muted">
                  <span>«{b.sheet}» varag'i{b.bar_length_m && ` · xlist ${Number(b.bar_length_m)} m`}</span>
                  {odd > 0 && r.currency === b.currency && <Pill tone="warn">{odd} qator shubhali</Pill>}
                  {b.exists && r.name === b.name && <Pill tone="bad">Bu nom band</Pill>}
                </div>
                {open === b.key && <Lines b={b} changed={r.currency !== b.currency} />}
              </div>
            );
          })}
        </div>
      )}
    </Dialog>
  );
}

function Lines({ b, changed }: { b: SheetBlock; changed: boolean }) {
  return (
    <div className="max-h-72 overflow-y-auto border-t border-line bg-ground/50 px-3 py-2">
      {changed && <p className="pb-1 text-xs text-muted">Valyuta o'zgardi — shubhali narxlar yuklashda qayta tekshiriladi.</p>}
      <table className="w-full text-xs">
        <tbody>
          {b.lines.map((l, i) => (
            <tr key={i}>
              <td className="py-0.5 pr-2">{l.name}
                {l.problem && !changed && <span className="ml-2 inline-flex items-center gap-1 text-warn"><CircleAlert className="size-3" strokeWidth={1.75} />{l.problem} — nofaol bo'ladi</span>}
              </td>
              <td className="pr-2 text-muted">{l.unit}</td>
              <td className="text-right tabular">{fmtMoney(l.price)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
