import { useEffect, useMemo, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { api } from "./commun/api";
import Chargement from "./commun/Chargement";
import PageConnexion from "./commun/PageConnexion";
import type { ReponseConnexion, Role, UtilisateurSession } from "./commun/types";
import PageAdministration from "./pages/administration/PageAdministration";
import PageAssistant from "./pages/assistant/PageAssistant";
import PageDocuments from "./pages/documents/PageDocuments";
import PageFicheEquipement from "./pages/parc/PageFicheEquipement";
import PageIncidents from "./pages/parc/PageIncidents";
import PageParc from "./pages/parc/PageParc";
import PageTableauDeBord from "./pages/tableau_de_bord/PageTableauDeBord";
import PageTechnicien from "./pages/technicien/PageTechnicien";
import PageTickets from "./pages/tickets/PageTickets";

type Lien = { to: string; label: string; roles: Role[] };

const LIENS: Lien[] = [
  { to: "/", label: "Tableau de bord", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/assistant", label: "Assistant", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/tickets", label: "Tickets", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/parc", label: "Parc", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/incidents", label: "Incidents", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/documents", label: "Documents", roles: ["technicien", "administrateur"] },
  { to: "/technicien", label: "Technicien", roles: ["technicien", "administrateur"] },
  { to: "/administration", label: "Administration", roles: ["technicien", "administrateur"] },
];

function lienActif({ isActive }: { isActive: boolean }) {
  return `block rounded px-3 py-2 text-sm ${isActive ? "bg-slate-800 text-white" : "text-slate-700 hover:bg-slate-100"}`;
}

export default function App() {
  const [utilisateur, setUtilisateur] = useState<UtilisateurSession | null>(null);
  const [chargement, setChargement] = useState(true);

  useEffect(() => {
    const jeton = sessionStorage.getItem("jeton");
    if (!jeton) {
      setChargement(false);
      return;
    }
    api<UtilisateurSession>("/api/auth/moi")
      .then(setUtilisateur)
      .catch(() => {
        sessionStorage.removeItem("jeton");
        setUtilisateur(null);
      })
      .finally(() => setChargement(false));
  }, []);

  const role = utilisateur?.role;
  const liens = useMemo(
    () => (role ? LIENS.filter((lien) => lien.roles.includes(role)) : []),
    [role],
  );

  function connecter(reponse: ReponseConnexion) {
    sessionStorage.setItem("jeton", reponse.jeton);
    setUtilisateur(reponse.utilisateur);
  }

  function deconnecter() {
    sessionStorage.removeItem("jeton");
    setUtilisateur(null);
  }

  if (chargement) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Chargement />
      </div>
    );
  }

  if (!utilisateur || !role) {
    return <PageConnexion onConnecte={connecter} />;
  }

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl flex-col gap-3 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-lg font-semibold tracking-tight">ResolvIT</p>
          <div className="flex flex-wrap items-center gap-3 text-sm text-slate-600">
            <span>
              {utilisateur.nom} · {utilisateur.role} · {utilisateur.site}
            </span>
            <button
              type="button"
              className="rounded border border-slate-300 px-3 py-1 text-sm text-slate-800"
              onClick={deconnecter}
            >
              Déconnexion
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto flex max-w-5xl flex-col gap-4 px-4 py-4 md:flex-row">
        <nav className="flex flex-row flex-wrap gap-1 md:w-48 md:flex-col">
          {liens.map((lien) => (
            <NavLink key={lien.to} to={lien.to} end={lien.to === "/"} className={lienActif}>
              {lien.label}
            </NavLink>
          ))}
        </nav>

        <main className="min-w-0 flex-1 rounded border border-slate-200 bg-white p-4">
          <Routes>
            <Route path="/" element={<PageTableauDeBord />} />
            <Route path="/assistant" element={<PageAssistant />} />
            <Route path="/tickets" element={<PageTickets />} />
            <Route path="/parc" element={<PageParc />} />
            <Route path="/parc/:id" element={<PageFicheEquipement />} />
            <Route path="/incidents" element={<PageIncidents />} />
            <Route
              path="/documents"
              element={role === "utilisateur" ? <Navigate to="/" replace /> : <PageDocuments />}
            />
            <Route
              path="/technicien"
              element={role === "utilisateur" ? <Navigate to="/" replace /> : <PageTechnicien />}
            />
            <Route
              path="/administration"
              element={
                role === "technicien" || role === "administrateur" ? (
                  <PageAdministration />
                ) : (
                  <Navigate to="/" replace />
                )
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
