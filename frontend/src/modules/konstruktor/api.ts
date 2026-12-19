import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api";
import { crudResource } from "@/lib/crud";
import { download } from "@/lib/download";
import type { RefShort } from "@/modules/projects/api";

import type { Design } from "./design";

export type RoleUnit = "bars" | "m" | "m2" | "pcs";
export type RoleChoice = { value: string; label: string; unit: RoleUnit };

export type SystemItem = {
  id?: number; role: string; price_list_item: number; factor: string; round_up: boolean;
  name?: string; unit?: string; price?: string; role_unit?: RoleUnit;
};

export type SystemListItem = {
  id: number; name: string; price_list: { id: number; name: string; currency: "USD" | "UZS" };
  product_type: RefShort | null; bar_length_mm: string; is_active: boolean; needs_check: boolean; constructions_count: number;
};

export const PARAMS = [
  "frame_width", "mullion_width", "sash_width", "weld_allowance", "mullion_allowance", "sash_overlap",
  "glass_deduction_fixed", "glass_deduction_sash", "bead_allowance", "slide_overlap", "shtulp_gap", "shtulp_deduction",
  "reinforcement_deduction", "sill_overhang",
] as const;
export type ParamKey = (typeof PARAMS)[number];
/** Sash outer size the hardware allows; 0 = no limit. */
export const LIMITS = ["sash_min_width", "sash_max_width", "sash_min_height", "sash_max_height"] as const;
export type LimitKey = (typeof LIMITS)[number];

export type ProfileSystem = SystemListItem & Record<ParamKey | LimitKey, string> & {
  price_list_id: number; product_type_id: number | null; kerf_mm: string; trim_mm: string; junk_pct: string;
  default_glass_id: number | null; notes: string; items: SystemItem[]; updated_at: string;
  offcuts_enabled: boolean; offcut_min_mm: string;
};

export const systemsApi = crudResource<SystemListItem, ProfileSystem, Record<string, unknown>>("konstruktor/systems");

export function useRoles() {
  return useQuery({
    queryKey: ["konstruktor", "roles"],
    queryFn: async () => (await api.get<RoleChoice[]>("/konstruktor/systems/roles/")).data,
    staleTime: Infinity,
  });
}

export type SystemCopy = {
  system: SystemListItem; guessed: { role: string; from: string; to: string }[]; missing: { role: string; from: string }[];
};

/** The system's numbers on another price list: lines found by name, then by kind. */
export function useCopySystem(id: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: { price_list_id: number; name: string }) =>
      (await api.post<SystemCopy>(`/konstruktor/systems/${id}/copy/`, body)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: systemsApi.keys.all }),
  });
}

// ------------------------------------------------------------------ engine output

export type LambriStrips = { width: number; dir: "h" | "v"; strips: number; length: number; last: number };
export type EnginePiece = { role: string; length: number; label: string };
export type EngineCell = {
  n: number; path: string; x: number; y: number; w: number; h: number; opening: [number, number];
  fill: string; sash: { type: string; hinge: string } | null; glass?: [number, number]; sash_size?: [number, number];
};
/** The design can be made, but someone should look at it. `path` = the cell it is about. */
export type EngineWarning = { path: string; code: string; text: string };
export type EngineResult = {
  w: number; h: number; area_m2: number; pieces: EnginePiece[];
  glass: { cell: number; panel?: number; item: number | null; w: number; h: number; m2: number; arched?: boolean;
    grid?: { rows: number; cols: number; kind: string } }[];
  /** `lambri`: the strips of a lambri filling (add-section-sizes-and-lambri); `last` = the width the last one is cut to */
  fills: { cell: number; panel?: number; fill: string; w: number; h: number; m2: number; lambri?: LambriStrips }[];
  cells: EngineCell[]; counts: Record<string, number>; lengths_m: Record<string, number>;
  warnings?: EngineWarning[]; // none on constructions saved before adopt-profstroy-builder step 2
  /** add-quote-sheet-lines Part B: only when the design has them */
  arch?: { h: number; radius: number; length: number }; outer?: [number, number];
};

export type PriceLine = {
  item_id: number; name: string; unit: string; price: string; qty: string; sum: string;
  price_list_id: number; from: string[]; bars: boolean;
};
/** A stored offcut a bar of the plan is sawn from (add-profile-offcuts). */
export type StockBar = { id: number; code: string; name: string; length: number };
export type CutPlan = {
  item: string; count: number; bar_length: number; total_length: number; waste_pct: number;
  /** stored offcuts sawn / reserved but no piece fits; absent on plans made before offcuts */
  stock_used?: number; stock_unused?: number[];
  /** saw kerf and end trim of the system, mm (plans made after add-profile-offcuts) */
  kerf?: number; trim?: number;
  bars: { pieces: EnginePiece[]; used: number; offcut: number; stock?: StockBar }[];
};
export type Priced = {
  lines: PriceLine[]; cut: Record<string, CutPlan>; unmapped: { label: string; qty: string; unit: string }[];
  totals: Record<string, string>; area_m2: string; count: number;
};
/** Free offcuts of one profile and length the drawing's pieces fit: a hint, it changes nothing. */
export type OffcutHint = { item: number; item_name: string; length_mm: number; count: number };
export type Preview = Priced & { result: EngineResult; offcuts: OffcutHint[] };

