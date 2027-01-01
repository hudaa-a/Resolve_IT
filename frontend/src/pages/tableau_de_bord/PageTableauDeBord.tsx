import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Chargement from "../../commun/Chargement";
import MessageErreur from "../../commun/MessageErreur";
import Tableau from "../../commun/Tableau";
import type { EtatService, TableauDeBord } from "../../commun/types";

function tonEtat(etat: EtatService): "ok" | "alerte" | "danger" {
  if (etat === "operationnel") return "ok";
  if (etat === "degrade") return "alerte";
  return "danger";
}

export default function PageTableauDeBord() {
  const [donnees, setDonnees] = useState<TableauDeBord | null>(null);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState("");

  useEffect(() => {
    api<TableauDeBord>("/api/tableau-de-bord")
      .then(setDonnees)
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger le tableau de bord.");
      })
      .finally(() => setChargement(false));
  }, []);

  if (chargement) {
    return <Chargement texte="Chargement du tableau de bord…" />;
  }

  if (!donnees) {
    return <MessageErreur message={erreur || "Impossible de charger le tableau de bord."} />;
  }

  return (
    <section className="flex flex-col gap-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-xl font-semibold">Tableau de bord</h1>
        <Link
          to="/assistant"
          className="inline-block rounded bg-slate-800 px-3 py-2 text-center text-sm text-white"
        >
          Ouvrir l’assistant
        </Link>
      </div>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div>
        <h2 className="mb-2 text-base font-semibold">Incidents du site</h2>
        <Tableau
          vide="Aucun incident en cours sur votre site."
          lignes={donnees.incidents}
          colonnes={[
            { cle: "id", titre: "Numéro", rendu: (ligne) => ligne.id },
            { cle: "titre", titre: "Titre", rendu: (ligne) => ligne.titre },
            { cle: "service", titre: "Service", rendu: (ligne) => ligne.service ?? "—" },
            {
              cle: "statut",
              titre: "Statut",
              rendu: (ligne) => <Badge texte={ligne.statut} ton="danger" />,
            },
          ]}
        />
        <p className="mt-2 text-sm">
          <Link to="/incidents" className="text-slate-800 underline">
            Voir tous les incidents
          </Link>
        </p>
      </div>

      <div>
        <h2 className="mb-2 text-base font-semibold">État des services</h2>
        <Tableau
          vide="Aucun service."
          lignes={donnees.services}
          colonnes={[
            { cle: "nom", titre: "Service", rendu: (ligne) => ligne.nom },
            {
              cle: "critique",
              titre: "Criticité",
              rendu: (ligne) => (ligne.critique ? "Critique" : "Standard"),
            },
            {
              cle: "etat",
              titre: "État",
              rendu: (ligne) => <Badge texte={ligne.etat} ton={tonEtat(ligne.etat)} />,
            },
          ]}
        />
      </div>

      <div>
        <h2 className="mb-2 text-base font-semibold">Équipements</h2>
        <Tableau
          vide="Aucun équipement."
          lignes={donnees.equipements}
          colonnes={[
            {
              cle: "id",
              titre: "Identifiant",
              rendu: (ligne) => (
                <Link to={`/parc/${ligne.id}`} className="underline">
                  {ligne.id}
                </Link>
              ),
            },
            { cle: "nom", titre: "Nom", rendu: (ligne) => ligne.nom },
            {
              cle: "etat",
              titre: "État",
              rendu: (ligne) => <Badge texte={ligne.etat} ton={tonEtat(ligne.etat)} />,
            },
          ]}
        />
      </div>

      <div>
        <h2 className="mb-2 text-base font-semibold">Tickets ouverts</h2>
        <Tableau
          vide="Aucun ticket ouvert."
          lignes={donnees.tickets_ouverts}
          colonnes={[
            { cle: "numero", titre: "Numéro", rendu: (ligne) => ligne.numero },
            { cle: "titre", titre: "Titre", rendu: (ligne) => ligne.titre },
            { cle: "priorite", titre: "Priorité", rendu: (ligne) => ligne.priorite },
            { cle: "statut", titre: "Statut", rendu: (ligne) => ligne.statut },
          ]}
        />
      </div>
    </section>
  );
}
