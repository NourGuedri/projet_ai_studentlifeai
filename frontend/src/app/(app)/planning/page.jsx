"use client";
import { useCallback, useEffect, useState } from "react";
import { Alert, Button, Card, Field, Input, Loading, Select, cx } from "@/components/ui";
import { api } from "@/lib/api";
import Calendar from "@/components/planning/Calendar";

const DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"];
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const add = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
const monday = (d) => add(d, -((d.getDay() + 6) % 7));

const time = [["start", "Début", "time"], ["end", "Fin", "time"]];
const weekday = ["weekday", "Jour", DAYS.map((d, i) => [i, d])];
const CATEGORIES = ["revision", "projet", "sport", "personnel"].map((c) => [c, c]);
const FORMS = {
  goals: ["Objectif", [["title", "Titre"], ["description", "Description"], ["category", "Catégorie"], ["start_date", "Début", "date"], ["due_date", "Date limite", "date"], ["progress", "Progression manuelle (%)", "number"]]],
  exceptions: ["Annuler ou déplacer une séance de cours", [["course", "Cours", "courses"], ["date", "Date de la séance", "date"], ["new_date", "Nouvelle date (vide = annulée)", "date"], ["new_start", "Nouveau début", "time"], ["new_end", "Nouvelle fin", "time"]]],
  courses: ["Cours", [["title", "Matière"], weekday, ...time, ["room", "Salle"], ["valid_from", "Début du semestre", "date"], ["valid_to", "Fin du semestre", "date"]]],
  events: ["Événement", [["title", "Titre"], ["category", "Catégorie", ["personnel", "examen", "reunion", "projet", "sport"].map((c) => [c, c])], ["date", "Date", "date"], ...time]],
  availability: ["Disponibilité", [weekday, ...time, ["level", "Préférence", [["preferred", "Préféré"], ["ok", "Si nécessaire"], ["avoid", "À éviter"]]]]],
  tasks: ["Tâche", [["title", "Titre"], ["due_date", "Échéance", "date"], ["minutes", "Durée (minutes)", "number"], ["priority", "Priorité", [[2, "Moyenne"], [3, "Élevée"], [1, "Faible"]]], ["category", "Catégorie", CATEGORIES], ["goal", "Objectif", "goals"]]],
};

