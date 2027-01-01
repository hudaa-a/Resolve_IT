import { useEffect, useState, type FormEvent } from "react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Chargement from "../../commun/Chargement";
import MessageErreur from "../../commun/MessageErreur";
import Tableau from "../../commun/Tableau";
import type {
  IncidentGlobal,
  Role,
  ServiceInfo,
  StatutIncident,
  UtilisateurSession,
} from "../../commun/types";
import { SITES } from "./constantes";

function tonStatut(statut: StatutIncident): "ok" | "danger" {
  return statut === "en_cours" ? "danger" : "ok";
}

function formaterDate(valeur: string | null): string {
  if (!valeur) return "—";
  const date = new Date(valeur);
  if (Number.isNaN(date.getTime())) return valeur;
  return date.toLocaleString("fr-FR");
}

export default function PageIncidents() {
  const [role, setRole] = useState<Role | null>(null);
  const [services, setServices] = useState<ServiceInfo[]>([]);
  const [incidents, setIncidents] = useState<IncidentGlobal[]>([]);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState("");
  const [actionId, setActionId] = useState<string | null>(null);
  const [envoi, setEnvoi] = useState(false);

  const [service, setService] = useState("");
  const [site, setSite] = useState("");
  const [depuis, setDepuis] = useState("");

  const [titre, setTitre] = useState("");
  const [serviceId, setServiceId] = useState("SRV-VPN");
  const [siteId, setSiteId] = useState("CAS");

  const technicien = role === "technicien" || role === "administrateur";

  async function charger(filtres?: { service: string; site: string; depuis: string }) {
    const params = new URLSearchParams();
    const serviceFiltre = filtres?.service ?? service;
    const siteFiltre = filtres?.site ?? site;
    const depuisFiltre = filtres?.depuis ?? depuis;
    if (serviceFiltre) params.set("service", serviceFiltre);
    if (siteFiltre) params.set("site", siteFiltre);
    if (depuisFiltre) params.set("depuis", depuisFiltre);
    const suffixe = params.toString() ? `?${params.toString()}` : "";
    const [moi, listeServices, listeIncidents] = await Promise.all([
      api<UtilisateurSession>("/api/auth/moi"),
      api<ServiceInfo[]>("/api/services"),
      api<IncidentGlobal[]>(`/api/incidents${suffixe}`),
    ]);
    setRole(moi.role);
    setServices(listeServices);
    setIncidents(listeIncidents);
    if (listeServices.length && !listeServices.some((item) => item.id === serviceId)) {
      setServiceId(listeServices[0].id);
    }
  }

  useEffect(() => {
    charger()
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger les incidents.");
      })
      .finally(() => setChargement(false));
  }, []);

  async function filtrer(event: FormEvent) {
    event.preventDefault();
    setErreur("");
    try {
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "La recherche a échoué.");
    }
  }

  async function signaler(incident: IncidentGlobal) {
    setErreur("");
    setActionId(incident.id);
    try {
      await api<IncidentGlobal>(`/api/incidents/${incident.id}/signaler`, { method: "POST" });
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "Le signalement a échoué.");
    } finally {
      setActionId(null);
    }
  }

  async function resoudre(incident: IncidentGlobal) {
    setErreur("");
    setActionId(incident.id);
    try {
      await api<IncidentGlobal>(`/api/incidents/${incident.id}`, {
        method: "PATCH",
        body: JSON.stringify({ statut: "resolu" }),
      });
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "La résolution a échoué.");
    } finally {
      setActionId(null);
    }
  }

  async function declarer(event: FormEvent) {
    event.preventDefault();
    setErreur("");
    setEnvoi(true);
    try {
      await api<IncidentGlobal>("/api/incidents", {
        method: "POST",
        body: JSON.stringify({ titre, service_id: serviceId, site_id: siteId }),
      });
      setTitre("");
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "La déclaration a échoué.");
    } finally {
      setEnvoi(false);
    }
  }

  if (chargement) {
    return <Chargement texte="Chargement des incidents…" />;
  }

  return (
    <section className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">Incidents</h1>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <form className="grid gap-3 rounded border border-slate-200 p-3 sm:grid-cols-3" onSubmit={filtrer}>
        <label className="block text-sm text-slate-700">
          Service
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={service}
            onChange={(event) => setService(event.target.value)}
          >
            <option value="">Tous</option>
            {services.map((item) => (
              <option key={item.id} value={item.id}>
                {item.nom}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-slate-700">
          Site
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={site}
            onChange={(event) => setSite(event.target.value)}
          >
            <option value="">Tous</option>
            {SITES.map((item) => (
              <option key={item.id} value={item.id}>
                {item.nom}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-slate-700">
          Période
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={depuis}
            onChange={(event) => setDepuis(event.target.value)}
          >
            <option value="">Toute la période</option>
            <option value="1">Depuis 1 jour</option>
            <option value="7">Depuis 7 jours</option>
            <option value="30">Depuis 30 jours</option>
          </select>
        </label>
        <div className="sm:col-span-3">
          <button type="submit" className="rounded bg-slate-800 px-3 py-2 text-sm text-white">
            Rechercher
          </button>
        </div>
      </form>

      {technicien ? (
        <form className="grid gap-3 rounded border border-slate-200 p-3 sm:grid-cols-2" onSubmit={declarer}>
          <h2 className="text-base font-semibold sm:col-span-2">Déclarer un incident</h2>
          <label className="block text-sm text-slate-700 sm:col-span-2">
            Titre
            <input
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={titre}
              onChange={(event) => setTitre(event.target.value)}
              required
            />
          </label>
          <label className="block text-sm text-slate-700">
            Service
            <select
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={serviceId}
              onChange={(event) => setServiceId(event.target.value)}
            >
              {services.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nom}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-sm text-slate-700">
            Site
            <select
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={siteId}
              onChange={(event) => setSiteId(event.target.value)}
            >
              {SITES.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nom}
                </option>
              ))}
            </select>
          </label>
          <div className="sm:col-span-2">
            <button
              type="submit"
              className="rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-60"
              disabled={envoi}
            >
              {envoi ? "Déclaration…" : "Déclarer"}
            </button>
          </div>
        </form>
      ) : null}

      <Tableau
        vide="Aucun incident."
        lignes={incidents}
        colonnes={[
          { cle: "id", titre: "Numéro", rendu: (ligne) => ligne.id },
          { cle: "titre", titre: "Titre", rendu: (ligne) => ligne.titre },
          { cle: "service", titre: "Service", rendu: (ligne) => ligne.service ?? "—" },
          { cle: "site", titre: "Site", rendu: (ligne) => ligne.site ?? "—" },
          {
            cle: "statut",
            titre: "Statut",
            rendu: (ligne) => <Badge texte={ligne.statut} ton={tonStatut(ligne.statut)} />,
          },
          { cle: "debut", titre: "Début", rendu: (ligne) => formaterDate(ligne.debut) },
          {
            cle: "touches",
            titre: "Touchés",
            rendu: (ligne) => String(ligne.personnes_touchees),
          },
          {
            cle: "actions",
            titre: "Actions",
            rendu: (ligne) => (
              <div className="flex flex-col gap-2">
                {ligne.statut === "en_cours" ? (
                  <button
                    type="button"
                    className="rounded border border-slate-300 px-2 py-1 text-xs"
                    disabled={actionId === ligne.id || ligne.deja_signale}
                    onClick={() => signaler(ligne)}
                  >
                    {ligne.deja_signale ? "Déjà signalé" : "Je suis aussi touché"}
                  </button>
                ) : null}
                {technicien && ligne.statut === "en_cours" ? (
                  <button
                    type="button"
                    className="rounded border border-slate-300 px-2 py-1 text-xs"
                    disabled={actionId === ligne.id}
                    onClick={() => resoudre(ligne)}
                  >
                    Résoudre
                  </button>
                ) : null}
              </div>
            ),
          },
        ]}
      />
    </section>
  );
}
