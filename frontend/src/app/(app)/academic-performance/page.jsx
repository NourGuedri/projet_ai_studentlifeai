import { redirect } from "next/navigation";

// La page « Vue d'ensemble » a été supprimée : on renvoie vers la première page du module
// (le lien du Dashboard vers /academic-performance continue ainsi de fonctionner).
export default function AcademicHome() {
  redirect("/academic-performance/grade");
}
