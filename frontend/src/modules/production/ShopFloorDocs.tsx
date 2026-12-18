// What a worker opens from the board (add-shop-floor-timer-items-docs D4/D5): the order's drawings (Chizma), the
// Uchastka's instructions (Ko'rsatma) and how the board works (Yordam).
import {
  BookOpen, CircleCheck, CirclePause, CirclePlay, FileDown, FileText, Hourglass, Image, LayoutGrid, ListChecks,
  Paperclip, PencilLine, ShieldCheck, Timer, Trash2,
} from "lucide-react";
import { useMemo, useRef, useState, type ReactNode } from "react";

import { useCan } from "@/auth/AuthProvider";
import { Dialog, Empty, ErrorNote, Spinner, Textarea } from "@/components/ui";
import { apiError } from "@/lib/api";
import { download } from "@/lib/download";
import { notifyError, notifyOk } from "@/lib/notify";
import { WindowDrawing } from "@/modules/konstruktor/WindowDrawing";
import { FileViewer } from "@/modules/projects/FileViewer";
import { mimeOf, type FileRef } from "@/modules/projects/api";

import { fileUrl, orderFilePath, stationFilePath, useDocs, useStationDocs, type Station, type StationFile } from "./api";
import { Tap } from "./parts";

const kb = (n: number) => (n >= 1024 * 1024 ? `${(n / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

function FileList({ files, onOpen, onRemove }: { files: StationFile[]; onOpen: (i: number) => void; onRemove?: (f: StationFile) => void }) {
  return (
    <ul className="grid gap-2">
      {files.map((f, i) => (
        <li key={f.id} className="flex items-center gap-2">
          <button type="button" onClick={() => onOpen(i)}
            className="press flex min-h-12 min-w-0 flex-1 items-center gap-3 rounded-xl border border-line bg-surface px-3 text-left hover:border-line-strong">
            {mimeOf(f.name).startsWith("image/") ? <Image className="size-5 shrink-0 text-muted" strokeWidth={1.75} />
              : <FileText className="size-5 shrink-0 text-muted" strokeWidth={1.75} />}
            <span className="min-w-0 flex-1 truncate font-medium">{f.name}</span>
            <span className="text-xs text-muted tabular">{kb(f.size)}</span>
          </button>
          {onRemove && (
            <Tap tone="ghost" size="sq" label={`O'chirish: ${f.name}`} onClick={() => onRemove(f)}>
              <Trash2 className="size-5 text-bad" strokeWidth={1.75} />
            </Tap>
          )}
        </li>
      ))}
    </ul>
  );
}

// ------------------------------------------------------------------ Chizma: the order's items and files

