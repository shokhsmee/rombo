import { useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import { crudResource } from "@/lib/crud";
import type { RefShort } from "@/modules/projects/api";

export type PriceItem = { id?: number; name: string; unit: string; price: string; is_active: boolean };

export type PriceListItem = {
  id: number;
  name: string;
  product_type: RefShort | null;
  bar_length_m: string | null;
  currency: "UZS" | "USD";
  is_active: boolean;
  /** loaded from the workshop's file and not checked yet */
  needs_check: boolean;
  items_count: number;
};

export type PriceList = PriceListItem & { product_type_id: number | null; notes: string; items: PriceItem[]; updated_at: string };

export type PriceListInput = Partial<Omit<PriceList, "id" | "product_type" | "items_count" | "updated_at">>;

export const pricingApi = crudResource<PriceListItem, PriceList, PriceListInput>("pricing");

// ------------------------------------------------------------------ the workshop's workbook (add-quote-sheet-lines C2)

export type SheetBlock = {
  key: string; sheet: string; title: string; name: string; exists: boolean; date: string | null; currency: "UZS" | "USD";
  bar_length_m: string | null; is_system: boolean; lines: { name: string; unit: string; price: string; problem: string }[];
};
export type SheetPick = { key: string; name: string; currency: "UZS" | "USD" };

const form = (file: File, picks?: SheetPick[]) => {
  const body = new FormData();
  body.append("file", file);
  if (picks) body.append("picks", JSON.stringify(picks));
  return body;
};

export function useReadSheet() {
  return useMutation({
    mutationFn: async (file: File) => (await api.post<{ blocks: SheetBlock[] }>("/pricing/sheet/read/", form(file))).data.blocks,
  });
}

export function useLoadSheet() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({ file, picks }: { file: File; picks: SheetPick[] }) =>
      (await api.post<{ created: PriceListItem[] }>("/pricing/sheet/load/", form(file, picks))).data.created,
    onSuccess: () => qc.invalidateQueries({ queryKey: pricingApi.keys.all }),
  });
}
