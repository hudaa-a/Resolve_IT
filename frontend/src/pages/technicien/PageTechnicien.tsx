import { useEffect, useState } from "react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Chargement from "../../commun/Chargement";
import MessageErreur from "../../commun/MessageErreur";
import Tableau from "../../commun/Tableau";
import type { UtilisateurSession } from "../../commun/types";
import FicheTicket from "../tickets/FicheTicket";
import {
  LIBELLE_CATEGORIE,
  LIBELLE_STATUT,
  formaterDate,
  nomPersonne,
  tonPriorite,
  tonStatut,
  type FicheTicket as Fiche,
  type ResumeTicket,
} from "../tickets/typesTickets";

export default function PageTechnicien() {
  const [moi, setMoi] = useState<UtilisateurSession | null>(null);
  const [file, setFile] = useState<ResumeTicket[]>([]);
  const [fiche, setFiche] = useState<Fiche | null>(null);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState("");

  async function chargerFile() {
    const liste = await api<ResumeTicket[]>("/api/tickets?tri=priorite_echeance");
    setFile(liste.filter((ticket) => ticket.statut !== "cloture"));
  }

  useEffect(() => {
    Promise.all([api<UtilisateurSession>("/api/auth/moi"), chargerFile()])
      .then(([session]) => setMoi(session))
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger la file.");
      })
      .finally(() => setChargement(false));
  }, []);

  async function ouvrir(numero: string) {
    setErreur("");
    try {
      const detail = await api<Fiche>(`/api/tickets/${numero}`);
      setFiche(detail);
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "Impossible d'ouvrir le ticket.");
    }
  }

  if (chargement) {
    return <Chargement texte="Chargement de la file…" />;
  }

  if (fiche && moi) {
    return (
      <FicheTicket
        fiche={fiche}
        role={moi.role}
        utilisateurId={moi.id}
        onRetour={() => {
          setFiche(null);
          void chargerFile().catch((err) => {
            setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger la file.");
          });
        }}
        onMaj={setFiche}
      />
    );
  }

  return (
    <section className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">Espace technicien</h1>
      <p className="text-sm text-slate-600">File triée par priorité, puis par échéance.</p>
      {erreur ? <MessageErreur message={erreur} /> : null}
      <Tableau
        vide="Aucun ticket dans la file."
        lignes={file}
        colonnes={[
          {
            cle: "numero",
            titre: "Numéro",
            rendu: (ligne) => (
              <button
                type="button"
                className="text-left text-sm underline"
                onClick={() => void ouvrir(ligne.numero)}
              >
                {ligne.numero}
              </button>
            ),
          },
          { cle: "titre", titre: "Titre", rendu: (ligne) => ligne.titre },
          {
            cle: "priorite",
            titre: "Priorité",
            rendu: (ligne) => <Badge texte={ligne.priorite} ton={tonPriorite(ligne.priorite)} />,
          },
          {
            cle: "statut",
            titre: "Statut",
            rendu: (ligne) => <Badge texte={LIBELLE_STATUT[ligne.statut]} ton={tonStatut(ligne.statut)} />,
          },
          {
            cle: "categorie",
            titre: "Catégorie",
            rendu: (ligne) => LIBELLE_CATEGORIE[ligne.categorie],
          },
          { cle: "technicien", titre: "Technicien", rendu: (ligne) => nomPersonne(ligne.technicien) },
          { cle: "echeance", titre: "Échéance", rendu: (ligne) => formaterDate(ligne.echeance) },
        ]}
      />
    </section>
  );
}
