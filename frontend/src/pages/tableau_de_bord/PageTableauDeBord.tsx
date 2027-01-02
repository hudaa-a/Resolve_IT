import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, Monitor, Server, Ticket } from "lucide-react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Carte from "../../commun/Carte";
import Chargement from "../../commun/Chargement";
import EtatVide from "../../commun/EtatVide";
import { libelle } from "../../commun/libelles";
import MessageErreur from "../../commun/MessageErreur";
import type { EtatService, TableauDeBord, UtilisateurSession } from "../../commun/types";

function tonEtat(etat: EtatService): "ok" | "alerte" | "danger" {
  if (etat === "operationnel") return "ok";
  if (etat === "degrade") return "alerte";
  return "danger";
}

function pastille(etat: EtatService): string {
  if (etat === "operationnel") return "bg-succes";
  if (etat === "degrade") return "bg-attention";
  return "bg-danger";
}

type Props = {
  utilisateur: UtilisateurSession;
};

export default function PageTableauDeBord({ utilisateur }: Props) {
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

  const servicesTouches = donnees.services.filter((service) => service.etat !== "operationnel").length;
  const chiffres = [
    { label: "Tickets ouverts", valeur: donnees.tickets_ouverts.length, icone: Ticket },
    { label: "Incidents en cours", valeur: donnees.incidents.length, icone: AlertTriangle },
    { label: "Services touchés", valeur: servicesTouches, icone: Server },
    { label: "Équipements", valeur: donnees.equipements.length, icone: Monitor },
  ];

  return (
    <section className="relative flex flex-col gap-8">
      <div
        className="pointer-events-none absolute -top-16 right-0 h-64 w-64 rounded-full bg-[radial-gradient(circle,rgb(42_150_148_/_0.22),transparent_70%)]"
        aria-hidden="true"
      />
      <div className="bandeau-lumiere relative px-6 py-10 sm:px-10 sm:py-12">
        <p className="text-xs tracking-[0.28em] text-accent uppercase">Tableau de bord</p>
        <div className="mt-5 flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h1 className="titre-ambiance">Bonjour {utilisateur.nom}</h1>
            <p className="mt-4 max-w-2xl text-[15px] text-texte-sec">
              Vue d’ensemble de votre site, de vos tickets et de vos équipements.
            </p>
          </div>
          <Link to="/assistant" className="bouton bouton-principal bouton-pilule shrink-0">
            Ouvrir l’assistant
          </Link>
        </div>
      </div>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {chiffres.map((item) => {
          const Icone = item.icone;
          return (
            <Carte lueur key={item.label} className="flex items-center gap-4 p-5">
              <span className="flex h-10 w-10 items-center justify-center rounded-full bg-accent/10 text-accent">
                <Icone size={18} strokeWidth={1.5} />
              </span>
              <div>
                <p className="text-3xl font-light text-accent">{item.valeur}</p>
                <p className="text-sm text-texte-sec">{item.label}</p>
              </div>
            </Carte>
          );
        })}
      </div>

      {donnees.incidents.length > 0 ? (
        <div className="rounded-[16px] border border-danger/40 bg-danger-fond p-4">
          <p className="flex items-center gap-2 font-medium text-danger">
            <AlertTriangle size={18} strokeWidth={1.5} />
            Incident en cours
          </p>
          <ul className="mt-3 flex flex-col gap-2">
            {donnees.incidents.map((incident) => (
              <li key={incident.id} className="text-[15px] text-texte">
                {incident.id} · {incident.titre}
                {incident.service ? ` · ${incident.service}` : ""}
              </li>
            ))}
          </ul>
          <Link to="/incidents" className="mt-3 inline-block text-sm text-accent">
            Voir tous les incidents
          </Link>
        </div>
      ) : null}

      <div>
        <h2 className="mb-4 text-xs tracking-[0.24em] text-accent uppercase">État des services</h2>
        {donnees.services.length === 0 ? (
          <EtatVide icone={<Server size={20} strokeWidth={1.5} />} texte="Aucun service." />
        ) : (
          <div className="grille-expertise sm:grid-cols-2 xl:grid-cols-4">
            {donnees.services.map((service) => (
              <div key={service.id} className="flex min-h-28 flex-col justify-between gap-4 p-5">
                <div>
                  <p className="text-[15px] text-texte">{service.nom}</p>
                  <p className="mt-1 text-xs text-texte-sec">{service.critique ? "Critique" : "Standard"}</p>
                </div>
                <span className="flex items-center gap-2 text-xs text-texte-sec">
                  <span className={`h-2 w-2 rounded-full ${pastille(service.etat)}`} />
                  {libelle(service.etat)}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div>
          <h2 className="mb-4 text-xs tracking-[0.24em] text-accent uppercase">Tickets récents</h2>
          {donnees.tickets_ouverts.length === 0 ? (
            <EtatVide icone={<Ticket size={20} strokeWidth={1.5} />} texte="Aucun ticket ouvert." />
          ) : (
            <Carte lueur className="divide-y divide-bordure">
              {donnees.tickets_ouverts.map((ticket) => (
                <Link
                  key={ticket.numero}
                  to="/tickets"
                  className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-accent/10"
                >
                  <div>
                    <p className="text-sm text-accent">{ticket.numero}</p>
                    <p className="text-[15px] text-texte">{ticket.titre}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge texte={ticket.priorite} ton={ticket.priorite === "P1" ? "danger" : ticket.priorite === "P2" ? "alerte" : "neutre"} />
                    <Badge texte={libelle(ticket.statut)} />
                  </div>
                </Link>
              ))}
            </Carte>
          )}
        </div>
        <div>
          <h2 className="mb-4 text-xs tracking-[0.24em] text-accent uppercase">Équipements</h2>
          {donnees.equipements.length === 0 ? (
            <EtatVide icone={<Monitor size={20} strokeWidth={1.5} />} texte="Aucun équipement." />
          ) : (
            <Carte lueur className="divide-y divide-bordure">
              {donnees.equipements.map((equipement) => (
                <Link
                  key={equipement.id}
                  to={`/parc/${equipement.id}`}
                  className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-accent/10"
                >
                  <div>
                    <p className="text-sm text-accent">{equipement.id}</p>
                    <p className="text-[15px] text-texte">{equipement.nom}</p>
                  </div>
                  <Badge texte={libelle(equipement.etat)} ton={tonEtat(equipement.etat)} />
                </Link>
              ))}
            </Carte>
          )}
        </div>
      </div>
    </section>
  );
}
