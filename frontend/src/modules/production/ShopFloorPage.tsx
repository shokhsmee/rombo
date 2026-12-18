// Ish doskasi (add-shop-floor, design D5/D8): the workers' board, tablet-first. Pick the Uchastka (the tablet
// remembers it), see its queue by deadline, press Boshlash / To'xtatish / Tugatish. Big targets, no hover-only
// controls, counts with +/− steppers. Lives outside the office Shell in its own minimal frame.
// add-shop-floor-timer-items-docs: a running clock on each card, counts per item (1, 2, 3…), the order's Chizma,
// the Uchastka's Ko'rsatma and a Yordam sheet.
// add-shop-floor-stages: cards held by the start rule are dimmed below the ready ones ("Kutilmoqda: Kesish 2/5"),
// and the Sifat nazorati sheet; Tugatish opens it while a required check is open.
import dayjs from "dayjs";
import {
  BookOpen, CircleCheck, CircleHelp, CirclePause, CirclePlay, Hourglass, LayoutGrid, LogOut, Minus, PencilRuler, Plus, Radio,
  ShieldAlert, ShieldCheck, Timer, TriangleAlert, Undo2, UserRound,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth, useCan } from "@/auth/AuthProvider";
import { NoAccess } from "@/auth/Guards";
import { BrandMark } from "@/components/Brand";
import { Dialog, Empty, ErrorNote, Pill, Spinner, type Tone } from "@/components/ui";
import { apiError } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useLiveConnected, useLiveSocket } from "@/lib/live";
import { notifyError, notifyOk } from "@/lib/notify";

import {
  useBoard, useCandidates, useOpenNaryad, usePress, type Board, type Card, type CardItem, type ItemCount, type OpStatus,
  type OverviewOrder, type Station,
} from "./api";
import { elapsed, fmtDur, Tap, useServerNow } from "./parts";
import { checksSummary, openRequired, QualitySheet } from "./QualitySheet";
import { ChizmaDialog, HelpDialog, InstructionsDialog } from "./ShopFloorDocs";

const STATION_KEY = "rombo.shopfloor.station";
const ALL = 0; // "Umumiy": the master's overview of every naryad

const OP_TONE: Record<OpStatus, Tone> = { pending: "neutral", running: "accent", paused: "warn", done: "ok" };

/** Route element: the frame + the board, or why it is closed. */
export function ShopFloorPage() {
  const { me } = useAuth();
  if (me?.permissions.shop_floor && !me.shop_floor_enabled) {
    return <Frame><Closed /></Frame>;
  }
  if (!me?.permissions.shop_floor) return <Frame><NoAccess /></Frame>;
  return <Frame><BoardView /></Frame>;
}

