import { useEffect, useMemo, useState } from "react";
import { Plus, Search, Ticket } from "lucide-react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Bouton from "../../commun/Bouton";
import Champ from "../../commun/Champ";
import Chargement from "../../commun/Chargement";
import EntetePage from "../../commun/EntetePage";
import EtatVide from "../../commun/EtatVide";
import MessageErreur from "../../commun/MessageErreur";
import Selecteur from "../../commun/Selecteur";
import Tableau from "../../commun/Tableau";
import type { Categorie, Priorite, StatutTicket, UtilisateurSession } from "../../commun/types";
import FicheTicket from "./FicheTicket";
import FormulaireCreation from "./FormulaireCreation";
import {
  CATEGORIES,
  LIBELLE_CATEGORIE,
  LIBELLE_STATUT,
  PRIORITES,
  STATUTS,
  formaterDate,
  nomPersonne,
  tonPriorite,
  tonStatut,
  type FicheTicket as Fiche,
  type ResumeTicket,
} from "./typesTickets";

type Vue = "liste" | "creation" | "fiche";

export default function PageTickets() {
  const [moi, setMoi] = useState<UtilisateurSession | null>(null);
  const [tickets, setTickets] = useState<ResumeTicket[]>([]);
  const [fiche, setFiche] = useState<Fiche | null>(null);
  const [vue, setVue] = useState<Vue>("liste");
  const [statut, setStatut] = useState("");
  const [priorite, setPriorite] = useState("");
  const [categorie, setCategorie] = useState("");
  const [recherche, setRecherche] = useState("");
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState("");

  async function chargerListe() {
    const params = new URLSearchParams();
    if (statut) params.set("statut", statut);
    if (priorite) params.set("priorite", priorite);
    if (categorie) params.set("categorie", categorie);
    const suffixe = params.toString() ? `?${params.toString()}` : "";
    const liste = await api<ResumeTicket[]>(`/api/tickets${suffixe}`);
    setTickets(liste);
  }

  useEffect(() => {
    api<UtilisateurSession>("/api/auth/moi")
      .then(setMoi)
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger la session.");
      });
  }, []);

  useEffect(() => {
    setChargement(true);
    chargerListe()
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger les tickets.");
      })
      .finally(() => setChargement(false));
  }, [statut, priorite, categorie]);

  async function ouvrir(numero: string) {
    setErreur("");
    try {
      const detail = await api<Fiche>(`/api/tickets/${numero}`);
      setFiche(detail);
      setVue("fiche");
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "Impossible d'ouvrir le ticket.");
    }
  }

  const visibles = useMemo(() => {
    const q = recherche.trim().toLowerCase();
    if (!q) return tickets;
    return tickets.filter(
      (ticket) =>
        ticket.numero.toLowerCase().includes(q) || ticket.titre.toLowerCase().includes(q),
    );
  }, [tickets, recherche]);

  if (!moi && chargement) {
    return <Chargement texte="Chargement des tickets…" />;
  }

  if (vue === "creation") {
    return (
      <FormulaireCreation
        onAnnuler={() => setVue("liste")}
        onCree={(creee) => {
          setFiche(creee);
          setVue("fiche");
          void chargerListe();
        }}
      />
    );
  }

  if (vue === "fiche" && fiche && moi) {
    return (
      <FicheTicket
        fiche={fiche}
        role={moi.role}
        utilisateurId={moi.id}
        onRetour={() => {
          setVue("liste");
          void chargerListe();
        }}
        onMaj={setFiche}
      />
    );
  }

  return (
    <section className="flex flex-col gap-6">
      <EntetePage
        titre="Tickets"
        description="Suivez vos demandes, leur priorité et leur échéance."
        action={
          <Bouton variante="principal" onClick={() => setVue("creation")}>
            <Plus size={18} strokeWidth={1.5} />
            Nouveau ticket
          </Bouton>
        }
      />
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="carte barre-filtres grid gap-3 md:grid-cols-4 md:items-end">
        <Champ
          label="Recherche"
          icone={<Search size={18} strokeWidth={1.5} />}
          value={recherche}
          onChange={(event) => setRecherche(event.target.value)}
          placeholder="Numéro ou titre"
        />
        <Selecteur label="Statut" value={statut} onChange={(event) => setStatut(event.target.value)}>
          <option value="">Tous</option>
          {STATUTS.map((valeur) => (
            <option key={valeur} value={valeur}>
              {LIBELLE_STATUT[valeur as StatutTicket]}
            </option>
          ))}
        </Selecteur>
        <Selecteur label="Priorité" value={priorite} onChange={(event) => setPriorite(event.target.value)}>
          <option value="">Toutes</option>
          {PRIORITES.map((valeur) => (
            <option key={valeur} value={valeur}>
              {valeur}
            </option>
          ))}
        </Selecteur>
        <Selecteur label="Catégorie" value={categorie} onChange={(event) => setCategorie(event.target.value)}>
          <option value="">Toutes</option>
          {CATEGORIES.map((valeur) => (
            <option key={valeur} value={valeur}>
              {LIBELLE_CATEGORIE[valeur as Categorie]}
            </option>
          ))}
        </Selecteur>
      </div>

      {chargement ? (
        <Chargement texte="Chargement des tickets…" />
      ) : visibles.length === 0 ? (
        <EtatVide
          icone={<Ticket size={20} strokeWidth={1.5} />}
          texte="Aucun ticket ne correspond à ces filtres."
          action={
            <Bouton variante="principal" onClick={() => setVue("creation")}>
              Nouveau ticket
            </Bouton>
          }
        />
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
              cle: "statut",
              titre: "Statut",
              rendu: (ligne) => <Badge texte={LIBELLE_STATUT[ligne.statut]} ton={tonStatut(ligne.statut)} />,
            },
            {
              cle: "priorite",
              titre: "Priorité",
              rendu: (ligne) => <Badge texte={ligne.priorite} ton={tonPriorite(ligne.priorite as Priorite)} />,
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
