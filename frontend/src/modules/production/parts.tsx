// Pieces shared by the Ish doskasi screens: glove-sized buttons and the timer (add-shop-floor-timer-items-docs D1).
import { useEffect, useState, type ReactNode } from "react";

import { Spinner } from "@/components/ui";

const TONE: Record<string, string> = {
  primary: "bg-accent text-white hover:bg-accent-ink",
  ok: "bg-ok text-white hover:opacity-90",
  bad: "bg-bad text-white hover:opacity-90",
  ghost: "border border-line-strong bg-surface text-ink hover:bg-ground",
};
const SIZE = {
  lg: "h-16 w-full gap-2.5 rounded-xl text-lg", // the card's main press: 64 px, the whole cell
  md: "h-12 gap-2 rounded-xl px-5 text-base", // dialog footers, the header, the card's documents
  sq: "size-14 rounded-xl", // +/− of a stepper
};

/** A button sized for gloves (the office Button is 36 px). */
export function Tap({ tone, size = "lg", busy, disabled, onClick, label, className = "", children }: {
  tone: keyof typeof TONE; size?: keyof typeof SIZE; busy?: boolean; disabled?: boolean; onClick: () => void;
  label?: string; className?: string; children: ReactNode;
}) {
  return (
    <button type="button" onClick={onClick} disabled={disabled || busy} aria-label={label}
      className={`press inline-flex shrink-0 items-center justify-center font-semibold disabled:cursor-not-allowed disabled:opacity-50 ${SIZE[size]} ${TONE[tone]} ${className}`}>
      {busy && <Spinner className="size-5" />}{children}
    </button>
  );
}

/** The server's "now" in ms, re-rendering every second while `ticking` (the tablet's own clock may be off). */
export function useServerNow(skew: number, ticking: boolean): number {
  const [, tick] = useState(0);
  useEffect(() => {
    if (!ticking) return;
    const t = window.setInterval(() => tick((x) => x + 1), 1000);
    return () => window.clearInterval(t);
  }, [ticking]);
  return Date.now() + skew;
}

/** Stored seconds plus the stretches still open at `now`. */
export const elapsed = (spent: number, since: string[], now: number) =>
  spent + since.reduce((s, x) => s + Math.max(0, (now - Date.parse(x)) / 1000), 0);

const pad = (n: number) => String(n).padStart(2, "0");
/** 75 → "1:15", 3725 → "1:02:05". */
export function fmtDur(sec: number): string {
  const s = Math.max(0, Math.floor(sec));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
  return h ? `${h}:${pad(m)}:${pad(x)}` : `${m}:${pad(x)}`;
}
