"use client";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { Badge, Card, EmptyState, Loading, PageHeader, ProgressBar, cx } from "@/components/ui";
import { api } from "@/lib/api";
import { LEVELS, label } from "@/lib/labels";

const SUGGESTIONS = ["python", "intelligence artificielle", "web", "données", "cloud", "cybersécurité"];

function FormationCard({ f, reasons, match }) {
  return (
    <Link href={`/learning/formations/${f.id}`} className="group">
      <Card className="flex h-full flex-col gap-3 transition-colors group-hover:border-brand-500">
        <div className="flex items-start justify-between gap-2">
          <h2 className="font-display text-lg font-semibold">{f.title}</h2>
          <div className="flex shrink-0 flex-col items-end gap-1">
            <Badge tone={f.is_published ? "blue" : "slate"}>{f.is_published ? label(LEVELS, f.level) : "Brouillon"}</Badge>
            {match > 0 && <Badge tone="green">{match} % pertinent</Badge>}
          </div>
        </div>
        {f.category && <p className="text-xs font-medium uppercase tracking-wide text-brand-700">{f.category}</p>}
        <p className="line-clamp-2 text-sm text-slate-600">{f.description}</p>
        {reasons?.length > 0 && (
          <ul className="space-y-1 rounded-lg bg-brand-50 p-3 text-sm text-brand-900">
            {reasons.map((r) => <li key={r}>• {r}</li>)}
          </ul>
        )}
        <p className="mt-auto text-sm text-slate-500">{f.teacher_name}, {f.lessons_count} leçon(s)</p>
        {f.enrolled && <ProgressBar value={f.progress} />}
      </Card>
    </Link>
  );
}

export default function FormationsPage() {
  const [formations, setFormations] = useState(null);
  const [reco, setReco] = useState(null);
  const [categories, setCategories] = useState([]);
  const [tab, setTab] = useState("catalogue"); // catalogue | mine
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [level, setLevel] = useState("");
  const [busy, setBusy] = useState(false);
  const first = useRef(true);

  useEffect(() => {
    api.get("/learning/formations/recommended/").then(setReco).catch(() => setReco({ results: [], personalized: false }));
    api.get("/learning/formations/categories/").then(setCategories).catch(() => {});
  }, []);

  useEffect(() => {
    const params = new URLSearchParams();
    if (query.trim()) params.set("search", query.trim());
    if (category) params.set("category", category);
    if (level) params.set("level", level);
    const qs = params.toString();
    const run = () => { setBusy(true); api.get(`/learning/formations/${qs ? `?${qs}` : ""}`).then(setFormations).finally(() => setBusy(false)); };
    if (first.current) { first.current = false; run(); return undefined; }
    const timer = setTimeout(run, 300); // on attend que l'utilisateur finisse de taper
    return () => clearTimeout(timer);
  }, [query, category, level]);

  const searching = Boolean(query.trim() || category || level);
  const list = useMemo(() => (tab === "mine" ? (formations || []).filter((f) => f.enrolled) : formations || []), [formations, tab]);
  if (!formations) return <Loading />;

  return (
    <>
      <PageHeader title="Formations" subtitle="Cherchez ce que vous voulez apprendre, ou laissez la plateforme vous conseiller selon vos cours, quiz, compétences et certifications." />

      <div className="mb-4 flex flex-col gap-3 sm:flex-row">
        <input value={query} onChange={(e) => setQuery(e.target.value)} type="search"
          placeholder="Que voulez-vous apprendre ? ex. python, ia, web, nheb n9ra data…"
          className="w-full rounded-xl border border-brand-200 bg-white px-4 py-2.5 text-sm shadow-sm focus:border-brand-500 focus:outline-none sm:flex-1" />
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="rounded-xl border border-brand-200 bg-white px-3 py-2.5 text-sm">
          <option value="">Toutes les catégories</option>
          {categories.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={level} onChange={(e) => setLevel(e.target.value)} className="rounded-xl border border-brand-200 bg-white px-3 py-2.5 text-sm">
          <option value="">Tous les niveaux</option>
          {LEVELS.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
        </select>
      </div>
      {!searching && (
        <div className="mb-5 flex flex-wrap items-center gap-2 text-sm text-slate-500">
          Essayez :
          {SUGGESTIONS.map((s) => (
            <button key={s} onClick={() => setQuery(s)} className="rounded-full border border-brand-200 bg-white px-3 py-1 text-brand-700 hover:bg-brand-50">{s}</button>
          ))}
        </div>
      )}

      {!searching && tab === "catalogue" && reco && reco.results.length > 0 && (
        <section className="mb-8">
          <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="font-display text-xl font-semibold">Recommandées pour vous</h2>
            <p className="text-xs text-slate-500">
              {reco.personalized
                ? "Calculées à partir de vos cours, résultats de quiz, compétences, certifications et projets. Ce ne sont que des suggestions : vous décidez."
                : "Complétez votre profil (compétences, certifications) et passez des quiz pour obtenir des conseils personnalisés."}
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {reco.results.slice(0, 4).map((f) => <FormationCard key={f.id} f={f} reasons={f.reasons} match={f.match} />)}
          </div>
        </section>
      )}

      <div className="mb-5 flex gap-2">
        {[["catalogue", searching ? "Résultats" : "Catalogue"], ["mine", "Mes inscriptions"]].map(([value, text]) => (
          <button key={value} onClick={() => setTab(value)}
            className={cx("rounded-full border px-3.5 py-1.5 text-sm font-medium", tab === value ? "border-brand-600 bg-brand-600 text-white" : "border-brand-200 bg-white text-brand-700 hover:bg-brand-50")}>
            {text}
          </button>
        ))}
        {busy && <span className="self-center text-xs text-slate-400">Recherche…</span>}
      </div>
      {list.length === 0 ? (
        <EmptyState title={tab === "mine" ? "Aucune inscription" : searching ? "Aucune formation trouvée" : "Aucune formation publiée"}
          text={tab === "mine" ? "Parcourez le catalogue pour vous inscrire." : searching ? "Essayez d'autres mots (ex. « python », « web », « ia »)." : "Revenez bientôt."} />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {list.map((f) => <FormationCard key={f.id} f={f} />)}
        </div>
      )}
    </>
  );
}