export default function PlanningPage() {
  const [first, setFirst] = useState(() => new Date());
  const [view, setView] = useState("week");
  const [selected, setSelected] = useState(null);
  const [panel, setPanel] = useState(null);
  const [step, setStep] = useState(0);
  const [preset, setPreset] = useState(null);
  const [allTasks, setAllTasks] = useState(false);
  const count = { day: 1, week: 7, month: 42 }[view];
  const from = view === "day" ? first : monday(view === "month" ? new Date(first.getFullYear(), first.getMonth(), 1) : first);
  const start = iso(from);
  const [data, setData] = useState(null);
  const [kind, setKind] = useState("courses");
  const [values, setValues] = useState({});
  const [proposal, setProposal] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState(null);
  const [options, setOptions] = useState({ span: 7, length: 60, pause: 15, daily_max: 240, priority: 1, revision: 60 });
  const [preview, setPreview] = useState(null);
  const [notes, setNotes] = useState([]);
  const [mail, setMail] = useState({ changes: [], error: "" });
  const [holiday, setHoliday] = useState("");
  const [term, setTerm] = useState({ valid_from: "", valid_to: "" });

  const load = useCallback(async () => {
    const [week, ...lists] = await Promise.all([`week/?start=${start}&days=${count}`, "tasks/", "courses/", "availability/", "goals/", "suggestions/", "assistant/", "exceptions/"].map((p) => api.get(`/planning/${p}`)));
    const [tasks, courses, availability, goals, suggestions, assistant, exceptions] = lists;
    setData({ week, tasks, courses, availability, goals, suggestions, assistant, exceptions });
  }, [start, count]);
  useEffect(() => { api.post("/planning/email-changes/", {}).then((r) => { setMail(r); if (r.changes.length) load(); }).catch((e) => setError(e.message)); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (window.innerWidth < 640) setView("day"); }, []);
  const firstVisit = data && data.courses.length === 0;
  useEffect(() => {
    let seen; try { seen = localStorage.getItem("planning-setup"); } catch {}
    if (firstVisit && !seen) setPanel("setup");
  }, [firstVisit]);
  useEffect(() => { load().catch((e) => setError(e.message)); }, [load]);

  const run = async (action) => {
    setBusy(true); setError("");
    try { await action(); await load(); } catch (e) { setError(e.message); }
    setBusy(false);
  };
  const save = (e) => {
    e.preventDefault();
    const body = {};
    for (const [name, , type] of FORMS[kind][1]) {
      const value = values[name] ?? (Array.isArray(type) ? type[0][0] : "");
      if (value !== "") body[name] = value;
      else if (editing && ["due_date", "goal", "new_date", "new_start", "new_end"].includes(name)) body[name] = null;
    }
    run(async () => { if (editing) await api.patch(`/planning/${kind}/${editing}/`, body); else await api.post(`/planning/${kind}/`, body); setEditing(null); setValues({}); setProposal(null); if (panel === "add") setPanel(null); });
  };
  const remove = (path, label) => window.confirm(`Supprimer « ${label} » ?`) && run(async () => { await api.del(`/planning/${path}/`); setSelected(null); setProposal(null); });
  const generate = () => run(async () => {
    const result = await api.post("/planning/generate/", { ...options, start });
    setPanel(null); setProposal({ ...result, items: result.items.map((i) => ({ ...i, keep: true })) });
  });
  const edit = (index, change) => setProposal({ ...proposal, items: proposal.items.map((i, n) => (n === index ? { ...i, ...change } : i)) });
  const validate = () => run(async () => { await api.post("/planning/apply/", { items: proposal.items.filter((i) => i.keep) }); setProposal(null); });

  const startEdit = (path, row) => { setPanel("add"); setPreset(null); setKind(path); setEditing(row.id); setValues(Object.fromEntries(Object.entries(row).filter(([, v]) => v !== null))); };
  const move = (x, day, start, end) => run(async () => {
    if (x.kind === "event") await api.patch(`/planning/events/${x.id}/`, { date: day, start, end });
    else await api.post("/planning/apply/", { items: [{ task: x.task, session: x.id, date: day, start, end }] });
    setSelected(null); setProposal(null);
  });
  const startException = (x) => { setPanel("add"); setKind("exceptions"); setEditing(null); setValues({ course: x.id, date: x.date, new_date: x.date, new_start: x.start, new_end: x.end }); };
  const open = (name, nextKind, category) => { setPanel(name); setError(""); setEditing(null); setPreset(category || null); setValues(category ? { category } : {}); if (nextKind) setKind(nextKind); };
  const goStep = (n) => { setStep(n); open("setup", n === 2 ? "availability" : "courses"); };
  const close = () => { setPanel(null); setEditing(null); setValues({}); try { localStorage.setItem("planning-setup", "1"); } catch {} };
  const editChange = (id, change) => setMail((m) => ({ ...m, changes: m.changes.map((c) => (c.id === id ? { ...c, ...change } : c)) }));
  const decide = (c, accept) => run(async () => {
    await api.post(`/planning/email-changes/${c.id}/`, { accept, date: c.date, start: c.start, end: c.end });
    setMail(await api.get("/planning/email-changes/"));
    setProposal(null);
  });
  const shift = (n) => setFirst(view === "month" ? new Date(first.getFullYear(), first.getMonth() + n, 1) : add(first, n * count));
  const readFile = (file) => file && run(async () => {
    const form = new FormData();
    form.append("file", file);
    const result = await api.form("/planning/import-timetable/", form);
    setPreview(result.courses.map((c) => ({ ...c, weekday: c.weekday ?? "", keep: true })));
    setNotes(result.warnings);
  });
  const saveImport = () => run(async () => {
    const courses = preview.filter((c) => c.keep).map(({ title, weekday, start, end, room }) => ({ title, weekday, start, end, room, ...term }));
    let result = await api.post("/planning/courses-bulk/", { courses });
    if (!result.saved) {
      const message = [...result.conflicts, ...result.duplicates.map((d) => `${d} existe déjà et sera ignoré`)].join("\n");
      if (!window.confirm(`${message}\n\nEnregistrer quand même ?`)) return;
      result = await api.post("/planning/courses-bulk/", { courses, confirm: true });
    }
    setPreview(null);
  });

  if (!data) return error ? <Alert>{error}</Alert> : <Loading />;
  const done = data.tasks.filter((t) => t.done).length;
  const today = iso(new Date());
  const month = new Date(first.getFullYear(), first.getMonth(), 1);
  const long = (d) => d.toLocaleDateString("fr-FR", { day: "numeric", month: "long" });
  const period = view === "day" ? long(first) : view === "week" ? `Semaine du ${from.getDate()} au ${long(add(from, 6))}` : first.toLocaleDateString("fr-FR", { month: "long", year: "numeric" });
  const shown = data.week.concat(proposal ? proposal.items.map((i, n) => ({ ...i, kind: "proposal", id: n })).filter((i) => i.keep) : []);
  const conflicts = data.week.filter((x) => x.conflict);
  const pending = data.tasks.filter((t) => !t.done).sort((a, b) => (a.due_date || "9999").localeCompare(b.due_date || "9999"));

  const fields = FORMS[kind][1].filter(([name]) => !(name === "category" && preset)).map(([name, label, type]) => {
    const change = (e) => setValues({ ...values, [name]: e.target.value });
    return (
      <Field key={`${kind}${name}`} label={label}>
        {type === "courses" || type === "goals"
          ? <Select required={type === "courses"} value={values[name] ?? ""} onChange={change}><option value="">Choisir</option>{data[type].map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}</Select>
          : Array.isArray(type)
            ? <Select value={values[name] ?? type[0][0]} onChange={change}>{type.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Select>
            : <Input type={type || "text"} required={!["room", "due_date", "description", "category", "progress", "goal", "new_date", "new_start", "new_end"].includes(name)} value={values[name] ?? ""} onChange={change} />}
      </Field>
    );
  });
  const form = <form onSubmit={save} className="space-y-3">{fields}<Button type="submit" loading={busy} className="w-full">{editing ? "Enregistrer les modifications" : "Ajouter"}</Button></form>;
  const rows = (path, list, text) => list.length === 0 ? <Empty>Rien pour le moment.</Empty> : list.map((r) => (
    <div key={r.id} className="flex items-center gap-1 rounded-xl bg-slate-50 p-2 text-sm">
      <span className="flex-1">{text(r)}</span>
      {path !== "exceptions" && <Button size="sm" variant="ghost" onClick={() => startEdit(path, r)}>Modifier</Button>}
      <Button size="sm" variant="ghost" onClick={() => remove(`${path}/${r.id}`, text(r))}>{path === "exceptions" ? "Rétablir" : "Supprimer"}</Button>
    </div>
  ));
  const slot = (r) => `${DAYS[r.weekday]} ${r.start.slice(0, 5)} à ${r.end.slice(0, 5)}`;
  const importer = (
    <div className="rounded-xl border-2 border-dashed border-brand-100 p-3">
      <Field label="Importer un PDF, un Excel ou une photo" hint="Lecture sur le serveur. Rien n’est enregistré sans votre vérification."><Input type="file" accept=".pdf,.xlsx,.jpg,.jpeg,.png" onChange={(e) => readFile(e.target.files[0])} /></Field>
      {busy && <Loading />}
      {preview && <div className="mt-3 space-y-2">
        {[["valid_from", "Début du semestre"], ["valid_to", "Fin du semestre"]].map(([n, l]) => <Field key={n} label={l}><Input type="date" value={term[n]} onChange={(e) => setTerm({ ...term, [n]: e.target.value })} /></Field>)}
        {notes.map((t) => <p key={t} className="text-sm text-amber-700">{t}</p>)}
        {preview.map((c, n) => {
          const set = (k, v) => setPreview(preview.map((r, i) => (i === n ? { ...r, [k]: v } : r)));
          return <div key={n} className="grid grid-cols-2 gap-1 rounded-xl bg-slate-50 p-2">
            <label className="col-span-2 text-sm"><input type="checkbox" checked={c.keep} onChange={(e) => set("keep", e.target.checked)} /> Garder ce cours</label>
            <Input aria-label="Matière" value={c.title} onChange={(e) => set("title", e.target.value)} />
            <Select aria-label="Jour" value={c.weekday} onChange={(e) => set("weekday", e.target.value)}>{DAYS.map((d, i) => <option key={d} value={i}>{d}</option>)}<option value="">Jour à choisir</option></Select>
            {c.warnings?.map((w) => <p key={w} className="col-span-2 text-xs text-red-700">{w}</p>)}
            {["start", "end", "room"].map((k) => <Input key={k} aria-label={k} type={k === "room" ? "text" : "time"} value={c[k]} onChange={(e) => set(k, e.target.value)} />)}
          </div>;
        })}
        <Button variant="secondary" onClick={() => setPreview([...preview, { title: "", weekday: 0, start: "", end: "", room: "", keep: true }])}>Ajouter un cours manquant</Button>
        <Button onClick={saveImport} loading={busy} disabled={!term.valid_from || !term.valid_to}>Valider les cours vérifiés</Button>
      </div>}
    </div>
  );
  const choose = (name, label, list) => (
    <Field label={label}><Select value={options[name]} onChange={(e) => setOptions({ ...options, [name]: Number(e.target.value) })}>{list.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</Select></Field>
  );

  return (
    <div className="space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div><h1 className="text-3xl font-bold">Mon planning</h1><p className="text-slate-500">Organisez votre semaine intelligemment.</p></div>
        <div className="flex flex-wrap gap-2">
          <Button variant="ghost" onClick={() => goStep(1)}>Mon emploi du temps</Button>
          <Button variant="secondary" onClick={() => open("add", "events", "personnel")}>Ajouter un événement</Button>
          <Button onClick={() => open("generate")}>Générer mon planning</Button>
        </div>
      </header>
      {!panel && <Alert>{error}</Alert>}

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {[["Événements", data.week.filter((x) => x.kind !== "session").length, "bg-blue-500"], ["Tâches restantes", pending.length, "bg-orange-500"], ["Tâches terminées", done, "bg-green-500"], ["Progression hebdomadaire", `${data.assistant.progress} %`, "bg-violet-500"]].map(([label, value, dot]) => (
          <Card key={label} className="!p-4 shadow-sm"><span className={cx("mb-2 block h-1.5 w-8 rounded-full", dot)} /><p className="text-2xl font-bold">{value}</p><p className="text-sm text-slate-500">{label}</p></Card>
        ))}
      </div>

      <Alert>{mail.error}</Alert>
      {mail.changes.length > 0 && <Card className="border-blue-300 shadow-sm">
        <h2 className="text-lg font-semibold">Changements détectés, à valider</h2>
        {mail.changes.map((c) => <div key={c.id} className="mt-2 flex flex-wrap items-center gap-2 rounded-xl bg-blue-50 p-3 text-sm">
          <b className="capitalize">{c.kind === "ferie" ? "Jour férié" : c.kind}</b><span>{c.title}</span>
          <Input aria-label="Date" type="date" className="!w-auto" value={c.date} onChange={(e) => editChange(c.id, { date: e.target.value })} />
          {c.kind !== "annulation" && c.kind !== "ferie" && ["start", "end"].map((k) => <Input key={k} aria-label={k} type="time" className="!w-auto" value={c[k]} onChange={(e) => editChange(c.id, { [k]: e.target.value })} />)}
          <Button size="sm" loading={busy} onClick={() => decide(c, true)}>Accepter</Button>
          <Button size="sm" variant="ghost" onClick={() => decide(c, false)}>Refuser</Button>
          {c.source && <p className="w-full text-slate-500">E-mail : {c.source}</p>}
          {c.warnings.map((w) => <p key={w} className="w-full text-red-700">{w}</p>)}
        </div>)}
      </Card>}

      {conflicts.length > 0 && <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm">
        <span><b>Conflit détecté :</b> {conflicts.map((x) => `${x.title} (${x.date.slice(8)}/${x.date.slice(5, 7)}, ${x.start})`).join(" et ")} se chevauchent. L’assistant ne déplace que les séances de travail.</span>
        <Button size="sm" onClick={() => open("generate")}>Proposer un nouveau créneau</Button>
      </div>}

      {proposal && <Card className="border-orange-300 shadow-sm">
        <h2 className="text-lg font-semibold">Propositions de l’IA, à valider</h2>
        {proposal.items.length === 0 && <Empty>Aucune séance à proposer. Vérifiez vos tâches et vos disponibilités.</Empty>}
        {proposal.items.map((i, n) => <div key={n} className="mt-2 flex flex-wrap items-center gap-2 rounded-xl bg-orange-50 p-2 text-sm">
          <input type="checkbox" checked={i.keep} aria-label={`Accepter ${i.title}`} onChange={(e) => edit(n, { keep: e.target.checked })} />
          <b>{i.title}</b>{i.old && <span className="line-through">{i.old}</span>}
          {["date", "start", "end"].map((k) => <Input key={k} aria-label={k} type={k === "date" ? "date" : "time"} className="!w-auto" value={i[k]} onChange={(e) => edit(n, { [k]: e.target.value })} />)}
          <span className="text-slate-600">{i.reason}</span>
        </div>)}
        {proposal.unplaced.map((u, n) => <p key={n} className="mt-2 text-sm text-red-700">Non planifié : {u.title} ({u.minutes} min). {u.reason}.</p>)}
        <div className="mt-3 flex flex-wrap gap-2">
          <Button onClick={validate} loading={busy} disabled={!proposal.items.some((i) => i.keep)}>Valider la sélection</Button>
          <Button variant="secondary" onClick={() => open("generate")}>Régénérer</Button>
          <Button variant="ghost" onClick={() => setProposal(null)}>Refuser</Button>
        </div>
      </Card>}

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_20rem]">
        <section className="min-w-0 space-y-3">
          <Card className="flex flex-wrap items-center justify-between gap-2 !p-3 shadow-sm">
            <div className="flex items-center gap-1">
              <Button size="sm" variant="ghost" aria-label="Précédent" onClick={() => shift(-1)}>‹</Button>
              <Button size="sm" variant="secondary" onClick={() => setFirst(new Date())}>Aujourd’hui</Button>
              <Button size="sm" variant="ghost" aria-label="Suivant" onClick={() => shift(1)}>›</Button>
              <b className="ml-2 text-sm">{period}</b>
            </div>
            <div className="flex rounded-xl bg-slate-100 p-1">{[["day", "Jour"], ["week", "Semaine"], ["month", "Mois"]].map(([v, l]) => <button key={v} onClick={() => setView(v)} className={cx("rounded-lg px-3 py-1 text-sm", view === v && "bg-white font-semibold shadow-sm")}>{l}</button>)}</div>
          </Card>
          {selected && <Card className="flex flex-wrap items-center gap-2 text-sm shadow-sm">
            <b>{selected.title}</b><span>{selected.date}, {selected.start} à {selected.end}</span>
            {selected.kind === "event" && <Button size="sm" onClick={() => run(async () => startEdit("events", await api.get(`/planning/events/${selected.id}/`)))}>Modifier</Button>}
            {selected.kind === "session" && <Button size="sm" onClick={() => run(async () => { await api.post(`/planning/sessions/${selected.id}/done/`, {}); setSelected(null); })}>{selected.done ? "Marquer non faite" : "Marquer faite"}</Button>}
            {selected.kind === "cours" && <>
              <Button size="sm" onClick={() => startEdit("courses", data.courses.find((c) => c.id === selected.id))}>Modifier le cours</Button>
              <Button size="sm" variant="secondary" onClick={() => startException(selected)}>Déplacer cette séance</Button>
              <Button size="sm" variant="secondary" onClick={() => run(async () => { await api.post("/planning/exceptions/", { course: selected.id, date: selected.date }); setSelected(null); })}>Annuler cette séance</Button>
            </>}
            <Button size="sm" variant="danger" onClick={() => remove(`${{ cours: "courses", event: "events", session: "sessions" }[selected.kind]}/${selected.id}`, selected.kind === "cours" ? `${selected.title} (tout le semestre)` : selected.title)}>Supprimer</Button>
            <Button size="sm" variant="ghost" onClick={() => setSelected(null)}>Fermer</Button>
          </Card>}
          <Calendar view={view} month={first.getMonth() + 1} items={shown} days={Array.from({ length: count }, (_, n) => iso(add(from, n)))}
            onSelect={(x) => x.kind !== "proposal" && setSelected(x)} onMove={move} onDay={(d) => { setFirst(new Date(`${d}T12:00`)); setView("day"); }} />
        </section>

        <aside className="grid content-start gap-5 md:grid-cols-2 xl:grid-cols-1">
          <Card className="shadow-sm">
            <h2 className="mb-2 font-semibold capitalize">{first.toLocaleDateString("fr-FR", { month: "long", year: "numeric" })}</h2>
            <div className="grid grid-cols-7 text-center text-sm">
              {DAYS.map((d) => <span key={d} className="text-slate-400">{d[0]}</span>)}
              {Array.from({ length: 42 }, (_, n) => add(monday(month), n)).map((d) => <button key={iso(d)} onClick={() => { setFirst(d); setView("day"); }} className={cx("rounded-full py-1", d.getMonth() !== first.getMonth() && "text-slate-300", iso(d) === today && "bg-brand-500 font-bold text-white")}>{d.getDate()}</button>)}
            </div>
          </Card>
          <Panel title="Mes tâches et échéances" action="Ajouter" onAction={() => open("add", "tasks")}>
            {data.tasks.length === 0 && <Empty>Aucune tâche. Ajoutez votre première échéance.</Empty>}
            {(allTasks ? [...pending, ...data.tasks.filter((t) => t.done)] : pending.slice(0, 4)).map((t) => {
              const status = t.done ? "Terminée" : t.due_date && t.due_date < today ? "En retard" : data.week.some((x) => x.task === t.id) ? "Planifiée" : "À faire";
              return <div key={t.id} className="rounded-xl bg-slate-50 p-3 text-sm">
                <label className="flex items-start gap-2 font-medium"><input type="checkbox" checked={t.done} onChange={() => run(async () => { await api.patch(`/planning/tasks/${t.id}/`, { done: !t.done }); setProposal(null); })} /><span className={cx(t.done && "line-through")}>{t.title}</span></label>
                <p className="mt-1 text-slate-500">{t.due_date || "Sans échéance"} · priorité {["", "faible", "moyenne", "élevée"][t.priority]}</p>
                <div className="flex items-center justify-between"><span className={cx("rounded-full px-2 text-xs", status === "En retard" ? "bg-red-100" : "bg-blue-100")}>{status}</span>
                  <span><Button size="sm" variant="ghost" onClick={() => startEdit("tasks", t)}>Modifier</Button><Button size="sm" variant="ghost" onClick={() => remove(`tasks/${t.id}`, t.title)}>Supprimer</Button></span></div>
              </div>;
            })}
            {data.tasks.length > 0 && <Button size="sm" variant="secondary" onClick={() => setAllTasks(!allTasks)}>{allTasks ? "Réduire" : "Voir toutes les tâches"}</Button>}
          </Panel>
          <Panel title="Assistant de planification IA" action="Générer" onAction={() => open("generate")}>
            {data.assistant.messages.length === 0 && <Empty>Aucune alerte : pas d’urgence ni de conflit détecté.</Empty>}
            {data.assistant.messages.map((m, n) => <p key={n} className="rounded-xl bg-blue-50 p-3 text-sm">{m}</p>)}
            {data.suggestions.map((x) => <div key={x.source} className="rounded-xl bg-slate-50 p-3 text-sm">{x.from} : {x.title}{x.assignee && ` (pour ${x.assignee})`}
              <Button size="sm" variant="ghost" onClick={() => run(() => api.post("/planning/tasks/", { title: x.title, source: x.source, ...(x.due_date && { due_date: x.due_date }) }))}>Ajouter à mes tâches</Button></div>)}
          </Panel>
        </aside>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel title="Mes objectifs" action="Ajouter" onAction={() => open("add", "goals")}>
          {data.goals.length === 0 && <Empty>Définissez un objectif pour suivre vos progrès.</Empty>}
          {data.goals.map((g) => <div key={g.id} className="rounded-xl bg-slate-50 p-3 text-sm">
            <div className="flex justify-between"><b>{g.title}</b><span>{g.percent} %</span></div>
            <div className="my-2 h-2 rounded-full bg-slate-200"><div className="h-2 rounded-full bg-brand-500" style={{ width: `${g.percent}%` }} /></div>
            <span className="text-slate-500">{g.category || "Sans catégorie"} · avant le {g.due_date}</span>
            <Button size="sm" variant="ghost" onClick={() => startEdit("goals", g)}>Modifier</Button>
            <Button size="sm" variant="ghost" onClick={() => remove(`goals/${g.id}`, g.title)}>Supprimer</Button>
          </div>)}
        </Panel>
        <Panel title="Mes disponibilités" action="Modifier mes disponibilités" onAction={() => goStep(2)}>
          {data.availability.length === 0 && <Empty>Sans disponibilités, l’IA ne peut rien proposer.</Empty>}
          {DAYS.map((d, n) => {
            const list = data.availability.filter((a) => a.weekday === n);
            return list.length > 0 && <p key={d} className="flex justify-between gap-2 text-sm"><b>{d}</b><span>{list.map((a) => `${a.start.slice(0, 5)} à ${a.end.slice(0, 5)}${a.level === "avoid" ? " (à éviter)" : a.level === "ok" ? " (si nécessaire)" : ""}`).join(", ")}</span></p>;
          })}
        </Panel>
      </div>

      {panel === "add" && <Drawer title={editing ? "Modifier" : "Ajouter"} error={error} onClose={close}>
        {!editing && ["courses", "events"].includes(kind) && <div className="flex flex-wrap gap-2">
          {[["Cours récurrent", "courses"], ["Événement ponctuel", "events"], ["Examen", "events", "examen"], ["Réunion", "events", "reunion"], ["Activité personnelle", "events", "personnel"]].map(([l, k, cat]) => <Button key={l} size="sm" variant={kind === k && preset === (cat || null) ? "primary" : "secondary"} onClick={() => open("add", k, cat)}>{l}</Button>)}
        </div>}
        {form}
      </Drawer>}

      {panel === "setup" && <Drawer title="Mon emploi du temps" error={error} onClose={close}>
        <div className="flex gap-1">{[0, 1, 2, 3].map((n) => <span key={n} className={cx("h-1.5 flex-1 rounded-full", n <= step ? "bg-brand-500" : "bg-slate-200")} />)}</div>
        {step === 0 && <p>Bienvenue. Ajoutez vos cours, puis vos disponibilités : votre calendrier se remplira ensuite.</p>}
        {step === 1 && <><Field label="Jour sans cours (Aïd, vacances…)"><Input type="date" value={holiday} onChange={(e) => setHoliday(e.target.value)} /></Field>
          <Button size="sm" variant="secondary" disabled={!holiday} onClick={() => run(async () => { setMail(await api.post("/planning/email-changes/", { holiday })); setHoliday(""); setPanel(null); })}>Proposer l’annulation des cours</Button>{importer}<h3 className="font-semibold">Ou saisir un cours</h3>{form}<h3 className="font-semibold">Mes cours</h3>{rows("courses", data.courses.filter((c) => c.valid_to >= today), (r) => `${r.title}, ${slot(r)}`)}
          {data.exceptions.length > 0 && <><h3 className="font-semibold">Séances modifiées</h3>{rows("exceptions", data.exceptions, (x) => `${data.courses.find((c) => c.id === x.course)?.title} du ${x.date} : ${x.new_date ? `déplacé au ${x.new_date}` : "annulé"}`)}</>}</>}
        {step === 2 && <><h3 className="font-semibold">Mes disponibilités</h3>{rows("availability", data.availability, slot)}{form}</>}
        {step === 3 && <p>{data.courses.length} cours et {data.availability.length} créneau(x) enregistrés. Vos cours sont dans le calendrier.</p>}
        <div className="flex justify-between">
          <Button variant="ghost" disabled={step === 0} onClick={() => goStep(step - 1)}>Retour</Button>
          {step < 3 ? <Button variant="secondary" onClick={() => goStep(step + 1)}>Continuer</Button> : <Button onClick={close}>Terminer</Button>}
        </div>
      </Drawer>}

      {panel === "generate" && <Drawer title="Générer mon planning" error={error} onClose={close}>
        <p className="rounded-xl bg-blue-50 p-3 text-sm">{pending.length} tâche(s) à planifier, {data.availability.length} créneau(x) de disponibilité. Les cours et événements restent à leur place.</p>
        {pending.map((t) => <p key={t.id} className="text-sm">• {t.title}</p>)}
        {choose("span", "Période", [[1, "Une journée"], [7, "Une semaine"], [14, "Deux semaines"], [31, "Un mois"]])}
        {choose("length", "Durée d’une séance", [[30, "30 min"], [60, "1 h"], [90, "1 h 30"], [120, "2 h"]])}
        {choose("pause", "Pause entre deux séances", [[0, "Aucune"], [10, "10 min"], [15, "15 min"], [30, "30 min"]])}
        {choose("daily_max", "Travail maximal par jour", [[60, "1 h"], [120, "2 h"], [240, "4 h"], [360, "6 h"]])}
        {choose("revision", "Révision par matière et par semaine", [[0, "Aucune"], [30, "30 min"], [60, "1 h"], [90, "1 h 30"], [120, "2 h"]])}
        {choose("priority", "Tâches concernées", [[1, "Toutes"], [2, "Priorité moyenne et élevée"], [3, "Priorité élevée"]])}
        <div className="grid grid-cols-2 gap-2">{[["earliest", "Pas avant"], ["latest", "Pas après"]].map(([k, l]) => <Field key={k} label={l}><Input type="time" value={options[k] ?? ""} onChange={(e) => setOptions({ ...options, [k]: e.target.value || undefined })} /></Field>)}</div>
        <div><p className="text-sm font-medium">Catégories (aucune sélection = toutes)</p><div className="flex flex-wrap gap-2">{CATEGORIES.map(([cat]) => {
          const on = options.categories?.includes(cat);
          return <Button key={cat} size="sm" variant={on ? "primary" : "secondary"} onClick={() => setOptions({ ...options, categories: on ? options.categories.filter((v) => v !== cat) : [...(options.categories || []), cat] })}>{cat}</Button>;
        })}</div></div>
        <Button className="w-full" onClick={generate} loading={busy}>Lancer la génération</Button>
      </Drawer>}
    </div>
  );
}

const Empty = ({ children }) => <p className="rounded-xl border border-dashed border-slate-200 p-3 text-center text-sm text-slate-500">{children}</p>;

function Panel({ title, action, onAction, children }) {
  return <Card className="space-y-2 shadow-sm"><div className="flex flex-wrap items-center justify-between gap-2"><h2 className="font-semibold">{title}</h2><Button size="sm" variant="ghost" onClick={onAction}>{action}</Button></div>{children}</Card>;
}

function Drawer({ title, error, onClose, children }) {
  useEffect(() => {
    const key = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div role="dialog" aria-modal="true" aria-label={title} className="h-full w-full max-w-md space-y-4 overflow-y-auto bg-white p-5 shadow-2xl">
        <div className="flex items-center justify-between"><h2 className="text-xl font-bold">{title}</h2><Button size="sm" variant="ghost" onClick={onClose}>Fermer</Button></div>
        <Alert>{error}</Alert>
        {children}
      </div>
    </div>
  );
}
