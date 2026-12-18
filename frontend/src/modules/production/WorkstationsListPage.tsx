// Sozlamalar → Bosqichlar (Uchastkalar) (add-shop-floor-stages D4): the production line in order. ↑ / ↓ move a stage
// (applies to naryads opened afterwards); a row opens its form: start rule, instructions, files, Sifat nazorati.
import { ArrowDown, ArrowUp, Paperclip, Plus, ShieldCheck } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import { useCan } from "@/auth/AuthProvider";
import { PageHeader } from "@/components/PageHeader";
import { ActivePill } from "@/components/Status";
import { Empty, ErrorNote, IconButton, Pill, Spinner, type Tone } from "@/components/ui";
import { apiError } from "@/lib/api";
import { rememberIds } from "@/lib/recordNav";
import { notifyError } from "@/lib/notify";

import { startRuleLabel, useWorkstationActions, useWorkstations, type StartRule } from "./api";

export const RULE_TONE: Record<StartRule, Tone> = { free: "neutral", after_previous: "accent", after_previous_done: "warn" };

export function WorkstationsListPage() {
  const can = useCan("shop_floor");
  const navigate = useNavigate();
  const list = useWorkstations();
  const { reorder } = useWorkstationActions();
  const rows = list.data ?? [];

  const move = (i: number, d: -1 | 1) => {
    const ids = rows.map((r) => r.id);
    [ids[i], ids[i + d]] = [ids[i + d], ids[i]];
    reorder.mutate(ids, { onError: notifyError });
  };
  const open = (id: number) => { rememberIds("workstations", rows.map((r) => r.id)); navigate(`/settings/workstations/${id}`); };

  return (
    <>
      <PageHeader title="Bosqichlar (Uchastkalar)"
        lede="Ishlab chiqarish liniyasi tartib bo'yicha. Har bir bosqich: qachon boshlanadi (oldingisini kutadimi), ko'rsatma va Sifat nazorati ro'yxati. Tartib va faollik yangi ochiladigan naryadlarga ta'sir qiladi."
        action={can.create && (
          <Link to="/settings/workstations/new" className="press inline-flex h-9 items-center gap-2 rounded-lg bg-accent px-3.5 text-sm font-medium text-white hover:bg-accent-ink">
            <Plus className="size-4" strokeWidth={1.75} /> Yangi bosqich
          </Link>
        )} />
      {list.isError && <ErrorNote error={apiError(list.error).message} />}
      {list.isLoading ? <Spinner /> : rows.length === 0 ? <Empty>Bosqich yo'q.</Empty> : (
        <div className="overflow-x-auto rounded-xl border border-line bg-surface">
          <table className="w-full min-w-[640px] text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs uppercase tracking-wider text-muted">
                {can.create && <th className="w-20 px-2 py-2.5 font-medium">Tartib</th>}
                <th className="px-4 py-2.5 font-medium">Bosqich</th>
                <th className="px-4 py-2.5 font-medium">Boshlanadi</th>
                <th className="px-4 py-2.5 font-medium">Sifat nazorati</th>
                <th className="px-4 py-2.5 font-medium">Ko'rsatma</th>
                <th className="w-28 px-4 py-2.5 font-medium">Holat</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => {
                const required = r.checks.filter((c) => c.required).length;
                return (
                  <tr key={r.id} onClick={() => open(r.id)}
                    className={`cursor-pointer border-b border-line last:border-0 hover:bg-sunk ${r.is_active ? "" : "text-muted"}`}>
                    {can.create && (
                      <td className="px-1" onClick={(e) => e.stopPropagation()}>
                        <span className="flex">
                          <IconButton label={`${r.name}: yuqoriga`} disabled={i === 0 || reorder.isPending} onClick={() => move(i, -1)}>
                            <ArrowUp className="size-4" strokeWidth={1.75} />
                          </IconButton>
                          <IconButton label={`${r.name}: pastga`} disabled={i === rows.length - 1 || reorder.isPending} onClick={() => move(i, 1)}>
                            <ArrowDown className="size-4" strokeWidth={1.75} />
                          </IconButton>
                        </span>
                      </td>
                    )}
                    <td className="px-4 py-2.5 font-medium"><span className="mr-2 text-xs text-faint tabular">{i + 1}.</span>{r.name}</td>
                    <td className="px-4 py-2.5"><Pill tone={RULE_TONE[r.start_rule]}>{startRuleLabel(r.start_rule)}</Pill></td>
                    <td className="px-4 py-2.5">
                      {r.checks.length ? (
                        <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
                          <ShieldCheck className="size-4 text-muted" strokeWidth={1.75} />{r.checks.length} ta
                          {required > 0 && <span className="text-xs text-muted">({required} majburiy)</span>}
                        </span>
                      ) : <span className="text-faint">—</span>}
                    </td>
                    <td className="px-4 py-2.5">
                      {r.instructions || r.files.length ? (
                        <span className="inline-flex items-center gap-1.5 text-muted">
                          {r.instructions ? "Matn" : ""}{r.instructions && r.files.length ? " · " : ""}
                          {r.files.length > 0 && <><Paperclip className="size-3.5" strokeWidth={1.75} />{r.files.length}</>}
                        </span>
                      ) : <span className="text-faint">—</span>}
                    </td>
                    <td className="px-4 py-2.5"><ActivePill active={r.is_active} /></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
