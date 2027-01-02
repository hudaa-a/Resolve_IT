import { useEffect, useMemo, useState } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { api } from "./commun/api";
import BarreLaterale, { type LienNav } from "./commun/BarreLaterale";
import Chargement from "./commun/Chargement";
import { ConversationsProvider } from "./commun/ConversationsContexte";
import Halo from "./commun/Halo";
import PageConnexion from "./commun/PageConnexion";
import type { ReponseConnexion, UtilisateurSession } from "./commun/types";
import PageAdministration from "./pages/administration/PageAdministration";
import PageAssistant from "./pages/assistant/PageAssistant";
import PageDocuments from "./pages/documents/PageDocuments";
import PageFicheEquipement from "./pages/parc/PageFicheEquipement";
import PageIncidents from "./pages/parc/PageIncidents";
import PageParc from "./pages/parc/PageParc";
import PageTableauDeBord from "./pages/tableau_de_bord/PageTableauDeBord";
import PageTechnicien from "./pages/technicien/PageTechnicien";
import PageTickets from "./pages/tickets/PageTickets";

const LIENS: LienNav[] = [
  { to: "/", label: "Tableau de bord", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/assistant", label: "Assistant", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/tickets", label: "Tickets", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/parc", label: "Parc", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/incidents", label: "Incidents", roles: ["utilisateur", "technicien", "administrateur"] },
  { to: "/documents", label: "Documents", roles: ["technicien", "administrateur"] },
  { to: "/technicien", label: "Technicien", roles: ["technicien", "administrateur"] },
  { to: "/administration", label: "Administration", roles: ["technicien", "administrateur"] },
];

export default function App() {
  const [utilisateur, setUtilisateur] = useState<UtilisateurSession | null>(null);
  const [chargement, setChargement] = useState(true);
  const [replie, setReplie] = useState(false);
  const [mobileOuvert, setMobileOuvert] = useState(false);
  const location = useLocation();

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
      <div className="relative flex min-h-screen items-center justify-center px-4">
        <Halo intensite="discret" />
        <div className="relative z-10 w-full max-w-md">
          <Chargement />
        </div>
      </div>
    );
  }

  if (!utilisateur || !role) {
    return <PageConnexion onConnecte={connecter} />;
  }

  const assistant = location.pathname === "/assistant";
  const marge = replie ? "lg:pl-[72px]" : "lg:pl-[264px]";

  return (
    <ConversationsProvider>
      <div className={`relative overflow-x-hidden ${assistant ? "flex h-dvh flex-col" : "min-h-screen"}`}>
        <Halo intensite="discret" />
        <BarreLaterale
          utilisateur={utilisateur}
          liens={liens}
          replie={replie}
          mobileOuvert={mobileOuvert}
          onReplier={() => setReplie((valeur) => !valeur)}
          onMobile={setMobileOuvert}
          onDeconnecter={deconnecter}
        />
        <main
          className={`relative z-10 min-w-0 ${marge} ${
            assistant ? "flex min-h-0 flex-1 flex-col" : "px-4 py-6 lg:px-8"
          }`}
        >
          <div className={assistant ? "flex min-h-0 flex-1 flex-col" : "mx-auto w-full max-w-[1200px]"}>
            <Routes>
              <Route path="/" element={<PageTableauDeBord utilisateur={utilisateur} />} />
              <Route path="/assistant" element={<PageAssistant utilisateur={utilisateur} />} />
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
          </div>
        </main>
      </div>
    </ConversationsProvider>
  );
}
