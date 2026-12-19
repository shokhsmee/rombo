// A profile system on another price list (add-quote-sheet-lines C2): its numbers, with the mapped lines found there
// by name or by kind. The copy opens inactive; what was guessed or not found is listed before going there.
import { ArrowRight, CircleAlert } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { Button, Dialog, Field, Input, Select } from "@/components/ui";
import { notifyError } from "@/lib/notify";
import { pricingApi } from "@/modules/pricing/api";

import { useCopySystem, type ProfileSystem, type SystemCopy } from "./api";

export function CopySystemDialog({ system, onClose }: { system: ProfileSystem; onClose: () => void }) {
  const navigate = useNavigate();
  const lists = (pricingApi.useList({ size: 100, sort: "name" }).data?.items ?? []).filter((l) => l.id !== system.price_list_id);
  const copy = useCopySystem(system.id);
  const [list, setList] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [done, setDone] = useState<SystemCopy | null>(null);
  const open = () => { onClose(); navigate(`/settings/profile-systems/${done!.system.id}`); };

  if (done) {
    return (
      <Dialog open onClose={onClose} title={`Nusxa tayyor — ${done.system.name}`} width="max-w-xl"
        footer={<><Button variant="ghost" onClick={onClose}>Yopish</Button><Button onClick={open}>Ochish</Button></>}>
        <p className="flex gap-2 rounded-lg bg-warn-soft px-3 py-2 text-sm text-warn">
          <CircleAlert className="mt-0.5 size-4 shrink-0" strokeWidth={1.75} />
          Tizim nofaol: rom, impost va tabaqa enlari hali «{system.name}» niki. Sex o'lchamlarni berib, bog'lanishlar tekshirilgach, faol qiling.
        </p>
        {done.guessed.length > 0 && (
          <div className="grid gap-1 text-sm">
            <p className="font-medium">Turi bo'yicha topildi — tekshiring</p>
            {done.guessed.map((g, i) => (
              <p key={i} className="flex flex-wrap items-center gap-1.5 text-muted">
                {g.from} <ArrowRight className="size-3.5" strokeWidth={1.75} /> <span className="text-ink">{g.to}</span>
                <span className="text-xs text-faint">{g.role}</span>
              </p>
            ))}
          </div>
        )}
        {done.missing.length > 0 && (
          <div className="grid gap-1 text-sm">
            <p className="font-medium">Yangi ro'yxatda topilmadi — qo'lda bog'lang</p>
            {done.missing.map((m, i) => <p key={i} className="text-muted">{m.from} <span className="text-xs text-faint">{m.role}</span></p>)}
          </div>
        )}
      </Dialog>
    );
  }
  return (
    <Dialog open onClose={onClose} title="Boshqa narx ro'yxatiga nusxa"
      footer={<>
        <Button variant="ghost" onClick={onClose}>Bekor qilish</Button>
        <Button disabled={!list || name.trim().length < 2} busy={copy.isPending}
          onClick={() => copy.mutate({ price_list_id: list!, name: name.trim() }, { onSuccess: setDone, onError: notifyError })}>
          Nusxa olish
        </Button>
      </>}>
      <p className="text-sm text-muted">«{system.name}» o'lcham va zaxiralari ko'chadi, profil va furnitura yangi ro'yxatdan nomi bo'yicha topiladi.</p>
      <Field label="Narx ro'yxati" required>
        <Select value={list ?? ""} onChange={(e) => {
          const l = lists.find((x) => x.id === Number(e.target.value));
          setList(l?.id ?? null);
          if (l) setName(l.name);
        }}>
          <option value="">—</option>
          {lists.map((l) => <option key={l.id} value={l.id}>{l.name}{l.is_active ? "" : " (nofaol)"}</option>)}
        </Select>
      </Field>
      <Field label="Yangi tizim nomi" required><Input value={name} onChange={(e) => setName(e.target.value)} /></Field>
    </Dialog>
  );
}
