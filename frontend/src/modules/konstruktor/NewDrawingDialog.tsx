// "Yangi chizma" from the menu: a drawing always belongs to a Loyiha, so pick an editable one or open a draft
// (name + client) right here, then go to the editor (add-drawings-menu, design D1).
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { useCan } from "@/auth/AuthProvider";
import { EntitySelect, type Option } from "@/components/EntitySelect";
import { Button, Dialog, Field, Input, Segmented } from "@/components/ui";
import { apiError } from "@/lib/api";
import { notifyError, notifyOk } from "@/lib/notify";
import { clientsApi } from "@/modules/clients/api";
import { projectsApi } from "@/modules/projects/api";

type Mode = "existing" | "new";
/** Statuses in which a Loyiha's constructions may still change (backend EDITABLE_STATUSES). */
const EDITABLE = ["draft", "confirmed"];

export function NewDrawingDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const navigate = useNavigate();
  const canProjects = useCan("projects");
  const canClients = useCan("clients");
  const saveProject = projectsApi.useSave();
  const saveClient = clientsApi.useSave();
  const [mode, setMode] = useState<Mode>("existing");
  const [projectId, setProjectId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [client, setClient] = useState<Option | null>(null);
  const [errors, setErrors] = useState<{ name?: string; client?: string }>({});

  const draw = (id: number) => {
    onClose();
    navigate(`/projects/${id}/constructions/new`, { state: { from: "drawings" } });
  };

  const submit = () => {
    if (mode === "existing") {
      if (projectId) draw(projectId);
      return;
    }
    const bad = { name: name.trim() ? undefined : "Nomini yozing", client: client ? undefined : "Mijozni tanlang" };
    setErrors(bad);
    if (bad.name || bad.client) return;
    saveProject.mutate({ data: { name: name.trim(), client_id: client!.id } }, {
      onSuccess: (p) => { notifyOk(`Loyiha ochildi: ${p.code}`); draw(p.id); },
      onError: (e) => {
        const err = apiError(e);
        if (err.field === "name" || err.field === "client_id") setErrors({ [err.field === "name" ? "name" : "client"]: err.message });
        else notifyError(e);
      },
    });
  };

  return (
    <Dialog open={open} onClose={onClose} title="Yangi chizma"
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>Bekor qilish</Button>
          <Button onClick={submit} busy={saveProject.isPending} disabled={mode === "existing" && !projectId}>Chizishni boshlash</Button>
        </>
      }>
      <div className="grid gap-4">
        {canProjects.create && (
          <Segmented value={mode} onChange={(m: Mode) => setMode(m)}
            options={[{ value: "existing", label: "Mavjud loyiha" }, { value: "new", label: "Yangi loyiha" }]} />
        )}
        {mode === "existing" ? (
          <Field label="Loyiha" required hint="Faqat qoralama va tasdiqlangan Loyihalar: keyingi bosqichlarda chizma qulflanadi.">
            <EntitySelect endpoint="projects" extraParams={{ status: EDITABLE, sort: "-created_at" }} placeholder="Kod, nom yoki mijoz"
              value={projectId} onChange={(id) => setProjectId(id)}
              describe={(o) => `${(o.client as { name?: string } | undefined)?.name ?? ""} · ${o.code ?? ""}`} />
          </Field>
        ) : (
          <>
            <Field label="Loyiha nomi" required error={errors.name}>
              <Input autoFocus placeholder="Chilonzor, 3 xonali — derazalar" value={name} error={errors.name}
                onChange={(e) => setName(e.target.value)} onKeyDown={(e) => e.key === "Enter" && submit()} />
            </Field>
            <Field label="Mijoz" required error={errors.client} hint={canClients.create ? "Ro'yxatda bo'lmasa, ismini yozib «yaratish» ni bosing." : undefined}>
              <EntitySelect endpoint="clients" value={client?.id ?? null} current={client} error={errors.client}
                onChange={(_, o) => setClient(o)}
                onCreate={canClients.create ? (typed) =>
                  saveClient.mutate({ data: { name: typed, kind: "individual" } }, {
                    onSuccess: (c) => { notifyOk(`Mijoz yaratildi: ${c.name}`); setClient(c); },
                    onError: notifyError,
                  }) : undefined} />
            </Field>
          </>
        )}
      </div>
    </Dialog>
  );
}
