// Raskroy on paper: the sheet the workshop saws from. A4, no app chrome, bars drawn as SVG outlines so they print
// clearly in black and white (browsers drop CSS backgrounds when printing).
import { useId } from "react";
import { useParams } from "react-router-dom";

import { projectsApi } from "@/modules/projects/api";
import { PrintFrame, RomboMark } from "@/modules/projects/print/PrintFrame";

import { useProjectSummary, type CutPlan } from "./api";

const W = 1000; // SVG units for one full bar
const H = 46;

/** Light tints per profile role; the outline and the numbers carry the meaning, the tint only helps. */
const TINT: Record<string, string> = {
  frame: "#dce8f8", sash: "#dcf0e1", door_sash: "#ebe2f6", sliding_sash: "#e6f0dc", mullion: "#fbe8cc",
  door_mullion: "#fbe8cc", shtulp: "#f6dede", bead: "#dff0f5", reinforcement: "#e4e4e4",
};

const short = (label: string) => label.replace(/KS-0*(\d+)/g, "KS-$1").replace(/ — /g, " ");
const mm = (v: number) => Math.round(v).toLocaleString("ru-RU").replace(/[  ]/g, " ");

export function CutPlanPrint() {
  const { id } = useParams();
  const projectId = Number(id);
  const project = projectsApi.useDetail(projectId).data;
  const summary = useProjectSummary(projectId).data;
  if (!project || !summary) return null;
  const plans = Object.values(summary.cut);
  const bars = plans.reduce((a, p) => a + p.count, 0);
  const fromStock = plans.reduce((a, p) => a + (p.stock_used ?? 0), 0);
  const glass = summary.lines.filter((l) => !l.bars && /м2|m2|м кв/i.test(l.unit) && /стекл/i.test(l.name));
  const today = new Date().toLocaleDateString("ru-RU");

  return (
    <PrintFrame title={`Raskroy · ${project.code}`}>
      <div className="font-sans text-[12px] text-[#111]">
        <div className="flex items-start justify-between gap-4 border-b-2 border-[#111] pb-2">
          <RomboMark size={28} />
          <div className="text-right">
            <div className="text-[20px] font-bold leading-tight">Raskroy — profil kesish xaritasi</div>
            <div className="text-[13px]"><b>{project.code}</b> · {project.name} · {project.client.name}</div>
            <div className="text-[#555]">Chop etildi: {today}</div>
          </div>
        </div>

        <table className="grid-table mt-3 text-[12px]">
          <thead>
            <tr className="bg-[#f2f2f2] font-bold">
              <td>Profil</td><td className="w-16 text-right">Xlist, m</td><td className="w-20 text-right">Yangi xlist</td>
              <td className="w-20 text-right">Qoldiqdan</td><td className="w-24 text-right">Detallar, m</td><td className="w-20 text-right">Chiqindi</td>
            </tr>
          </thead>
          <tbody>
            {plans.map((p, i) => (
              <tr key={i}>
                <td className="font-semibold">{p.item}</td>
                <td className="text-right tabular-nums">{p.bar_length / 1000}</td>
                <td className="text-right text-[14px] font-bold tabular-nums">{p.count}</td>
                <td className="text-right tabular-nums">{p.stock_used || "—"}</td>
                <td className="text-right tabular-nums">{(p.total_length / 1000).toFixed(2)}</td>
                <td className="text-right tabular-nums">{p.waste_pct}%</td>
              </tr>
            ))}
            <tr className="font-bold">
              <td>Jami · {summary.count} konstruksiya, {Number(summary.area_m2)} m²</td><td />
              <td className="text-right text-[14px] tabular-nums">{bars}</td><td className="text-right tabular-nums">{fromStock || "—"}</td><td /><td />
            </tr>
          </tbody>
        </table>

        {plans.length === 0 && <p className="mt-4">Kesiladigan profil yo'q.</p>}
        {plans.map((plan, i) => <PlanPrint key={i} plan={plan} />)}

        {glass.length > 0 && (
          <div className="mt-4 break-inside-avoid">
            <div className="border-b border-[#111] pb-1 text-[13px] font-bold uppercase tracking-wide">Oyna buyurtmasi</div>
            <p className="mt-1">{glass.map((g) => `${g.name}: ${Number(g.qty)} ${g.unit}`).join(" · ")}</p>
          </div>
        )}
        <p className="mt-4 text-[10px] text-[#555]">
          Har kesimga arra qalinligi qo'shilgan. Raqamlar — detal uzunligi, mm. Kvadratchaga kesilgan xlistni belgilang.
        </p>
      </div>
    </PrintFrame>
  );
}

function PlanPrint({ plan }: { plan: CutPlan }) {
  const newBars = plan.bars.filter((b) => !b.stock);
  return (
    <div className="mt-5">
      <div className="flex items-baseline justify-between gap-2 border-b border-[#111] pb-1 [break-after:avoid]">
        <span className="text-[14px] font-bold">{plan.item}</span>
        <span className="tabular-nums">
          {plan.count} xlist × {mm(plan.bar_length)} mm{plan.stock_used ? ` + ${plan.stock_used} qoldiq` : ""} · chiqindi {plan.waste_pct}%
        </span>
      </div>
      {plan.bars.map((bar, i) => {
        const name = bar.stock ? bar.stock.code : `#${newBars.indexOf(bar) + 1}`;
        return (
          <div key={i} className="grid grid-cols-[18px_70px_minmax(0,1fr)] items-start gap-x-2 border-b border-[#ccc] py-1.5 break-inside-avoid">
            <span className="mt-[3px] block size-[13px] border-[1.5px] border-[#111]" />
            <div className="leading-tight">
              <div className={`whitespace-nowrap font-bold tabular-nums ${bar.stock ? "text-[11px]" : "text-[13px]"}`}>{name}</div>
              {bar.stock && <div className="text-[9px] text-[#555]">qoldiq {mm(bar.stock.length)}</div>}
            </div>
            <div>
              <BarSvg plan={plan} bar={bar} />
              <div className="mt-0.5 flex flex-wrap gap-x-3 text-[9.5px] leading-snug text-[#333]">
                {bar.pieces.map((p, j) => (
                  <span key={j} className="whitespace-nowrap"><b className="tabular-nums">{p.length}</b> {short(p.label)}</span>
                ))}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

function BarSvg({ plan, bar }: { plan: CutPlan; bar: CutPlan["bars"][number] }) {
  const capacity = bar.stock?.length ?? plan.bar_length;
  const kerf = plan.kerf ?? 0;
  const scale = W / plan.bar_length; // stored offcuts are drawn to the same scale: shorter boxes
  const total = capacity * scale;
  let x = 0;
  const cells = bar.pieces.map((p) => {
    const w = p.length * scale;
    const cell = { x, w, p };
    x += w + kerf * scale;
    return cell;
  });
  const rest = Math.max(total - x, 0);
  const pid = `hatch${useId().replace(/:/g, "")}`;

  return (
    <svg viewBox={`0 0 ${W + 2} ${H + 2}`} className="block w-full" role="img" aria-label={`${plan.item}: ${bar.pieces.map((p) => p.length).join(", ")}`}>
      <defs>
        <pattern id={pid} width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2="8" stroke="#999" strokeWidth="1.2" />
        </pattern>
      </defs>
      <g transform="translate(1 1)">
        {cells.map(({ x: cx, w, p }, j) => {
          const fs = Math.min(20, w / 2.9);
          return (
            <g key={j}>
              <rect x={cx} y={0} width={w} height={H} fill={TINT[p.role] ?? "#eeeeee"} stroke="#111" strokeWidth="1.6" />
              {fs >= 7 && (
                <text x={cx + w / 2} y={H / 2} dominantBaseline="central" textAnchor="middle" fontSize={fs} fontWeight={700}
                  fontFamily="Arial, sans-serif" fill="#111">{p.length}</text>
              )}
            </g>
          );
        })}
        {rest > 0.5 && (
          <g>
            <rect x={x} y={0} width={rest} height={H} fill={`url(#${pid})`} stroke="#111" strokeWidth="1.2" strokeDasharray="5 3" />
            {rest > 70 && (
              <text x={x + rest / 2} y={H / 2} dominantBaseline="central" textAnchor="middle" fontSize={Math.min(16, rest / 6)}
                fontFamily="Arial, sans-serif" fill="#111" stroke="#fff" strokeWidth="3" paintOrder="stroke">qoldiq {Math.round(bar.offcut)}</text>
            )}
          </g>
        )}
      </g>
    </svg>
  );
}
