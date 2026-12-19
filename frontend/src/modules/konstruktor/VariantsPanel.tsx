// The Loyiha's constructions priced in other profile systems side by side (add-quote-sheet-lines C1): "Hozirgi" and up
// to four variants. Choosing one swaps it with the present state, so it can be taken back.
import { CircleAlert, List, MoreHorizontal, Pencil, Plus, Printer, Replace, Trash2 } from "lucide-react";
import { useState } from "react";

import { useCan } from "@/auth/AuthProvider";
import { Button, ConfirmDialog, Dialog, ErrorNote, Field, IconButton, Input, Menu, Pill, Select, Spinner } from "@/components/ui";
import { apiError } from "@/lib/api";
import { fmtArea, fmtMoney } from "@/lib/format";
import { notifyError, notifyOk } from "@/lib/notify";

import { systemsApi, useVariantActions, useVariants, type Comparison, type VariantColumn } from "./api";

/** Something of the drawing is not in the sum (unmapped glass, a sill the list lacks), so it is not comparable as is. */
export const isPartial = (v: VariantColumn) => v.unmapped.length > 0 || v.notes.length > 0;

const sums = (v: VariantColumn) => Object.entries(v.totals).map(([cur, s]) => fmtMoney(s, cur)).join(" + ");

export function VariantsPanel({ projectId, canChoose }: { projectId: number; canChoose: boolean }) {
  const can = useCan("constructions");
  const q = useVariants(projectId);
  const { remove, choose } = useVariantActions(projectId);
  const [editing, setEditing] = useState<VariantColumn | "new" | null>(null);
  const [lines, setLines] = useState<VariantColumn | null>(null);
  const [picked, setPicked] = useState<VariantColumn | null>(null);
  const [after, setAfter] = useState<string[]>([]);
  const c = q.data;
  if (!c) return q.isError ? <ErrorNote error={apiError(q.error).message} /> : <Spinner className="size-5" />;
  const edit = can.update && !c.locked;
  const columns = [c.current, ...c.variants];
  const best = Math.min(...columns.filter((v) => v.total !== null).map((v) => Number(v.total)));

  return (
    <div className="grid gap-3">
      <div className="flex flex-wrap items-center gap-2">
        {edit && c.variants.length < c.max && (
          <Button variant="soft" onClick={() => setEditing("new")}><Plus className="size-4" strokeWidth={1.75} /> Variant qo'shish</Button>
        )}
        {c.variants.length > 0 && (
          <Button variant="ghost" onClick={() => window.open(`/print/projects/${projectId}/variants`, "_blank")}>
            <Printer className="size-4" strokeWidth={1.75} /> Taklif (mijozga)
          </Button>
        )}
        {c.variants.length === 0 && (
          <span className="text-sm text-muted">Shu chizmalar boshqa profil tizimida qancha turadi? Variant qo'shing — narxlar yonma-yon chiqadi.</span>
        )}
      </div>

      {c.variants.length > 0 && (
        <div className="grid grid-cols-[repeat(auto-fit,minmax(210px,1fr))] gap-3">
          {columns.map((v) => (
            <div key={v.id ?? "current"} className={`grid grid-cols-1 content-start gap-2 rounded-xl border p-3.5 ${v.id === null ? "border-accent bg-accent-soft/40" : "border-line bg-surface"}`}>
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold" title={v.name}>{v.name}</p>
                  {v.systems.join(" + ") !== v.name && <p className="text-xs text-muted">{v.systems.join(" + ")}</p>}
                </div>
                {v.id !== null && edit && (
                  <Menu align="right" trigger={() => <IconButton label="Amallar"><MoreHorizontal className="size-4" strokeWidth={1.75} /></IconButton>}
                    items={[
                      { label: "O'zgartirish", icon: <Pencil className="size-4 text-muted" strokeWidth={1.75} />, onClick: () => setEditing(v) },
                      { label: "O'chirish", danger: true, icon: <Trash2 className="size-4" strokeWidth={1.75} />,
                        onClick: () => remove.mutate(v.id!, { onSuccess: () => notifyOk("Variant o'chirildi"), onError: notifyError }) },
                    ]} />
                )}
              </div>
              {v.total !== null ? (
                <div>
                  <p className="text-xl font-semibold tabular">{fmtMoney(v.total, c.currency)}</p>
                  <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted">
                    {v.per_m2 && <span className="tabular">{fmtMoney(v.per_m2, c.currency)} / m²</span>}
                    {v.diff && Number(v.diff) !== 0 && (
                      <Pill tone={Number(v.diff) < 0 ? "ok" : "warn"}>{Number(v.diff) > 0 ? "+" : "−"}{fmtMoney(Math.abs(Number(v.diff)), c.currency)}</Pill>
                    )}
                    {v.unmapped.length > 0 ? <Pill tone="warn">Narxi to'liq emas</Pill>
                      : columns.length > 2 && Number(v.total) === best && !isPartial(v) && <Pill tone="accent">Eng arzon</Pill>}
                  </div>
                </div>
              ) : v.errors.length > 0 ? (
                <div className="grid gap-1 text-xs text-bad">
                  <b>Bu tizimda yasab bo'lmaydi</b>
                  {v.errors.map((e, i) => <span key={i}>{e.code && `${e.code}: `}{e.text}</span>)}
                </div>
              ) : (
                <div>
                  <p className="text-sm font-semibold tabular">{sums(v)}</p>
                  <p className="text-xs text-warn">USD kursini kiriting — summa bitta valyutada chiqadi.</p>
                </div>
              )}
              {Object.keys(v.typed).length > 0 && (
                <p className="text-xs text-muted">Shundan qo'lda yozilgan qatorlar: {Object.entries(v.typed).map(([cur, s]) => fmtMoney(s, cur)).join(" + ")}</p>
              )}
              <Remarks v={v} />
              <div className="mt-auto flex flex-wrap gap-2 pt-1">
                {v.lines.length > 0 && <Button size="sm" variant="quiet" onClick={() => setLines(v)}><List className="size-4" strokeWidth={1.75} /> Tarkibi</Button>}
                {v.id !== null && edit && canChoose && v.errors.length === 0 && (
                  <Button size="sm" variant="soft" onClick={() => setPicked(v)}><Replace className="size-4" strokeWidth={1.75} /> Tanlash</Button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {editing && <VariantDialog projectId={projectId} c={c} variant={editing === "new" ? null : editing} onClose={() => setEditing(null)} />}
      {lines && <LinesDialog v={lines} onClose={() => setLines(null)} />}
      <ConfirmDialog open={!!picked} onClose={() => setPicked(null)} title={`«${picked?.name}» ni tanlash`} confirmLabel="Tanlash" busy={choose.isPending}
        text={<span className="grid gap-2">
          <span>Konstruksiyalar shu tizimga o'tadi va qayta kesiladi; hisob-kitob bo'lsa, qayta to'ldiriladi. Hozirgi holat variant bo'lib qoladi — istalgan payt qaytarsa bo'ladi.</span>
          {picked?.notes.map((n, i) => <span key={i} className="text-warn">{n}</span>)}
        </span>}
        onConfirm={() => choose.mutate(picked!.id!, {
          onSuccess: (r) => {
            setPicked(null);
            notifyOk("Variant tanlandi");
            setAfter([...r.chosen_notes, ...(r.other_calcs.length
              ? [`Eski hisob-kitobda qo'lda yozilgan qatorlar qoldi va summaga kiradi: ${r.other_calcs.join(", ")}`] : [])]);
          },
          onError: notifyError,
        })} />
      <Dialog open={after.length > 0} onClose={() => setAfter([])} title="Variant tanlandi — tekshiring"
        footer={<Button onClick={() => setAfter([])}>Tushunarli</Button>}>
        <ul className="grid gap-1.5 text-sm">
          {after.map((t, i) => (
            <li key={i} className="flex gap-2"><CircleAlert className="mt-0.5 size-4 shrink-0 text-warn" strokeWidth={1.75} /><span className="min-w-0 break-words">{t}</span></li>
          ))}
        </ul>
      </Dialog>
    </div>
  );
}

/** What makes the sum uncertain: replaced glass or sill, unmapped lines, widths nobody confirmed. */
function Remarks({ v }: { v: VariantColumn }) {
  const rows = [
    ...v.notes,
    ...(v.unmapped.length ? [`Narxga kirmagan: ${v.unmapped.map((u) => u.label).join(", ")}`] : []),
    ...(v.needs_check.length ? [`Sex tasdiqlamagan: ${v.needs_check.join(", ")}`] : []),
  ];
  if (!rows.length) return null;
  return (
    <ul className="grid grid-cols-1 gap-0.5 text-xs text-warn">
      {rows.map((r, i) => (
        <li key={i} className="flex gap-1.5"><CircleAlert className="mt-0.5 size-3.5 shrink-0" strokeWidth={1.75} /><span className="min-w-0 break-words">{r}</span></li>
      ))}
    </ul>
  );
}

function LinesDialog({ v, onClose }: { v: VariantColumn; onClose: () => void }) {
  const currencies = Object.keys(v.totals);
  return (
    <Dialog open onClose={onClose} title={`${v.name} — tarkibi`} width="max-w-2xl" footer={<Button variant="ghost" onClick={onClose}>Yopish</Button>}>
      <div className="overflow-x-auto rounded-xl border border-line">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-line text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-3 py-2 font-medium">Nomi</th><th className="px-3 py-2 text-right font-medium">Soni</th>
              <th className="px-3 py-2 text-right font-medium">Narx</th><th className="px-3 py-2 text-right font-medium">Summa</th>
            </tr>
          </thead>
          <tbody>
            {v.lines.map((l) => (
              <tr key={l.item_id} className="border-b border-line last:border-0">
                <td className="px-3 py-1.5">{l.name}<span className="block text-xs text-faint">{l.from.join(", ")}</span></td>
                <td className="whitespace-nowrap px-3 text-right tabular">{Number(l.qty).toLocaleString("ru-RU")} {l.unit}</td>
                <td className="px-3 text-right tabular">{fmtMoney(l.price)}</td>
                <td className="px-3 text-right font-medium tabular">{fmtMoney(l.sum)}</td>
              </tr>
            ))}
            {Object.entries(v.typed).map(([cur, s]) => (
              <tr key={cur}><td className="px-3 py-1.5" colSpan={3}>Hisob-kitobda qo'lda yozilgan</td><td className="px-3 text-right font-medium tabular">{fmtMoney(s)}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-right text-sm text-muted">{v.area_m2 && `${fmtArea(v.area_m2)} · `}Jami: <b className="text-ink tabular">{currencies.length ? sums(v) : "—"}</b></p>
    </Dialog>
  );
}

function VariantDialog({ projectId, c, variant, onClose }: { projectId: number; c: Comparison; variant: VariantColumn | null; onClose: () => void }) {
  const { save } = useVariantActions(projectId);
  const list = systemsApi.useList({ is_active: true, size: 100, sort: "name" });
  const systems = list.data?.items ?? [];
  const own = c.current.items;
  const [name, setName] = useState(variant?.name ?? "");
  const [pick, setPick] = useState<Record<number, number>>(() =>
    Object.fromEntries((variant ?? c.current).items.map((i) => [i.construction_id, i.system_id])));
  const changed = own.some((i) => pick[i.construction_id] !== i.system_id);
  const used = new Set(Object.values(pick));
  const submit = () => save.mutate(
    { id: variant?.id ?? undefined, name, lines: own.map((i) => ({ construction_id: i.construction_id, system_id: pick[i.construction_id] ?? i.system_id })) },
    { onSuccess: () => { notifyOk(variant ? "Saqlandi" : "Variant qo'shildi"); onClose(); } });

  // the dialog sits inside the Loyiha's form: Enter must not submit that one
  const options = (current: { system_id: number; system: string }) => (
    <>
      {!systems.some((s) => s.id === current.system_id) && <option value={current.system_id}>{current.system}</option>}
      {systems.map((s) => <option key={s.id} value={s.id}>{s.name}{s.needs_check ? " · tasdiqlanmagan" : ""}</option>)}
    </>
  );
  return (
    <Dialog open onClose={onClose} title={variant ? "Variantni o'zgartirish" : "Yangi variant"} width="max-w-lg"
      footer={<>
        <Button variant="ghost" onClick={onClose}>Bekor qilish</Button>
        <Button disabled={!changed} busy={save.isPending} onClick={submit}>{variant ? "Saqlash" : "Hisoblash"}</Button>
      </>}>
      {list.data && systems.length < 2 && (
        <p className="rounded-lg bg-warn-soft px-3 py-2 text-sm text-warn">
          Faol profil tizimi bitta. Boshqasini Sozlamalar → Profil tizimlari sahifasida qo'shing: «Boshqa narx ro'yxatiga nusxa».
        </p>
      )}
      <Field label="Hamma konstruksiya uchun tizim">
        <Select value={used.size === 1 ? [...used][0] : ""} onChange={(e) => {
          const sid = Number(e.target.value);
          if (sid) setPick(Object.fromEntries(own.map((i) => [i.construction_id, sid])));
        }}>
          <option value="">{used.size > 1 ? "Har xil" : "—"}</option>
          {options(own[0] ?? { system_id: 0, system: "—" })}
        </Select>
      </Field>
      {own.length > 1 && (
        <div className="grid gap-1.5">
          <p className="text-sm font-medium">Yoki har biriga alohida</p>
          {own.map((i) => (
            <div key={i.construction_id} className="flex items-center gap-3">
              <span className="min-w-0 flex-1 truncate text-sm">{i.name || i.code}{i.count > 1 && <span className="text-muted"> × {i.count}</span>}</span>
              <Select aria-label={`${i.code} tizimi`} className="w-60" value={pick[i.construction_id] ?? i.system_id}
                onChange={(e) => setPick({ ...pick, [i.construction_id]: Number(e.target.value) })}>
                {options(i)}
              </Select>
            </div>
          ))}
        </div>
      )}
      <Field label="Nomi" hint="Mijozga shu nom ko'rinadi; bo'sh qolsa — tizimlar nomi">
        <Input value={name} maxLength={150} placeholder="Masalan: Arzon variant" onChange={(e) => setName(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); if (changed && !save.isPending) submit(); } }} />
      </Field>
      <ErrorNote error={save.isError ? apiError(save.error).message : null} />
    </Dialog>
  );
}
