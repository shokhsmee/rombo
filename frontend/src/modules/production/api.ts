// Ish doskasi (add-shop-floor): the board a tablet reads and the three buttons. Every query lives under
// ["production"], which lib/live.ts refreshes on a {"type": "shop_floor"} push.
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";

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
  prev: { name: string; qty_done: number; qty_planned: number } | null;
  work_order: { id: number; code: string; status: string; qty: number; items_text: string; notes: string; project: ProjectRef };
  workers: { id: number; name: string; since: string }[];
  mine: { since: string } | null;
};

export type OverviewOrder = {
  id: number; code: string; status: string; status_label: string; qty: number; items_text: string; project: ProjectRef;
  operations: { id: number; workstation: string; status: OpStatus; qty_done: number; qty_scrap: number; qty_planned: number }[];
};

export type Board = {
  workstations: { id: number; name: string; queue: number; running: number }[];
  worker: { id: number; name: string } | null;
  mine: Card[];
  queue: Card[];
  orders: OverviewOrder[];
  pause_reasons: { value: string; label: string }[];
};

export function useBoard(workstation: number | null) {
  return useQuery({
    queryKey: ["production", "board", workstation],
    queryFn: async () => (await api.get<Board>("/production/board/", { params: workstation ? { workstation } : {} })).data,
    placeholderData: keepPreviousData,
    refetchInterval: 60_000, // the socket refreshes on every press; this only covers a dropped socket
  });
}

export type PressBody = { qty_done?: number; qty_scrap?: number; reason?: string; note?: string };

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
