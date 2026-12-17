// Chizmalar: every construction of every Loyiha in one list, and the way to start a drawing from the menu
// (add-drawings-menu). A drawing always belongs to a Loyiha: "Yangi chizma" picks one or creates a draft.
import { Plus } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { useCan } from "@/auth/AuthProvider";
import { DataTable, Toolbar, type Column } from "@/components/DataTable";
import { PageHeader } from "@/components/PageHeader";
import { SearchInput } from "@/components/SearchInput";
import { Button, Select } from "@/components/ui";
import { useListParams } from "@/hooks/useListParams";
import { fmtDate } from "@/lib/format";

import { constructionsApi, systemsApi, type Construction } from "./api";
import { NewDrawingDialog } from "./NewDrawingDialog";
import { WindowDrawing } from "./WindowDrawing";

const columns: Column<Construction>[] = [
  { key: "thumb", title: "", className: "w-24",
    render: (r) => (
      <div className="grid h-14 w-20 place-items-center rounded-md bg-ground/70 p-1">
        <WindowDrawing design={r.design} compact className="h-full w-full" />
      </div>
    ) },
  { key: "code", title: "Chizma", sort: "code",
    render: (r) => (
      <div className="min-w-0">
        <div className="truncate font-medium">{r.name || r.code}</div>
        <div className="font-mono text-xs text-muted">{r.code}</div>
      </div>
    ) },
  { key: "project", title: "Loyiha",
    render: (r) => (
      <div className="min-w-0">
        <div className="truncate">{r.project.client.name}</div>
        <div className="text-xs text-muted"><span className="font-mono">{r.project.code}</span> · {r.project.name}</div>
      </div>
    ) },
  { key: "size", title: "O'lcham, mm", render: (r) => <span className="tabular">{r.size_label}</span> },
  { key: "count", title: "Soni", align: "right", render: (r) => r.count },
  { key: "area", title: "m²", align: "right", sort: "area_m2", render: (r) => (Number(r.area_m2) * r.count).toFixed(2) },
  { key: "system", title: "Profil tizimi", render: (r) => r.system.name },
  { key: "updated", title: "O'zgargan", sort: "updated_at", render: (r) => <span className="tabular text-muted">{fmtDate(r.updated_at)}</span> },
];

export function DrawingsListPage() {
  const can = useCan("constructions");
  const navigate = useNavigate();
  const { params, update, query } = useListParams({ sort: "-updated_at" });
  const list = constructionsApi.useList(query);
  const systems = systemsApi.useList({ size: 100 });
  const [fresh, setFresh] = useState(false);

  return (
    <>
      <PageHeader title="Chizmalar"
        lede="Barcha Loyihalarning deraza, eshik va vitraj chizmalari. Chizma har doim Loyihaga tegishli: yangisini mavjud Loyihaga qo'shing yoki shu yerning o'zida yangi Loyiha oching."
        action={can.create && <Button onClick={() => setFresh(true)}><Plus className="size-4" /> Yangi chizma</Button>} />
      <Toolbar>
        <SearchInput value={params.q} onChange={(q) => update({ q })} />
        <Select className="w-60" aria-label="Profil tizimi" value={(params.filters.system as string) ?? ""}
          onChange={(e) => update({ filters: { system: e.target.value || null } })}>
          <option value="">Barcha tizimlar</option>
          {(systems.data?.items ?? []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </Select>
      </Toolbar>
      <DataTable columns={columns} data={list.data} loading={list.isFetching} params={params} onParams={update}
        empty={params.q || params.filters.system ? undefined : "Hali chizma yo'q. «Yangi chizma» ni bosing."}
        // state.from: the editor's "back" returns here instead of the Loyiha list
        onRowClick={(r) => navigate(`/projects/${r.project_id}/constructions/${r.id}`, { state: { from: "drawings" } })} />
      <NewDrawingDialog open={fresh} onClose={() => setFresh(false)} />
    </>
  );
}
