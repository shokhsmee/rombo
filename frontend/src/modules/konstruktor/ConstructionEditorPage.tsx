// Konstruksiya muharriri: pick a template, set the outer size, click a cell to split it or to choose its
// filling and opening. The right column shows what the engine makes of it (pieces, glass, price) live.
import {
  AlertTriangle, Columns2, Copy, Eye, FileDown, LayoutTemplate, Lock, Minus, Plus, Redo2, Rows2, Ruler, Settings2, Undo2, Ungroup,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

import { useCan } from "@/auth/AuthProvider";
import { ActionBar, DeleteButton, RecordNav, RecordPage, Sheet } from "@/components/Record";
import { Button, Dialog, Field, IconButton, Input, Kpi, Segmented, Select, Textarea, Toggle } from "@/components/ui";
import { apiError } from "@/lib/api";
import { fmtMoney, toNum } from "@/lib/format";
import { notifyError, notifyOk } from "@/lib/notify";
import { pricingApi } from "@/modules/pricing/api";
import { projectsApi } from "@/modules/projects/api";
import { EDITABLE } from "@/modules/projects/statuses";
import { RefSelect } from "@/modules/references/RefSelect";

import {
  constructionsApi, systemsApi, useDownloadDrawing, useDuplicate, useEqualise, useInvalidateProject, usePreview,
  type DimRows, type EqualiseBy, type LambriStrips, type Preview,
} from "./api";
import {
  atShtulp, canShtulp, cellAt, defaultDesign, divideCell, evenSizes, FILL_LABEL, findCell, flipSash, hasSliding, isShtulp, isSplit,
  LAMBRI_DEFAULT, LAMBRI_DIR_LABEL, LAMBRI_MAX, LAMBRI_MIN, layout, mainGlass, maxPart, mergeCell, mergeParent, MIN_CELL, mm, pathKey,
  resizeOuter, resizePart, resizeSection, sashOwner, sectionAxis, sectionMax, setDivider, setSash, spanOf, TEMPLATES, updateCell, withFill,
  withGlass, clearArchTop, GRID_LABEL, JOIN_LABEL, MAX_EXT, MAX_GRID, MIN_ARCH, MIN_EXT, MIN_STRAIGHT, SIDE_NAME, SIDES,
  type Design, type Dim, type Divider, type Fill, type Grid, type GridKind, type Join, type LambriDir, type Leaf, type Path, type Sash,
  type Side4,
} from "./design";
import { anchorOf, DimEditor, EqualiseButtons, type Anchor } from "./DimEditor";
import { DivideDialog, WhereToDivide } from "./DivideDialog";
import { lastCut, ResultPanel } from "./ResultPanel";
import { SashDialog, SashSide, sashSummary, SashTypePicker } from "./SashDialog";
import { DEFAULT_WIDTHS, WindowDrawing, type Widths } from "./WindowDrawing";

type Sel = { path: Path; kind: "leaf" | "split" };
type Meta = { name: string; system_id: number | null; product_type_id: number | null; count: number; notes: string };

export function ConstructionEditorPage() {
  const { id, cid } = useParams();
  const projectId = Number(id);
  const isNew = cid === "new";
  const navigate = useNavigate();
  // opened from the Chizmalar menu: "back", save and delete keep returning there (add-drawings-menu)
  const fromDrawings = (useLocation().state as { from?: string } | null)?.from === "drawings";
  const keep = fromDrawings ? { state: { from: "drawings" } } : {};
  const can = useCan("constructions");
  const project = projectsApi.useDetail(projectId);
  const detail = constructionsApi.useDetail(isNew ? undefined : cid);
  const systems = systemsApi.useList({ is_active: true, size: 100 });
  const save = constructionsApi.useSave();
  const remove = constructionsApi.useRemove();
  const duplicate = useDuplicate();
  const pdf = useDownloadDrawing(projectId);
  const invalidate = useInvalidateProject();
  const c = detail.data;
  const p = project.data;

  const [design, setDesignRaw] = useState<Design>(defaultDesign);
  const [meta, setMeta] = useState<Meta>({ name: "", system_id: null, product_type_id: null, count: 1, notes: "" });
  const [clean, setClean] = useState<string>("");
  const [picked, setSel] = useState<Sel | null>({ path: [1], kind: "leaf" });
  const [past, setPast] = useState<Design[]>([]);
  const [future, setFuture] = useState<Design[]>([]);
  const [templates, setTemplates] = useState(isNew);
  const [dividing, setDivide] = useState<{ path: Path; inSash: boolean } | null>(null); // the cell the divide dialog is open for
  const [sashOpen, setSashOpen] = useState<Path | null>(null); // the cell whose sash the dialog is open for
  const [dimOpen, setDimEdit] = useState<{ dim: Dim; anchor: Anchor } | null>(null); // the number being typed over
  const closeDim = useCallback(() => setDimEdit(null), []);
  const [dims, setDims] = useState<DimRows>("all");
  const frame = useRef<HTMLDivElement>(null);

  // load the record (or defaults for a new one) once
  useEffect(() => {
    if (c) {
      setDesignRaw(c.design);
      const m = { name: c.name, system_id: c.system_id, product_type_id: c.product_type_id, count: c.count, notes: c.notes };
      setMeta(m);
      setClean(JSON.stringify([c.design, m]));
      setSel(null);
    }
  }, [c]);
  // a new one starts where the Loyiha's last drawing left off: its system, glass and product type
  const last = constructionsApi.useList({ project: projectId, sort: "-updated_at", size: 1 }, { enabled: isNew });
  const [start, setStart] = useState<{ code: string; system_id: number; glass: number | null } | null>(null);
  const seeded = useRef(false);
  useEffect(() => {
    const list = systems.data?.items;
    if (!isNew || seeded.current || !list?.length || last.isFetching) return;
    seeded.current = true;
    const prev = last.data?.items[0];
    const sys = list.find((s) => s.id === prev?.system_id); // missing when that system is no longer active
    if (!prev || !sys) {
      setMeta((m) => ({ ...m, system_id: list[0].id }));
      return;
    }
    const glass = mainGlass(prev.design);
    setStart({ code: prev.code, system_id: sys.id, glass });
    // the system's own type is left empty, so it follows when another system is chosen
    setMeta((m) => ({ ...m, system_id: sys.id, product_type_id: prev.product_type_id === sys.product_type?.id ? null : prev.product_type_id }));
    setDesignRaw((d) => withGlass(d, glass));
  }, [isNew, systems.data, last.data, last.isFetching]);

  const system = systemsApi.useDetail(meta.system_id ?? undefined).data;
  const priceList = pricingApi.useDetail(system?.price_list_id).data;
  const glassNames = useMemo(() => new Map(priceList?.items.map((i) => [i.id, i.name])), [priceList]);
  const glassItems = (priceList?.items ?? []).filter((i) => i.is_active && /^(м2|m2|м кв|м²)$/i.test(i.unit.trim()) && /стекл|oyna|steklo/i.test(i.name));
  const widths: Widths = system
    ? { frame: Number(system.frame_width), mullion: Number(system.mullion_width), sash: Number(system.sash_width), overlap: Number(system.sash_overlap),
      shtulp: Number(system.shtulp_gap) }
    : DEFAULT_WIDTHS;

  const current = useRef(design);
  current.current = design;
  const setDesign = useCallback((next: Design | ((d: Design) => Design)) => {
    const cur = current.current;
    const d = typeof next === "function" ? next(cur) : next;
    if (JSON.stringify(d) === JSON.stringify(cur)) return;
    current.current = d;
    setPast((ps) => [...ps.slice(-49), cur]);
    setFuture([]);
    setDesignRaw(d);
  }, []);
  const undo = () => past.length && (setFuture((f) => [design, ...f]), setDesignRaw(past[past.length - 1]), setPast((ps) => ps.slice(0, -1)));
  const redo = () => future.length && (setPast((ps) => [...ps, design]), setDesignRaw(future[0]), setFuture((f) => f.slice(1)));

  const locked = !!p && !EDITABLE.includes(p.status);
  const editable = (isNew ? can.create : can.update) && !locked;
  const dirty = isNew || JSON.stringify([design, meta]) !== clean;

  // live engine preview (debounced)
  const preview = usePreview();
  const [result, setResult] = useState<Preview | null>(null);
  const [resultOf, setResultOf] = useState<{ design: Design; system: number } | null>(null); // what it was calculated from
  const [error, setError] = useState<{ message: string; path: string | null } | null>(null);
  const seq = useRef(0);
  useEffect(() => {
    if (!meta.system_id) return;
    const n = ++seq.current;
    const t = window.setTimeout(() => {
      preview.mutate({ system_id: meta.system_id!, design, count: meta.count || 1 }, {
        onSuccess: (r) => { if (n === seq.current) { setResult(r); setResultOf({ design, system: meta.system_id! }); setError(null); } },
        onError: (e) => {
          if (n !== seq.current) return;
          const err = apiError(e);
          setError({ message: err.message, path: err.field?.startsWith("design.") ? err.field.slice(7) : null });
        },
      });
    }, 280);
    return () => window.clearTimeout(t);
  }, [design, meta.system_id, meta.count]); // eslint-disable-line react-hooks/exhaustive-deps

  /** Equal parts in one or several splits: one undo step, dropped when the drawing changed meanwhile. */
  const equalise = useEqualise();
  const makeEqual = async (paths: Path[], by: EqualiseBy) => {
    if (!meta.system_id) return;
    const before = current.current;
    try {
      let d = before;
      for (const path of paths) d = await equalise.mutateAsync({ system_id: meta.system_id, design: d, path: pathKey(path), by });
      if (current.current !== before) return;
      if (JSON.stringify(d) === JSON.stringify(before)) notifyOk("Qismlar allaqachon teng");
      setDesign(d);
      closeDim();
    } catch (e) {
      notifyError(e);
    }
  };

  /** Glass belongs to a price list: with a system of another list the cells go back to the system's own glass. */
  const pickSystem = (id: number | null) => {
    const listOf = (sid: number | null) => systems.data?.items.find((s) => s.id === sid)?.price_list.id;
    if (listOf(id) !== (listOf(meta.system_id) ?? system?.price_list_id)) {
      setDesign((d) => ({ ...withGlass(d, null), sill: null })); // a sill line belongs to the old list too
      setStart(null);
    }
    setMeta({ ...meta, system_id: id });
  };

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || (e.target as HTMLElement)?.tagName === "INPUT") return;
      if (e.key.toLowerCase() === "z") { e.preventDefault(); if (e.shiftKey) redo(); else undo(); }
      if (e.key.toLowerCase() === "y") { e.preventDefault(); redo(); }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });

  const submit = () => {
    if (!meta.system_id) return notifyError({ response: { data: { error: { message: "Profil tizimini tanlang" } } } });
    const data = { project_id: projectId, system_id: meta.system_id, product_type_id: meta.product_type_id, name: meta.name,
      count: meta.count, notes: meta.notes, design };
    save.mutate({ id: isNew ? undefined : cid, data }, {
      onSuccess: (saved) => {
        notifyOk("Konstruksiya saqlandi");
        invalidate();
        setClean(JSON.stringify([saved.design, { name: saved.name, system_id: saved.system_id, product_type_id: saved.product_type_id, count: saved.count, notes: saved.notes }]));
        if (isNew) navigate(`/projects/${projectId}/constructions/${saved.id}`, { replace: true, ...keep });
      },
      onError: (e) => {
        const err = apiError(e);
        if (err.field?.startsWith("design.")) setError({ message: err.message, path: err.field.slice(7) });
        notifyError(e);
      },
    });
  };

  const divideInto = (path: Path, dir: "v" | "h", sizes: number[], inSash: boolean) => {
    const r = divideCell(design, path, dir, sizes, inSash);
    setDesign(r.design);
    setSel({ path: r.path, kind: "leaf" });
  };

  /** Double click: the sash the cell belongs to opens the other way. */
  const flip = (path: Path) => {
    const at = sashOwner(design.root, path);
    const next = at && flipSash(design, at);
    if (next) setDesign(next);
    else if (at && atShtulp(design.root, at)) notifyError({ response: { data: { error: { message: "Shtulp bor: luplar tashqi tomonda qoladi" } } } });
  };

  if (!p || (!isNew && !c)) return null;
  // undo can take away the cell that is selected or being edited: then nothing is
  const isAt = (path: Path, kind: "leaf" | "split", part = 0) => {
    const cell = findCell(design.root, path);
    return !!cell && (isSplit(cell) ? kind === "split" && part < cell.cells.length : kind === "leaf");
  };
  const sel = picked && isAt(picked.path, picked.kind) ? picked : null;
  const divide = dividing && isAt(dividing.path, "leaf") ? dividing : null;
  const sashPath = sashOpen && findCell(design.root, sashOpen) ? sashOpen : null;
  const dim = dimOpen?.dim;
  const dimEdit = dim && (dim.kind === "outer" || dim.paths.every((path) => isAt(path, "split", dim.index))) ? dimOpen : null;
  const leaf = sel?.kind === "leaf" ? (cellAt(design.root, sel.path) as Leaf) : null;
  const selKey = sel ? pathKey(sel.path) : null;
  const owner = leaf ? sashOwner(design.root, sel!.path) : null; // the cell that holds its sash
  const warnings = error ? [] : result?.result.warnings ?? [];
  // the sizes printed in the cells: none rather than those of the drawing before this edit
  const sizes = resultOf?.design === design && resultOf.system === meta.system_id ? result?.result : undefined;
  const sashHeight = (path: Path) => result?.result.cells.find((x) => `${x.path}.`.startsWith(`${pathKey(path)}.`))?.sash_size?.[1];
  const currency = Object.keys(result?.totals ?? {})[0] ?? system?.price_list.currency ?? "USD";
  const total = result ? Number(result.totals[currency] ?? 0) : 0;

  return (
    <RecordPage chatter={c ? { model: "konstruktor.construction", id: c.id } : null}>
      <RecordNav listTo={fromDrawings ? "/drawings" : "/projects"} listLabel={fromDrawings ? "Chizmalar" : "Loyihalar"} navKey="construction"
        name={c ? c.code : "Yangi chizma"} crumb={
        <><Link to={`/projects/${projectId}`} className="hover:underline">{p.code}</Link> / {c ? `${c.code} ${c.name}` : "Yangi konstruksiya"}</>} />

      <ActionBar right={
        <div className="flex items-center gap-2">
          <Kpi label="Maydon" value={`${(design.w * design.h / 1e6).toFixed(2)} m²`} sub={meta.count > 1 ? `× ${meta.count} = ${(design.w * design.h / 1e6 * meta.count).toFixed(2)} m²` : undefined} />
          <Kpi label="Narx (taxminiy)" value={result ? fmtMoney(total, currency) : "…"} sub={meta.count > 1 ? `${meta.count} dona uchun` : "1 dona"} />
        </div>
      }>
        {editable && dirty && <Button onClick={submit} busy={save.isPending} disabled={!!error}>Saqlash</Button>}
        {editable && dirty && !isNew && c && (
          <Button variant="ghost" onClick={() => { setDesignRaw(c.design); setMeta({ name: c.name, system_id: c.system_id, product_type_id: c.product_type_id, count: c.count, notes: c.notes }); }}>Bekor qilish</Button>
        )}
        {editable && (
          <>
            <IconButton label="Orqaga (Ctrl+Z)" disabled={!past.length} onClick={undo}><Undo2 className="size-4" strokeWidth={1.75} /></IconButton>
            <IconButton label="Qaytarish (Ctrl+Y)" disabled={!future.length} onClick={redo}><Redo2 className="size-4" strokeWidth={1.75} /></IconButton>
            <Button variant="ghost" onClick={() => setTemplates(true)}><LayoutTemplate className="size-4" strokeWidth={1.75} /> Shablon</Button>
          </>
        )}
        {c && !dirty && (
          <Button variant="ghost" busy={pdf.isPending} title="O'lcham qatorlari chizmadagi tanlov bo'yicha"
            onClick={() => pdf.mutate({ construction: c.id, dims }, { onError: notifyError })}>
            <FileDown className="size-4" strokeWidth={1.75} /> Chizma PDF
          </Button>
        )}
        {c && !dirty && can.create && !locked && (
          <Button variant="ghost" busy={duplicate.isPending} onClick={() => duplicate.mutate(c.id, {
            onSuccess: (d) => { notifyOk(`Nusxa: ${d.code}`); navigate(`/projects/${projectId}/constructions/${d.id}`, keep); }, onError: notifyError })}>
            <Copy className="size-4" strokeWidth={1.75} /> Nusxa
          </Button>
        )}
        {c && !dirty && can.delete && !locked && (
          <DeleteButton busy={remove.isPending} text="Konstruksiya o'chiriladi, Loyiha buyumlari qayta hisoblanadi."
            onConfirm={() => remove.mutate(c.id, { onSuccess: () => { invalidate(); navigate(fromDrawings ? "/drawings" : `/projects/${projectId}`); }, onError: notifyError })} />
        )}
      </ActionBar>

      {locked && (
        <p className="flex items-center gap-2 rounded-xl border border-line bg-sunk/60 px-3 py-2 text-sm text-muted">
          <Lock className="size-4" strokeWidth={1.75} /> Loyiha ishlab chiqarish bosqichida — chizma qulflangan.
        </p>
      )}
      {system?.needs_check && (
        <p className="flex items-center gap-2 rounded-xl border border-warn/30 bg-warn-soft px-3 py-2 text-sm text-warn">
          <AlertTriangle className="size-4 shrink-0" strokeWidth={1.75} />
          «{system.name}» o'lchamlari sex tomonidan hali tasdiqlanmagan — kesish uzunliklarini tekshirib turing.
        </p>
      )}

      {system && Number(system.slide_overlap) === 0 && hasSliding(design) && (
        <p className="flex items-center gap-2 rounded-xl border border-warn/30 bg-warn-soft px-3 py-2 text-sm text-warn">
          <AlertTriangle className="size-4 shrink-0" strokeWidth={1.75} />
          «{system.name}» tizimida razdvijnoy ustamasi 0 mm — tabaqa va oyna eni taxminiy. Profil tizimida sex bergan sonni yozing.
        </p>
      )}

      <div className="grid items-start gap-3 xl:grid-cols-[minmax(0,1fr)_380px]">
        {/* The drawing stays in view while the side panels (Katak, Hisob, Konstruksiya) scroll past it. */}
        <div className="min-w-0 xl:sticky xl:top-[69px] xl:max-h-[calc(100vh-90px)] xl:overflow-y-auto">
        <Sheet>
          <div className="flex flex-wrap items-end gap-3">
            <Field label="Eni, mm" className="w-28">
              <MmInput whole value={design.w} disabled={!editable} onCommit={(w) => setDesign((d) => resizeOuter(d, w, d.h))} />
            </Field>
            <Field label="Bo'yi, mm" className="w-28">
              <MmInput whole value={design.h} disabled={!editable} onCommit={(h) => setDesign((d) => resizeOuter(d, d.w, h))} />
            </Field>
            <Field label="Soni" className="w-32">
              <Stepper value={meta.count} disabled={!editable} onChange={(count) => setMeta({ ...meta, count })} />
            </Field>
            <p className="ml-auto max-w-xs text-xs text-muted">Katakni bosing — bo'ling, oyna yoki tabaqa tanlang. O'lcham sonini bosing — yangisini yozing yoki teng bo'ling.</p>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <span className="flex items-center gap-1.5 text-muted"><Eye className="size-4" strokeWidth={1.75} /> Ichkaridan ko'rinish</span>
            <div className="flex items-center gap-2">
              <span className="text-muted">O'lchamlar</span>
              <Segmented size="sm" value={dims} onChange={(v) => { setDims(v); closeDim(); }}
                options={[{ value: "all", label: "Hammasi" }, { value: "overall", label: "Umumiy" }, { value: "none", label: "Yo'q" }]} />
            </div>
          </div>

          <div ref={frame} className="relative grid place-items-center rounded-xl border border-line bg-ground/60 p-3" onClick={() => setSel(null)}>
            <WindowDrawing design={design} widths={widths} selected={selKey} errorPath={error?.path ?? null}
              warnings={warnings} onFlip={editable ? flip : undefined} result={sizes} glassNames={glassNames} dims={dims} className="h-[min(62vh,640px)] w-full xl:h-[min(62vh,640px,calc(100vh-440px))]"
              onSelect={(path, kind) => setSel({ path, kind })} editing={dimEdit?.dim}
              onDim={editable ? (dim, at) => setDimEdit({ dim, anchor: anchorOf(at, frame.current!.getBoundingClientRect()) }) : undefined} />
            {dimEdit && (
              <DimEditor key={JSON.stringify(dimEdit.dim)} design={design} dim={dimEdit.dim} anchor={dimEdit.anchor} busy={equalise.isPending}
                onApply={setDesign} onClose={closeDim}
                onEqualise={(by) => { if (dimEdit.dim.kind === "part") void makeEqual(dimEdit.dim.paths, by); }} />
            )}
          </div>

          {error && (
            <p className="flex items-center gap-2 rounded-lg border border-bad/20 bg-bad-soft px-3 py-2 text-sm font-medium text-bad">
              <AlertTriangle className="size-4 shrink-0" strokeWidth={1.75} /> {error.message}
            </p>
          )}
          {warnings.length > 0 && (
            <ul className="grid gap-1 rounded-lg border border-warn/30 bg-warn-soft px-3 py-2 text-sm text-warn">
              {warnings.map((w) => (
                <li key={`${w.path}:${w.code}`} className="flex items-start gap-2">
                  <AlertTriangle className="mt-0.5 size-4 shrink-0" strokeWidth={1.75} /> {w.text}
                </li>
              ))}
            </ul>
          )}
        </Sheet>
        </div>

        <div className="grid content-start gap-3">
          <Panel title={sel ? (sel.kind === "leaf" ? `Katak ${leafNumber(design, sel.path)}` : "Impost — qismlar") : "Katakni tanlang"}>
            {!sel && <p className="text-sm text-muted">Chizmadagi katakni yoki impostni bosing.</p>}
            {sel?.kind === "split" && (
              <SplitInspector design={design} path={sel.path} disabled={!editable} onChange={setDesign}
                equalising={equalise.isPending} onEqualise={(by) => void makeEqual([sel.path], by)} unchecked={!!system?.needs_check}
                onMerge={() => { const r = mergeParent(design, [...sel.path, 0]); setDesign(r.design); setSel({ path: r.path, kind: "leaf" }); }} />
            )}
            {sel?.kind === "leaf" && leaf && (
              <LeafInspector key={pathKey(sel.path)} design={design} path={sel.path} leaf={leaf} owner={owner} disabled={!editable}
                glassItems={glassItems} defaultGlass={system?.default_glass_id ?? null}
                onSash={(s) => setDesign((d) => setSash(d, owner ?? sel.path, s))} onSashMore={() => setSashOpen(owner ?? sel.path)}
                onChange={(fn) => setDesign((d) => updateCell(d, sel.path, (cell) => fn(cell as Leaf)))}
                onResize={(dir, v, from) => setDesign((d) => resizeSection(d, sel.path, dir, v, from))}
                strips={sizes?.fills.find((f) => f.cell === leafNumber(design, sel.path))?.lambri}
                onSplit={(dir, n, inSash) => { const s = spanOf(design, sel.path); divideInto(sel.path, dir, evenSizes(dir === "v" ? s.w : s.h, n), inSash); }}
                onDivide={(inSash) => setDivide({ path: sel.path, inSash })}
                onMerge={sel.path.length ? () => { const r = mergeCell(design, sel.path); setDesign(r.design); setSel({ path: r.path, kind: "leaf" }); } : undefined} />
            )}
          </Panel>

          <ResultPanel preview={result} busy={preview.isPending} currency={currency} projectId={projectId} />

          <Panel title="Konstruksiya">
            <fieldset disabled={!editable} className="grid gap-3">
              <Field label="Nomi"><Input placeholder="Mehmonxona derazasi" value={meta.name} onChange={(e) => setMeta({ ...meta, name: e.target.value })} /></Field>
              <Field label="Profil tizimi" required hint={isNew && start && start.system_id === meta.system_id ? `${start.code} dagidek` : undefined}>
                <Select value={meta.system_id ?? ""} onChange={(e) => pickSystem(Number(e.target.value) || null)}>
                  {(systems.data?.items ?? []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </Select>
              </Field>
              <Field label="Buyurtma turi" hint={!meta.product_type_id && system?.product_type ? `Tizimdan: ${system.product_type.name}` : undefined}>
                <RefSelect kind="product_type" value={meta.product_type_id} onChange={(x) => setMeta({ ...meta, product_type_id: x })} />
              </Field>
              <Extras design={design} items={priceList?.items ?? []} overhang={toNum(system?.sill_overhang ?? "100")}
                onChange={(patch) => setDesign((d) => ({ ...d, ...patch }))} />
              <Shape design={design} onChange={(patch) => setDesign((d) => ({ ...d, ...patch }))} />
              <Field label="Izoh"><Textarea rows={2} value={meta.notes} onChange={(e) => setMeta({ ...meta, notes: e.target.value })} /></Field>
            </fieldset>
          </Panel>
        </div>
      </div>

      {divide && editable && (
        <DivideDialog design={design} path={divide.path} widths={widths} sash={cellAt(design.root, divide.path).sash} inSash={divide.inSash}
          onClose={() => setDivide(null)}
          onDivide={(dir, sizes, inSash) => { divideInto(divide.path, dir, sizes, inSash); setDivide(null); }} />
      )}
      {sashPath && editable && (
        <SashDialog design={design} path={sashPath} widths={widths} sashHeight={sashHeight(sashPath)} onClose={() => setSashOpen(null)}
          onApply={(s) => { setDesign((d) => setSash(d, sashPath, s)); setSashOpen(null); }} />
      )}

      <Dialog open={templates && editable} onClose={() => setTemplates(false)} title="Shablon tanlang" width="max-w-3xl">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {TEMPLATES.map((t) => (
            <button key={t.key} type="button" onClick={() => { setDesign(clearArchTop({ ...withGlass(structuredClone(t.design), start?.glass ?? null), sill: design.sill, dismantle: design.dismantle,
              threshold: design.threshold, joins: design.joins, extenders: design.extenders })); setSel(null); setTemplates(false); }}
              className="press grid gap-2 rounded-xl border border-line bg-surface p-3 text-left hover:border-accent">
              <WindowDrawing design={t.design} compact className="h-28 w-full" />
              <span className="text-sm font-medium">{t.label}</span>
              <span className="text-xs text-muted tabular">{t.design.w} × {t.design.h}</span>
            </button>
          ))}
        </div>
        <p className="text-xs text-muted">Shablondan keyin o'lcham va kataklarni o'zgartirasiz.</p>
      </Dialog>
    </RecordPage>
  );
}

function leafNumber(d: Design, path: Path): number {
  let n = 0, found = 0;
  const walk = (c: Design["root"], p: Path) => {
    if (!isSplit(c)) { n += 1; if (pathKey(p) === pathKey(path)) found = n; return; }
    c.cells.forEach((ch, i) => walk(ch, [...p, i]));
  };
  walk(d.root, []);
  return found;
}

export function Panel({ title, children, right }: { title: ReactNode; children: ReactNode; right?: ReactNode }) {
  return (
    <section className="grid gap-3 rounded-xl border border-line bg-surface p-4 shadow-[var(--shadow-card)]">
      <div className="flex items-center justify-between gap-2"><h2 className="t-label">{title}</h2>{right}</div>
      {children}
    </section>
  );
}

/** A mm input that applies on blur / Enter, so typing "1" on the way to "1200" doesn't resize the frame. */
function MmInput({ value, onCommit, disabled, min = 300, max = 6000, whole }: {
  value: number; onCommit: (v: number) => void; disabled?: boolean; min?: number; max?: number; whole?: boolean;
}) {
  const round = whole ? Math.round : mm;
  const [text, setText] = useState(String(value));
  useEffect(() => setText(String(mm(value))), [value]);
  const bad = !(toNum(text) >= min && toNum(text) <= max);
  const commit = () => {
    if (bad) return;
    const v = round(toNum(text));
    if (v !== mm(value)) onCommit(v); else setText(String(v));
  };
  return (
    <Input inputMode="numeric" className="text-right tabular" value={text} disabled={disabled} error={bad ? `${min}–${max}` : undefined}
      onChange={(e) => setText(e.target.value)} onBlur={commit} onKeyDown={(e) => e.key === "Enter" && commit()}
      onFocus={(e) => e.target.select()} />
  );
}

const SILL = /подокон|под\s*оконник|podokon/i;

/** Sill and dismantling: lines of the quote sheet that belong to the construction, not to a cell
 *  (add-quote-sheet-lines). The sill follows the width until a length is typed. */
function Extras({ design, items, overhang, onChange }: {
  design: Design; items: { id?: number; name: string; unit: string; price: string; is_active: boolean }[]; overhang: number;
  onChange: (patch: Partial<Design>) => void;
}) {
  const named = items.filter((i) => i.is_active && SILL.test(i.name));
  const choices = named.length ? named : items.filter((i) => i.is_active);
  const sill = design.sill ?? null;
  const auto = design.w + overhang;
  return (
    <div className="grid gap-3 rounded-lg border border-line p-3">
      <Field label="Podokonnik" hint={named.length ? undefined : "Narx ro'yxatida «Подокон…» qatori yo'q — istalgan qatorni tanlash mumkin"}>
        <Select value={sill?.item ?? ""} onChange={(e) => {
          const item = Number(e.target.value) || null;
          onChange({ sill: item ? { item, length: sill?.length ?? null } : null });
        }}>
          <option value="">Yo'q</option>
          {choices.map((i) => <option key={i.id} value={i.id}>{i.name} · {i.unit} · {Number(i.price)}</option>)}
        </Select>
      </Field>
      {sill && (
        <Field label="Podokonnik uzunligi, mm" hint={sill.length == null ? `Eni + ${overhang} mm` : (
          <button type="button" className="text-accent hover:underline" onClick={() => onChange({ sill: { item: sill.item, length: null } })}>
            Eniga qaytarish ({auto} mm)
          </button>)}>
          <MmInput whole min={100} max={8000} value={sill.length ?? auto}
            onCommit={(length) => onChange({ sill: { item: sill.item, length: length === auto ? null : length } })} />
        </Field>
      )}
      <Toggle checked={!!design.dismantle} label="Demontaj — eski deraza olinadi" onChange={(on) => onChange({ dismantle: on || undefined })} />
    </div>
  );
}

/** Part B of add-quote-sheet-lines (design.md D1, D2, D4, D5): the arch, the door threshold, and what stands
 *  outside the frame on each side — an extender and a joint with the next construction. */
function Shape({ design, onChange }: { design: Design; onChange: (patch: Partial<Design>) => void }) {
  const maxRise = Math.floor(Math.min(design.w / 2, design.h - MIN_STRAIGHT));
  const setSide = <K extends "extenders" | "joins">(key: K, side: Side4, value: NonNullable<Design[K]>[Side4] | null) => {
    const next = { ...(design[key] ?? {}) } as Record<Side4, unknown>;
    if (value == null) delete next[side]; else next[side] = value;
    onChange({ [key]: Object.keys(next).length ? next : undefined } as Partial<Design>);
  };
  return (
    <div className="grid gap-3 rounded-lg border border-line p-3">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
        <Toggle checked={!!design.arch} label="Arka" disabled={!design.arch && maxRise < MIN_ARCH}
          onChange={(on) => onChange(on ? clearArchTop({ ...design, arch: { h: Math.max(MIN_ARCH, Math.min(Math.round(design.w / 4), maxRise)) } })
            : { arch: undefined })} />
        <Toggle checked={!!design.threshold} label="Ostona (porog)" onChange={(on) => onChange({ threshold: on || undefined })} />
      </div>
      {design.arch && (
        <Field label="Arka balandligi, mm" hint={`${MIN_ARCH}–${maxRise} mm; eni yarmi — yarim doira`}>
          <MmInput whole min={MIN_ARCH} max={Math.max(maxRise, MIN_ARCH)} value={design.arch.h} onCommit={(h) => onChange({ arch: { h } })} />
        </Field>
      )}
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-muted">
            <th className="pb-1 font-normal">Tomon</th>
            <th className="pb-1 font-normal">Kengaytirgich, mm</th>
            <th className="pb-1 font-normal">Ulanish</th>
          </tr>
        </thead>
        <tbody>
          {SIDES.map((side) => {
            const blocked = side === "top" && !!design.arch;
            return (
              <tr key={side}>
                <td className="py-0.5 pr-2">{SIDE_NAME[side]}</td>
                <td className="py-0.5 pr-2">
                  <OptionalMm value={design.extenders?.[side]} disabled={blocked} min={MIN_EXT} max={MAX_EXT}
                    onCommit={(v) => setSide("extenders", side, v)} />
                </td>
                <td className="py-0.5">
                  <Select value={design.joins?.[side] ?? ""} disabled={blocked} aria-label={`${SIDE_NAME[side]} ulanish`}
                    onChange={(e) => setSide("joins", side, (e.target.value || null) as Join | null)}>
                    <option value="">Yo'q</option>
                    {(Object.keys(JOIN_LABEL) as Join[]).map((j) => <option key={j} value={j}>{JOIN_LABEL[j]}</option>)}
                  </Select>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="text-xs text-muted">Ulanishni ikki konstruksiyadan faqat bittasiga qo'ying.</p>
    </div>
  );
}

/** A size that may be left empty (= none). */
function OptionalMm({ value, onCommit, disabled, min, max }: {
  value?: number; onCommit: (v: number | null) => void; disabled?: boolean; min: number; max: number;
}) {
  const [text, setText] = useState(value == null ? "" : String(value));
  useEffect(() => setText(value == null ? "" : String(value)), [value]);
  const empty = !text.trim();
  const bad = !empty && !(toNum(text) >= min && toNum(text) <= max);
  const commit = () => {
    if (bad) return;
    const v = empty ? null : Math.round(toNum(text));
    if (v !== (value ?? null)) onCommit(v);
  };
  return (
    <Input inputMode="numeric" className="w-24 text-right tabular" placeholder="—" value={text} disabled={disabled}
      error={bad ? `${min}–${max}` : undefined} onChange={(e) => setText(e.target.value)} onBlur={commit}
      onKeyDown={(e) => e.key === "Enter" && commit()} />
  );
}

/** «Шотланка» on a glass cell: none, or rows × columns of narrow or wide bars (D3). */
function GridFields({ grid, onChange }: { grid: Grid | null; onChange: (g: Grid | null) => void }) {
  const kind: GridKind | "" = grid ? grid.kind ?? "narrow" : "";
  const count = (v: number, other: number) => Math.max(1, Math.min(MAX_GRID, v)) * other > 1;
  return (
    <div className="grid gap-1.5">
      <span className="text-sm font-medium">Shotlanka</span>
      <Segmented size="sm" value={kind || "none"} onChange={(v: string) => onChange(v === "none" ? null : { rows: grid?.rows ?? 2, cols: grid?.cols ?? 2, kind: v as GridKind })}
        options={[{ value: "none", label: "Yo'q" }, ...(Object.keys(GRID_LABEL) as GridKind[]).map((k) => ({ value: k, label: GRID_LABEL[k] }))]} />
      {grid && (
        <div className="grid grid-cols-2 gap-3">
          <Field label="Qator">
            <Stepper value={grid.rows} onChange={(rows) => count(rows, grid.cols) && onChange({ ...grid, rows: Math.min(rows, MAX_GRID) })} />
          </Field>
          <Field label="Ustun">
            <Stepper value={grid.cols} onChange={(cols) => count(cols, grid.rows) && onChange({ ...grid, cols: Math.min(cols, MAX_GRID) })} />
          </Field>
        </div>
      )}
    </div>
  );
}

function Stepper({ value, onChange, disabled }: { value: number; onChange: (v: number) => void; disabled?: boolean }) {
  return (
    <div className="flex h-9 items-center rounded-lg border border-line bg-surface">
      <IconButton label="Kamaytirish" disabled={disabled || value <= 1} onClick={() => onChange(Math.max(1, value - 1))}><Minus className="size-4" /></IconButton>
      <input className="w-full bg-transparent text-center text-sm font-semibold tabular outline-none" value={value} disabled={disabled}
        inputMode="numeric" onChange={(e) => { const n = Math.floor(toNum(e.target.value)); if (n >= 1 && n <= 999) onChange(n); }} />
      <IconButton label="Ko'paytirish" disabled={disabled || value >= 999} onClick={() => onChange(value + 1)}><Plus className="size-4" /></IconButton>
    </div>
  );
}

/** `owner` = the cell that holds the sash this one belongs to: itself, or the divided sash around it. */
function LeafInspector({ design, path, leaf, owner, disabled, glassItems, defaultGlass, onSash, onSashMore, onChange, onResize, strips, onSplit, onDivide, onMerge }: {
  design: Design; path: Path; leaf: Leaf; owner: Path | null; disabled: boolean; glassItems: { id?: number; name: string; price: string }[];
  defaultGlass: number | null; onSash: (s: Sash | null) => void; onSashMore: () => void; onChange: (fn: (l: Leaf) => Leaf) => void;
  onResize: (dir: "v" | "h", size: number, from: Side) => void; strips?: LambriStrips;
  onSplit: (dir: "v" | "h", n: number, inSash: boolean) => void; onDivide: (inSash: boolean) => void; onMerge?: () => void;
}) {
  const { w, h } = spanOf(design, path);
  const [parts, setParts] = useState(2);
  const fill = leaf.fill ?? "glass";
  const sash = owner ? cellAt(design.root, owner).sash ?? null : null;
  const inside = !!owner && owner.length < path.length; // a part of a divided sash
  // a post in the frame or a crossbar in the sash: a door gets crossbars, a window is divided into columns
  const [where, setWhere] = useState<boolean | null>(null);
  const canInSash = !!leaf.sash && leaf.sash.type !== "sliding";
  const inSash = canInSash && (where ?? leaf.sash?.type === "door");
  const canV = w / parts >= MIN_CELL, canH = h / parts >= MIN_CELL;
  const arched = !!design.arch && (layout(design).leaves.find((l) => pathKey(l.path) === pathKey(path))?.y ?? 1) < 0.01;
  return (
    <fieldset disabled={disabled} className="grid gap-4">
      <div className="grid gap-1.5">
        <span className="text-sm font-medium">Katak o'lchami, mm</span>
        <div className="grid grid-cols-2 gap-3">
          <SectionSize design={design} path={path} dir="v" disabled={disabled} onCommit={(v, from) => onResize("v", v, from)} />
          <SectionSize design={design} path={path} dir="h" disabled={disabled} onCommit={(v, from) => onResize("h", v, from)} />
        </div>
      </div>

      <div className="grid gap-1.5">
        <span className="text-sm font-medium">{inside ? "Ochilishi — butun tabaqa" : "Ochilishi"}</span>
        <SashTypePicker sash={sash} onChange={onSash} divided={inside} arched={arched} />
        {arched && <span className="text-xs text-muted">Arka ostidagi katak — faqat qo'zg'almas</span>}
        {sash && owner && (
          <div className="grid gap-2 pt-1">
            <SashSide sash={sash} onChange={onSash} width={spanOf(design, owner).w} shtulp={atShtulp(design.root, owner)} />
            <button type="button" onClick={onSashMore}
              className="press flex items-center gap-2 rounded-lg border border-line px-3 py-2 text-left text-sm hover:border-line-strong disabled:opacity-50">
              <Settings2 className="size-4 shrink-0 text-muted" strokeWidth={1.75} />
              <span className="grid leading-tight">
                <span className="font-medium">Tabaqa sozlamalari…</span>
                <span className="text-xs text-muted">{sashSummary(sash) || "moskit to'r yo'q"}</span>
              </span>
            </button>
          </div>
        )}
      </div>

      <div className="grid gap-1.5">
        <span className="text-sm font-medium">To'ldirish</span>
        <Segmented value={fill} onChange={(f: Fill) => onChange((l) => withFill(l, f, lastLambri(design)))}
          options={(Object.keys(FILL_LABEL) as Fill[]).map((f) => ({ value: f, label: FILL_LABEL[f] }))} />
        {fill === "glass" && (
          <Select value={leaf.glass ?? ""} onChange={(e) => onChange((l) => ({ ...l, glass: Number(e.target.value) || null }))}>
            <option value="">{`Asosiy oyna${defaultGlass ? ` — ${glassItems.find((g) => g.id === defaultGlass)?.name ?? ""}` : ""}`}</option>
            {glassItems.map((g) => <option key={g.id} value={g.id}>{g.name} · {Number(g.price)}</option>)}
          </Select>
        )}
        {fill === "lambri" && (
          <LambriFields lambri={leaf.lambri ?? LAMBRI_DEFAULT} strips={strips} disabled={disabled}
            onChange={(lambri) => onChange((l) => ({ ...l, lambri }))} />
        )}
      </div>

      {fill === "glass" && (
        <GridFields grid={leaf.grid ?? null} onChange={(grid) => onChange((l) => {
          const { grid: _, ...rest } = l;
          return grid ? { ...rest, grid } : rest;
        })} />
      )}

      <div className="grid gap-1.5">
        <span className="text-sm font-medium">Bo'lish</span>
        {canInSash && <WhereToDivide size="sm" value={inSash} onChange={setWhere} />}
        <div className="flex items-center gap-2">
          <Segmented size="sm" value={String(parts) as "2" | "3" | "4"} onChange={(v) => setParts(Number(v))}
            options={[{ value: "2", label: "2" }, { value: "3", label: "3" }, { value: "4", label: "4" }]} />
          <Button size="sm" variant="ghost" disabled={!canV} onClick={() => onSplit("v", parts, inSash)} title="Vertikal impost"><Columns2 className="size-4" strokeWidth={1.75} /> Ustunlarga</Button>
          <Button size="sm" variant="ghost" disabled={!canH} onClick={() => onSplit("h", parts, inSash)} title="Gorizontal impost"><Rows2 className="size-4" strokeWidth={1.75} /> Qatorlarga</Button>
        </div>
        <Button size="sm" variant="ghost" className="justify-self-start" disabled={w < 2 * MIN_CELL && h < 2 * MIN_CELL} onClick={() => onDivide(inSash)}>
          <Ruler className="size-4" strokeWidth={1.75} /> Aniq o'lcham bilan…
        </Button>
        {onMerge && (
          <Button size="sm" variant="quiet" className="justify-start" onClick={onMerge}><Ungroup className="size-4" strokeWidth={1.75} /> Qo'shni katak bilan birlashtirish</Button>
        )}
      </div>
    </fieldset>
  );
}

type Side = "before" | "after";

/** The lambri strips other cells of the drawing already have: a new lambri cell starts with the same. */
const lastLambri = (d: Design) => layout(d).leaves.find((l) => l.cell.fill === "lambri" && l.cell.lambri)?.cell.lambri ?? LAMBRI_DEFAULT;

/** Width (v) or height (h) of one cell, typed: its part of the nearest split across gives way on the side picked,
 *  or the outer size changes when no split crosses it (add-section-sizes-and-lambri). */
function SectionSize({ design, path, dir, disabled, onCommit }: {
  design: Design; path: Path; dir: "v" | "h"; disabled: boolean; onCommit: (v: number, from: Side) => void;
}) {
  const at = sectionAxis(design, path, dir);
  const [side, setSide] = useState<Side>("after");
  const from: Side = at && !at.after ? "before" : at && !at.before ? "after" : side;
  const span = spanOf(design, path);
  const names = dir === "v" ? ["chapdagi", "o'ngdagi"] : ["tepadagi", "pastdagi"];
  const label = dir === "v" ? "Eni" : "Bo'yi";
  return (
    <div className="grid min-w-0 content-start gap-1.5 text-sm">
      <span className="text-xs text-muted">{label}</span>
      <MmInput value={dir === "v" ? span.w : span.h} disabled={disabled} whole={!at}
        min={at ? MIN_CELL : 300} max={sectionMax(design, path, dir, from) ?? 6000} onCommit={(v) => onCommit(v, from)} />
      {!at ? <span className="text-xs text-muted">{dir === "v" ? "Rom eni" : "Rom bo'yi"} o'zgaradi</span>
        : at.before && at.after ? (
          <div className="grid gap-1">
            <span className="text-xs text-muted">Moslashadi:</span>
            <Segmented size="sm" value={side} onChange={setSide}
              options={[{ value: "before", label: dir === "v" ? "← Chap" : "↑ Tepa" }, { value: "after", label: dir === "v" ? "O'ng →" : "Past ↓" }]} />
          </div>
        ) : <span className="text-xs text-muted">{from === "before" ? names[0] : names[1]} katak moslashadi</span>}
    </div>
  );
}

/** Strip width and direction of a lambri cell, and what the engine makes of them. */
function LambriFields({ lambri, strips, disabled, onChange }: {
  lambri: { width: number; dir: LambriDir }; strips?: LambriStrips; disabled: boolean; onChange: (l: { width: number; dir: LambriDir }) => void;
}) {
  const cut = strips && lastCut(strips);
  return (
    <div className="grid gap-2 rounded-lg border border-line bg-ground/60 p-2.5">
      <div className="grid grid-cols-2 gap-3">
        <div className="grid content-start gap-1.5">
          <span className="text-xs text-muted">Lamel eni, mm</span>
          <MmInput whole value={lambri.width} min={LAMBRI_MIN} max={LAMBRI_MAX} disabled={disabled} onCommit={(width) => onChange({ ...lambri, width })} />
        </div>
        <div className="grid content-start gap-1.5">
          <span className="text-xs text-muted">Yo'nalishi</span>
          <Segmented size="sm" value={lambri.dir} onChange={(dir: LambriDir) => onChange({ ...lambri, dir })}
            options={(["h", "v"] as LambriDir[]).map((d) => ({ value: d, label: LAMBRI_DIR_LABEL[d] }))} />
        </div>
      </div>
      {strips && (
        <p className="text-xs text-muted tabular">
          <span className="font-semibold text-ink">{strips.strips} ta lamel</span> × {mm(strips.length)} mm{cut ? `, oxirgisi ${cut} ga kesiladi` : ""}
        </p>
      )}
    </div>
  );
}

function SplitInspector({ design, path, disabled, onChange, onMerge, equalising, onEqualise, unchecked }: {
  design: Design; path: Path; disabled: boolean; onChange: (d: Design | ((d: Design) => Design)) => void; onMerge: () => void;
  equalising: boolean; onEqualise: (by: EqualiseBy) => void; unchecked: boolean;
}) {
  const s = cellAt(design.root, path);
  if (!isSplit(s)) return null;
  const span = spanOf(design, path);
  const total = s.split === "v" ? span.w : span.h;
  return (
    <fieldset disabled={disabled} className="grid gap-3">
      <p className="text-xs text-muted">{s.split === "v" ? "Ustunlar eni" : "Qatorlar bo'yi"} — impost markazigacha. Jami {Math.round(total)} mm; bittasini o'zgartirsangiz, qo'shnisi moslashadi.</p>
      <div className="grid gap-2">
        {s.sizes.map((size, i) => (
          <div key={i} className="flex items-center gap-2">
            <span className="w-16 shrink-0 text-sm text-muted">{s.split === "v" ? "Ustun" : "Qator"} {i + 1}</span>
            <MmInput value={size} min={MIN_CELL} max={maxPart(s, i)} disabled={disabled} onCommit={(v) => onChange((d) => resizePart(d, path, i, v))} />
            <span className="text-xs text-muted">mm</span>
          </div>
        ))}
      </div>
      <Dividers design={design} path={path} onChange={onChange} />
      <EqualiseButtons busy={equalising} onPick={onEqualise} />
      {unchecked && <p className="text-xs text-warn">Teng oyna profil eniga bog'liq — sex uni hali tasdiqlamagan.</p>}
      <div>
        <Button size="sm" variant="quiet" onClick={onMerge}><Ungroup className="size-4" strokeWidth={1.75} /> Impostlarni olib tashlash</Button>
      </div>
    </fieldset>
  );
}

/** What stands between the parts. Shown where a shtulp is possible: between two cells side by side in the frame. */
function Dividers({ design, path, onChange }: { design: Design; path: Path; onChange: (d: Design) => void }) {
  const s = cellAt(design.root, path);
  if (!isSplit(s)) return null;
  const rows = s.cells.slice(1).map((_, i) => i).filter((i) => isShtulp(s, i) || canShtulp(design, path, i));
  if (!rows.length) return null;
  return (
    <div className="grid gap-1.5">
      <span className="text-sm font-medium">Orasida</span>
      {rows.map((i) => (
        <div key={i} className="flex items-center gap-2">
          <span className="w-16 shrink-0 text-sm text-muted tabular">{i + 1} | {i + 2}</span>
          <Segmented size="sm" value={isShtulp(s, i) ? "shtulp" : "impost"} onChange={(kind: Divider) => onChange(setDivider(design, path, i, kind))}
            options={[{ value: "impost", label: "Impost" }, { value: "shtulp", label: "Shtulp" }]} />
        </div>
      ))}
      <p className="text-xs text-muted">Shtulp: ikki tabaqa bir-biriga yopiladi, o'rtada ustun qolmaydi.</p>
    </div>
  );
}