// ------------------------------------------------------------------ profile offcuts (add-profile-offcuts)

export type OffcutStatus = "free" | "reserved" | "used" | "written_off";
export const OFFCUT_STATUS: Record<OffcutStatus, string> = {
  free: "Bo'sh", reserved: "Band", used: "Ishlatilgan", written_off: "Hisobdan chiqarilgan",
};
type ProjectRef = { id: number; code: string; name: string } | null;
export type Offcut = {
  id: number; code: string; item_id: number; item_name: string; name: string; length_mm: string; status: OffcutStatus;
  source_project: ProjectRef; reserved_for: ProjectRef; written_off_at: string | null; notes: string;
  created_at: string; updated_at: string;
};
/** Leftovers of one profile and length in the Loyiha's cut: `left` may still be kept. */
export type KeepGroup = { item: number; item_name: string; length_mm: number; count: number; kept: number; left: number };
export type OfferedOffcut = { id: number; code: string; name: string; item: number; item_name: string; length_mm: number; source: string };
export type OffcutsBlock = {
  /** `saves`: new bars fewer if this one is used too (0 = it fits, but no bar is saved) */
  keep_open: boolean; reserve_open: boolean; keepable: KeepGroup[]; offered: (OfferedOffcut & { saves: number })[];
  reserved: (OfferedOffcut & { in_plan: boolean })[];
};
export type ProjectSummary = Priced & { offcuts: OffcutsBlock };

export const offcutsApi = crudResource<Offcut, Offcut, Record<string, unknown>>("konstruktor/offcuts");

export type OffcutProfile = { id: number; name: string; price_list: string; systems: string[] };

/** Profiles a piece can be added for by hand: cut from bars in some profile system. */
export function useOffcutProfiles(enabled = true) {
  return useQuery({
    queryKey: ["konstruktor/offcuts", "profiles"],
    queryFn: async () => (await api.get<OffcutProfile[]>("/konstruktor/offcuts/profiles/")).data,
    enabled,
    staleTime: 60_000,
  });
}

function useInvalidateOffcuts() {
  const qc = useQueryClient();
  const project = useInvalidateProject();
  return () => { qc.invalidateQueries({ queryKey: ["konstruktor/offcuts"] }); project(); };
}

export function useOffcutWriteOff() {
  const invalidate = useInvalidateOffcuts();
  return useMutation({
    mutationFn: async (id: number) => (await api.post<Offcut>(`/konstruktor/offcuts/${id}/write-off/`)).data,
    onSuccess: invalidate,
  });
}

export function useKeepOffcuts(projectId: number) {
  const invalidate = useInvalidateOffcuts();
  return useMutation({
    mutationFn: async (rows: { item: number; length_mm: number; qty: number; name: string }[]) =>
      (await api.post<{ created: Offcut[] }>(`/konstruktor/projects/${projectId}/offcuts/keep/`, { rows })).data.created,
    onSuccess: invalidate,
  });
}

/** "Ishlatish" / "Bo'shatish": reserve a stored offcut for the Loyiha's cut, or free it. */
export function useReserveOffcut(projectId: number) {
  const invalidate = useInvalidateOffcuts();
  return useMutation({
    mutationFn: async ({ id, release }: { id: number; release?: boolean }) =>
      (await api.post<Offcut>(`/konstruktor/projects/${projectId}/offcuts/${id}/${release ? "release" : "reserve"}/`)).data,
    onSuccess: invalidate,
  });
}

// ------------------------------------------------------------------ variants (add-quote-sheet-lines C1)

/** The Loyiha's constructions in some systems, cut and priced now. `total` is null when something can't be made,
 *  or when the lists are in two currencies and the Loyiha has no USD rate (then `totals` has each sum). */
export type VariantColumn = {
  id: number | null; name: string; total: string | null; per_m2: string | null; totals: Record<string, string>;
  area_m2: string | null; diff?: string | null; systems: string[]; needs_check: string[]; notes: string[];
  errors: { construction_id: number | null; code: string; text: string }[];
  items: { construction_id: number; code: string; name: string; count: number; system_id: number; system: string }[];
  lines: PriceLine[]; unmapped: { label: string; qty: string; unit: string }[];
  /** {currency: sum} of the hand-typed hisob-kitob lines, already in the total */
  typed: Record<string, string>;
};
export type Comparison = {
  currency: "UZS" | "USD"; usd_rate: string | null; locked: boolean; max: number; current: VariantColumn; variants: VariantColumn[];
};
export type VariantInput = { name?: string; lines?: { construction_id: number; system_id: number }[] };

