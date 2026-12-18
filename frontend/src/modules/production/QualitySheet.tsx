// Sifat nazorati on the card (add-shop-floor-stages D3): the bosqich's checks, copied from the Uchastka's
// checklist when the naryad opened. The worker taps Ha / Yo'q or enters a measure; a fail needs a note and goes to
// the Loyiha's history. Required open checks block Tugatish (the server refuses it too).
import dayjs from "dayjs";
import { Check, Plus, ShieldCheck, TriangleAlert, X } from "lucide-react";
import { useState } from "react";

import { useCan } from "@/auth/AuthProvider";
import { Dialog, Empty, ErrorNote, Input, Pill, Segmented, Textarea, Toggle } from "@/components/ui";
import { apiError } from "@/lib/api";
import { notifyError, notifyOk } from "@/lib/notify";

import { limitsText, outOfLimits, useCheckActions, type Card, type CheckKind, type QualityCheck } from "./api";
import { Tap } from "./parts";

/** Required checks still open: Tugatish waits for them. */
export const openRequired = (card: Card) => card.checks.filter((c) => c.required && c.result === "");

/** "Sifat nazorati 2/4" — how many are recorded, red when one failed. */
export function checksSummary(card: Card) {
  const done = card.checks.filter((c) => c.result !== "").length;
  const failed = card.checks.some((c) => c.result === "fail");
  return { done, total: card.checks.length, failed, open: openRequired(card).length };
}

const num = (s: string) => (s.trim() === "" ? null : Number(s.replace(",", ".")));

export function QualitySheet({ card, blocking, onClose }: { card: Card; blocking?: boolean; onClose: () => void }) {
  const can = useCan("shop_floor");
  const open = openRequired(card);
  return (
    <Dialog open onClose={onClose} title={`Sifat nazorati — ${card.workstation.name}`} width="max-w-2xl"
      footer={<Tap tone="ghost" size="md" onClick={onClose}>Yopish</Tap>}>
      <p className="text-base">{card.work_order.code} · {card.work_order.project.name}</p>
      {blocking && open.length > 0 && (
        <p className="flex items-start gap-2 rounded-xl border border-warn/30 bg-warn-soft px-4 py-3 text-base font-medium text-warn">
          <TriangleAlert className="mt-0.5 size-5 shrink-0" strokeWidth={1.75} />
          Tugatishdan oldin majburiy tekshiruvlarni to'ldiring: {open.map((c) => c.title).join(", ")}
        </p>
      )}
      {card.checks.length === 0 ? <Empty>Bu bosqichda tekshiruv yo'q.</Empty> : (
        <ol className="grid gap-3">
          {card.checks.map((c, i) => <CheckRow key={c.id} no={i + 1} check={c} card={card} editable={can.update} />)}
        </ol>
      )}
      {can.create && <AddCheck operationId={card.id} />}
    </Dialog>
  );
}