export function ChizmaDialog({ workOrderId, title, startItem, onClose }: {
  workOrderId: number; title: string; startItem?: number; onClose: () => void;
}) {
  const docs = useDocs(workOrderId);
  const d = docs.data;
  const [picked, setPicked] = useState<number | undefined>(startItem);
  const [view, setView] = useState<number | null>(null);
  const glassNames = useMemo(
    () => new Map(Object.entries(d?.glass_names ?? {}).map(([k, v]) => [Number(k) as number | undefined, v])),
    [d?.glass_names],
  );
  const item = d?.items.find((i) => i.id === picked) ?? d?.items.find((i) => i.construction) ?? d?.items[0];
  const c = item?.construction;
  const pdf = (all: boolean) =>
    download(`/production/work-orders/${workOrderId}/drawing/`, all ? {} : { item: item?.id }, "chizma.pdf").catch(notifyError);

  return (
    <Dialog open onClose={onClose} title={`Chizma — ${title}`} width="max-w-5xl"
      footer={<Tap tone="ghost" size="md" onClick={onClose}>Yopish</Tap>}>
      {docs.isError && <ErrorNote error={apiError(docs.error).message} />}
      {!d ? <div className="grid h-40 place-items-center text-muted"><Spinner className="size-6" /></div> : (
        <div className="grid gap-4">
          {/* the 1 · 2 · 3 · 4 picker: one button per item of the order */}
          <nav aria-label="Buyum" className="no-scrollbar -mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
            {d.items.map((i) => (
              <button key={i.id} type="button" aria-pressed={i.id === item?.id} onClick={() => setPicked(i.id)}
                className={`press flex h-14 shrink-0 items-center gap-2 rounded-xl border px-3 text-left ${
                  i.id === item?.id ? "border-ink bg-ink text-on-ink" : "border-line bg-surface hover:border-line-strong"}`}>
                <span className={`grid size-8 place-items-center rounded-lg text-base font-semibold tabular ${i.id === item?.id ? "bg-on-ink/20" : "bg-sunk"}`}>{i.no}</span>
                <span className="grid leading-tight">
                  <span className="max-w-48 truncate text-sm font-semibold">{i.label}</span>
                  <span className={`text-xs ${i.id === item?.id ? "opacity-75" : "text-muted"}`}>{i.size_label || " "} × {i.qty}</span>
                </span>
              </button>
            ))}
          </nav>

          {item && (c ? (
            <div className="grid gap-3">
              <div className="grid h-[52vh] min-h-72 place-items-center rounded-2xl border border-line bg-surface p-3">
                <WindowDrawing design={c.design} result={c.result} widths={c.widths} glassNames={glassNames} dims="all" className="h-full w-full" />
              </div>
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
                <span className="text-base font-semibold">{item.no}. {item.label}</span>
                {item.size_label && <span className="tabular">{item.size_label}</span>}
                <span>× {item.qty} dona</span>
                <span className="text-muted">{c.system}{c.code && ` · ${c.code}`}</span>
              </div>
              {c.notes && <p className="rounded-lg bg-warn-soft px-3 py-2 text-sm text-warn">{c.notes}</p>}
              <div className="flex flex-wrap gap-2">
                <Tap tone="ghost" size="md" onClick={() => pdf(false)}><FileDown className="size-5" strokeWidth={1.75} /> PDF — {item.no}-buyum</Tap>
                {d.items.filter((i) => i.construction).length > 1 && (
                  <Tap tone="ghost" size="md" onClick={() => pdf(true)}><FileDown className="size-5" strokeWidth={1.75} /> PDF — hammasi</Tap>
                )}
              </div>
            </div>
          ) : (
            <Empty>{item.no}. {item.label} × {item.qty} — Konstruktorda chizilmagan. Chizma fayli bo'lsa, pastda.</Empty>
          ))}

          <section className="grid gap-2">
            <h3 className="flex items-center gap-2 text-base font-semibold"><Paperclip className="size-4" strokeWidth={1.75} /> Loyiha fayllari</h3>
            {d.files.length === 0 ? <p className="text-sm text-muted">Yuklangan fayl yo'q.</p> : <FileList files={d.files} onOpen={setView} />}
          </section>
          {view !== null && (
            <FileViewer files={d.files} start={view} onClose={() => setView(null)}
              load={(f: FileRef) => fileUrl(orderFilePath(workOrderId, f), f)}
              download={(f: FileRef) => download(orderFilePath(workOrderId, f), {}, f.name)} />
          )}
        </div>
      )}
    </Dialog>
  );
}

// ------------------------------------------------------------------ Ko'rsatma: the Uchastka's instructions

export function InstructionsDialog({ station, onClose }: { station: Station; onClose: () => void }) {
  const can = useCan("shop_floor");
  const { save, upload, remove } = useStationDocs(station.id);
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(station.instructions);
  const [view, setView] = useState<number | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const empty = !station.instructions && station.files.length === 0;

  return (
    <Dialog open onClose={onClose} title={`Ko'rsatma — ${station.name}`} width="max-w-2xl"
      footer={editing ? <>
        <Tap tone="ghost" size="md" onClick={() => { setText(station.instructions); setEditing(false); }}>Bekor</Tap>
        <Tap tone="primary" size="md" busy={save.isPending}
          onClick={() => save.mutate(text, { onSuccess: () => { notifyOk("Saqlandi"); setEditing(false); }, onError: notifyError })}>
          Saqlash
        </Tap>
      </> : <Tap tone="ghost" size="md" onClick={onClose}>Yopish</Tap>}>
      {editing ? (
        <Textarea rows={10} value={text} onChange={(e) => setText(e.target.value)} className="text-base"
          placeholder={"Masalan:\n1. Profilni 45° burchakda kesing.\n2. Arra: 5 mm, uchlar 10 mm.\n3. Har bir bo'lakka konstruksiya raqamini yozing."} />
      ) : station.instructions ? (
        <p className="whitespace-pre-wrap text-lg leading-relaxed">{station.instructions}</p>
      ) : empty && <Empty>Bu uchastka uchun ko'rsatma yozilmagan.{can.create && " «Tahrirlash» — yozing yoki fayl qo'shing."}</Empty>}

      {station.files.length > 0 && (
        <FileList files={station.files} onOpen={setView}
          onRemove={can.create ? (f) => remove.mutate(f.id, { onSuccess: () => notifyOk("O'chirildi"), onError: notifyError }) : undefined} />
      )}

      {can.create && !editing && (
        <div className="flex flex-wrap gap-2">
          <Tap tone="ghost" size="md" onClick={() => setEditing(true)}><PencilLine className="size-5" strokeWidth={1.75} /> Tahrirlash</Tap>
          <Tap tone="ghost" size="md" busy={upload.isPending} onClick={() => input.current?.click()}>
            <Paperclip className="size-5" strokeWidth={1.75} /> PDF yoki rasm
          </Tap>
          <input ref={input} type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" hidden
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = "";
              if (f) upload.mutate(f, { onSuccess: () => notifyOk(`Yuklandi: ${f.name}`), onError: notifyError });
            }} />
        </div>
      )}
      {view !== null && (
        <FileViewer files={station.files} start={view} onClose={() => setView(null)}
          load={(f: FileRef) => fileUrl(stationFilePath(station.id, f), f)}
          download={(f: FileRef) => download(stationFilePath(station.id, f), {}, f.name)} />
      )}
    </Dialog>
  );
}

