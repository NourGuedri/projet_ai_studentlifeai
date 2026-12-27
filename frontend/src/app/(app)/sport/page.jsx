"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { Alert, Badge, Button, Card, EmptyState, Field, Input, Loading, PageHeader, ProgressBar, ScoreRing, Select } from "@/components/ui";
import { BarChart, StatCard } from "@/components/admin";
import { api } from "@/lib/api";
import { CoachAvatar, Figure } from "@/components/sport/Figure";

const LibCtx = createContext({ byName: {}, byKey: {} });
function motionOf(b, lib) {
  if (b.motion) return b.motion;
  const hit = lib.byName[b.name];
  if (hit) return hit.motion;
  if (b.kind === "cardio") return /vélo/i.test(b.name) ? "bike" : /corde/i.test(b.name) ? "rope" : /marche/i.test(b.name) ? "walk" : "run";
  return b.kind === "warmup" ? "walk" : "stretch";
}

const dayLabel = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" });

const IMPORTANCE_LABELS = {
  time_ratio: "durée de la séance par rapport à votre temps libre",
  level: "votre niveau",
  intensity: "l'intensité",
  sessions_per_week: "le nombre de séances par semaine",
  sleep_hours: "votre sommeil",
  study_hours_week: "votre charge d'études",
  load_index: "la charge hebdomadaire",
  weekly_minutes: "le volume hebdomadaire",
};

const DEFAULT_PROFILE = {
  goal: "bien_etre", level: "debutant", equipment: "aucun", age: 21, study_hours_week: 25,
  sleep_hours: 7, free_minutes_day: 45, available_days: [0, 1, 2, 3, 4, 5, 6],
  gender: "", weight_kg: "", height_cm: "", days_per_week: "", reminders_enabled: true,
};

