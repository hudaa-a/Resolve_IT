import { useEffect, useMemo, useState } from "react";
import { Search, Wrench } from "lucide-react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Chargement from "../../commun/Chargement";
import EntetePage from "../../commun/EntetePage";
import EtatVide from "../../commun/EtatVide";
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
  const [recherche, setRecherche] = useState("");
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

  const visibles = useMemo(() => {
    const q = recherche.trim().toLowerCase();
    if (!q) return file;
    return file.filter(
      (ticket) => ticket.numero.toLowerCase().includes(q) || ticket.titre.toLowerCase().includes(q),
    );
  }, [file, recherche]);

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
    <section className="flex flex-col gap-6">
      <EntetePage
        titre="Espace technicien"
        description="File triée par priorité, puis par échéance."
      />
      {erreur ? <MessageErreur message={erreur} /> : null}
      <label className="relative block max-w-md">
        <span className="sr-only">Recherche</span>
        <Search size={18} strokeWidth={1.5} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-texte-sec" />
        <input
          className="champ champ-avec-icone"
          value={recherche}
          onChange={(event) => setRecherche(event.target.value)}
          placeholder="Numéro ou titre"
        />
      </label>
      {visibles.length === 0 ? (
        <EtatVide icone={<Wrench size={20} strokeWidth={1.5} />} texte="Aucun ticket dans la file." />
      ) : (
        <Tableau
          lignes={visibles}
          colonnes={[
            {
              cle: "numero",
              titre: "Numéro",
              rendu: (ligne) => (
                <button type="button" className="text-accent" onClick={() => void ouvrir(ligne.numero)}>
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
      )}
    </section>
  );
}