// under "projects": the USD rate, the status and the hisob-kitob all change what the columns say
const variantsKey = (projectId: number) => ["projects", "variants", projectId];

export function useVariants(projectId: number) {
  return useQuery({
    queryKey: variantsKey(projectId),
    queryFn: async () => (await api.get<Comparison>(`/konstruktor/projects/${projectId}/variants/`)).data,
    enabled: !!projectId,
  });
}

export function useVariantActions(projectId: number) {
  const qc = useQueryClient();
  const invalidate = useInvalidateProject();
  const url = `/konstruktor/projects/${projectId}/variants/`;
  const put = (c: Comparison) => {
    qc.setQueryData(variantsKey(projectId), c);
    qc.invalidateQueries({ queryKey: ["chatter", "projects.project", projectId] });
  };
  return {
    save: useMutation({
      mutationFn: async ({ id, ...body }: VariantInput & { id?: number }) =>
        (id ? await api.patch<Comparison>(`${url}${id}/`, body) : await api.post<Comparison>(url, body)).data,
      onSuccess: put,
    }),
    remove: useMutation({ mutationFn: async (id: number) => api.delete(`${url}${id}/`), onSuccess: invalidate }),
    choose: useMutation({
      mutationFn: async (id: number) =>
        (await api.post<Comparison & { chosen_notes: string[]; other_calcs: string[] }>(`${url}${id}/choose/`)).data,
      onSuccess: invalidate,
    }),
  };
}

// ------------------------------------------------------------------ constructions

export type Construction = {
  id: number; code: string; project_id: number; system_id: number; system: { id: number; name: string; price_list_id: number };
  /** the Loyiha it belongs to: shown on the drawings list */
  project: { id: number; code: string; name: string; status: string; client: { id: number; name: string } };
  product_type_id: number | null; product_type: RefShort | null; name: string; sort_order: number; count: number;
  design: Design; result: EngineResult; area_m2: string; size_label: string; notes: string; updated_at: string;
};

export type ConstructionInput = Partial<Pick<Construction, "project_id" | "system_id" | "product_type_id" | "name" | "count" | "design" | "notes" | "sort_order">>;

const cons = crudResource<Construction, Construction, ConstructionInput>("konstruktor/constructions");

export const constructionsApi = {
  ...cons,
  useOfProject(projectId: number | undefined) {
    return useQuery({
      queryKey: ["konstruktor/constructions", "project", projectId],
      queryFn: async () => (await api.get<{ items: Construction[] }>("/konstruktor/constructions/", { params: { project: projectId, size: 100 } })).data.items,
      enabled: !!projectId,
    });
  },
};

export function usePreview() {
  return useMutation({
    mutationFn: async (body: { system_id: number; design: Design; count: number }) =>
      (await api.post<Preview>("/konstruktor/constructions/preview/", body)).data,
  });
}

/** What becomes equal between the parts of a split. */
export type EqualiseBy = "glass" | "opening" | "axis";

export function useEqualise() {
  return useMutation({
    mutationFn: async (body: { system_id: number; design: Design; path: string; by: EqualiseBy }) =>
      (await api.post<{ design: Design }>("/konstruktor/constructions/equalise/", body)).data.design,
  });
}

export function useProjectSummary(projectId: number | undefined, enabled = true) {
  return useQuery({
    queryKey: ["konstruktor/constructions", "summary", projectId],
    queryFn: async () => (await api.get<ProjectSummary>(`/konstruktor/projects/${projectId}/summary/`)).data,
    enabled: !!projectId && enabled,
  });
}

/** After any construction write the Loyiha (items, amount, chatter) and its calcs changed too. */
export function useInvalidateProject() {
  const qc = useQueryClient();
  return () => {
    qc.invalidateQueries({ queryKey: ["konstruktor/constructions"] });
    qc.invalidateQueries({ queryKey: ["projects"] });
    qc.invalidateQueries({ queryKey: ["chatter"] });
  };
}

export function useFillCalc(projectId: number) {
  const invalidate = useInvalidateProject();
  return useMutation({
    mutationFn: async () => (await api.post<{ calcs: { id: number; title: string; total: string }[] }>(`/konstruktor/projects/${projectId}/fill-calc/`)).data,
    onSuccess: invalidate,
  });
}

export function useDuplicate() {
  const invalidate = useInvalidateProject();
  return useMutation({
    mutationFn: async (id: number) => (await api.post<Construction>(`/konstruktor/constructions/${id}/duplicate/`)).data,
    onSuccess: invalidate,
  });
}

/** Size rows on a drawing: every part, the outer size only, or nothing. */
export type DimRows = "all" | "overall" | "none";

/** The drawing PDF with the workshop data: the whole Loyiha, or one construction. */
export function useDownloadDrawing(projectId: number) {
  return useMutation({
    mutationFn: ({ construction, dims = "all" }: { construction?: number; dims?: DimRows }) =>
      download(`/konstruktor/projects/${projectId}/drawing/`, { construction, dims }, "Chizma.pdf"),
  });
}