/* Estimation du niveau (modèle de classification entraîné sur des données réelles de salle de sport) */
function LevelHelper({ profile, levels, onLevel }) {
  const [open, setOpen] = useState(false);
  const [habits, setHabits] = useState({ usual_sessions_week: 2, usual_minutes: 45 });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const ready = profile.gender && profile.weight_kg && profile.height_cm && profile.age;

  async function estimate() {
    setBusy(true); setError(""); setMsg("");
    try {
      const r = await api.post("/sport/level/", {
        gender: profile.gender, age: Number(profile.age), weight_kg: Number(profile.weight_kg),
        height_cm: Number(profile.height_cm), ...habits,
      });
      onLevel(r.level);
      setMsg(`Niveau suggéré : ${levels.find((l) => l.value === r.level)?.label ?? r.level}. Vous pouvez le modifier.`);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return (
    <div className="sm:col-span-2 rounded-lg border border-brand-100 bg-brand-50/40 p-3 text-sm">
      <button type="button" className="font-medium text-brand-700" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? "Masquer" : "Je ne sais pas quel niveau choisir"}
      </button>
      {open && (
        <div className="mt-3 space-y-3">
          <p className="text-slate-600">Dites-nous ce que vous faites aujourd'hui : l'IA estime votre niveau. Elle a besoin de votre âge, sexe, poids et taille (remplis plus bas).</p>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Séances de sport par semaine, aujourd'hui">
              <Input type="number" min={0} max={7} value={habits.usual_sessions_week}
                onChange={(e) => setHabits({ ...habits, usual_sessions_week: Number(e.target.value) })} />
            </Field>
            <Field label="Durée habituelle d'une séance (minutes)">
              <Input type="number" min={0} max={240} step={5} value={habits.usual_minutes}
                onChange={(e) => setHabits({ ...habits, usual_minutes: Number(e.target.value) })} />
            </Field>
          </div>
          <Button type="button" variant="secondary" size="sm" loading={busy} disabled={!ready} onClick={estimate}>Estimer mon niveau</Button>
          {!ready && <p className="text-xs text-slate-500">Remplissez d'abord l'âge, le sexe, le poids et la taille.</p>}
          <Alert tone="info">{msg}</Alert>
          <Alert>{error}</Alert>
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------ BF48 : profil -> programme */
function ProfileForm({ options, initial, hasPlan, onGenerated }) {
  const [p, setP] = useState({ ...DEFAULT_PROFILE, ...(initial || {}) });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (key) => (e) => setP({ ...p, [key]: e.target.value });
  const num = (key) => (e) => setP({ ...p, [key]: e.target.value === "" ? "" : Number(e.target.value) });
  const days = new Set(p.available_days);
  const toggleDay = (d) => {
    const next = new Set(days);
    next.has(d) ? next.delete(d) : next.add(d);
    setP({ ...p, available_days: [...next].sort() });
  };

  async function submit(e) {
    e.preventDefault();
    if (hasPlan && !confirm("Un nouveau programme remplace l'actuel. Vos séances déjà faites sont conservées dans l'historique. Continuer ?")) return;
    setBusy(true);
    setError("");
    const body = { ...p, days_per_week: p.days_per_week === "" || p.days_per_week == null ? null : Number(p.days_per_week), weight_kg: p.weight_kg === "" ? null : p.weight_kg, height_cm: p.height_cm === "" ? null : p.height_cm };
    try {
      onGenerated(await api.post("/sport/plan/", body));
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return (
    <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2">
      <Field label="Mon objectif">
        <Select value={p.goal} onChange={set("goal")}>{options.goals.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</Select>
      </Field>
      <Field label="Mon niveau">
        <Select value={p.level} onChange={set("level")}>{options.levels.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</Select>
      </Field>
      <LevelHelper profile={p} levels={options.levels} onLevel={(level) => setP((cur) => ({ ...cur, level }))} />
      <Field label="Mon matériel">
        <Select value={p.equipment} onChange={set("equipment")}>{options.equipment.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</Select>
      </Field>
      <Field label="Mon âge">
        <Input required type="number" min={16} max={40} value={p.age} onChange={num("age")} />
      </Field>
      <Field label="Temps libre un jour d'entraînement (minutes)" hint="Le programme ne dépassera jamais ce temps.">
        <Input required type="number" min={15} max={240} step={5} value={p.free_minutes_day} onChange={num("free_minutes_day")} />
      </Field>
      <Field label="Heures d'études par semaine" hint="Cours, projets et révisions.">
        <Input required type="number" min={0} max={70} value={p.study_hours_week} onChange={num("study_hours_week")} />
      </Field>
      <Field label="Heures de sommeil par nuit">
        <Input required type="number" min={3} max={12} step={0.5} value={p.sleep_hours} onChange={num("sleep_hours")} />
      </Field>
      <Field label="Sexe (facultatif)" hint="Sert uniquement à estimer les calories.">
        <Select value={p.gender} onChange={set("gender")}>
          <option value="">Je préfère ne pas le dire</option>
          {options.genders.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </Select>
      </Field>
      <Field label="Poids en kg (facultatif)">
        <Input type="number" min={30} max={200} step={0.5} value={p.weight_kg ?? ""} onChange={num("weight_kg")} />
      </Field>
      <Field label="Taille en cm (facultatif)">
        <Input type="number" min={130} max={220} value={p.height_cm ?? ""} onChange={num("height_cm")} />
      </Field>
      <Field label="Combien de jours par semaine je veux m'entraîner" hint="Choisissez 3, 4 ou 5 jours : le coach prépare le programme de chaque jour. Sinon l'IA choisit pour vous.">
        <Select value={p.days_per_week ?? ""} onChange={set("days_per_week")}>
          <option value="">L'IA choisit pour moi</option>
          <option value={3}>3 jours par semaine</option>
          <option value={4}>4 jours par semaine</option>
          <option value={5}>5 jours par semaine</option>
        </Select>
      </Field>
      <label className="flex items-center gap-2 self-end text-sm text-slate-700">
        <input type="checkbox" checked={!!p.reminders_enabled} onChange={(e) => setP({ ...p, reminders_enabled: e.target.checked })} />
        Me rappeler mes séances (notifications)
      </label>
      <fieldset className="sm:col-span-2">
        <legend className="mb-1.5 text-sm font-medium text-slate-700">Jours où je peux m'entraîner</legend>
        <div className="flex flex-wrap gap-2">
          {options.days.map((d) => (
            <label key={d.value} className={`cursor-pointer rounded-lg border px-3 py-1.5 text-sm ${days.has(d.value) ? "border-brand-600 bg-brand-50 font-medium text-brand-700" : "border-brand-100 text-slate-600"}`}>
              <input type="checkbox" className="sr-only" checked={days.has(d.value)} onChange={() => toggleDay(d.value)} />
              {d.label}
            </label>
          ))}
        </div>
      </fieldset>
      <div className="sm:col-span-2 flex flex-col gap-3">
        <Alert>{error}</Alert>
        <div><Button type="submit" loading={busy}>{hasPlan ? "Générer un nouveau programme" : "Générer mon programme"}</Button></div>
      </div>
    </form>
  );
}

/* ------------------------------------------------------------ programme : efficace et durable */
function PlanSummary({ plan, notice }) {
  const risky = plan.high_dropout_risk;
  const pct = plan.predicted_adherence;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-5">
        {pct !== null && <ScoreRing percent={Math.round(pct)} size={104} />}
        <div className="min-w-0 space-y-1.5">
          <p className="text-lg font-semibold">
            {plan.sessions_per_week} séances de {plan.minutes_per_session} min par semaine
          </p>
          <p className="text-sm text-slate-600">
            {plan.goal_label} · {plan.level_label} · volume {plan.weekly_minutes} min (objectif ≈ {plan.weekly_target_min} min)
          </p>
          <div className="flex flex-wrap gap-2">
            {pct === null ? <Badge tone="slate">Sans prédiction</Badge> : (
              <>
                <Badge tone={pct >= 70 ? "green" : "amber"}>Vous devriez tenir ≈ {Math.round(pct)} % des séances</Badge>
                <Badge tone={risky ? "red" : "green"}>{risky ? "Risque d'abandon élevé" : "Risque d'abandon faible"} ({Math.round(plan.dropout_probability * 100)} %)</Badge>
              </>
            )}
            {plan.weekly_kcal && <Badge tone="blue">≈ {plan.weekly_kcal} kcal par semaine (indicatif)</Badge>}
            {plan.adaptations > 0 && <Badge tone="blue">Adapté {plan.adaptations} fois</Badge>}
          </div>
        </div>
      </div>
      <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">
        {plan.rationale.map((r) => <li key={r}>{r}</li>)}
      </ul>
      <p className="text-xs text-slate-500">{notice}</p>
    </div>
  );
}

/* ------------------------------------------------------------ le coach : semaine type */
function WeekTemplate({ plan }) {
  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-600">
        Voici votre semaine type de {plan.sessions_per_week} jours. Les autres jours sont des jours de repos : marche légère ou étirements, c'est là que le corps progresse.
      </p>
      <ol className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
        {plan.week_template.map((d) => (
          <li key={d.day} className="rounded-lg border border-brand-100 bg-brand-50/40 px-3 py-2 text-sm">
            <span className="font-semibold text-brand-700">Jour {d.day}</span>
            <span className="block text-slate-700">{d.title}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}

/* ------------------------------------------------------------ BF49 : manque de temps */
function AdaptPanel({ plan, progress, onAdapted }) {
  const [minutes, setMinutes] = useState(Math.max(15, Math.round(plan.minutes_per_session * 0.7 / 5) * 5));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function adapt() {
    setBusy(true);
    setError("");
    try {
      onAdapted(await api.post("/sport/plan/adapt/", { free_minutes_day: Number(minutes) }));
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  return (
    <div className="space-y-3">
      {progress.suggest_adapt && <Alert tone="info">{progress.message}</Alert>}
      <p className="text-sm text-slate-600">
        Examens, projet à rendre, fatigue ? Dites combien de minutes vous avez vraiment : les séances à venir sont raccourcies
        (jamais supprimées) et le programme est recalculé. Les séances déjà faites sont conservées.
      </p>
      <div className="flex flex-wrap items-end gap-3">
        <Field label="Temps libre par séance (minutes)">
          <Input type="number" min={15} max={240} step={5} value={minutes} onChange={(e) => setMinutes(e.target.value)} className="w-40" />
        </Field>
        <Button variant="secondary" loading={busy} onClick={adapt}>Adapter mon programme</Button>
      </div>
      <Alert>{error}</Alert>
    </div>
  );
}

/* ------------------------------------------------------------ BF50 : suivi des séances */
const STATUS = { planned: ["slate", "Prévue"], done: ["green", "Faite"], skipped: ["amber", "Passée"] };

function SessionRow({ s, onChanged, onError, defaultOpen = false }) {
  const lib = useContext(LibCtx);
  const [open, setOpen] = useState(defaultOpen);
  const [effort, setEffort] = useState("");
  const [busy, setBusy] = useState("");
  const [moveTo, setMoveTo] = useState("");

  async function run(name, path, body) {
    setBusy(name);
    onError("");
    try {
      await api.post(`/sport/sessions/${s.id}/${path}/`, body ?? {});
      await onChanged();
    } catch (err) { onError(err.message); }
    finally { setBusy(""); }
  }

  const [tone, label] = s.is_missed ? ["red", "Manquée"] : STATUS[s.status];
  const planned = s.status === "planned";
  return (
    <li className="py-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="min-w-0 text-left">
          <p className="font-medium">{s.title}</p>
          <p className="text-sm text-slate-600">
            {dayLabel(s.date)} · {s.minutes} min{s.original_minutes ? ` (au lieu de ${s.original_minutes})` : ""}{s.calories_estimate ? ` · ≈ ${s.calories_estimate} kcal` : ""} · {open ? "masquer" : "voir le détail"}
          </p>
        </button>
        <Badge tone={tone}>{label}</Badge>
      </div>

      {open && (
        <div className="mt-3 space-y-3 rounded-lg bg-brand-50/50 p-3 text-sm">
          {s.coach_note && (
            <p className="rounded-md border border-brand-100 bg-white p-2.5 text-slate-700">
              <strong className="text-brand-700">Le mot du coach : </strong>{s.coach_note}
            </p>
          )}
          <ol className="space-y-2.5">
            {s.blocks.map((b, i) => (
              <li key={`${b.name}-${i}`} className="rounded-md bg-white p-2.5">
                <div className="flex gap-3">
                  <Figure motion={motionOf(b, lib)} className="h-20 w-24 shrink-0 rounded-md bg-brand-50/60" label={b.name} />
                  <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                  <strong>{b.kind === "exercise" ? `${i}. ` : ""}{b.name}</strong>
                  <span className="text-slate-500">{b.minutes} min</span>
                </div>
                <p className="text-slate-700">{b.detail}</p>
                {b.muscles?.length > 0 && <p className="text-xs text-brand-700">{b.muscles.join(" · ")}</p>}
                {b.tip && <p className="mt-0.5 text-xs text-slate-600"><strong>Conseil :</strong> {b.tip}</p>}
                {(b.easier || b.harder) && (
                  <p className="mt-0.5 text-xs text-slate-500">
                    {b.easier && <>Plus facile : {b.easier}. </>}{b.harder && <>Plus dur : {b.harder}.</>}
                  </p>
                )}
                {b.video && <a href={b.video} target="_blank" rel="noopener noreferrer" className="mt-1 inline-block text-xs font-medium text-brand-700 underline">Voir une vidéo</a>}
                  </div>
                </div>
              </li>
            ))}
          </ol>
        </div>
      )}

      {planned && (
        <div className="mt-3 flex flex-wrap items-end gap-2">
          <Select aria-label="Effort ressenti" value={effort} onChange={(e) => setEffort(e.target.value)} className="!w-auto">
            <option value="">Effort ressenti (facultatif)</option>
            {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => <option key={n} value={n}>{n} / 10</option>)}
          </Select>
          <Button size="sm" variant="success" loading={busy === "complete"} disabled={!!busy}
            onClick={() => run("complete", "complete", { perceived_effort: effort ? Number(effort) : null })}>Séance faite</Button>
          {s.minutes > 15 && (
            <Button size="sm" variant="secondary" loading={busy === "shorten"} disabled={!!busy}
              onClick={() => run("shorten", "shorten", { minutes: Math.max(15, Math.round(s.minutes / 2 / 5) * 5) })}>Version courte</Button>
          )}
          <Button size="sm" variant="ghost" loading={busy === "skip"} disabled={!!busy} onClick={() => run("skip", "skip")}>Passer</Button>
          <Input aria-label="Nouvelle date" type="date" value={moveTo} onChange={(e) => setMoveTo(e.target.value)} className="!w-auto" />
          <Button size="sm" variant="ghost" loading={busy === "move"} disabled={!!busy || !moveTo} onClick={() => run("move", "move", { date: moveTo })}>Déplacer</Button>
        </div>
      )}
      {s.status === "done" && s.perceived_effort && <p className="mt-1 text-xs text-slate-500">Effort ressenti : {s.perceived_effort} / 10</p>}
    </li>
  );
}

function Sessions({ plan, onChanged, onError }) {
  const weeks = [...new Set(plan.sessions.map((s) => s.week_index))].sort((x, y) => x - y);
  const next = plan.sessions.find((s) => s.status === "planned" && !s.is_missed);
  const [week, setWeek] = useState(next?.week_index ?? weeks[0]);
  if (!weeks.length) return <p className="text-sm text-slate-600">Aucune séance à venir.</p>;
  const current = weeks.includes(week) ? week : weeks[0];
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Semaines du programme">
        {weeks.map((w) => (
          <button key={w} type="button" role="tab" aria-selected={w === current} onClick={() => setWeek(w)}
            className={`rounded-lg border px-3 py-1.5 text-sm ${w === current ? "border-brand-600 bg-brand-50 font-medium text-brand-700" : "border-brand-100 text-slate-600"}`}>
            Semaine {w}{w === plan.weeks ? " (allégée)" : ""}
          </button>
        ))}
      </div>
      <ul className="divide-y divide-brand-50">
        {plan.sessions.filter((s) => s.week_index === current).map((s) => (
          <SessionRow key={s.id} s={s} onChanged={onChanged} onError={onError} defaultOpen={next?.id === s.id} />
        ))}
      </ul>
    </div>
  );
}

function Progress({ progress, plan }) {
  const rate = progress.planned_sessions ? Math.round((progress.done_sessions / progress.planned_sessions) * 100) : 0;
  return (
    <div className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <StatCard label="Séances faites" value={`${progress.done_sessions} / ${progress.planned_sessions}`} tone="green" />
        <StatCard label="Minutes d'entraînement" value={progress.done_minutes} tone="blue" />
        <StatCard label="Séances d'affilée" value={progress.streak} hint="Les plus récentes, sans interruption" tone="blue" />
      </div>
      <div>
        <p className="mb-1 text-sm text-slate-600">Avancement du programme : {rate} %</p>
        <ProgressBar value={rate} />
      </div>
      <BarChart title="Séances faites par semaine" tone="green"
        data={progress.weeks.map((w) => ({ label: `S${w.week}`, value: w.done }))} />
      <p className="text-xs text-slate-500">
        Prévues par semaine : {progress.weeks.map((w) => `S${w.week} ${w.planned}`).join(" · ")}.
        {plan.high_dropout_risk ? " Le risque d'abandon est élevé : pensez à utiliser « Version courte »." : ""}
      </p>
    </div>
  );
}

function ModelCard({ model }) {
  if (!model) {
    return <Alert tone="info">Les modèles de prédiction ne sont pas disponibles sur ce serveur : le programme est généré par des règles, sans estimation de ce que vous tiendrez.</Alert>;
  }
  const r = model.regression, c = model.classification;
  const top = Object.keys(model.importance || {}).slice(0, 3).map((k) => IMPORTANCE_LABELS[k] || k);
  return (
    <div className="space-y-2 text-sm text-slate-700">
      <p>
        Deux modèles de machine learning choisissent un programme que vous avez de bonnes chances de tenir :
        <strong> {r.model}</strong> (régression) prédit le % de séances que vous ferez (erreur moyenne ≈ {r.mae.toFixed(1)} points, R² = {r.r2.toFixed(2)}) et
        <strong> {c.model}</strong> (classification) détecte le risque d'abandon (rappel = {Math.round(c.recall * 100)} %, F1 = {c.f1.toFixed(2)}, AUC = {c.auc.toFixed(2)}, seuil = {model.threshold}).
      </p>
      {top.length > 0 && <p>Ce qui compte le plus : {top.join(", ")}.</p>}
      {model.gym && (
        <p>
          Deux autres modèles viennent de données réelles de salle de sport ({model.gym.n_rows} adhérents) :
          <strong> {model.gym.calories.model}</strong> estime les calories d'une séance (erreur moyenne ≈ {Math.round(model.gym.calories.mae)} kcal, R² = {model.gym.calories.r2.toFixed(2)}) et
          <strong> {model.gym.level.model}</strong> estime votre niveau ({Math.round(model.gym.level.accuracy * 100)} % de bonnes réponses).
          Ces adhérents ont de 18 à 59 ans et les calories de ce jeu de données sont plutôt élevées : prenez-les comme un ordre de grandeur.
        </p>
      )}
      <p className="text-xs text-slate-500">
        Limite : {model.dataset} Les prédictions sont des estimations, pas des certitudes.
      </p>
    </div>
  );
}

/* ------------------------------------------------------------ séance guidée (lecteur) */
const fmt = (sec) => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;

function buildSteps(session, lib) {
  const steps = [];
  const ex = session.blocks.filter((b) => b.kind === "exercise");
  session.blocks.forEach((b) => {
    const motion = motionOf(b, lib);
    if (b.kind !== "exercise") {
      const seconds = b.kind === "stretch" ? 40 : Math.max(30, Math.round(b.minutes * 60));
      steps.push({ type: "timer", title: b.name, motion, seconds, text: b.detail, tip: b.tip, video: b.video });
      return;
    }
    const sets = b.sets || 1;
    const hold = /s$/.test(String(b.reps)) ? parseInt(b.reps, 10) : null;
    for (let n = 1; n <= sets; n += 1) {
      steps.push({ type: hold ? "timer" : "work", title: b.name, motion, seconds: hold, set: n, sets, reps: b.reps, text: hold ? `Tenez ${hold} secondes` : `${b.reps} répétitions`, tip: b.tip, easier: b.easier, harder: b.harder, video: b.video, muscles: b.muscles });
      const lastOfAll = b === ex[ex.length - 1] && n === sets;
      if (!lastOfAll && b.rest_s) steps.push({ type: "rest", title: "Repos", motion: "stretch", seconds: b.rest_s, text: n === sets ? "Prochain exercice bientôt" : `Série ${n + 1} dans un instant` });
    }
  });
  return steps;
}

function WorkoutPlayer({ session, who, onClose, onDone }) {
  const lib = useContext(LibCtx);
  const steps = useMemo(() => buildSteps(session, lib), [session, lib]);
  const [i, setI] = useState(0);
  const [left, setLeft] = useState(steps[0]?.seconds ?? 0);
  const [paused, setPaused] = useState(false);
  const [effort, setEffort] = useState("7");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const finished = i >= steps.length;
  const step = steps[i];

  const go = useCallback((n) => { setI(n); setLeft(steps[n]?.seconds ?? 0); }, [steps]);
  useEffect(() => {
    if (finished || paused || !step?.seconds) return undefined;
    const id = setInterval(() => setLeft((v) => v - 1), 1000);
    return () => clearInterval(id);
  }, [finished, paused, step]);
  useEffect(() => { if (!finished && step?.seconds && left <= 0) go(i + 1); }, [left, finished, step, i, go]);

  async function finish() {
    setBusy(true); setError("");
    try { await api.post(`/sport/sessions/${session.id}/complete/`, { perceived_effort: Number(effort) }); await onDone(); }
    catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/60 p-0 sm:items-center sm:p-4" role="dialog" aria-modal="true" aria-label="Séance guidée">
      <div className="max-h-full w-full max-w-xl overflow-y-auto rounded-t-2xl bg-white p-5 shadow-xl sm:rounded-2xl">
        <div className="mb-3 flex items-center justify-between gap-3">
          <p className="text-sm font-medium text-slate-600">{session.title}</p>
          <button type="button" onClick={onClose} className="rounded-md px-2 py-1 text-sm text-slate-500 hover:bg-slate-100">Quitter</button>
        </div>
        <ProgressBar value={Math.round((Math.min(i, steps.length) / Math.max(steps.length, 1)) * 100)} />
        {finished ? (
          <div className="space-y-4 py-4 text-center">
            <div className="flex justify-center"><CoachAvatar who={who} mood="cheer" size={72} /></div>
            <h2 className="text-xl font-semibold">Bravo, séance terminée !</h2>
            <p className="text-sm text-slate-600">Chaque séance tenue vous rapproche de votre objectif. Comment était l'effort ?</p>
            <Select aria-label="Effort ressenti" value={effort} onChange={(e) => setEffort(e.target.value)}>
              {Array.from({ length: 10 }, (_, n) => n + 1).map((n) => <option key={n} value={n}>{n} / 10</option>)}
            </Select>
            <Alert>{error}</Alert>
            <Button loading={busy} onClick={finish}>Enregistrer la séance</Button>
          </div>
        ) : (
          <div className="space-y-3 pt-3">
            <Figure motion={step.motion} className="mx-auto h-48 w-full max-w-sm rounded-xl bg-brand-50/60" label={step.title} />
            <div className="text-center">
              <p className="text-xs uppercase tracking-wide text-slate-500">
                {step.type === "rest" ? "Repos" : step.sets ? `Série ${step.set} sur ${step.sets}` : "Étape"} · {i + 1}/{steps.length}
              </p>
              <h2 className="text-xl font-semibold">{step.title}</h2>
              {step.muscles?.length > 0 && <p className="text-xs text-brand-700">{step.muscles.join(" · ")}</p>}
              <p className="mt-1 text-slate-700">{step.text}</p>
              {step.seconds ? <p className="mt-2 text-4xl font-bold tabular-nums text-brand-700" aria-live="off">{fmt(Math.max(left, 0))}</p> : null}
            </div>
            {step.tip && <p className="rounded-lg bg-slate-50 p-2.5 text-sm text-slate-700"><strong>Conseil du coach :</strong> {step.tip}</p>}
            {step.easier && <p className="text-xs text-slate-500">Plus facile : {step.easier}. Plus dur : {step.harder}.</p>}
            <div className="flex flex-wrap justify-center gap-2 pt-1">
              {step.seconds ? (
                <>
                  <Button variant="secondary" onClick={() => setPaused(!paused)}>{paused ? "Reprendre" : "Pause"}</Button>
                  <Button onClick={() => go(i + 1)}>{step.type === "rest" ? "Passer le repos" : "Suivant"}</Button>
                </>
              ) : <Button onClick={() => go(i + 1)}>Série terminée</Button>}
              {i > 0 && <Button variant="ghost" onClick={() => go(i - 1)}>Précédent</Button>}
              {step.video && <a href={step.video} target="_blank" rel="noopener noreferrer" className="self-center text-sm font-medium text-brand-700 underline">Voir une vidéo</a>}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------ onglet Aujourd'hui */
const MOOD_TONE = { cheer: "green", proud: "green", calm: "blue", alert: "amber" };

function TodayTab({ plan, brief, who, onStart, onTab }) {
  const next = plan.sessions.find((s) => s.id === brief?.next_session?.id) || plan.sessions.find((s) => s.status === "planned");
  const lib = useContext(LibCtx);
  const exercises = next ? next.blocks.filter((b) => b.kind === "exercise").slice(0, 4) : [];
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card className="lg:col-span-2">
        <div className="flex items-start gap-4">
          <CoachAvatar who={who} mood={brief?.mood} size={64} />
          <div className="min-w-0 flex-1 space-y-2">
            <p className="text-lg font-semibold">{brief?.headline || "Votre coach"}</p>
            <p className="text-slate-700">{brief?.message || "Je prépare votre résumé…"}</p>
            {brief?.goal && (
              <div className="max-w-md">
                <p className="mb-1 text-xs text-slate-500">Objectif « {brief.goal.label} » : {brief.goal.percent} % du programme fait</p>
                <ProgressBar value={brief.goal.percent} />
              </div>
            )}
            <div className="flex flex-wrap gap-2 pt-1">
              <Button size="sm" variant="secondary" onClick={() => onTab("coach")}>Parler à mon coach</Button>
            </div>
          </div>
        </div>
      </Card>
      <Card className="lg:col-span-2">
        {next ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-xs uppercase tracking-wide text-slate-500">{brief?.next_session?.is_today ? "Aujourd'hui" : dayLabel(next.date)}</p>
                <h2 className="text-xl font-semibold">{next.title}</h2>
                <p className="text-sm text-slate-600">{next.minutes} min{next.calories_estimate ? ` · ≈ ${next.calories_estimate} kcal` : ""} · {next.blocks.filter((b) => b.kind === "exercise").length} exercices</p>
              </div>
              <Button onClick={() => onStart(next)}>Démarrer la séance</Button>
            </div>
            {exercises.length > 0 && (
              <ul className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {exercises.map((b) => (
                  <li key={b.name} className="rounded-xl bg-brand-50/60 p-2 text-center">
                    <Figure motion={motionOf(b, lib)} className="h-24 w-full" label={b.name} />
                    <p className="line-clamp-2 text-xs font-medium text-slate-700">{b.name}</p>
                  </li>
                ))}
              </ul>
            )}
            {next.coach_note && <p className="rounded-lg border border-brand-100 bg-white p-3 text-sm text-slate-700"><strong className="text-brand-700">Le mot du coach : </strong>{next.coach_note}</p>}
          </div>
        ) : <EmptyState title="Programme terminé" text="Bravo ! Générez un nouveau programme pour continuer à progresser." />}
      </Card>
      {brief?.tips?.length > 0 && (
        <Card>
          <h2 className="mb-2 text-lg font-semibold">Conseils du coach</h2>
          <ul className="list-disc space-y-1.5 pl-5 text-sm text-slate-700">{brief.tips.map((t) => <li key={t}>{t}</li>)}</ul>
        </Card>
      )}
      {brief?.badges?.length > 0 && (
        <Card>
          <h2 className="mb-2 text-lg font-semibold">Mes médailles</h2>
          <ul className="grid grid-cols-2 gap-2 text-sm">
            {brief.badges.map((b) => (
              <li key={b.key} title={b.hint} className={`rounded-lg border px-3 py-2 ${b.earned ? "border-brand-600 bg-brand-50 font-medium text-brand-700" : "border-slate-200 text-slate-400"}`}>
                {b.earned ? "★ " : "☆ "}{b.label}
                {!b.earned && <span className="block text-xs font-normal">{b.hint}</span>}
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}

/* ------------------------------------------------------------ bibliothèque d'exercices */
function LibraryTab({ data }) {
  const [q, setQ] = useState("");
  const [muscle, setMuscle] = useState("");
  const [equipment, setEquipment] = useState("");
  const [open, setOpen] = useState(null);
  if (!data) return <Loading />;
  const list = data.exercises.filter((e) =>
    (!q || e.name.toLowerCase().includes(q.toLowerCase())) && (!muscle || e.muscles.includes(muscle)) && (!equipment || e.equipment.includes(equipment)));
  return (
    <div className="space-y-4">
      <Card>
        <div className="grid gap-3 sm:grid-cols-3">
          <Field label="Rechercher"><Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Squat, pompes…" /></Field>
          <Field label="Muscle">
            <Select value={muscle} onChange={(e) => setMuscle(e.target.value)}>
              <option value="">Tous</option>{data.muscles.map((m) => <option key={m}>{m}</option>)}
            </Select>
          </Field>
          <Field label="Matériel">
            <Select value={equipment} onChange={(e) => setEquipment(e.target.value)}>
              <option value="">Tout</option><option value="aucun">Aucun matériel</option><option value="halteres">Haltères / élastiques</option><option value="salle">Salle de sport</option>
            </Select>
          </Field>
        </div>
      </Card>
      <p className="text-sm text-slate-600">{list.length} exercice{list.length > 1 ? "s" : ""}. Cliquez pour voir la démonstration en grand.</p>
      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {list.map((e) => (
          <li key={e.key}>
            <button type="button" onClick={() => setOpen(e)} className="w-full rounded-xl border border-brand-100 bg-white p-2 text-left shadow-sm hover:border-brand-600">
              <Figure motion={e.motion} className="h-28 w-full rounded-lg bg-brand-50/60" label={e.name} />
              <p className="mt-1 line-clamp-2 text-sm font-medium">{e.name}</p>
              <p className="text-xs text-brand-700">{e.muscles.join(" · ")}</p>
            </button>
          </li>
        ))}
      </ul>
      {open && (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/60 sm:items-center sm:p-4" role="dialog" aria-modal="true" aria-label={open.name}>
          <div className="max-h-full w-full max-w-lg space-y-3 overflow-y-auto rounded-t-2xl bg-white p-5 sm:rounded-2xl">
            <div className="flex items-start justify-between gap-3">
              <h2 className="text-lg font-semibold">{open.name}</h2>
              <button type="button" onClick={() => setOpen(null)} className="rounded-md px-2 py-1 text-sm text-slate-500 hover:bg-slate-100">Fermer</button>
            </div>
            <Figure motion={open.motion} className="mx-auto h-56 w-full rounded-xl bg-brand-50/60" label={open.name} />
            <div className="flex flex-wrap gap-2">{open.muscles.map((m) => <Badge key={m} tone="green">{m}</Badge>)}</div>
            <p className="text-sm text-slate-700"><strong>Comment faire :</strong> {open.tip}</p>
            {open.easier && <p className="text-sm text-slate-600"><strong>Plus facile :</strong> {open.easier}</p>}
            {open.harder && <p className="text-sm text-slate-600"><strong>Plus dur :</strong> {open.harder}</p>}
            <a href={open.video} target="_blank" rel="noopener noreferrer" className="inline-block text-sm font-medium text-brand-700 underline">Voir des vidéos de cet exercice</a>
            <p className="text-xs text-slate-500">La démonstration animée est un schéma simplifié : suivez toujours les conseils ci-dessus et allez-y doucement.</p>
          </div>
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------ chat avec le coach IA */
function CoachTab({ who, setWho, plan, brief, onAdapted, onTab }) {
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const end = useRef(null);
  useEffect(() => {
    try { setMsgs(JSON.parse(localStorage.getItem("sport-coach-chat") || "[]")); } catch { /* ignore */ }
  }, []);
  useEffect(() => {
    try { localStorage.setItem("sport-coach-chat", JSON.stringify(msgs.slice(-30))); } catch { /* ignore */ }
    end.current?.scrollIntoView?.({ block: "end" });
  }, [msgs]);

  async function send(message) {
    const m = message.trim();
    if (!m || busy) return;
    const history = msgs.slice(-8).map((x) => ({ role: x.role, text: x.text }));
    setMsgs((cur) => [...cur, { role: "user", text: m }]);
    setText(""); setBusy(true); setError("");
    try {
      const r = await api.post("/sport/coach/chat/", { message: m, history });
      setMsgs((cur) => [...cur, { role: "coach", text: r.reply, suggestions: r.suggestions, action: r.action, source: r.source }]);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  async function act(a) {
    setError("");
    try {
      if (a.type === "adapt") { onAdapted(await api.post("/sport/plan/adapt/", { free_minutes_day: a.minutes })); setMsgs((c) => [...c, { role: "coach", text: `C'est fait : vos prochaines séances durent ${a.minutes} minutes. Courage !` }]); }
      else onTab("today");
    } catch (err) { setError(err.message); }
  }
  const starters = ["Quelle est ma prochaine séance ?", "Je suis fatigué, que faire ?", "Comment rester motivé ?", "Comment bien récupérer ?"];
  const last = msgs[msgs.length - 1];
  return (
    <Card className="mx-auto max-w-2xl">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-3">
          <CoachAvatar who={who} mood={brief?.mood} size={48} />
          <div><p className="font-semibold">Coach {who === "salma" ? "Salma" : "Karim"}</p><p className="text-xs text-slate-500">Votre coach personnel · conseils généraux, pas un avis médical</p></div>
        </div>
        <Select aria-label="Choisir mon coach" value={who} onChange={(e) => setWho(e.target.value)} className="!w-auto">
          <option value="salma">Salma</option><option value="karim">Karim</option>
        </Select>
      </div>
      <div className="h-[22rem] space-y-3 overflow-y-auto rounded-xl bg-slate-50 p-3" aria-live="polite">
        {msgs.length === 0 && <p className="text-sm text-slate-500">Posez-moi une question sur votre séance, votre motivation, la fatigue ou la récupération.</p>}
        {msgs.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm ${m.role === "user" ? "bg-brand-600 text-white" : "bg-white text-slate-800 shadow-sm"}`}>
              <p className="whitespace-pre-wrap">{m.text}</p>
              {m.action && i === msgs.length - 1 && <Button size="sm" className="mt-2" onClick={() => act(m.action)}>{m.action.label}</Button>}
            </div>
          </div>
        ))}
        {busy && <p className="text-xs text-slate-500">Le coach écrit…</p>}
        <div ref={end} />
      </div>
      <Alert>{error}</Alert>
      <div className="mt-3 flex flex-wrap gap-2">
        {(last?.role === "coach" && last.suggestions?.length ? last.suggestions : starters).map((s) => (
          <button key={s} type="button" onClick={() => send(s)} className="rounded-full border border-brand-100 px-3 py-1 text-xs text-brand-700 hover:bg-brand-50">{s}</button>
        ))}
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(text); }} className="mt-3 flex gap-2">
        <Input aria-label="Votre message" maxLength={600} value={text} onChange={(e) => setText(e.target.value)} placeholder="Écrivez à votre coach…" />
        <Button type="submit" loading={busy} disabled={!text.trim()}>Envoyer</Button>
      </form>
      {last?.source && <p className="mt-2 text-xs text-slate-400">{last.source === "gemini" ? "Réponse générée par l'IA (Gemini)." : "Réponse du coach intégré (règles et suivi de votre programme)."}</p>}
    </Card>
  );
}

/* ------------------------------------------------------------ page */
const TABS = [["today", "Aujourd'hui"], ["program", "Programme"], ["exercises", "Exercices"], ["coach", "Coach"], ["progress", "Progrès"]];

export default function SportPage() {
  const [options, setOptions] = useState(null);
  const [profile, setProfile] = useState(undefined);
  const [plan, setPlan] = useState(undefined);
  const [brief, setBrief] = useState(null);
  const [libData, setLibData] = useState(null);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [tab, setTab] = useState("today");
  const [playing, setPlaying] = useState(null);
  const [who, setWhoState] = useState("salma");

  useEffect(() => { try { setWhoState(localStorage.getItem("sport-coach-who") || "salma"); } catch { /* ignore */ } }, []);
  const setWho = (v) => { setWhoState(v); try { localStorage.setItem("sport-coach-who", v); } catch { /* ignore */ } };

  const loadBrief = useCallback(() => api.get("/sport/coach/").then(setBrief).catch(() => {}), []);
  const loadPlan = useCallback(async () => { try { setPlan(await api.get("/sport/plan/")); loadBrief(); } catch (e) { setError(e.message); } }, [loadBrief]);

  useEffect(() => {
    api.get("/sport/options/").then(setOptions).catch((e) => setError(e.message));
    api.get("/sport/profile/").then(setProfile).catch((e) => setError(e.message));
    api.get("/sport/exercises/").then(setLibData).catch(() => {});
    loadPlan();
  }, [loadPlan]);

  const lib = useMemo(() => ({
    byName: Object.fromEntries((libData?.exercises || []).map((e) => [e.name, e])),
    byKey: Object.fromEntries((libData?.exercises || []).map((e) => [e.key, e])),
  }), [libData]);

  if (!options || plan === undefined || profile === undefined) return error ? <Alert>{error}</Alert> : <Loading />;

  const onNewPlan = (p) => { setPlan(p); setShowForm(false); setError(""); loadBrief(); };
  const onDone = async () => { setPlaying(null); await loadPlan(); setTab("today"); };

  return (
    <LibCtx.Provider value={lib}>
      <PageHeader title="Mon coach sportif"
        subtitle="Une vraie appli de sport : programme jour par jour, exercices animés, séance guidée et un coach IA qui vous accompagne vers votre objectif."
        actions={plan && !showForm ? <Button variant="secondary" onClick={() => { setShowForm(true); setTab("program"); }}>Changer de programme</Button> : null} />
      <Alert>{error}</Alert>

      {plan && (
        <nav className="sticky top-0 z-30 -mx-1 mb-5 flex gap-1 overflow-x-auto rounded-xl bg-white/90 p-1 shadow-sm backdrop-blur" role="tablist" aria-label="Sections du sport">
          {TABS.map(([k, l]) => (
            <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
              className={`whitespace-nowrap rounded-lg px-4 py-2 text-sm ${tab === k ? "bg-brand-600 font-semibold text-white" : "text-slate-600 hover:bg-brand-50"}`}>{l}</button>
          ))}
        </nav>
      )}

      {(!plan || showForm) && (
        <Card className="mb-6">
          <div className="mb-4 flex items-center gap-3">
            <CoachAvatar who={who} mood="cheer" size={56} />
            <div>
              <h2 className="text-lg font-semibold">{plan ? "Nouveau programme" : "Bonjour, je suis votre coach !"}</h2>
              <p className="text-sm text-slate-600">Dites-moi qui vous êtes : je teste de nombreux programmes et je garde celui qui atteint votre objectif tout en restant réaliste avec vos études et votre sommeil.</p>
            </div>
          </div>
          <ProfileForm options={options} initial={profile} hasPlan={!!plan} onGenerated={onNewPlan} />
        </Card>
      )}

      {plan ? (
        <>
          {tab === "today" && <TodayTab plan={plan} brief={brief} who={who} onStart={setPlaying} onTab={setTab} />}
          {tab === "program" && (
            <div className="grid gap-6 lg:grid-cols-2">
              <Card className="lg:col-span-2"><h2 className="mb-3 text-lg font-semibold">Mon programme</h2><PlanSummary plan={plan} notice={options.notice} /></Card>
              <Card className="lg:col-span-2"><h2 className="mb-3 text-lg font-semibold">Ma semaine type</h2><WeekTemplate plan={plan} /></Card>
              <Card className="lg:col-span-2"><h2 className="mb-3 text-lg font-semibold">Mes séances</h2><Sessions plan={plan} onChanged={loadPlan} onError={setError} /></Card>
              <Card className="lg:col-span-2"><h2 className="mb-3 text-lg font-semibold">Je manque de temps</h2><AdaptPanel key={plan.adaptations} plan={plan} progress={plan.progress} onAdapted={onNewPlan} /></Card>
            </div>
          )}
          {tab === "exercises" && <LibraryTab data={libData} />}
          {tab === "coach" && <CoachTab who={who} setWho={setWho} plan={plan} brief={brief} onAdapted={onNewPlan} onTab={setTab} />}
          {tab === "progress" && (
            <div className="grid gap-6 lg:grid-cols-2">
              <Card><h2 className="mb-3 text-lg font-semibold">Mon suivi</h2><Progress progress={plan.progress} plan={plan} /></Card>
             
            </div>
          )}
          {playing && <WorkoutPlayer session={playing} who={who} onClose={() => setPlaying(null)} onDone={onDone} />}
        </>
      ) : !showForm && (
        <EmptyState title="Pas encore de programme" text="Remplissez le formulaire pour générer votre premier programme de 4 semaines." />
      )}
    </LibCtx.Provider>
  );
}
