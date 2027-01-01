import { useEffect, useState } from "react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Chargement from "../../commun/Chargement";
import MessageErreur from "../../commun/MessageErreur";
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
    <section className="flex flex-col gap-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-xl font-semibold">Tickets</h1>
        <button
          type="button"
          className="w-full rounded bg-slate-800 px-3 py-2 text-sm text-white sm:w-auto"
          onClick={() => setVue("creation")}
        >
          Nouveau ticket
        </button>
      </div>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="grid gap-3 sm:grid-cols-3">
        <label className="block text-sm text-slate-700">
          Statut
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={statut}
            onChange={(event) => setStatut(event.target.value)}
          >
            <option value="">Tous</option>
            {STATUTS.map((valeur) => (
              <option key={valeur} value={valeur}>
                {LIBELLE_STATUT[valeur as StatutTicket]}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-slate-700">
          Priorité
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={priorite}
            onChange={(event) => setPriorite(event.target.value)}
          >
            <option value="">Toutes</option>
            {PRIORITES.map((valeur) => (
              <option key={valeur} value={valeur}>
                {valeur}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-slate-700">
          Catégorie
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={categorie}
            onChange={(event) => setCategorie(event.target.value)}
          >
            <option value="">Toutes</option>
            {CATEGORIES.map((valeur) => (
              <option key={valeur} value={valeur}>
                {LIBELLE_CATEGORIE[valeur as Categorie]}
              </option>
            ))}
          </select>
        </label>
      </div>

      {chargement ? (
        <Chargement texte="Chargement des tickets…" />
      ) : (
        <Tableau
          vide="Aucun ticket."
          lignes={tickets}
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
