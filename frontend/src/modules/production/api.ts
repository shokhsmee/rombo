// Ish doskasi (add-shop-floor, add-shop-floor-timer-items-docs): the board a tablet reads, the three buttons, the
// order's documents and the Uchastka's instructions. Every query lives under ["production"], which lib/live.ts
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
};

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
  }[];
};

export type StationFile = { id: number; name: string; size: number };
export type Station = {
  id: number; name: string; queue: number; running: number; instructions: string; files: StationFile[];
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
