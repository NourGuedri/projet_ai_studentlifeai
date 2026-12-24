"use client";
import { Badge, Card, PageHeader, ProgressBar } from "@/components/ui";
import { AcademicNav, PredictionForm } from "@/components/academic";

function GradeResult({ result }) {
  const grade = result.predicted_grade;
  return (
    <Card>
      <p className="text-sm text-slate-600">Note finale prédite</p>
      <p className="mt-2 font-display text-5xl font-bold text-brand-600">{grade.toFixed(1)} <span className="text-2xl text-slate-500">/ {result.max_grade}</span></p>
      <div className="mt-3"><ProgressBar value={(100 * grade) / result.max_grade} tone={grade >= 10 ? "green" : "blue"} /></div>
      <p className="mt-3 text-sm"><Badge tone={grade >= 10 ? "green" : "red"}>{grade >= 10 ? "Au-dessus du seuil de réussite (10)" : "En dessous du seuil de réussite (10)"}</Badge></p>
      <p className="mt-3 text-xs text-slate-500">Estimation statistique issue d'un modèle entraîné sur des données réelles : elle ne garantit pas votre note.</p>
    </Card>
  );
}

export default function GradePredictionPage() {
  return (
    <>
      <PageHeader title="Prédire ma note finale" subtitle="Régression : estimation de la note finale G3 sur 20." />
      <AcademicNav />
      <PredictionForm task="regression" renderResult={(r) => <GradeResult result={r} />} />
    </>
  );
}
