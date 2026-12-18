// Raskroy → profile offcuts (add-profile-offcuts): keep this Loyiha's leftovers in stock, use stored ones here.
import { PackagePlus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { useCan } from "@/auth/AuthProvider";
import { Button, Checkbox, Input, Pill } from "@/components/ui";
import { notifyError, notifyOk } from "@/lib/notify";

import { useKeepOffcuts, useReserveOffcut, type KeepGroup, type OffcutsBlock } from "./api";

const key = (g: KeepGroup) => `${g.item}:${g.length_mm}`;

export function OffcutsPanel({ projectId, block }: { projectId: number; block: OffcutsBlock }) {
  const can = useCan("offcuts");
  if (!can.view) return null;
  const stock = [...block.reserved, ...block.offered];
  return (
    <>
      {stock.length > 0 && <UseBlock projectId={projectId} block={block} canUse={can.update} />}
      {block.keepable.length > 0 && (block.keep_open
        ? <KeepBlock projectId={projectId} block={block} canKeep={can.create} />
        : <p className="text-xs text-muted print:hidden">
            Qoldiqlar: {block.keepable.map((g) => `${g.item_name} ${g.length_mm} mm × ${g.count}`).join(", ")} — Loyiha «Ishlab chiqarishda» bo'lgach omborga olish so'raladi.
          </p>)}
    </>
  );
}

type Choice = { on: boolean; qty: string; name: string };

function KeepBlock({ projectId, block, canKeep }: { projectId: number; block: OffcutsBlock; canKeep: boolean }) {
  const keep = useKeepOffcuts(projectId);
  const [picks, setPicks] = useState<Record<string, Choice>>({});
  const open = canKeep;
  const pick = (g: KeepGroup): Choice => picks[key(g)] ?? { on: false, qty: String(g.left), name: "" };
  const set = (g: KeepGroup, patch: Partial<Choice>) => setPicks((p) => ({ ...p, [key(g)]: { ...pick(g), ...patch } }));
  const chosen = block.keepable.filter((g) => g.left > 0 && pick(g).on);
  const bad = chosen.some((g) => { const n = Number(pick(g).qty); return !Number.isInteger(n) || n < 1 || n > g.left; });

  const submit = () => keep.mutate(
    chosen.map((g) => ({ item: g.item, length_mm: g.length_mm, qty: Number(pick(g).qty), name: pick(g).name.trim() })),
    {
      onSuccess: (rows) => { notifyOk(`Omborga ${rows.length} ta qoldiq olindi`); setPicks({}); },
      onError: notifyError,
    });

  return (
    <div className="grid gap-2 break-inside-avoid print:hidden">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-line pb-2">
        <p className="t-label">Qoldiqlar — omborga olinsinmi?</p>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-muted">
              <th className="w-8 py-1" />
              <th className="py-1 font-medium">Profil</th>
              <th className="py-1 text-right font-medium">Uzunligi</th>
              <th className="py-1 text-right font-medium">Soni</th>
              <th className="w-24 px-2 py-1 font-medium">Olinadi</th>
              <th className="py-1 font-medium">Nomi</th>
            </tr>
          </thead>
          <tbody>
            {block.keepable.map((g) => {
              const p = pick(g);
              const done = g.left === 0;
              return (
                <tr key={key(g)} className={`border-t border-line ${done ? "text-muted" : ""}`}>
                  <td className="py-1.5"><Checkbox label="Tanlash" checked={p.on && !done} onChange={open && !done ? (x) => set(g, { on: x }) : undefined} /></td>
                  <td className="py-1.5">{g.item_name}</td>
                  <td className="py-1.5 text-right tabular">{g.length_mm} mm</td>
                  <td className="py-1.5 text-right tabular">× {g.count}{g.kept > 0 && <span className="ml-1 text-xs text-muted">(olingan {g.kept})</span>}</td>
                  <td className="px-2 py-1.5">
                    {!done && p.on && open && (
                      <Input inputMode="numeric" className="h-8 text-right tabular" value={p.qty} aria-label="Nechta"
                        error={Number(p.qty) > g.left || Number(p.qty) < 1 ? `1…${g.left}` : undefined}
                        onChange={(e) => set(g, { qty: e.target.value })} />
                    )}
                  </td>
                  <td className="py-1.5">
                    {!done && p.on && open
                      ? <Input className="h-8" value={p.name} placeholder={g.item_name} aria-label="Nomi" onChange={(e) => set(g, { name: e.target.value })} />
                      : done ? <Pill tone="ok">Olingan</Pill> : null}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {open && (
        <div className="flex flex-wrap items-center gap-3">
          <Button disabled={!chosen.length || bad} busy={keep.isPending} onClick={submit}>
            <PackagePlus className="size-4" strokeWidth={1.75} /> Omborga olish
          </Button>
          <span className="text-xs text-muted">Tanlanmaganlari tashlanadi. Nomi bo'sh bo'lsa — profil nomi.</span>
        </div>
      )}
    </div>
  );
}

function UseBlock({ projectId, block, canUse }: { projectId: number; block: OffcutsBlock; canUse: boolean }) {
  const reserve = useReserveOffcut(projectId);
  const open = block.reserve_open && canUse;
  const rows = [...block.reserved.map((o) => ({ ...o, on: true, saves: null as number | null })),
    ...block.offered.map((o) => ({ ...o, on: false, in_plan: true }))];
  const toggle = (id: number, on: boolean) => reserve.mutate({ id, release: !on }, {
    onSuccess: () => notifyOk(on ? "Qoldiq band qilindi — raskroy qayta hisoblandi" : "Qoldiq bo'shatildi"),
    onError: notifyError,
  });

  return (
    <div className="grid gap-2 break-inside-avoid print:hidden">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-line pb-2">
        <p className="t-label">Ombordagi mos qoldiqlar</p>
        <Link to="/inventory/offcuts" className="text-xs text-muted hover:underline">Barcha qoldiqlar</Link>
      </div>
      <p className="text-xs text-muted">Faqat shu loyiha detallaridan uzunlari. Belgilangani avval kesiladi — yangi xlist kamroq ketadi.</p>
      <div className="grid gap-1">
        {rows.map((o) => (
          <div key={o.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-line py-1.5 text-sm">
            <Checkbox label="Ishlatish" checked={o.on} onChange={open && !reserve.isPending ? (x) => toggle(o.id, x) : undefined} />
            <span className="font-medium tabular">{o.code}</span>
            <span className="min-w-0 flex-1 truncate">{o.name}{o.name !== o.item_name && <span className="text-muted"> · {o.item_name}</span>}</span>
            <span className="tabular">{o.length_mm} mm</span>
            {o.source && <span className="text-xs text-muted">{o.source} dan</span>}
            {o.on && (o.in_plan ? <Pill tone="ok">Ishlatiladi</Pill> : <Pill tone="warn">Ishlatilmayapti — bo'shating</Pill>)}
            {!o.on && o.saves !== null && (o.saves > 0
              ? <Pill tone="ok">−{o.saves} xlist</Pill>
              : <span className="text-xs text-muted" title="Detal sig'adi, lekin yangi xlist soni o'zgarmaydi">xlist kamaymaydi</span>)}
          </div>
        ))}
      </div>
    </div>
  );
}
