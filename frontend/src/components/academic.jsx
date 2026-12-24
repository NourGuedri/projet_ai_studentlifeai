"use client";
/** Briques partagées du module Academic Performance (navigation, formulaire dynamique). */
import { Alert, Card, Loading, btnClass } from "@/components/ui";
import { api } from "@/lib/api";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

export const SP = "/student-performance";

const TABS = [
  { href: "/academic-performance/grade", label: "Prédire ma note" },
  { href: "/academic-performance/success", label: "Réussite ou échec" },
];

export function AcademicNav() {
  const pathname = usePathname();
  return (
    <nav className="mb-6 flex flex-wrap gap-2" aria-label="Academic Performance">
      {TABS.map((t) => (
        <Link key={t.href} href={t.href} className={btnClass(pathname === t.href ? "primary" : "secondary", "sm")}>{t.label}</Link>
      ))}
    </nav>
  );
}

const INPUT = "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-600 focus:outline-none";
const CHOICE_LABELS = { yes: "Oui", no: "Non", F: "Féminin", M: "Masculin" };

/** Validation côté client : même règles que l'API (obligatoire, entier, intervalle). */
function validate(fields, values) {
  const errors = {};
  for (const f of fields) {
    const v = values[f.name];
    if (v === undefined || v === "") { errors[f.name] = "Ce champ est obligatoire."; continue; }
    if (f.type === "categorical") continue;
    const n = Number(v);
    if (!Number.isInteger(n)) errors[f.name] = "Doit être un nombre entier.";
    else if (n < f.min || n > f.max) errors[f.name] = `Doit être compris entre ${f.min} et ${f.max}.`;
  }
  return errors;
}

function Field({ spec, value, error, onChange }) {
  const id = `f-${spec.name}`;
  let control;
  if (spec.type === "categorical") {
    control = (
      <select id={id} className={INPUT} value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
        <option value="">Choisir…</option>
        {spec.choices.map((c) => <option key={c} value={c}>{CHOICE_LABELS[c] || c}</option>)}
      </select>
    );
  } else if (spec.options) {
    control = (
      <select id={id} className={INPUT} value={value ?? ""} onChange={(e) => onChange(e.target.value)}>
        <option value="">Choisir…</option>
        {Object.entries(spec.options).map(([k, label]) => <option key={k} value={k}>{k} – {label}</option>)}
      </select>
    );
  } else {
    control = (
      <input id={id} type="number" inputMode="numeric" step="1" min={spec.min} max={spec.max} className={INPUT}
        value={value ?? ""} onChange={(e) => onChange(e.target.value)} placeholder={`${spec.min} à ${spec.max}`} />
    );
  }
  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium">{spec.label}</label>
      {control}
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  );
}

/**
 * Formulaire de prédiction : le modèle utilisé est celui sélectionné automatiquement pendant
 * l'entraînement (aucun choix d'algorithme). Les champs affichés sont ceux de ce modèle.
 * `renderResult(result)` affiche la réponse de l'API.
 */
export function PredictionForm({ task, renderResult }) {
  const [info, setInfo] = useState(null);
  const [values, setValues] = useState({});
  const [errors, setErrors] = useState({});
  const [result, setResult] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [submitError, setSubmitError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get(`${SP}/models/${task}/`)
      .then(setInfo)
      .catch((e) => setLoadError(e.message || "Impossible de charger le modèle."));
  }, [task]);

  if (loadError) return <Alert>{loadError}</Alert>;
  if (!info) return <Loading />;
  const fields = info.form_fields;

  async function submit(e) {
    e.preventDefault();
    setSubmitError(""); setResult(null);
    const errs = validate(fields, values);
    setErrors(errs);
    if (Object.keys(errs).length) return;
    const inputs = Object.fromEntries(fields.map((f) => [f.name, f.type === "categorical" ? values[f.name] : Number(values[f.name])]));
    setBusy(true);
    try {
      setResult(await api.post(`${SP}/predict/${task}/`, { inputs }));
    } catch (err) {
      const serverErrors = err?.data?.inputs;
      if (serverErrors) setErrors(serverErrors);
      setSubmitError(err.message || "La prédiction a échoué.");
    } finally { setBusy(false); }
  }

  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <Card className="lg:col-span-2">
        <form onSubmit={submit} noValidate>
          <div className="grid gap-4 md:grid-cols-2">
            {fields.map((f) => (
              <Field key={f.name} spec={f} value={values[f.name]} error={errors[f.name]}
                onChange={(v) => setValues((s) => ({ ...s, [f.name]: v }))} />
            ))}
          </div>
          {submitError && <div className="mt-4"><Alert>{submitError}</Alert></div>}
          <button type="submit" disabled={busy} className={btnClass("primary", undefined, "mt-5")}>{busy ? "Calcul…" : "Predict"}</button>
        </form>
      </Card>
      <div>{result ? renderResult(result) : (
        <Card><p className="text-sm text-slate-600">Remplissez le formulaire puis cliquez sur Predict. Le résultat apparaîtra ici.</p></Card>
      )}</div>
    </div>
  );
}