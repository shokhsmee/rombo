// Ish doskasi (add-shop-floor, design D5/D8): the workers' board, tablet-first. Pick the Uchastka (the tablet
// remembers it), see its queue by deadline, press Boshlash / To'xtatish / Tugatish. Big targets, no hover-only
// controls, counts with +/− steppers. Lives outside the office Shell in its own minimal frame.
import dayjs from "dayjs";
import { CirclePause, CirclePlay, CircleCheck, LayoutGrid, LogOut, Minus, Plus, Radio, TriangleAlert, Undo2, UserRound } from "lucide-react";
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

import { useBoard, useCandidates, useOpenNaryad, usePress, type Board, type Card, type OpStatus, type OverviewOrder } from "./api";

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
          <Tap tone="ghost" size="md" onClick={() => { logout(); navigate("/login"); }}>
            <LogOut className="size-4" strokeWidth={1.75} /> Chiqish
          </Tap>
        </div>
      </header>
      <main className="min-w-0 flex-1 px-4 py-4 md:px-6">{children}</main>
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
        <Overview orders={data.orders} onPick={setStation} stations={data.workstations} />
      ) : (
        <section className="grid gap-2">
          <h2 className="t-h2">{current?.name} — navbat <span className="text-muted">({data.queue.length})</span></h2>
          {data.queue.length === 0 ? <Empty>Bu uchastkada navbat bo'sh.</Empty> : (
            <div className="grid gap-3 lg:grid-cols-2">
              {data.queue.filter((c) => !c.mine).map((c) => <OpCard key={c.id} card={c} board={data} />)}
            </div>
          )}
        </section>
      )}
    </div>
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
      {board.workstations.map((w) => item(w.id, w.name, w.queue > 0 && (
        <span className={`rounded-full px-2 py-0.5 text-xs tabular ${value === w.id ? "bg-on-ink/20" : w.running ? "bg-accent-soft text-accent-ink" : "bg-sunk text-muted"}`}>{w.queue}</span>
      )))}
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

function OpCard({ card, board, highlight }: { card: Card; board: Board; highlight?: boolean }) {
  const can = useCan("shop_floor");
  const press = usePress();
  const [dialog, setDialog] = useState<"pause" | "finish" | null>(null);
  const wo = card.work_order;
  const p = wo.project;
  // the previous stage has handed over no more than this one already used: workers may be waiting on it
  const prevBehind = !!card.prev && card.prev.qty_done < card.prev.qty_planned && card.prev.qty_done <= card.qty_done + card.qty_scrap;
  const start = () => press.mutate({ id: card.id, verb: "start" }, {
    onSuccess: () => notifyOk(`Boshlandi: ${wo.code} · ${card.workstation.name}`), onError: notifyError });

  return (
    <article className={`grid gap-3 rounded-2xl border bg-surface p-4 shadow-card ${highlight ? "border-accent ring-2 ring-accent/20" : "border-line"}`}>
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
      {wo.items_text && <p className="text-base">{wo.items_text}</p>}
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
        {card.prev && (
          <p className={`text-sm ${prevBehind ? "text-warn" : "text-muted"}`}>
            Oldingi: {card.prev.name} {card.prev.qty_done} / {card.prev.qty_planned}
          </p>
        )}
      </div>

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
            <Tap tone="ok" onClick={() => setDialog("finish")}><CircleCheck className="size-6" strokeWidth={1.75} /> Tugatish</Tap>
          </div>
        ) : (
          <Tap tone="primary" busy={press.isPending} disabled={!board.worker || card.qty_left === 0} onClick={start}>
            <CirclePlay className="size-6" strokeWidth={1.75} /> {card.status === "paused" ? "Davom ettirish" : "Boshlash"}
          </Tap>
        )
      )}
      {dialog === "finish" && <FinishDialog card={card} onClose={() => setDialog(null)} />}
      {dialog === "pause" && <PauseDialog card={card} reasons={board.pause_reasons} onClose={() => setDialog(null)} />}
    </article>
  );
}

const TONE: Record<string, string> = {
  primary: "bg-accent text-white hover:bg-accent-ink",
  ok: "bg-ok text-white hover:opacity-90",
  ghost: "border border-line-strong bg-surface text-ink hover:bg-ground",
};
const SIZE = {
  lg: "h-16 w-full gap-2.5 rounded-xl text-lg", // the card's main press: 64 px, the whole cell
  md: "h-12 gap-2 rounded-xl px-5 text-base", // dialog footers, the header
  sq: "size-14 rounded-xl", // +/− of a stepper
};

/** A button sized for gloves (the office Button is 36 px). */
function Tap({ tone, size = "lg", busy, disabled, onClick, label, children }: {
  tone: keyof typeof TONE; size?: keyof typeof SIZE; busy?: boolean; disabled?: boolean; onClick: () => void;
  label?: string; children: ReactNode;
}) {
  return (
    <button type="button" onClick={onClick} disabled={disabled || busy} aria-label={label}
      className={`press inline-flex shrink-0 items-center justify-center font-semibold disabled:cursor-not-allowed disabled:opacity-50 ${SIZE[size]} ${TONE[tone]}`}>
      {busy && <Spinner className="size-5" />}{children}
    </button>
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

function FinishDialog({ card, onClose }: { card: Card; onClose: () => void }) {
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
  const [reason, setReason] = useState(reasons[0]?.value ?? "");
  const [done, setDone] = useState(0);
  const [scrap, setScrap] = useState(0);
  const submit = () => press.mutate({ id: card.id, verb: "pause", body: { qty_done: done, qty_scrap: scrap, reason } }, {
    onSuccess: () => { notifyOk("To'xtatildi"); onClose(); },
  });
  return (
    <Dialog open onClose={onClose} title={`To'xtatish — ${card.workstation.name}`} width="max-w-lg"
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
      <Stepper label="Shu paytgacha tayyor" value={done} onChange={(v) => setDone(Math.min(v, card.qty_left - scrap))} max={card.qty_left} />
      <Stepper label="Brak (yaroqsiz)" value={scrap} onChange={(v) => setScrap(Math.min(v, card.qty_left - done))} max={card.qty_left} tone="text-bad" />
      <ErrorNote error={press.error ? apiError(press.error).message : null} />
    </Dialog>
  );
}

// ------------------------------------------------------------------ overview (the master's view)

function Overview({ orders, stations, onPick }: { orders: OverviewOrder[]; stations: Board["workstations"]; onPick: (id: number) => void }) {
  const can = useCan("shop_floor");
  const [open, setOpen] = useState(false);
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
                        {op ? <Pill tone={OP_TONE[op.status]}>{op.qty_done}/{op.qty_planned}{op.qty_scrap > 0 && ` · ${op.qty_scrap}✕`}</Pill> : <span className="text-faint">—</span>}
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
