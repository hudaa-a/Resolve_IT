import { useEffect, useState, type FormEvent } from "react";
import { AlertTriangle } from "lucide-react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Bouton from "../../commun/Bouton";
import Carte from "../../commun/Carte";
import Champ from "../../commun/Champ";
import Chargement from "../../commun/Chargement";
import { formaterDate } from "../../commun/dates";
import EntetePage from "../../commun/EntetePage";
import EtatVide from "../../commun/EtatVide";
import { libelle } from "../../commun/libelles";
import MessageErreur from "../../commun/MessageErreur";
import Selecteur from "../../commun/Selecteur";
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
    <section className="flex flex-col gap-6">
      <EntetePage titre="Incidents" description="Suivez les pannes de service et les personnes touchées." />
      {erreur ? <MessageErreur message={erreur} /> : null}

      <form className="carte barre-filtres grid gap-3 md:grid-cols-4 md:items-end" onSubmit={filtrer}>
        <Selecteur label="Service" value={service} onChange={(event) => setService(event.target.value)}>
          <option value="">Tous</option>
          {services.map((item) => (
            <option key={item.id} value={item.id}>
              {item.nom}
            </option>
          ))}
        </Selecteur>
        <Selecteur label="Site" value={site} onChange={(event) => setSite(event.target.value)}>
          <option value="">Tous</option>
          {SITES.map((item) => (
            <option key={item.id} value={item.id}>
              {item.nom}
            </option>
          ))}
        </Selecteur>
        <Selecteur label="Période" value={depuis} onChange={(event) => setDepuis(event.target.value)}>
          <option value="">Toute la période</option>
          <option value="1">Depuis 1 jour</option>
          <option value="7">Depuis 7 jours</option>
          <option value="30">Depuis 30 jours</option>
        </Selecteur>
        <Bouton type="submit" variante="secondaire">
          Rechercher
        </Bouton>
      </form>

      {technicien ? (
        <Carte className="p-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={declarer}>
            <h2 className="text-base font-medium text-texte sm:col-span-2">Déclarer un incident</h2>
            <div className="sm:col-span-2">
              <Champ label="Titre" value={titre} onChange={(event) => setTitre(event.target.value)} required />
            </div>
            <Selecteur
              label="Service"
              value={serviceId}
              onChange={(event) => setServiceId(event.target.value)}
            >
              {services.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nom}
                </option>
              ))}
            </Selecteur>
            <Selecteur label="Site" value={siteId} onChange={(event) => setSiteId(event.target.value)}>
              {SITES.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nom}
                </option>
              ))}
            </Selecteur>
            <div className="sm:col-span-2">
              <Bouton type="submit" variante="principal" disabled={envoi}>
                {envoi ? "Déclaration…" : "Déclarer"}
              </Bouton>
            </div>
          </form>
        </Carte>
      ) : null}

      {incidents.length === 0 ? (
        <EtatVide icone={<AlertTriangle size={20} strokeWidth={1.5} />} texte="Aucun incident." />
      ) : (
        <Tableau
          lignes={incidents}
          colonnes={[
            { cle: "id", titre: "Numéro", rendu: (ligne) => <span className="text-accent">{ligne.id}</span> },
            { cle: "titre", titre: "Titre", rendu: (ligne) => ligne.titre },
            { cle: "service", titre: "Service", rendu: (ligne) => ligne.service ?? "—" },
            { cle: "site", titre: "Site", rendu: (ligne) => ligne.site ?? "—" },
            {
              cle: "statut",
              titre: "Statut",
              rendu: (ligne) => <Badge texte={libelle(ligne.statut)} ton={tonStatut(ligne.statut)} />,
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
                    <Bouton
                      variante="secondaire"
                      disabled={actionId === ligne.id || ligne.deja_signale}
                      onClick={() => signaler(ligne)}
                    >
                      {ligne.deja_signale ? "Déjà signalé" : "Je suis aussi touché"}
                    </Bouton>
                  ) : null}
                  {technicien && ligne.statut === "en_cours" ? (
                    <Bouton
                      variante="discret"
                      disabled={actionId === ligne.id}
                      onClick={() => resoudre(ligne)}
                    >
                      Résoudre
                    </Bouton>
                  ) : null}
                </div>
              ),
            },
          ]}
        />
      )}
    </section>
  );
}
