// "Taklif": the variants side by side on paper for the client (add-quote-sheet-lines C1). Only what can be made and
// priced is printed; our own remarks (unconfirmed widths, replaced glass) stay on the screen, above the sheet.
import { Phone } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router-dom";

import { fmtMoney } from "@/lib/format";
import { useCompany } from "@/modules/company/api";
import { projectsApi } from "@/modules/projects/api";
import { PrintFrame, RomboMark } from "@/modules/projects/print/PrintFrame";

import { useVariants, type VariantColumn } from "./api";

export function OfferPrint() {
  const { id } = useParams();
  const projectId = Number(id);
  const p = projectsApi.useDetail(projectId).data;
  const c = useVariants(projectId).data;
  const company = useCompany().data;
  const [perM2, setPerM2] = useState(true);
  const [picked, setPicked] = useState<Record<string, boolean>>({});
  if (!p || !c) return null;

  const all = [c.current, ...c.variants];
  const ok = all.filter((v) => v.total !== null);
  // a sum that leaves something out never goes to the client by itself
  const shown = (v: VariantColumn) => picked[String(v.id)] ?? v.unmapped.length === 0;
  const cols = ok.filter(shown);
  const service = Number(p.service_amount) || 0;
  const title = (v: VariantColumn) => (v.id === null ? v.systems.join(" + ") : v.name);
  const money = (v: string | number) => fmtMoney(v, c.currency);
  const remarks = cols.flatMap((v) => [
    ...v.notes, ...(v.needs_check.length ? [`sex tasdiqlamagan: ${v.needs_check.join(", ")}`] : []),
    ...(v.unmapped.length ? [`narxga kirmagan: ${v.unmapped.map((u) => u.label).join(", ")}`] : []),
  ].map((t) => `${title(v)} — ${t}`));

  return (
    <PrintFrame title={`Taklif · ${p.code}`}>
      <div className="mb-4 grid gap-2 rounded-lg border border-[#ddd] bg-[#fafafa] p-3 font-sans text-xs text-[#444] print:hidden">
        <div className="flex flex-wrap gap-x-4 gap-y-1">
          {ok.map((v) => (
            <label key={v.id ?? "current"} className="flex items-center gap-1.5">
              <input type="checkbox" checked={shown(v)} onChange={(e) => setPicked({ ...picked, [String(v.id)]: e.target.checked })} /> {title(v)}
              {v.unmapped.length > 0 && <span className="text-[#a33]">(narxi to'liq emas)</span>}
            </label>
          ))}
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={perM2} onChange={(e) => setPerM2(e.target.checked)} /> 1 m² narxi</label>
        </div>
        {all.length > ok.length && <p className="text-[#a33]">Qog'ozga chiqmaydi (narxi hisoblanmagan): {all.filter((v) => v.total === null).map(title).join(", ")}</p>}
        {remarks.length > 0 && <p className="text-[#8a5a00]">Berishdan oldin tekshiring: {remarks.join("; ")}</p>}
      </div>

      <div className="font-sans text-[12px] text-[#111]">
        <div className="flex items-start justify-between gap-4 border-b-2 border-[#111] pb-2">
          <RomboMark size={28} />
          <div className="text-right">
            <div className="text-[20px] font-bold leading-tight">Narx taklifi</div>
            <div className="text-[13px]"><b>{p.code}</b> · {p.name}</div>
            <div className="text-[#555]">Buyurtmachi: {p.client.name} · {new Date().toLocaleDateString("ru-RU")}</div>
          </div>
        </div>

        {cols.length === 0 ? <p className="mt-6">Chop etish uchun variant yo'q.</p> : (
          <table className="grid-table mt-4">
            <thead>
              <tr className="bg-[#f2f2f2] align-top font-bold">
                <td>Konstruksiya</td><td className="w-12 text-center">Soni</td>
                {cols.map((v) => <td key={v.id ?? "current"} className="text-center">{title(v)}</td>)}
              </tr>
            </thead>
            <tbody>
              {cols[0].items.map((it, i) => (
                <tr key={it.construction_id}>
                  <td className="font-semibold">{it.name || it.code}</td>
                  <td className="text-center tabular-nums">{it.count}</td>
                  {cols.map((v) => <td key={v.id ?? "current"} className="text-center">{v.items[i]?.system}</td>)}
                </tr>
              ))}
              <tr>
                <td colSpan={2}>Maydoni, m²</td>
                {cols.map((v) => <td key={v.id ?? "current"} className="text-center tabular-nums">{Number(v.area_m2).toLocaleString("ru-RU")}</td>)}
              </tr>
              {perM2 && (
                <tr>
                  <td colSpan={2}>1 m² narxi</td>
                  {cols.map((v) => <td key={v.id ?? "current"} className="text-center tabular-nums">{v.per_m2 ? money(v.per_m2) : "—"}</td>)}
                </tr>
              )}
              {service > 0 && (
                <>
                  <tr><td colSpan={2}>Konstruksiyalar</td>{cols.map((v) => <td key={v.id ?? "current"} className="text-center tabular-nums">{money(v.total!)}</td>)}</tr>
                  <tr><td colSpan={2}>Xizmat haqi</td>{cols.map((v) => <td key={v.id ?? "current"} className="text-center tabular-nums">{money(service)}</td>)}</tr>
                </>
              )}
              <tr className="text-[14px] font-bold">
                <td colSpan={2}>Jami</td>
                {cols.map((v) => <td key={v.id ?? "current"} className="text-center tabular-nums">{money(Number(v.total) + service)}</td>)}
              </tr>
            </tbody>
          </table>
        )}
        <p className="mt-3 italic">Narxlar taklif berilgan kunda amal qiladi.</p>
        <div className="mt-6 flex justify-between gap-6">
          <span>{p.manager && <>Menejer: <b>{p.manager.name}</b></>}</span>
          {company?.phone && <span className="whitespace-nowrap"><Phone className="mr-1 inline size-3.5" />{company.phone}</span>}
        </div>
      </div>
    </PrintFrame>
  );
}
