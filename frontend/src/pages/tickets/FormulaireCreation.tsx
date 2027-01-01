import { useEffect, useState, type FormEvent } from "react";
import { api, ErreurRequete } from "../../commun/api";
import FenetreConfirmation from "../../commun/FenetreConfirmation";
import MessageErreur from "../../commun/MessageErreur";
import type { Categorie } from "../../commun/types";
import {
  CATEGORIES,
  LIBELLE_CATEGORIE,
  formaterDate,
  type EquipementListe,
  type EvaluationPriorite,
  type FicheTicket,
  type ServiceListe,
} from "./typesTickets";

type Props = {
  onAnnuler: () => void;
  onCree: (fiche: FicheTicket) => void;
};

const IMPACTS = [
  { valeur: 1, texte: "1 — une personne" },
  { valeur: 2, texte: "2 — de 2 à 19 personnes" },
  { valeur: 3, texte: "3 — 20 personnes ou plus, ou un site entier" },
];

const URGENCES = [
  { valeur: 1, texte: "1 — faible : le travail peut continuer" },
  { valeur: 2, texte: "2 — moyenne : le travail est gêné" },
  { valeur: 3, texte: "3 — élevée : le travail est bloqué" },
];

export default function FormulaireCreation({ onAnnuler, onCree }: Props) {
  const [equipements, setEquipements] = useState<EquipementListe[]>([]);
  const [services, setServices] = useState<ServiceListe[]>([]);
  const [cible, setCible] = useState<"equipement" | "service">("equipement");
  const [titre, setTitre] = useState("");
  const [description, setDescription] = useState("");
  const [categorie, setCategorie] = useState<Categorie>("vpn");
  const [impact, setImpact] = useState(1);
  const [urgence, setUrgence] = useState(2);
  const [equipementId, setEquipementId] = useState("");
  const [serviceId, setServiceId] = useState("");
  const [essais, setEssais] = useState("");
  const [evaluation, setEvaluation] = useState<EvaluationPriorite | null>(null);
  const [erreur, setErreur] = useState("");
  const [doublon, setDoublon] = useState<{ incident_id: string; message: string } | null>(null);
  const [confirmation, setConfirmation] = useState(false);
  const [envoi, setEnvoi] = useState(false);
  const [signalement, setSignalement] = useState("");

  useEffect(() => {
    Promise.all([api<EquipementListe[]>("/api/equipements"), api<ServiceListe[]>("/api/services")])
      .then(([listeEquipements, listeServices]) => {
        setEquipements(listeEquipements);
        setServices(listeServices);
        if (listeEquipements[0]) setEquipementId(listeEquipements[0].id);
        if (listeServices[0]) setServiceId(listeServices[0].id);
      })
      .catch((err) => {
        setErreur(
          err instanceof ErreurRequete && err.message
            ? err.message
            : "Les listes d'équipements et de services sont indisponibles. Saisissez l'identifiant.",
        );
      });
  }, []);

  useEffect(() => {
    api<EvaluationPriorite>("/api/tickets/evaluer-priorite", {
      method: "POST",
      body: JSON.stringify({
        impact,
        urgence,
        categorie,
        service_id: serviceId || null,
      }),
    })
      .then(setEvaluation)
      .catch(() => setEvaluation(null));
  }, [impact, urgence, categorie, serviceId]);

  function demanderCreation(event: FormEvent) {
    event.preventDefault();
    setErreur("");
    setDoublon(null);
    setSignalement("");
    if (cible === "equipement" && !equipementId) {
      setErreur("Choisissez un équipement.");
      return;
    }
    if (cible === "service" && !serviceId) {
      setErreur("Choisissez un service.");
      return;
    }
    setConfirmation(true);
  }

  async function creer() {
    setConfirmation(false);
    setEnvoi(true);
    setErreur("");
    try {
      const fiche = await api<FicheTicket>("/api/tickets", {
        method: "POST",
        body: JSON.stringify({
          titre,
          description,
          categorie,
          impact,
          urgence,
          equipement_id: cible === "equipement" ? equipementId : null,
          service_id: serviceId || null,
          essais_realises: essais.trim() || null,
        }),
      });
      onCree(fiche);
    } catch (err) {
      if (err instanceof ErreurRequete && err.code === "DOUBLON_INCIDENT") {
        const incidentId = String(err.details.incident_id ?? "");
        setDoublon({ incident_id: incidentId, message: err.message });
      } else {
        setErreur(err instanceof ErreurRequete ? err.message : "La création a échoué.");
      }
    } finally {
      setEnvoi(false);
    }
  }

  async function signaler() {
    if (!doublon?.incident_id) return;
    setErreur("");
    try {
      await api(`/api/incidents/${doublon.incident_id}/signaler`, { method: "POST" });
      setSignalement("Vous avez été ajouté aux personnes touchées, sans création de ticket.");
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "Le signalement a échoué.");
    }
  }

  return (
    <section className="flex flex-col gap-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-xl font-semibold">Nouveau ticket</h1>
        <button type="button" className="rounded border border-slate-300 px-3 py-2 text-sm" onClick={onAnnuler}>
          Retour
        </button>
      </div>
      {erreur ? <MessageErreur message={erreur} /> : null}
      {doublon ? (
        <div className="rounded border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
          <p>{doublon.message}</p>
          <p className="mt-1">Incident existant : {doublon.incident_id || "non précisé"}.</p>
          {doublon.incident_id ? (
            <button
              type="button"
              className="mt-2 rounded border border-amber-300 px-3 py-2 text-sm"
              onClick={() => void signaler()}
            >
              Signaler que je suis touché
            </button>
          ) : null}
          {signalement ? <p className="mt-2">{signalement}</p> : null}
        </div>
      ) : null}

      <form className="grid gap-3" onSubmit={demanderCreation}>
        <label className="block text-sm text-slate-700">
          Titre
          <input
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={titre}
            onChange={(event) => setTitre(event.target.value)}
            required
          />
        </label>
        <label className="block text-sm text-slate-700">
          Description
          <textarea
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            rows={4}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            required
          />
        </label>
        <fieldset className="grid gap-2">
          <legend className="text-sm text-slate-700">Concerne</legend>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="radio"
              name="cible"
              checked={cible === "equipement"}
              onChange={() => setCible("equipement")}
            />
            Un équipement
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="radio"
              name="cible"
              checked={cible === "service"}
              onChange={() => setCible("service")}
            />
            Un service
          </label>
        </fieldset>
        {cible === "equipement" ? (
          <label className="block text-sm text-slate-700">
            Équipement
            {equipements.length > 0 ? (
              <select
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={equipementId}
                onChange={(event) => setEquipementId(event.target.value)}
                required
              >
                {equipements.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.id} · {item.nom}
                  </option>
                ))}
              </select>
            ) : (
              <input
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={equipementId}
                onChange={(event) => setEquipementId(event.target.value)}
                placeholder="EQ-001"
                required
              />
            )}
          </label>
        ) : null}
        <label className="block text-sm text-slate-700">
          Service {cible === "equipement" ? "(facultatif, pour la priorité)" : ""}
          {services.length > 0 ? (
            <select
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={serviceId}
              onChange={(event) => setServiceId(event.target.value)}
              required={cible === "service"}
            >
              {cible === "equipement" ? <option value="">Aucun</option> : null}
              {services.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.id} · {item.nom}
                  {item.critique ? " · critique" : ""}
                </option>
              ))}
            </select>
          ) : (
            <input
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={serviceId}
              onChange={(event) => setServiceId(event.target.value)}
              placeholder="SRV-VPN"
              required={cible === "service"}
            />
          )}
        </label>
        <label className="block text-sm text-slate-700">
          Catégorie
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={categorie}
            onChange={(event) => setCategorie(event.target.value as Categorie)}
          >
            {CATEGORIES.map((valeur) => (
              <option key={valeur} value={valeur}>
                {LIBELLE_CATEGORIE[valeur]}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-slate-700">
          Impact
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={impact}
            onChange={(event) => setImpact(Number(event.target.value))}
          >
            {IMPACTS.map((item) => (
              <option key={item.valeur} value={item.valeur}>
                {item.texte}
              </option>
            ))}
          </select>
        </label>
        <p className="text-xs text-slate-600">L'impact indique combien de personnes sont touchées.</p>
        <label className="block text-sm text-slate-700">
          Urgence
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={urgence}
            onChange={(event) => setUrgence(Number(event.target.value))}
          >
            {URGENCES.map((item) => (
              <option key={item.valeur} value={item.valeur}>
                {item.texte}
              </option>
            ))}
          </select>
        </label>
        <p className="text-xs text-slate-600">L'urgence indique si le travail peut continuer.</p>
        <label className="block text-sm text-slate-700">
          Essais déjà réalisés
          <textarea
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            rows={3}
            value={essais}
            onChange={(event) => setEssais(event.target.value)}
          />
        </label>
        {evaluation ? (
          <p className="rounded border border-slate-200 bg-slate-50 p-3 text-sm">
            Priorité calculée : {evaluation.priorite}, échéance {formaterDate(evaluation.echeance)}.
            <span className="mt-1 block text-slate-600">{evaluation.explication}</span>
          </p>
        ) : null}
        <button
          type="submit"
          className="w-full rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-60 sm:w-auto"
          disabled={envoi}
        >
          Créer le ticket
        </button>
      </form>

      {confirmation ? (
        <FenetreConfirmation
          titre="Créer le ticket"
          resume={`Le ticket « ${titre} » sera créé avec la priorité ${evaluation?.priorite ?? "calculée par le serveur"}.`}
          onAccepter={() => void creer()}
          onRefuser={() => setConfirmation(false)}
        />
      ) : null}
    </section>
  );
}