function CheckRow({ no, check: c, card, editable }: { no: number; check: QualityCheck; card: Card; editable: boolean }) {
  const { record } = useCheckActions(card.id);
  const [value, setValue] = useState(c.value === null ? "" : String(c.value));
  const [note, setNote] = useState(c.note);
  const [failing, setFailing] = useState(false); // Yo'q tapped: the note is asked before it is saved
  const v = num(value);
  const bad = c.kind === "measure" && v !== null && Number.isFinite(v) && outOfLimits(c, v);
  // a measure is re-sent only when it changed; a saved fail keeps its note shown above, not the editor
  const changed = c.kind === "measure" && (v !== c.value || (bad && note.trim() !== c.note));
  const askNote = failing || (bad && changed);
  const limits = limitsText(c);
  const send = (body: Parameters<typeof record.mutate>[0]["body"]) => record.mutate({ id: c.id, body }, {
    onSuccess: (r) => { setFailing(false); notifyOk(r.result === "fail" ? "Nosozlik yozildi" : r.result ? "Yozildi" : "Tozalandi"); },
  });
  const tone = c.result === "pass" ? "border-ok/30 bg-ok-soft/40" : c.result === "fail" ? "border-bad/40 bg-bad-soft/40" : "border-line";

  return (
    <li className={`grid gap-2.5 rounded-xl border p-3 ${tone}`}>
      <div className="flex items-start gap-2">
        <span className="grid size-8 shrink-0 place-items-center rounded-lg bg-sunk font-semibold tabular">{no}</span>
        <div className="min-w-0 flex-1">
          <p className="text-base font-semibold">{c.title}</p>
          <p className="flex flex-wrap items-center gap-x-2 text-sm text-muted">
            {c.kind === "measure" ? <span>O'lchov{limits && `: ${limits}`}</span> : <span>Ha / yo'q</span>}
            {c.required ? <Pill tone="warn">majburiy</Pill> : <span>ixtiyoriy</span>}
            {c.one_off && <span>· shu naryad uchun</span>}
          </p>
        </div>
        {c.result === "pass" && <Pill tone="ok">Yaxshi{c.value !== null && ` · ${c.value} ${c.unit}`}</Pill>}
        {c.result === "fail" && <Pill tone="bad">Nosoz{c.value !== null && ` · ${c.value} ${c.unit}`}</Pill>}
      </div>
      {c.result === "fail" && c.note && <p className="rounded-lg bg-bad-soft px-3 py-2 text-sm text-bad">{c.note}</p>}
      {c.checked_by && <p className="text-xs text-muted">{c.checked_by} · {dayjs(c.checked_at).format("DD.MM HH:mm")}</p>}

      {editable && (
        <div className="grid gap-2">
          {c.kind === "check" ? (
            <div className="grid grid-cols-2 gap-2">
              <Tap tone={c.result === "pass" ? "ok" : "ghost"} size="md" busy={record.isPending && !failing}
                onClick={() => send({ result: "pass", note: "" })}>
                <Check className="size-5" strokeWidth={1.75} /> Ha
              </Tap>
              <Tap tone={c.result === "fail" || failing ? "bad" : "ghost"} size="md" onClick={() => setFailing(true)}>
                <X className="size-5" strokeWidth={1.75} /> Yo'q
              </Tap>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <input inputMode="decimal" aria-label={`${c.title}, ${c.unit || "qiymat"}`} placeholder="0"
                className={`h-14 w-36 rounded-xl border bg-surface text-center text-2xl font-semibold tabular focus:outline-none focus:ring-2 ${
                  bad ? "border-bad text-bad focus:ring-bad/15" : "border-line focus:border-accent focus:ring-accent/15"}`}
                value={value} onChange={(e) => setValue(e.target.value.replace(/[^\d.,-]/g, ""))} />
              <span className="text-base text-muted">{c.unit}</span>
              {!askNote && changed && (
                <Tap tone="primary" size="md" className="ml-auto" busy={record.isPending} disabled={v === null || !Number.isFinite(v)}
                  onClick={() => send({ value: v, note: "" })}>Saqlash</Tap>
              )}
            </div>
          )}
          {askNote && (
            <div className="grid gap-2">
              {bad && <p className="text-sm font-medium text-bad">Ruxsatdan tashqarida ({limits}) — sababini yozing.</p>}
              <Textarea rows={2} className="text-base" placeholder="Nima nosoz, nima qilinadi?" value={note} onChange={(e) => setNote(e.target.value)} />
              <div className="flex gap-2">
                {failing && <Tap tone="ghost" size="md" onClick={() => setFailing(false)}>Bekor</Tap>}
                <Tap tone="primary" size="md" className="ml-auto" busy={record.isPending} disabled={!note.trim()}
                  onClick={() => send(c.kind === "check" ? { result: "fail", note } : { value: v, note })}>
                  Nosozlikni yozish
                </Tap>
              </div>
            </div>
          )}
          <ErrorNote error={record.error ? apiError(record.error).message : null} />
        </div>
      )}
    </li>
  );
}

/** The master adds a check to this naryad's bosqich only (`shop_floor` create). */
function AddCheck({ operationId }: { operationId: number }) {
  const { add } = useCheckActions(operationId);
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [kind, setKind] = useState<CheckKind>("check");
  const [unit, setUnit] = useState("mm");
  const [lo, setLo] = useState("");
  const [hi, setHi] = useState("");
  const [required, setRequired] = useState(true);
  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className="inline-flex items-center gap-1.5 justify-self-start text-sm font-medium text-accent-ink hover:underline">
        <Plus className="size-4" /> Shu naryadga tekshiruv qo'shish
      </button>
    );
  }
  const submit = () => add.mutate(
    { title, kind, required, ...(kind === "measure" ? { unit, min_value: num(lo), max_value: num(hi) } : {}) },
    { onSuccess: () => { notifyOk("Qo'shildi"); setOpen(false); setTitle(""); setLo(""); setHi(""); }, onError: notifyError },
  );
  return (
    <div className="grid gap-2 rounded-xl border border-dashed border-line-strong p-3">
      <p className="flex items-center gap-2 text-sm font-semibold"><ShieldCheck className="size-4" strokeWidth={1.75} /> Yangi tekshiruv (faqat shu naryad)</p>
      <Input autoFocus placeholder="Masalan: Mijoz rangini tekshiring" value={title} onChange={(e) => setTitle(e.target.value)} />
      <div className="flex flex-wrap items-center gap-3">
        <Segmented value={kind} onChange={setKind} options={[{ value: "check", label: "Ha / yo'q" }, { value: "measure", label: "O'lchov" }]} />
        <Toggle label="Majburiy" checked={required} onChange={setRequired} />
      </div>
      {kind === "measure" && (
        <div className="grid grid-cols-3 gap-2">
          <Input placeholder="Birlik" value={unit} onChange={(e) => setUnit(e.target.value)} />
          <Input inputMode="decimal" placeholder="Kamida" value={lo} onChange={(e) => setLo(e.target.value)} />
          <Input inputMode="decimal" placeholder="Ko'pi bilan" value={hi} onChange={(e) => setHi(e.target.value)} />
        </div>
      )}
      <div className="flex justify-end gap-2">
        <Tap tone="ghost" size="md" onClick={() => setOpen(false)}>Bekor</Tap>
        <Tap tone="primary" size="md" busy={add.isPending} disabled={!title.trim()} onClick={submit}>Qo'shish</Tap>
      </div>
    </div>
  );
}
