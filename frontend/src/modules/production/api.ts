// Ish doskasi (add-shop-floor, add-shop-floor-timer-items-docs, add-shop-floor-stages): the board a tablet reads,
// the three buttons, the order's documents, the Uchastka's instructions, start rules and Sifat nazorati. Every query lives under ["production"], which lib/live.ts
// refreshes on a {"type": "shop_floor"} push.
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Design } from "@/modules/konstruktor/design";
import type { EngineResult } from "@/modules/konstruktor/api";
import { mimeOf, type FileRef } from "@/modules/projects/api";
import type { Widths } from "@/modules/konstruktor/WindowDrawing";

export type OpStatus = "pending" | "running" | "paused" | "done";
export type ProjectRef = { id: number; code: string | null; name: string; deadline: string | null };

export type Card = {
  id: number;
  status: OpStatus;
  status_label: string;
  workstation: { id: number; name: string };
  sequence: number;
  qty_planned: number;
  qty_done: number;
  qty_scrap: number;
  qty_left: number;
  /** worker-seconds of closed time logs; the clock adds the open stretches of `workers` */
  seconds_spent: number;
  items: CardItem[];
  prev: { name: string; qty_done: number; qty_planned: number } | null;
  work_order: { id: number; code: string; status: string; qty: number; items_text: string; notes: string; project: ProjectRef };
  workers: { id: number; name: string; since: string }[];
  mine: { since: string } | null;
  /** start rule met (add-shop-floor-stages D1); else `waiting` says why: "Kutilmoqda: Kesish 2/5" */
  ready: boolean;
  waiting: string;
  /** pieces handed over and not used yet (`after_previous`); null = no cap */
  arrived: number | null;
  checks: QualityCheck[];
};

export type StartRule = "free" | "after_previous" | "after_previous_done";
export const START_RULES: { value: StartRule; label: string; about: string }[] = [
  { value: "free", label: "Darhol", about: "Naryad ochilishi bilan navbatga tushadi va boshlash mumkin." },
  { value: "after_previous", label: "Oldingi topshirgach",
    about: "Oldingi bosqich bir nechta dona topshirganda boshlanadi; kelgan donadan ko'p yozib bo'lmaydi." },
  { value: "after_previous_done", label: "Oldingi tugagach", about: "Faqat oldingi bosqich to'liq tugagandan keyin." },
];
export const startRuleLabel = (r: StartRule) => START_RULES.find((x) => x.value === r)?.label ?? r;

export type CheckKind = "check" | "measure";
export type CheckResult = "" | "pass" | "fail";
/** A bosqich's Sifat nazorati line: a copy of the Uchastka's template or a one-off. */
export type QualityCheck = {
  id: number; title: string; kind: CheckKind; unit: string; min_value: number | null; max_value: number | null;
  required: boolean; result: CheckResult; value: number | null; note: string; checked_by: string | null;
  checked_at: string | null; one_off: boolean;
};

/** "0–2 mm", "≥ 5 mm", "" */
export function limitsText(c: { unit: string; min_value: number | string | null; max_value: number | string | null }): string {
  const lo = c.min_value === null || c.min_value === "" ? null : Number(c.min_value);
  const hi = c.max_value === null || c.max_value === "" ? null : Number(c.max_value);
  const rng = lo !== null && hi !== null ? `${lo}–${hi}` : lo !== null ? `≥ ${lo}` : hi !== null ? `≤ ${hi}` : "";
  return [rng, c.unit].filter(Boolean).join(" ");
}

export const outOfLimits = (c: QualityCheck, v: number) =>
  (c.min_value !== null && v < c.min_value) || (c.max_value !== null && v > c.max_value);

/** Item 1…n of the naryad with this bosqich's counts. */
export type CardItem = {
  id: number; no: number; label: string; size_label: string; qty: number;
  qty_done: number; qty_scrap: number; qty_left: number; has_drawing: boolean;
};

export type OverviewOrder = {
  id: number; code: string; status: string; status_label: string; qty: number; items_text: string; project: ProjectRef;
  operations: {
    id: number; workstation: string; status: OpStatus; qty_done: number; qty_scrap: number; qty_planned: number;
    seconds_spent: number; running_since: string[];
    /** waiting for the previous stage (start rule) */
    blocked: boolean; checks_failed: number; checks_open: number;
  }[];
};

export type StationFile = { id: number; name: string; size: number };
export type Station = {
  /** queue = cards that can start now; waiting = held by the start rule */
  id: number; name: string; start_rule: StartRule; queue: number; waiting: number; running: number;
  instructions: string; files: StationFile[];
};

export type Board = {
  now: string;
  /** server clock − this tablet's clock, ms, when the board was read */
  skew: number;
  workstations: Station[];
  worker: { id: number; name: string } | null;
  mine: Card[];
  queue: Card[];
  orders: OverviewOrder[];
  pause_reasons: { value: string; label: string }[];
};

export function useBoard(workstation: number | null) {
  return useQuery({
    queryKey: ["production", "board", workstation],
    queryFn: async () => {
      const data = (await api.get<Board>("/production/board/", { params: workstation ? { workstation } : {} })).data;
      return { ...data, skew: Date.parse(data.now) - Date.now() };
    },
    placeholderData: keepPreviousData,
    refetchInterval: 60_000, // the socket refreshes on every press; this only covers a dropped socket
  });
}

export type ItemCount = { item: number; qty_done: number; qty_scrap: number };
export type PressBody = { qty_done?: number; qty_scrap?: number; reason?: string; note?: string; items?: ItemCount[] };