// ------------------------------------------------------------------ Yordam: how the board works

const HELP: { icon: ReactNode; h: string; text: string }[] = [
  { icon: <LayoutGrid className="size-6" strokeWidth={1.75} />, h: "Uchastkani tanlang",
    text: "Yuqoridagi katta tugmalardan o'z uchastkangizni bosing (Kesish, Payvandlash…). Planshet eslab qoladi. Raqam — navbatdagi ishlar soni." },
  { icon: <ListChecks className="size-6" strokeWidth={1.75} />, h: "Kartochka",
    text: "Har bir kartochka — bitta buyurtma (naryad). Muddat: qizil — kechikkan, sariq — 2 kun qoldi. «Oldingi» — oldingi uchastka nechta tayyorlagani." },
  { icon: <CirclePlay className="size-6" strokeWidth={1.75} />, h: "Boshlash",
    text: "Ishni boshlaganda bosing. Kartochka tepaga — «Mening ishim»ga chiqadi va soat yura boshlaydi. Bir vaqtda faqat bitta ish." },
  { icon: <CirclePause className="size-6" strokeWidth={1.75} />, h: "To'xtatish",
    text: "Tanaffus, smena tugadi, material yo'q, uskuna buzildi — sababni tanlang va nechta tayyor bo'lganini yozing. Soat to'xtaydi. Keyin «Davom ettirish»." },
  { icon: <CircleCheck className="size-6" strokeWidth={1.75} />, h: "Tugatish",
    text: "Hammasi tayyor bo'lganda. Odatda bir marta bosish kifoya. Yaroqsiz (brak) bo'lsa — sonini yozing." },
  { icon: <Timer className="size-6" strokeWidth={1.75} />, h: "Soat",
    text: "Kartochkadagi soat — shu bosqichga ketgan jami vaqt (hamma ishchilar). «Siz» — sizning hozirgi ishingiz vaqti." },
  { icon: <span className="grid size-6 place-items-center rounded-md bg-sunk text-sm font-semibold">1</span>, h: "Buyumlar 1, 2, 3…",
    text: "Buyurtmadagi har bir deraza / eshik raqamlangan. To'xtatish va Tugatishda har biri uchun alohida son yozasiz. Raqamni bossangiz — chizmasi ochiladi." },
  { icon: <Hourglass className="size-6" strokeWidth={1.75} />, h: "Kutilmoqda",
    text: "Xira kartochka — oldingi uchastka hali topshirmagan. «Kutilmoqda: Kesish 2/5» — Kesish 5 tadan 2 tasini berdi. Kelgan donadan ko'p yozib bo'lmaydi." },
  { icon: <ShieldCheck className="size-6" strokeWidth={1.75} />, h: "Sifat nazorati",
    text: "Kartochkadagi «Sifat nazorati» — tekshiruvlar ro'yxati. «Ha / Yo'q»ni bosing yoki o'lchovni yozing. Nosoz bo'lsa — sababini yozing. Majburiylari to'lmaguncha «Tugatish» bo'lmaydi." },
  { icon: <BookOpen className="size-6" strokeWidth={1.75} />, h: "Chizma va Ko'rsatma",
    text: "«Chizma» — buyumning chizmasi, o'lchamlari va loyiha fayllari. «Ko'rsatma» — shu uchastkada ishni qanday qilish (usta yozadi)." },
];

export function HelpDialog({ onClose }: { onClose: () => void }) {
  return (
    <Dialog open onClose={onClose} title="Ish doskasi — qanday ishlaydi" width="max-w-2xl"
      footer={<Tap tone="primary" size="md" onClick={onClose}>Tushunarli</Tap>}>
      <ol className="grid gap-3">
        {HELP.map((s, i) => (
          <li key={s.h} className="flex gap-3">
            <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-accent-soft text-accent-ink">{s.icon}</span>
            <div className="grid gap-0.5">
              <span className="text-base font-semibold">{i + 1}. {s.h}</span>
              <span className="text-base text-muted">{s.text}</span>
            </div>
          </li>
        ))}
      </ol>
    </Dialog>
  );
}
