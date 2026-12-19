import type { StatusMap } from "@/components/Status";

import type { ProjectStatus } from "./api";

export const STATUS: StatusMap<ProjectStatus> = {
  draft: { label: "Qoralama", tone: "neutral" },
  measured: { label: "O'lchov olindi", tone: "neutral" },
  offered: { label: "Taklif berildi", tone: "info" },
  confirmed: { label: "Tasdiqlangan", tone: "accent" },
  procurement: { label: "Xaridda", tone: "warn" },
  production: { label: "Ishlab chiqarishda", tone: "info" },
  ready: { label: "Tayyor", tone: "done" },
  part_delivered: { label: "Qisman yetkazildi", tone: "done" },
  delivered: { label: "Yetkazildi", tone: "ok" },
  closed: { label: "Yopildi", tone: "neutral" },
  cancelled: { label: "Bekor qilindi", tone: "bad" },
};

/** Main path shown in the status track (cancelled is shown on its own). */
export const PIPELINE: ProjectStatus[] = [
  "draft", "measured", "offered", "confirmed", "procurement", "production", "ready", "part_delivered", "delivered", "closed",
];

/** Production data may still change (backend EDITABLE_STATUSES). */
export const EDITABLE: ProjectStatus[] = ["draft", "measured", "offered", "confirmed"];

/** Sold and not handed over in full yet (backend OPEN_STATUSES). */
export const ACTIVE: ProjectStatus[] = ["confirmed", "procurement", "production", "ready", "part_delivered"];

/** Steps a Loyiha may skip. */
export const OPTIONAL: ProjectStatus[] = ["measured", "offered", "part_delivered"];

/** The steps shown on a Loyiha: the ones that may be skipped appear only around their time. */
export const trackOf = (status: ProjectStatus): ProjectStatus[] => PIPELINE.filter((s) =>
  s === status || !(["measured", "offered"].includes(s) ? status === "confirmed" || !EDITABLE.includes(status)
    : s === "part_delivered" && status !== "ready"));

export const FINISHED: ProjectStatus[] = ["delivered", "closed", "cancelled"];

/** Verb for the button that moves to a status. */
export const ACTION_LABEL: Record<ProjectStatus, string> = {
  draft: "Qoralamaga qaytarish",
  measured: "O'lchov olindi",
  offered: "Taklif berildi",
  confirmed: "Tasdiqlash",
  procurement: "Xaridga o'tkazish",
  production: "Ishlab chiqarishga",
  ready: "Tayyor",
  part_delivered: "Qisman yetkazildi",
  delivered: "Yetkazildi",
  closed: "Yopish",
  cancelled: "Bekor qilish",
};