function Closed() {
  return (
    <div className="grid min-h-[60vh] place-items-center text-center">
      <div className="grid justify-items-center gap-2">
        <span className="grid size-14 place-items-center rounded-2xl bg-sunk text-muted"><LayoutGrid className="size-6" strokeWidth={1.75} /></span>
        <h2 className="t-h2">Ish doskasi o'chirilgan</h2>
        <p className="text-sm text-muted">Yoqish: Sozlamalar → Kompaniya → «Ish doskasi».</p>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ frame (design D8)

function Clock() {
  const [now, setNow] = useState(() => dayjs());
  useEffect(() => {
    const t = window.setInterval(() => setNow(dayjs()), 15_000);
    return () => window.clearInterval(t);
  }, []);
  return <span className="tabular text-lg font-semibold">{now.format("HH:mm")}</span>;
}

function Frame({ children }: { children: ReactNode }) {
  const { me, logout } = useAuth();
  const navigate = useNavigate();
  useLiveSocket(!!me);
  const connected = useLiveConnected();
  const kiosk = !!me?.shop_floor_mode;
  const [help, setHelp] = useState(false);
  return (
    <div className="flex min-h-screen flex-col bg-ground">
      <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-line bg-surface px-4 py-2.5 md:px-6">
        <BrandMark size={28} className="text-brand" />
        <span className="text-lg font-semibold tracking-tight">Ish doskasi</span>
        <span className={`ml-1 inline-flex items-center gap-1.5 text-xs ${connected ? "text-ok" : "text-faint"}`} title={connected ? "Jonli yangilanadi" : "Aloqa tiklanmoqda"}>
          <Radio className="size-3.5" strokeWidth={1.75} />{connected ? "Jonli" : "Oflayn"}
        </span>
        <div className="ml-auto flex items-center gap-3">
          <Clock />
          <span className="hidden items-center gap-1.5 text-sm text-muted sm:inline-flex">
            <UserRound className="size-4" strokeWidth={1.75} />{me?.employee?.name ?? me?.full_name}
          </span>
          {!kiosk && (
            <Link to="/" className="press inline-flex h-12 items-center gap-1.5 rounded-xl border border-line-strong bg-surface px-4 text-base font-semibold hover:bg-ground">
              <Undo2 className="size-4" strokeWidth={1.75} /> ERP
            </Link>
          )}
          <Tap tone="ghost" size="md" onClick={() => setHelp(true)} label="Yordam">
            <CircleHelp className="size-5" strokeWidth={1.75} /><span className="hidden md:inline">Yordam</span>
          </Tap>
          <Tap tone="ghost" size="md" onClick={() => { logout(); navigate("/login"); }}>
            <LogOut className="size-4" strokeWidth={1.75} /> Chiqish
          </Tap>
        </div>
      </header>
      <main className="min-w-0 flex-1 px-4 py-4 md:px-6">{children}</main>
      {help && <HelpDialog onClose={() => setHelp(false)} />}
    </div>
  );
}

// ------------------------------------------------------------------ board

function useStation(): [number, (v: number) => void] {
  const [v, setV] = useState<number>(() => Number(localStorage.getItem(STATION_KEY) ?? ALL) || ALL);
  const set = (x: number) => { localStorage.setItem(STATION_KEY, String(x)); setV(x); };
  return [v, set];
}

function BoardView() {
  const [station, setStation] = useStation();
  const board = useBoard(station || null);
  const can = useCan("shop_floor");
  const data = board.data;

  if (board.isError) return <ErrorNote error={apiError(board.error).message} />;
  if (!data) return <div className="grid min-h-[50vh] place-items-center text-muted"><Spinner className="size-6" /></div>;

  // a remembered Uchastka that was switched off falls back to the overview
  const current = data.workstations.find((w) => w.id === station);
  const stationId = current ? station : ALL;

  return (
    <div className="grid gap-4">
      <StationPicker board={data} value={stationId} onChange={setStation} />
      {!data.worker && can.update && (
        <p className="flex items-center gap-2 rounded-xl border border-warn/30 bg-warn-soft px-4 py-3 text-base font-medium text-warn">
          <TriangleAlert className="size-5 shrink-0" strokeWidth={1.75} />
          Loginingiz xodimga bog'lanmagan — ishni boshlash uchun administratorga ayting.
        </p>
      )}
      {data.mine.length > 0 && (
        <section className="grid gap-2">
          <h2 className="t-h2">Mening ishim</h2>
          <div className="grid gap-3 lg:grid-cols-2">
            {data.mine.map((c) => <OpCard key={c.id} card={c} board={data} highlight />)}
          </div>
        </section>
      )}
      {stationId === ALL ? (
        <Overview orders={data.orders} onPick={setStation} stations={data.workstations} skew={data.skew} />
      ) : (
        <section className="grid gap-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="t-h2">{current?.name} — navbat <span className="text-muted">({data.queue.length})</span></h2>
            {current && <InstructionsButton station={current} />}
          </div>
          {data.queue.length === 0 ? <Empty>Bu uchastkada navbat bo'sh.</Empty> : <Queue board={data} />}
        </section>
      )}
    </div>
  );
}

/** Ready cards first; the ones held by the start rule follow, dimmed (design D2). */
function Queue({ board }: { board: Board }) {
  const cards = board.queue.filter((c) => !c.mine);
  const ready = cards.filter((c) => c.ready || c.workers.length > 0);
  const waiting = cards.filter((c) => !(c.ready || c.workers.length > 0));
  return (
    <>
      {ready.length > 0 && (
        <div className="grid gap-3 lg:grid-cols-2">{ready.map((c) => <OpCard key={c.id} card={c} board={board} />)}</div>
      )}
      {ready.length === 0 && cards.length > 0 && <Empty>Hozir boshlanadigan ish yo'q — oldingi bosqichni kutyapti.</Empty>}
      {waiting.length > 0 && (
        <>
          <h3 className="mt-2 flex items-center gap-2 text-base font-semibold text-muted">
            <Hourglass className="size-4" strokeWidth={1.75} /> Kutilmoqda <span className="tabular">({waiting.length})</span>
          </h3>
          <div className="grid gap-3 lg:grid-cols-2">{waiting.map((c) => <OpCard key={c.id} card={c} board={board} />)}</div>
        </>
      )}
    </>
  );
}

function StationPicker({ board, value, onChange }: { board: Board; value: number; onChange: (v: number) => void }) {
  const item = (id: number, label: ReactNode, badge?: ReactNode) => (
    <button key={id} type="button" onClick={() => onChange(id)} aria-pressed={value === id}
      className={`press inline-flex h-14 shrink-0 items-center gap-2 rounded-xl border px-4 text-base font-semibold ${
        value === id ? "border-ink bg-ink text-on-ink" : "border-line bg-surface text-ink hover:border-line-strong"}`}>
      {label}{badge}
    </button>
  );
  return (
    <nav aria-label="Uchastka" className="no-scrollbar -mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
      {item(ALL, <><LayoutGrid className="size-5" strokeWidth={1.75} /> Umumiy</>)}
      {board.workstations.map((w) => item(w.id, w.name, <>
        {w.queue > 0 && (
          <span className={`rounded-full px-2 py-0.5 text-xs tabular ${value === w.id ? "bg-on-ink/20" : w.running ? "bg-accent-soft text-accent-ink" : "bg-sunk text-muted"}`}>{w.queue}</span>
        )}
        {w.waiting > 0 && (
          <span title="Oldingi bosqichni kutyapti" className={`inline-flex items-center gap-0.5 text-xs tabular ${value === w.id ? "opacity-70" : "text-faint"}`}>
            <Hourglass className="size-3" strokeWidth={1.75} />{w.waiting}
          </span>
        )}
      </>))}
    </nav>
  );
}

// ------------------------------------------------------------------ one card

function deadlineTone(d: string | null): Tone {
  if (!d) return "neutral";
  const days = dayjs(d).startOf("day").diff(dayjs().startOf("day"), "day");
  return days < 0 ? "bad" : days <= 2 ? "warn" : "neutral";
}

function Progress({ done, scrap, planned }: { done: number; scrap: number; planned: number }) {
  const pct = (n: number) => `${Math.min(100, (n / Math.max(planned, 1)) * 100)}%`;
  return (
    <div className="flex h-3 overflow-hidden rounded-full bg-sunk" aria-hidden>
      <span className="bg-ok" style={{ width: pct(done) }} />
      <span className="bg-bad" style={{ width: pct(scrap) }} />
    </div>
  );
}

/** Ko'rsatma of an Uchastka: shown when there is something to read, or to the master who writes it. */
function InstructionsButton({ station, size = "md" }: { station: Station; size?: "md" }) {
  const can = useCan("shop_floor");
  const [open, setOpen] = useState(false);
  const has = !!station.instructions || station.files.length > 0;
  if (!has && !can.create) return null;
  return (
    <>
      <Tap tone="ghost" size={size} onClick={() => setOpen(true)}>
        <BookOpen className="size-5" strokeWidth={1.75} /> Ko'rsatma
        {station.files.length > 0 && <span className="rounded-full bg-sunk px-2 py-0.5 text-xs tabular">{station.files.length}</span>}
      </Tap>
      {open && <InstructionsDialog station={station} onClose={() => setOpen(false)} />}
    </>
  );
}

/** The card's clock (design D1): time spent on the bosqich by everyone, ticking while someone is on it. */
function CardTimer({ card, skew }: { card: Card; skew: number }) {
  const running = card.workers.length > 0;
  const now = useServerNow(skew, running);
  const total = elapsed(card.seconds_spent, card.workers.map((w) => w.since), now);
  if (!running && total < 1) return null;
  return (
    <p className={`flex flex-wrap items-center gap-x-3 gap-y-1 ${running ? "text-accent-ink" : card.status === "paused" ? "text-warn" : "text-muted"}`}>
      <span className="inline-flex items-center gap-1.5" title="Shu bosqichga ketgan jami vaqt">
        <Timer className={`size-5 ${running ? "animate-pulse" : ""}`} strokeWidth={1.75} />
        <b className="text-2xl font-semibold tabular">{fmtDur(total)}</b>
      </span>
      {card.mine && <span className="text-sm">siz: <b className="tabular">{fmtDur(elapsed(0, [card.mine.since], now))}</b></span>}
      {!running && card.status === "paused" && <span className="text-sm">to'xtatilgan</span>}
    </p>
  );
}

/** Items 1, 2, 3… of the order with this bosqich's counts; a tap opens the item's drawing. */
function ItemChips({ items, onOpen }: { items: CardItem[]; onOpen: (id: number) => void }) {
  return (
    <ul className="flex flex-wrap gap-1.5">
      {items.map((i) => {
        const full = i.qty_left === 0, some = i.qty_done + i.qty_scrap > 0;
        return (
          <li key={i.id}>
            <button type="button" onClick={() => onOpen(i.id)} title={`${i.no}. ${i.label}${i.size_label ? ` · ${i.size_label}` : ""}`}
              className={`press flex min-h-11 items-center gap-2 rounded-xl border px-2.5 py-1 text-left text-sm ${
                full ? "border-ok/30 bg-ok-soft text-ok" : some ? "border-accent/30 bg-accent-soft text-accent-ink" : "border-line bg-surface hover:border-line-strong"}`}>
              <span className="grid size-7 place-items-center rounded-lg bg-surface/70 text-sm font-semibold tabular ring-1 ring-line">{i.no}</span>
              <span className="grid leading-tight">
                <span className="max-w-44 truncate font-medium">{i.label}</span>
                <span className="text-xs tabular opacity-80">
                  {i.qty_done}/{i.qty}{i.qty_scrap > 0 && ` · ${i.qty_scrap}✕`}{i.size_label && ` · ${i.size_label}`}
                </span>
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

function OpCard({ card, board, highlight }: { card: Card; board: Board; highlight?: boolean }) {
  const can = useCan("shop_floor");
  const press = usePress();
  const [dialog, setDialog] = useState<"pause" | "finish" | "checks" | "checks-finish" | null>(null);
  const [chizma, setChizma] = useState<number | 0 | null>(null); // item id, 0 = the first drawn one
  const station = board.workstations.find((w) => w.id === card.workstation.id);
  const wo = card.work_order;
  const p = wo.project;
  // the previous stage has handed over no more than this one already used: workers may be waiting on it
  const prevBehind = !!card.prev && card.prev.qty_done < card.prev.qty_planned && card.prev.qty_done <= card.qty_done + card.qty_scrap;
  const start = () => press.mutate({ id: card.id, verb: "start" }, {
    onSuccess: () => notifyOk(`Boshlandi: ${wo.code} · ${card.workstation.name}`), onError: notifyError });
  // held by the start rule (design D2): dimmed, no Boshlash; people already on it keep working
  const held = !card.ready && card.workers.length === 0;
  const qc = checksSummary(card);
  // Tugatish waits for the required checks (the server refuses it too)
  const finish = () => setDialog(openRequired(card).length > 0 ? "checks-finish" : "finish");

  return (
    <article className={`grid gap-3 rounded-2xl border bg-surface p-4 shadow-card ${highlight ? "border-accent ring-2 ring-accent/20" : "border-line"} ${held ? "opacity-70" : ""}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-sm text-muted"><b className="font-mono text-ink">{wo.code}</b> · {p.code}{highlight && ` · ${card.workstation.name}`}</p>
          <h3 className="truncate text-xl font-semibold">{p.name}</h3>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <Pill tone={OP_TONE[card.status]}>{card.status_label}</Pill>
          {p.deadline && <Pill tone={deadlineTone(p.deadline)}>Muddat {fmtDate(p.deadline)}</Pill>}
        </div>
      </div>
      {card.items.length > 0 ? <ItemChips items={card.items} onOpen={setChizma} />
        : wo.items_text && <p className="text-base">{wo.items_text}</p>}
      {wo.notes && <p className="rounded-lg bg-warn-soft px-3 py-2 text-sm text-warn">{wo.notes}</p>}

      <div className="grid gap-1.5">
        <div className="flex items-baseline justify-between gap-2">
          <span className="text-3xl font-semibold tabular">{card.qty_done}<span className="text-lg text-muted"> / {card.qty_planned}</span></span>
          <span className="text-sm text-muted">
            qoldi <b className="text-ink tabular">{card.qty_left}</b>
            {card.qty_scrap > 0 && <> · brak <b className="text-bad tabular">{card.qty_scrap}</b></>}
          </span>
        </div>
        <Progress done={card.qty_done} scrap={card.qty_scrap} planned={card.qty_planned} />
        {card.prev && !held && (
          <p className={`text-sm ${prevBehind ? "text-warn" : "text-muted"}`}>
            Oldingi: {card.prev.name} {card.prev.qty_done} / {card.prev.qty_planned}
            {card.arrived !== null && card.arrived > 0 && <> · <b className="text-ink">keldi {card.arrived} dona</b></>}
          </p>
        )}
      </div>
      {!card.ready && (
        <p className="flex items-center gap-2 rounded-xl bg-sunk px-3 py-2.5 text-base font-medium text-muted">
          <Hourglass className="size-5 shrink-0" strokeWidth={1.75} />{card.waiting}
        </p>
      )}

      <CardTimer card={card} skew={board.skew} />

      {card.workers.length > 0 && (
        <p className="flex flex-wrap items-center gap-1.5 text-sm text-muted">
          <UserRound className="size-4" strokeWidth={1.75} />
          {card.workers.map((w) => <span key={w.id} className="rounded-full bg-accent-soft px-2 py-0.5 text-accent-ink">{w.name} · {dayjs(w.since).format("HH:mm")}</span>)}
        </p>
      )}

      {can.update && (
        card.mine ? (
          <div className="grid grid-cols-2 gap-2">
            <Tap tone="ghost" onClick={() => setDialog("pause")}><CirclePause className="size-6" strokeWidth={1.75} /> To'xtatish</Tap>
            <Tap tone="ok" onClick={finish}><CircleCheck className="size-6" strokeWidth={1.75} /> Tugatish</Tap>
          </div>
        ) : held ? (
          <Tap tone="ghost" disabled onClick={() => undefined}>
            <Hourglass className="size-6" strokeWidth={1.75} /> Kutilmoqda
          </Tap>
        ) : (
          <Tap tone="primary" busy={press.isPending} disabled={!board.worker || card.qty_left === 0} onClick={start}>
            <CirclePlay className="size-6" strokeWidth={1.75} /> {card.status === "paused" ? "Davom ettirish" : "Boshlash"}
          </Tap>
        )
      )}
      <div className="flex flex-wrap gap-2">
        <Tap tone="ghost" size="md" className="flex-1" onClick={() => setChizma(0)}>
          <PencilRuler className="size-5" strokeWidth={1.75} /> Chizma
        </Tap>
        {(qc.total > 0 || can.create) && (
          <Tap tone="ghost" size="md" className={`flex-1 ${qc.failed ? "text-bad" : qc.open ? "text-warn" : qc.total && qc.done === qc.total ? "text-ok" : ""}`}
            onClick={() => setDialog("checks")}>
            {qc.failed ? <ShieldAlert className="size-5" strokeWidth={1.75} /> : <ShieldCheck className="size-5" strokeWidth={1.75} />}
            Sifat nazorati{qc.total > 0 && <span className="tabular">{qc.done}/{qc.total}</span>}
          </Tap>
        )}
        {station && highlight && <InstructionsButton station={station} />}
      </div>
      {chizma !== null && (
        <ChizmaDialog workOrderId={wo.id} title={`${wo.code} · ${p.name}`} startItem={chizma || undefined} onClose={() => setChizma(null)} />
      )}
      {dialog === "finish" && <FinishDialog card={card} onClose={() => setDialog(null)} />}
      {(dialog === "checks" || dialog === "checks-finish") && (
        <QualitySheet card={card} blocking={dialog === "checks-finish"} onClose={() => setDialog(null)} />
      )}
      {dialog === "pause" && <PauseDialog card={card} reasons={board.pause_reasons} onClose={() => setDialog(null)} />}
    </article>
  );
}

// ------------------------------------------------------------------ dialogs

function Stepper({ label, value, onChange, max, tone = "" }: { label: string; value: number; onChange: (v: number) => void; max: number; tone?: string }) {
  const set = (v: number) => onChange(Math.max(0, Math.min(max, Number.isFinite(v) ? v : 0)));
  return (
    <div className="grid gap-1.5">
      <span className="text-sm font-medium">{label}</span>
      <div className="flex items-center gap-2">
        <Tap tone="ghost" size="sq" label={`${label}: kamaytirish`} onClick={() => set(value - 1)}><Minus className="size-6" /></Tap>
        <input inputMode="numeric" aria-label={label}
          className={`h-14 w-24 rounded-xl border border-line bg-surface text-center text-2xl font-semibold tabular focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/15 ${tone}`}
          value={String(value)} onChange={(e) => set(Number(e.target.value.replace(/\D/g, "")))} />
        <Tap tone="ghost" size="sq" label={`${label}: oshirish`} onClick={() => set(value + 1)}><Plus className="size-6" /></Tap>
        <span className="text-sm text-muted">/ {max}</span>
      </div>
    </div>
  );
}

/** Items still open on this bosqich: the ones a press can count (design D3). */
const openItems = (card: Card) => card.items.filter((i) => i.qty_left > 0);

function ItemHead({ item }: { item: CardItem }) {
  return (
    <p className="flex items-center gap-2 text-base">
      <span className="grid size-8 place-items-center rounded-lg bg-sunk font-semibold tabular">{item.no}</span>
      <span className="min-w-0 flex-1 truncate font-semibold">{item.label}</span>
      <span className="text-sm text-muted tabular">qoldi {item.qty_left}</span>
    </p>
  );
}

function FinishDialog({ card, onClose }: { card: Card; onClose: () => void }) {
  const items = openItems(card);
  if (items.length > 1) return <FinishItemsDialog card={card} items={items} onClose={onClose} />;
  return <FinishOneDialog card={card} onClose={onClose} />;
}

/** Several items left: brak per item, the rest of each is "tayyor". */
function FinishItemsDialog({ card, items, onClose }: { card: Card; items: CardItem[]; onClose: () => void }) {
  const press = usePress();
  const [scrap, setScrap] = useState<Record<number, number>>({});
  const body: ItemCount[] = items.map((i) => ({ item: i.id, qty_scrap: scrap[i.id] ?? 0, qty_done: i.qty_left - (scrap[i.id] ?? 0) }));
  const done = body.reduce((s, x) => s + x.qty_done, 0);
  const submit = () => press.mutate({ id: card.id, verb: "finish", body: { items: body } }, {
    onSuccess: () => { notifyOk(`Tugadi: ${card.work_order.code} · ${card.workstation.name}`); onClose(); },
  });
  return (
    <Dialog open onClose={onClose} title={`Tugatish — ${card.workstation.name}`} width="max-w-2xl"
      footer={<>
        <Tap tone="ghost" size="md" onClick={onClose}>Bekor</Tap>
        <Tap tone="ok" size="md" busy={press.isPending} onClick={submit}><CircleCheck className="size-5" /> Tugatish</Tap>
      </>}>
      <p className="text-base">{card.work_order.code} · {card.work_order.project.name}</p>
      <p className="rounded-xl bg-ok-soft px-4 py-3 text-ok">Tayyor: <b className="text-2xl tabular">{done}</b> dona</p>
      <div className="grid gap-3">
        {items.map((i) => (
          <div key={i.id} className="grid gap-2 rounded-xl border border-line p-3">
            <ItemHead item={i} />
            <Stepper label="Brak (yaroqsiz)" value={scrap[i.id] ?? 0} onChange={(v) => setScrap({ ...scrap, [i.id]: v })} max={i.qty_left} tone="text-bad" />
          </div>
        ))}
      </div>
      <p className="text-xs text-muted">Qisman topshirmoqchi bo'lsangiz — «To'xtatish».</p>
      <ErrorNote error={press.error ? apiError(press.error).message : null} />
    </Dialog>
  );
}

function FinishOneDialog({ card, onClose }: { card: Card; onClose: () => void }) {
  const press = usePress();
  const [scrap, setScrap] = useState(0);
  const done = Math.max(card.qty_left - scrap, 0);
  const submit = () => press.mutate({ id: card.id, verb: "finish", body: { qty_done: done, qty_scrap: scrap } }, {
    onSuccess: () => { notifyOk(`Tugadi: ${card.work_order.code} · ${card.workstation.name}`); onClose(); },
  });
  return (
    <Dialog open onClose={onClose} title={`Tugatish — ${card.workstation.name}`}
      footer={<>
        <Tap tone="ghost" size="md" onClick={onClose}>Bekor</Tap>
        <Tap tone="ok" size="md" busy={press.isPending} onClick={submit}><CircleCheck className="size-5" /> Tugatish</Tap>
      </>}>
      <p className="text-base">{card.work_order.code} · {card.work_order.project.name}</p>
      <p className="rounded-xl bg-ok-soft px-4 py-3 text-ok">
        Tayyor: <b className="text-2xl tabular">{done}</b> dona
      </p>
      <Stepper label="Brak (yaroqsiz)" value={scrap} onChange={setScrap} max={card.qty_left} tone="text-bad" />
      <p className="text-xs text-muted">Qisman topshirmoqchi bo'lsangiz — «To'xtatish».</p>
      <ErrorNote error={press.error ? apiError(press.error).message : null} />
    </Dialog>
  );
}

function PauseDialog({ card, reasons, onClose }: { card: Card; reasons: Board["pause_reasons"]; onClose: () => void }) {
  const press = usePress();
  const items = openItems(card);
  const perItem = items.length > 1;
  const [reason, setReason] = useState(reasons[0]?.value ?? "");
  const [done, setDone] = useState(0);
  const [scrap, setScrap] = useState(0);
  const [counts, setCounts] = useState<Record<number, [number, number]>>({}); // item → [tayyor, brak]
  const of = (id: number) => counts[id] ?? [0, 0];
  const body = perItem
    ? { reason, items: items.map((i) => ({ item: i.id, qty_done: of(i.id)[0], qty_scrap: of(i.id)[1] })).filter((x) => x.qty_done || x.qty_scrap) }
    : { qty_done: done, qty_scrap: scrap, reason };
  const submit = () => press.mutate({ id: card.id, verb: "pause", body }, {
    onSuccess: () => { notifyOk("To'xtatildi"); onClose(); },
  });
  return (
    <Dialog open onClose={onClose} title={`To'xtatish — ${card.workstation.name}`} width={perItem ? "max-w-3xl" : "max-w-lg"}
      footer={<>
        <Tap tone="ghost" size="md" onClick={onClose}>Bekor</Tap>
        <Tap tone="primary" size="md" busy={press.isPending} onClick={submit}><CirclePause className="size-5" /> To'xtatish</Tap>
      </>}>
      <div className="grid gap-1.5">
        <span className="text-sm font-medium">Sabab</span>
        <div className="grid grid-cols-2 gap-2">
          {reasons.map((r) => (
            <button key={r.value} type="button" aria-pressed={reason === r.value} onClick={() => setReason(r.value)}
              className={`press h-14 rounded-xl border text-base font-medium ${reason === r.value ? "border-ink bg-ink text-on-ink" : "border-line bg-surface hover:border-line-strong"}`}>
              {r.label}
            </button>
          ))}
        </div>
      </div>
      {perItem ? (
        <div className="grid gap-3">
          <span className="text-sm font-medium">Shu paytgacha — har bir buyum</span>
          {items.map((i) => {
            const [d, sc] = of(i.id);
            return (
              <div key={i.id} className="grid gap-2 rounded-xl border border-line p-3">
                <ItemHead item={i} />
                <div className="grid gap-3 sm:grid-cols-2">
                  <Stepper label="Tayyor" value={d} onChange={(v) => setCounts({ ...counts, [i.id]: [Math.min(v, i.qty_left - sc), sc] })} max={i.qty_left} />
                  <Stepper label="Brak" value={sc} onChange={(v) => setCounts({ ...counts, [i.id]: [d, Math.min(v, i.qty_left - d)] })} max={i.qty_left} tone="text-bad" />
                </div>
              </div>
            );
          })}
        </div>
      ) : <>
        <Stepper label="Shu paytgacha tayyor" value={done} onChange={(v) => setDone(Math.min(v, card.qty_left - scrap))} max={card.qty_left} />
        <Stepper label="Brak (yaroqsiz)" value={scrap} onChange={(v) => setScrap(Math.min(v, card.qty_left - done))} max={card.qty_left} tone="text-bad" />
      </>}
      <ErrorNote error={press.error ? apiError(press.error).message : null} />
    </Dialog>
  );
}

// ------------------------------------------------------------------ overview (the master's view)

function Overview({ orders, stations, onPick, skew }: { orders: OverviewOrder[]; stations: Board["workstations"]; onPick: (id: number) => void; skew: number }) {
  const can = useCan("shop_floor");
  const [open, setOpen] = useState(false);
  const now = useServerNow(skew, orders.some((o) => o.operations.some((x) => x.running_since.length > 0)));
  return (
    <section className="grid gap-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="t-h2">Ochiq naryadlar <span className="text-muted">({orders.length})</span></h2>
        {can.create && <Tap tone="ghost" size="md" onClick={() => setOpen(true)}><Plus className="size-4" /> Naryad ochish</Tap>}
      </div>
      {orders.length === 0 ? (
        <Empty>Ochiq naryad yo'q. Loyiha «Ishlab chiqarishda» holatiga o'tganda naryad o'zi ochiladi.</Empty>
      ) : (
        <div className="overflow-x-auto rounded-2xl border border-line bg-surface">
          <table className="w-full min-w-[720px] text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs text-muted">
                <th className="px-3 py-2.5 font-medium">Naryad</th>
                {stations.map((s) => (
                  <th key={s.id} className="px-2 py-2.5 text-center font-medium">
                    <button type="button" className="hover:text-ink hover:underline" onClick={() => onPick(s.id)}>{s.name}</button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.id} className="border-b border-line last:border-0">
                  <td className="px-3 py-2.5">
                    <p className="font-semibold">{o.project.name}</p>
                    <p className="text-xs text-muted"><span className="font-mono">{o.code}</span> · {o.project.code} · {o.qty} dona
                      {o.project.deadline && <> · <span className={deadlineTone(o.project.deadline) === "bad" ? "text-bad" : ""}>{fmtDate(o.project.deadline)}</span></>}</p>
                  </td>
                  {stations.map((s) => {
                    const op = o.operations.find((x) => x.workstation === s.name);
                    return (
                      <td key={s.id} className="px-2 py-2.5 text-center">
                        {op ? (
                          <span className="inline-grid justify-items-center gap-0.5">
                            {op.blocked ? (
                              <span title="Oldingi bosqichni kutyapti" className="inline-flex items-center gap-1 rounded-full border border-dashed border-line-strong px-2 py-0.5 text-xs text-muted">
                                <Hourglass className="size-3" strokeWidth={1.75} />kutadi{op.qty_done > 0 && <span className="tabular">{op.qty_done}/{op.qty_planned}</span>}
                              </span>
                            ) : (
                              <Pill tone={OP_TONE[op.status]}>{op.qty_done}/{op.qty_planned}{op.qty_scrap > 0 && ` · ${op.qty_scrap}✕`}</Pill>
                            )}
                            {op.checks_failed > 0 && (
                              <span className="inline-flex items-center gap-0.5 text-xs font-semibold text-bad" title="Sifat nazoratida nosozlik">
                                <ShieldAlert className="size-3.5" strokeWidth={1.75} />{op.checks_failed}
                              </span>
                            )}
                            {(op.seconds_spent > 0 || op.running_since.length > 0) && (
                              <span className={`text-xs tabular ${op.running_since.length ? "text-accent-ink" : "text-muted"}`}>
                                {fmtDur(elapsed(op.seconds_spent, op.running_since, now))}
                              </span>
                            )}
                          </span>
                        ) : <span className="text-faint">—</span>}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {open && <OpenNaryadDialog onClose={() => setOpen(false)} />}
    </section>
  );
}

function OpenNaryadDialog({ onClose }: { onClose: () => void }) {
  const list = useCandidates(true);
  const open = useOpenNaryad();
  return (
    <Dialog open onClose={onClose} title="Naryad ochish" width="max-w-lg">
      <p className="text-sm text-muted">«Ishlab chiqarishda» holatidagi, naryadi yo'q loyihalar.</p>
      {list.data?.length === 0 && <Empty>Hammasining naryadi bor.</Empty>}
      <div className="grid gap-2">
        {(list.data ?? []).map((p) => (
          <div key={p.id} className="flex items-center gap-3 rounded-xl border border-line px-3 py-2.5">
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium">{p.name}</p>
              <p className="text-xs text-muted">{p.code}{p.deadline && ` · muddat ${fmtDate(p.deadline)}`}</p>
            </div>
            <Tap tone="primary" size="md" busy={open.isPending && open.variables === p.id}
              onClick={() => open.mutate(p.id, { onSuccess: (wo) => notifyOk(`Naryad ${wo.code} ochildi`), onError: notifyError })}>
              Ochish
            </Tap>
          </div>
        ))}
      </div>
    </Dialog>
  );
}
