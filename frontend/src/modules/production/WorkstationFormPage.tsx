// One Bosqich (Uchastka) of the line (add-shop-floor-stages D4): name, order, active, the start rule (D1), the
// instructions and files the worker opens as "Ko'rsatma", and the Sifat nazorati checklist (D3) copied into every
// naryad's bosqich when it opens. Saved with `shop_floor` create; files upload at once.
import { ArrowDown, ArrowUp, FileText, Image, Paperclip, Plus, Trash2, X } from "lucide-react";
import { useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { useCan } from "@/auth/AuthProvider";
import { ActionBar, DeleteButton, FieldGrid, RecordNav, RecordPage, Row, SaveButtons, Sheet, SheetTitle } from "@/components/Record";
import { ActivePill } from "@/components/Status";
import { Checkbox, IconButton, Input, Pill, Select, Textarea, Toggle } from "@/components/ui";
import { applyServerErrors, useServerForm } from "@/hooks/useServerForm";
import { download } from "@/lib/download";
import { notifyError, notifyOk } from "@/lib/notify";
import { FileViewer } from "@/modules/projects/FileViewer";
import { mimeOf, type FileRef } from "@/modules/projects/api";

import {
  fileUrl, limitsText, START_RULES, stationFilePath, startRuleLabel, useStationDocs, useWorkstation, useWorkstationActions,
  type CheckKind, type StartRule, type Workstation,
} from "./api";
import { RULE_TONE } from "./WorkstationsListPage";

type CheckRow = { id?: number; title: string; kind: CheckKind; unit: string; min_value: string; max_value: string; required: boolean };
type Values = {
  name: string; sort_order: string; is_active: boolean; start_rule: StartRule; instructions: string; checks: CheckRow[];
};

const EMPTY: Values = { name: "", sort_order: "", is_active: true, start_rule: "after_previous", instructions: "", checks: [] };
const NEW_ROW: CheckRow = { title: "", kind: "check", unit: "", min_value: "", max_value: "", required: true };

const dec = (s: string) => (s.trim() === "" ? null : s.trim().replace(",", "."));
const shown = (s: string | null) => (s === null ? "" : String(Number(s)));

export function WorkstationFormPage() {
  const { id } = useParams();
  const isNew = id === "new";
  const navigate = useNavigate();
  const can = useCan("shop_floor");
  const detail = useWorkstation(isNew ? undefined : id);
  const { save, remove } = useWorkstationActions();
  const ws = detail.data;
  const editable = can.create;

  const form = useServerForm<Values, Workstation>({
    initial: EMPTY,
    record: ws,
    toForm: (r) => ({
      name: r.name, sort_order: String(r.sort_order), is_active: r.is_active, start_rule: r.start_rule, instructions: r.instructions,
      checks: r.checks.map((c) => ({
        id: c.id, title: c.title, kind: c.kind, unit: c.unit, min_value: shown(c.min_value), max_value: shown(c.max_value), required: c.required,
      })),
    }),
    validate: {
      name: (v) => (v.trim().length >= 2 ? null : "Kamida 2 ta belgi"),
      sort_order: (v) => (v === "" || /^\d+$/.test(v) ? null : "Butun son"),
      checks: (rows) => {
        if (rows.some((r) => !r.title.trim())) return "Har qatorda tekshiruv nomini yozing";
        const bad = rows.find((r) => r.kind === "measure" && [r.min_value, r.max_value].some((x) => x.trim() !== "" && !Number.isFinite(Number(dec(x)))));
        if (bad) return `«${bad.title}»: chegara raqam bo'lsin`;
        const flip = rows.find((r) => r.kind === "measure" && dec(r.min_value) !== null && dec(r.max_value) !== null && Number(dec(r.min_value)) > Number(dec(r.max_value)));
        return flip ? `«${flip.title}»: kamida ko'pi bilandan katta` : null;
      },
    },
  });
  const v = form.values;
  const setRow = (i: number, patch: Partial<CheckRow>) => form.set("checks", v.checks.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  const moveRow = (i: number, d: -1 | 1) => {
    const rows = [...v.checks];
    [rows[i], rows[i + d]] = [rows[i + d], rows[i]];
    form.set("checks", rows);
  };

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.check()) return;
    const data = {
      name: v.name.trim(), is_active: v.is_active, start_rule: v.start_rule, instructions: v.instructions,
      ...(v.sort_order !== "" ? { sort_order: Number(v.sort_order) } : {}),
      checks: v.checks.map((r) => ({
        ...(r.id ? { id: r.id } : {}), title: r.title.trim(), kind: r.kind, required: r.required,
        unit: r.kind === "measure" ? r.unit.trim() : "",
        min_value: r.kind === "measure" ? dec(r.min_value) : null, max_value: r.kind === "measure" ? dec(r.max_value) : null,
      })),
    };
    save.mutate({ id: ws?.id, data }, {
      onSuccess: (saved) => { notifyOk("Saqlandi"); form.commit(); if (isNew) navigate(`/settings/workstations/${saved.id}`, { replace: true }); },
      onError: (err) => applyServerErrors(form, err),
    });
  };

  if (!isNew && !ws) return null;

  return (
    <form onSubmit={submit}>
      <RecordPage chatter={ws ? { model: "production.workstation", id: ws.id } : null}>
        <RecordNav listTo="/settings/workstations" listLabel="Bosqichlar" crumb={ws?.name ?? "Yangi"} navKey="workstations" id={ws?.id} />
        <ActionBar right={ws && <div className="flex gap-2"><Pill tone={RULE_TONE[ws.start_rule]}>{startRuleLabel(ws.start_rule)}</Pill><ActivePill active={ws.is_active} /></div>}>
          {editable && <SaveButtons dirty={form.dirty} saving={save.isPending} isNew={isNew} onReset={form.reset} />}
          {ws && can.delete && !form.dirty && (
            <DeleteButton busy={remove.isPending} text="Bosqich arxivga o'tadi. Ochiq naryadlarda bo'lsa, o'chirib bo'lmaydi — nofaol qiling."
              onConfirm={() => remove.mutate(ws.id, { onSuccess: () => navigate("/settings/workstations"), onError: notifyError })} />
          )}
        </ActionBar>
        <Sheet>
          <SheetTitle eyebrow="Bosqich (uchastka)" title={isNew ? "Yangi bosqich" : ws!.name} />
          <fieldset disabled={!editable} className="grid gap-6">
            <FieldGrid>
              <Row label="Nomi" required error={form.errors.name}><Input placeholder="Laminatsiya" {...form.text("name")} /></Row>
              <Row label="Tartib" error={form.errors.sort_order}>
                <Input inputMode="numeric" className="tabular" placeholder={isNew ? "oxiriga" : ""} {...form.text("sort_order")} />
              </Row>
              <Row label="Holat">
                <div className="pt-2"><Toggle label={v.is_active ? "Faol — yangi naryadlarga kiradi" : "Nofaol — yangi naryadlarga kirmaydi"} checked={v.is_active} onChange={(x) => form.set("is_active", x)} /></div>
              </Row>
            </FieldGrid>

            <div className="grid gap-3">
              <p className="t-label border-b border-line pb-2">Qachon boshlanadi</p>
              <div role="radiogroup" aria-label="Qachon boshlanadi" className="grid gap-2 md:grid-cols-3">
                {START_RULES.map((r) => (
                  <button key={r.value} type="button" role="radio" aria-checked={v.start_rule === r.value} onClick={() => form.set("start_rule", r.value)}
                    className={`press grid content-start gap-1 rounded-xl border p-3 text-left ${
                      v.start_rule === r.value ? "border-accent bg-accent-soft ring-2 ring-accent/15" : "border-line bg-surface hover:border-line-strong"}`}>
                    <span className="flex items-center gap-2 font-medium">
                      <span className={`size-3.5 rounded-full border-2 ${v.start_rule === r.value ? "border-accent bg-accent" : "border-line-strong"}`} />
                      {r.label}
                    </span>
                    <span className="text-xs text-muted">{r.about}</span>
                  </button>
                ))}
              </div>
              <p className="text-xs text-muted">Darhol amal qiladi, ochiq naryadlarga ham. Oldingi bosqich — naryaddagi shu bosqichdan oldingi faol bosqich.</p>
            </div>

            <div className="grid gap-2">
              <p className="t-label border-b border-line pb-2">Sifat nazorati</p>
              <p className="text-xs text-muted">
                Naryad ochilganda har bir naryadning shu bosqichiga nusxa olinadi. Ishchi «Ha / yo'q»ni belgilaydi yoki o'lchovni yozadi; chegaradan
                chiqsa — qizil va sababi so'raladi. Majburiy tekshiruv to'ldirilmaguncha «Tugatish» bo'lmaydi. Yangi qator hali boshlanmagan naryadlarga ham qo'shiladi.
              </p>
              <div className="overflow-x-auto rounded-xl border border-line">
                <table className="w-full min-w-[720px] text-sm">
                  <thead>
                    <tr className="border-b border-line text-left text-xs uppercase tracking-wider text-muted">
                      <th className="px-3 py-2.5 font-medium">Tekshiruv</th>
                      <th className="w-36 px-3 py-2.5 font-medium">Turi</th>
                      <th className="w-24 px-3 py-2.5 font-medium">Birlik</th>
                      <th className="w-24 px-3 py-2.5 font-medium">Kamida</th>
                      <th className="w-24 px-3 py-2.5 font-medium">Ko'pi bilan</th>
                      <th className="w-24 px-3 py-2.5 text-center font-medium">Majburiy</th>
                      {editable && <th className="w-28" />}
                    </tr>
                  </thead>
                  <tbody>
                    {v.checks.length === 0 && (
                      <tr><td colSpan={7} className="px-3 py-4 text-center text-muted">Tekshiruv yo'q — bosqich tekshiruvsiz tugaydi.</td></tr>
                    )}
                    {v.checks.map((r, i) => {
                      const m = r.kind === "measure";
                      return (
                        <tr key={r.id ?? `new-${i}`} className="border-b border-line last:border-0">
                          <td className="min-w-52 px-2 py-1.5">
                            <Input aria-label="Tekshiruv nomi" placeholder="Diagonal farqi" value={r.title} onChange={(e) => setRow(i, { title: e.target.value })} />
                          </td>
                          <td className="px-2 py-1.5">
                            <Select aria-label="Turi" value={r.kind} onChange={(e) => setRow(i, { kind: e.target.value as CheckKind })}>
                              <option value="check">Ha / yo'q</option>
                              <option value="measure">O'lchov</option>
                            </Select>
                          </td>
                          <td className="px-2 py-1.5">{m && <Input aria-label="Birlik" placeholder="mm" value={r.unit} onChange={(e) => setRow(i, { unit: e.target.value })} />}</td>
                          <td className="px-2 py-1.5">{m && <Input aria-label="Kamida" inputMode="decimal" className="text-right tabular" value={r.min_value} onChange={(e) => setRow(i, { min_value: e.target.value })} />}</td>
                          <td className="px-2 py-1.5">{m && <Input aria-label="Ko'pi bilan" inputMode="decimal" className="text-right tabular" value={r.max_value} onChange={(e) => setRow(i, { max_value: e.target.value })} />}</td>
                          <td className="px-2 text-center">
                            <Checkbox label="Majburiy" checked={r.required} onChange={editable ? (x) => setRow(i, { required: x }) : undefined} />
                          </td>
                          {editable && (
                            <td className="px-1">
                              <span className="flex justify-end">
                                <IconButton label="Yuqoriga" disabled={i === 0} onClick={() => moveRow(i, -1)}><ArrowUp className="size-4" strokeWidth={1.75} /></IconButton>
                                <IconButton label="Pastga" disabled={i === v.checks.length - 1} onClick={() => moveRow(i, 1)}><ArrowDown className="size-4" strokeWidth={1.75} /></IconButton>
                                <IconButton label="O'chirish" className="hover:text-bad" onClick={() => form.set("checks", v.checks.filter((_, j) => j !== i))}><X className="size-4" /></IconButton>
                              </span>
                            </td>
                          )}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
                {editable && (
                  <div className="border-t border-line bg-ground/60 px-3 py-2.5">
                    <button type="button" onClick={() => form.set("checks", [...v.checks, { ...NEW_ROW }])}
                      className="inline-flex items-center gap-1 text-sm font-medium text-accent-ink hover:underline">
                      <Plus className="size-4" /> Tekshiruv qo'shish
                    </button>
                  </div>
                )}
              </div>
              {form.errors.checks && <p className="text-xs font-medium text-bad">{form.errors.checks}</p>}
              {v.checks.some((r) => r.kind === "measure" && limitsText(r)) && (
                <p className="text-xs text-muted">
                  Ishchi ko'radi: {v.checks.filter((r) => r.kind === "measure").map((r) => `${r.title || "…"} ${limitsText({ ...r, min_value: dec(r.min_value), max_value: dec(r.max_value) })}`).join(" · ")}
                </p>
              )}
            </div>

            <div className="grid gap-2">
              <p className="t-label border-b border-line pb-2">Ko'rsatma</p>
              <Textarea rows={5} placeholder={"Masalan:\n1. Profilni 45° burchakda kesing.\n2. Har bir bo'lakka konstruksiya raqamini yozing."} {...form.text("instructions")} />
            </div>
          </fieldset>
          {ws && <StationFiles ws={ws} editable={editable} />}
        </Sheet>
      </RecordPage>
    </form>
  );
}

/** PDF / photos of the instructions: uploaded and removed at once, not with Saqlash. */
function StationFiles({ ws, editable }: { ws: Workstation; editable: boolean }) {
  const { upload, remove } = useStationDocs(ws.id);
  const input = useRef<HTMLInputElement>(null);
  const [view, setView] = useState<number | null>(null);
  return (
    <div className="mt-6 grid gap-2">
      <p className="t-label border-b border-line pb-2">Ko'rsatma fayllari</p>
      {ws.files.length === 0 && <p className="text-sm text-muted">Fayl yo'q.</p>}
      <ul className="grid gap-1.5">
        {ws.files.map((f, i) => (
          <li key={f.id} className="flex items-center gap-2">
            <button type="button" onClick={() => setView(i)} className="flex min-w-0 flex-1 items-center gap-2 rounded-lg border border-line px-3 py-2 text-left hover:border-line-strong">
              {mimeOf(f.name).startsWith("image/") ? <Image className="size-4 shrink-0 text-muted" strokeWidth={1.75} /> : <FileText className="size-4 shrink-0 text-muted" strokeWidth={1.75} />}
              <span className="min-w-0 flex-1 truncate">{f.name}</span>
              <span className="text-xs text-muted tabular">{Math.max(1, Math.round(f.size / 1024))} KB</span>
            </button>
            {editable && (
              <IconButton label={`O'chirish: ${f.name}`} className="hover:text-bad"
                onClick={() => remove.mutate(f.id, { onSuccess: () => notifyOk("O'chirildi"), onError: notifyError })}>
                <Trash2 className="size-4" strokeWidth={1.75} />
              </IconButton>
            )}
          </li>
        ))}
      </ul>
      {editable && (
        <div>
          <button type="button" disabled={upload.isPending} onClick={() => input.current?.click()}
            className="inline-flex items-center gap-1 text-sm font-medium text-accent-ink hover:underline disabled:opacity-50">
            <Paperclip className="size-4" strokeWidth={1.75} /> PDF yoki rasm qo'shish
          </button>
          <input ref={input} type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" hidden
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (f) upload.mutate(f, { onSuccess: () => notifyOk(`Yuklandi: ${f.name}`), onError: notifyError });
            }} />
        </div>
      )}
      {view !== null && (
        <FileViewer files={ws.files} start={view} onClose={() => setView(null)}
          load={(f: FileRef) => fileUrl(stationFilePath(ws.id, f), f)}
          download={(f: FileRef) => download(stationFilePath(ws.id, f), {}, f.name)} />
      )}
    </div>
  );
}