/** Boshlash / To'xtatish / Tugatish. */
export function usePress() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ id, verb, body }: { id: number; verb: "start" | "pause" | "finish"; body?: PressBody }) =>
      (await api.post(`/production/operations/${id}/${verb}/`, body ?? {})).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["production"] }),
  });
}

export function useCandidates(enabled: boolean) {
  return useQuery({
    queryKey: ["production", "candidates"],
    queryFn: async () => (await api.get<ProjectRef[]>("/production/work-orders/candidates/")).data,
    enabled,
  });
}

export function useOpenNaryad() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (projectId: number) => (await api.post<{ code: string }>("/production/work-orders/", { project_id: projectId })).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["production"] }),
  });
}

// ------------------------------------------------------------------ documents (add-shop-floor-timer-items-docs D4)

export type DocItem = {
  id: number; no: number; label: string; size_label: string; qty: number;
  construction: {
    id: number; code: string | null; name: string; system: string; design: Design; result: EngineResult; notes: string;
    widths: Widths;
  } | null;
};
export type Docs = {
  id: number; code: string; project: ProjectRef; notes: string; items: DocItem[];
  files: StationFile[]; glass_names: Record<string, string>;
};

export function useDocs(workOrderId: number) {
  return useQuery({
    queryKey: ["production", "docs", workOrderId],
    queryFn: async () => (await api.get<Docs>(`/production/work-orders/${workOrderId}/docs/`)).data,
  });
}

/** A stored file as a blob URL for the viewer (the caller revokes it). */
export async function fileUrl(path: string, f: FileRef): Promise<string> {
  const { data } = await api.get<Blob>(path, { responseType: "blob" });
  const type = data.type && data.type !== "application/octet-stream" ? data.type : mimeOf(f.name);
  return URL.createObjectURL(type === data.type ? data : new Blob([data], { type }));
}

export const orderFilePath = (workOrderId: number, f: FileRef) => `/production/work-orders/${workOrderId}/files/${f.id}/`;
export const stationFilePath = (stationId: number, f: FileRef) => `/production/workstations/${stationId}/files/${f.id}/`;

/** Instructions of an Uchastka: the text and its PDF / photos (`shop_floor` create). */
export function useStationDocs(stationId: number) {
  const qc = useQueryClient();
  const refresh = () => qc.invalidateQueries({ queryKey: ["production"] });
  const save = useMutation({
    mutationFn: async (instructions: string) => api.patch(`/production/workstations/${stationId}/`, { instructions }),
    onSuccess: refresh,
  });
  const upload = useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return api.post(`/production/workstations/${stationId}/files/`, fd);
    },
    onSuccess: refresh,
  });
  const remove = useMutation({
    mutationFn: async (fileId: number) => api.delete(`/production/workstations/${stationId}/files/${fileId}/`),
    onSuccess: refresh,
  });
  return { save, upload, remove };
}

// ------------------------------------------------------------------ Sifat nazorati on the card (add-shop-floor-stages D3)

export type CheckBody = { result?: CheckResult; value?: number | null; note?: string };
export type NewCheck = {
  title: string; kind: CheckKind; unit?: string; min_value?: number | null; max_value?: number | null; required: boolean;
};

export function useCheckActions(operationId: number) {
  const qc = useQueryClient();
  const refresh = () => qc.invalidateQueries({ queryKey: ["production"] });
  const record = useMutation({
    mutationFn: async ({ id, body }: { id: number; body: CheckBody }) =>
      (await api.post<QualityCheck>(`/production/operations/${operationId}/checks/${id}/`, body)).data,
    onSuccess: refresh,
  });
  const add = useMutation({
    mutationFn: async (body: NewCheck) => (await api.post<QualityCheck>(`/production/operations/${operationId}/checks/`, body)).data,
    onSuccess: refresh,
  });
  return { record, add };
}

// ------------------------------------------------------------------ Sozlamalar → Bosqichlar (add-shop-floor-stages D4)

export type CheckTemplate = {
  id?: number; title: string; kind: CheckKind; unit: string; min_value: string | null; max_value: string | null;
  required: boolean;
};
export type Workstation = {
  id: number; name: string; sort_order: number; is_active: boolean; start_rule: StartRule; start_rule_label: string;
  instructions: string; checks: CheckTemplate[]; files: (StationFile & { created_at: string })[];
};
export type WorkstationInput = Omit<Workstation, "id" | "start_rule_label" | "files">;

export function useWorkstations() {
  return useQuery({
    queryKey: ["production", "workstations"],
    queryFn: async () => (await api.get<Workstation[]>("/production/workstations/")).data,
  });
}

export function useWorkstation(id: string | undefined) {
  return useQuery({
    queryKey: ["production", "workstations", id],
    queryFn: async () => (await api.get<Workstation>(`/production/workstations/${id}/`)).data,
    enabled: !!id,
  });
}

export function useWorkstationActions() {
  const qc = useQueryClient();
  const refresh = () => qc.invalidateQueries({ queryKey: ["production"] });
  const save = useMutation({
    mutationFn: async ({ id, data }: { id?: number; data: Partial<WorkstationInput> }) =>
      (id ? await api.patch<Workstation>(`/production/workstations/${id}/`, data)
        : await api.post<Workstation>("/production/workstations/", data)).data,
    onSuccess: refresh,
  });
  const remove = useMutation({
    mutationFn: async (id: number) => api.delete(`/production/workstations/${id}/`),
    onSuccess: refresh,
  });
  const reorder = useMutation({
    mutationFn: async (ids: number[]) => (await api.post<Workstation[]>("/production/workstations/reorder/", { ids })).data,
    onSuccess: (rows) => { qc.setQueryData(["production", "workstations"], rows); return refresh(); },
  });
  return { save, remove, reorder };
}
