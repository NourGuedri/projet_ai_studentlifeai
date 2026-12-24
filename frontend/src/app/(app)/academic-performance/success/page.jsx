"use client";
import { AcademicNav, PredictionForm } from "@/components/academic";
import { Badge, Card, PageHeader, ProgressBar } from "@/components/ui";

function SuccessResult({ result }) {
  const pass = result.prediction === "Pass";
  const pct = typeof result.probability === "number" ? Math.round(result.probability * 100) : null;
  return (
    <Card>
      <p className="text-sm text-slate-600">Résultat prédit</p>
      <p className="mt-3"><Badge tone={pass ? "green" : "red"}>{pass ? "Réussite (Pass)" : "Échec (Fail)"}</Badge></p>
      {pct !== null && (
        <div className="mt-4">
          <p className="mb-1 text-sm">Probabilité de cette classe : <span className="font-semibold">{pct}%</span></p>
          <ProgressBar value={pct} tone={pass ? "green" : "blue"} />
        </div>
      )}
      <p className="mt-3 text-xs text-slate-500">Pass : note finale ≥ 10 / 20. Estimation statistique, non garantie.</p>
    </Card>
  );
}

export default function SuccessPredictionPage() {
  return (
    <>
      <PageHeader title="Réussite ou échec" subtitle="Classification : l'étudiant réussira-t-il (G3 ≥ 10) ?" />
      <AcademicNav />
      <PredictionForm task="classification" renderResult={(r) => <SuccessResult result={r} />} />
    </>
  );
}
