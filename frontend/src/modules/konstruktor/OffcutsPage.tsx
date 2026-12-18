// Ombor → Profil qoldiqlari (add-profile-offcuts): pieces kept from the Raskroy, and where each went.
import { Plus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { useCan } from "@/auth/AuthProvider";
import { DataTable, Toolbar, type Column } from "@/components/DataTable";
import { PageHeader } from "@/components/PageHeader";
import { SearchInput } from "@/components/SearchInput";
import { Button, ConfirmDialog, Dialog, Field, Input, Pill, Segmented, Select, Textarea, type Tone } from "@/components/ui";
import { useListParams } from "@/hooks/useListParams";
import { apiError } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { notifyError, notifyOk } from "@/lib/notify";

import { OFFCUT_STATUS, offcutsApi, useOffcutProfiles, useOffcutWriteOff, type Offcut, type OffcutStatus } from "./api";

const TONE: Record<OffcutStatus, Tone> = { free: "ok", reserved: "warn", used: "neutral", written_off: "neutral" };

const columns: Column<Offcut>[] = [
  { key: "code", title: "Kod", sort: "code", className: "whitespace-nowrap font-mono text-xs", render: (r) => r.code },
  { key: "name", title: "Nomi", sort: "name", render: (r) => (
    <div><div className="font-medium">{r.name}</div>{r.name !== r.item_name && <div className="text-xs text-muted">{r.item_name}</div>}</div>) },
  { key: "length", title: "Uzunligi", sort: "length_mm", align: "right", className: "whitespace-nowrap tabular font-medium",
    render: (r) => `${Number(r.length_mm)} mm` },
  { key: "status", title: "Holat", render: (r) => <Pill tone={TONE[r.status]}>{OFFCUT_STATUS[r.status]}</Pill> },
  { key: "from", title: "Qayerdan", className: "whitespace-nowrap text-sm", render: (r) => r.source_project
    ? <Link to={`/projects/${r.source_project.id}/cut-plan`} onClick={(e) => e.stopPropagation()} className="hover:underline">{r.source_project.code}</Link>
    : <span className="text-muted">qo'lda</span> },
  { key: "to", title: "Qayerga", className: "whitespace-nowrap text-sm", render: (r) => r.reserved_for && r.status !== "free"
    ? <Link to={`/projects/${r.reserved_for.id}/cut-plan`} onClick={(e) => e.stopPropagation()} className="hover:underline">{r.reserved_for.code}</Link>
    : <span className="text-muted">—</span> },
  { key: "date", title: "Sana", sort: "created_at", className: "whitespace-nowrap text-xs text-muted", render: (r) => fmtDate(r.created_at) },
];

export function OffcutsPage() {
  const can = useCan("offcuts");
  const { params, update, query } = useListParams({ sort: "item__name" });
  const status = (params.filters.status as string) || "free";
  const list = offcutsApi.useList({ ...query, status: status === "all" ? undefined : status });
  const [edit, setEdit] = useState<Offcut | "new" | null>(null);

  return (
    <>
      <PageHeader title="Profil qoldiqlari"
        lede="Raskroydan omborga olingan bo'laklar. Yangi loyihaning raskroyida mos uzunlari taklif qilinadi; qisqasi taklif qilinmaydi."
        action={can.create && <Button onClick={() => setEdit("new")}><Plus className="size-4" strokeWidth={1.75} /> Qoldiq</Button>} />
      <Toolbar>
        <SearchInput value={params.q} onChange={(q) => update({ q })} placeholder="Kod, nomi, profil, loyiha…" />
        <Segmented value={status} onChange={(s) => update({ filters: { status: s } })}
          options={[{ value: "free", label: "Bo'sh" }, { value: "reserved", label: "Band" }, { value: "used", label: "Ishlatilgan" },
            { value: "written_off", label: "Chiqarilgan" }, { value: "all", label: "Barchasi" }]} />
      </Toolbar>
      <DataTable columns={columns} data={list.data} loading={list.isFetching} params={params} onParams={update}
        onRowClick={(r) => setEdit(r)} empty="Qoldiq yo'q. Profil tizimida «Qoldiqlar» yoqilsa, raskroyda omborga olish so'raladi." />
      {edit && <OffcutDialog row={edit === "new" ? null : edit} onClose={() => setEdit(null)} />}
    </>
  );
}

function OffcutDialog({ row, onClose }: { row: Offcut | null; onClose: () => void }) {
  const can = useCan("offcuts");
  const editable = row ? can.update && row.status === "free" : can.create;
  const profiles = useOffcutProfiles(!row);
  const save = offcutsApi.useSave();
  const remove = offcutsApi.useRemove();
  const writeOff = useOffcutWriteOff();
  const [itemId, setItemId] = useState<number | null>(row?.item_id ?? null);
  const [name, setName] = useState(row?.name ?? "");
  const [length, setLength] = useState(row ? String(Number(row.length_mm)) : "");
  const [notes, setNotes] = useState(row?.notes ?? "");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [ask, setAsk] = useState<"delete" | "write_off" | null>(null);
  const nameOnly = !!row && can.update && row.status !== "free" && row.status !== "written_off";

  const submit = () => {
    const mm = Number(length.replace(",", "."));
    if (!itemId) return setErrors({ item: "Profilni tanlang" });
    if (!(mm >= 1)) return setErrors({ length_mm: "Uzunligini yozing" });
    const data = row ? { name, notes, ...(row.status === "free" ? { length_mm: String(mm) } : {}) } : { item_id: itemId, name, length_mm: String(mm), notes };
    save.mutate({ id: row?.id, data }, {
      onSuccess: (o) => { notifyOk(row ? "Saqlandi" : `${o.code} qo'shildi`); onClose(); },
      onError: (e) => { const x = apiError(e); if (x.field) setErrors({ [x.field.replace(/_id$/, "")]: x.message }); else notifyError(e); },
    });
  };
  const done = (msg: string) => ({ onSuccess: () => { notifyOk(msg); setAsk(null); onClose(); }, onError: (e: unknown) => { setAsk(null); notifyError(e); } });

  return (
    <Dialog open onClose={onClose} title={row ? `${row.code} · ${OFFCUT_STATUS[row.status]}` : "Yangi qoldiq"}
      footer={<>
        {row?.status === "free" && can.update && <Button variant="quiet" className="mr-auto" onClick={() => setAsk("write_off")}>Hisobdan chiqarish</Button>}
        {row?.status === "free" && can.delete && <Button variant="quiet" className="text-bad" onClick={() => setAsk("delete")}>O'chirish</Button>}
        <Button variant="ghost" onClick={onClose}>{editable || nameOnly ? "Bekor qilish" : "Yopish"}</Button>
        {(editable || nameOnly) && <Button busy={save.isPending} onClick={submit}>Saqlash</Button>}
      </>}>
      <Field label="Profil" required error={errors.item}>
        {row ? <Input value={row.item_name} disabled /> : (
          <Select value={itemId ?? ""} error={errors.item} onChange={(e) => setItemId(Number(e.target.value) || null)}>
            <option value="">—</option>
            {(profiles.data ?? []).map((p) => <option key={p.id} value={p.id}>{p.name} — {p.systems.join(", ")}</option>)}
          </Select>
        )}
      </Field>
      <Field label="Uzunligi, mm" required error={errors.length_mm}>
        <Input inputMode="decimal" className="tabular" value={length} disabled={!editable} error={errors.length_mm} onChange={(e) => setLength(e.target.value)} />
      </Field>
      <Field label="Nomi" hint="Bo'sh bo'lsa — profil nomi" error={errors.name}>
        <Input value={name} disabled={!(editable || nameOnly)} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field label="Izoh"><Textarea rows={2} value={notes} disabled={!(editable || nameOnly)} onChange={(e) => setNotes(e.target.value)} /></Field>
      {row && (
        <p className="text-xs text-muted">
          {row.source_project ? `${row.source_project.code} raskroyidan` : "Qo'lda qo'shilgan"}, {fmtDate(row.created_at)}
          {row.reserved_for && row.status !== "free" && ` · ${row.reserved_for.code} uchun`}
          {row.written_off_at && ` · hisobdan chiqarilgan ${fmtDate(row.written_off_at)}`}
        </p>
      )}
      <ConfirmDialog open={ask === "write_off"} onClose={() => setAsk(null)} title="Hisobdan chiqarish" confirmLabel="Chiqarish" busy={writeOff.isPending}
        text="Bo'lak yaroqsiz yoki yo'q: boshqa taklif qilinmaydi. Ro'yxatda «Chiqarilgan» bo'lib qoladi."
        onConfirm={() => row && writeOff.mutate(row.id, done("Hisobdan chiqarildi"))} />
      <ConfirmDialog open={ask === "delete"} onClose={() => setAsk(null)} title="Qoldiqni o'chirish" danger confirmLabel="O'chirish" busy={remove.isPending}
        text="Xato kiritilgan bo'lsa o'chiring. Bor bo'lakni chiqarish uchun «Hisobdan chiqarish»."
        onConfirm={() => row && remove.mutate(row.id, done("O'chirildi"))} />
    </Dialog>
  );
}
