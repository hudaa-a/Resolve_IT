import { useEffect, useState, type FormEvent } from "react";
import { api, ErreurRequete } from "../../commun/api";
import Bouton from "../../commun/Bouton";
import Carte from "../../commun/Carte";
import Champ from "../../commun/Champ";
import EntetePage from "../../commun/EntetePage";
import FenetreConfirmation from "../../commun/FenetreConfirmation";
import MessageErreur from "../../commun/MessageErreur";
import Selecteur from "../../commun/Selecteur";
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
  const [erreurCible, setErreurCible] = useState("");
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
    setErreurCible("");
    setDoublon(null);
    setSignalement("");
    if (cible === "equipement" && !equipementId) {
      setErreurCible("Choisissez un équipement.");
      return;
    }
    if (cible === "service" && !serviceId) {
      setErreurCible("Choisissez un service.");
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
    <section className="flex flex-col gap-6">
      <EntetePage
        titre="Nouveau ticket"
        description="Décrivez le problème. La priorité est calculée par le serveur."
        action={
          <Bouton variante="secondaire" onClick={onAnnuler}>
            Retour
          </Bouton>
        }
      />
      {erreur ? <MessageErreur message={erreur} /> : null}
      {doublon ? (
        <Carte className="border-attention/40 p-4">
          <p className="text-[15px] text-texte">{doublon.message}</p>
          <p className="mt-1 text-sm text-texte-sec">Incident existant : {doublon.incident_id || "non précisé"}.</p>
          {doublon.incident_id ? (
            <Bouton variante="secondaire" className="mt-3" onClick={() => void signaler()}>
              Signaler que je suis touché
            </Bouton>
          ) : null}
          {signalement ? <p className="mt-2 text-sm text-texte">{signalement}</p> : null}
        </Carte>
      ) : null}

      <form className="grid gap-4" onSubmit={demanderCreation}>
        <Carte className="grid gap-4 p-4">
          <Champ label="Titre" value={titre} onChange={(event) => setTitre(event.target.value)} required />
          <Champ
            label="Description"
            multiligne
            rows={4}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            required
          />
        </Carte>
        <Carte className="grid gap-4 p-4">
          <fieldset className="grid gap-2">
            <legend className="text-[15px] text-texte-sec">Concerne</legend>
            <label className="flex items-center gap-2 text-[15px] text-texte">
              <input
                type="radio"
                name="cible"
                checked={cible === "equipement"}
                onChange={() => setCible("equipement")}
              />
              Un équipement
            </label>
            <label className="flex items-center gap-2 text-[15px] text-texte">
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
            equipements.length > 0 ? (
              <Selecteur
                label="Équipement"
                value={equipementId}
                onChange={(event) => setEquipementId(event.target.value)}
                required
              >
                {equipements.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.id} · {item.nom}
                  </option>
                ))}
              </Selecteur>
            ) : (
              <Champ
                label="Équipement"
                value={equipementId}
                onChange={(event) => setEquipementId(event.target.value)}
                placeholder="EQ-001"
                required
                erreur={erreurCible}
              />
            )
          ) : null}
          {services.length > 0 ? (
            <Selecteur
              label={`Service ${cible === "equipement" ? "(facultatif, pour la priorité)" : ""}`}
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
            </Selecteur>
          ) : (
            <Champ
              label="Service"
              value={serviceId}
              onChange={(event) => setServiceId(event.target.value)}
              placeholder="SRV-VPN"
              required={cible === "service"}
              erreur={erreurCible}
            />
          )}
          {erreurCible && (equipements.length > 0 || services.length > 0) ? (
            <p className="text-sm text-danger">{erreurCible}</p>
          ) : null}
        </Carte>
        <Carte className="grid gap-4 p-4">
          <Selecteur
            label="Catégorie"
            value={categorie}
            onChange={(event) => setCategorie(event.target.value as Categorie)}
          >
            {CATEGORIES.map((valeur) => (
              <option key={valeur} value={valeur}>
                {LIBELLE_CATEGORIE[valeur]}
              </option>
            ))}
          </Selecteur>
          <Selecteur
            label="Impact"
            value={impact}
            onChange={(event) => setImpact(Number(event.target.value))}
          >
            {IMPACTS.map((item) => (
              <option key={item.valeur} value={item.valeur}>
                {item.texte}
              </option>
            ))}
          </Selecteur>
          <p className="text-xs text-texte-sec">L'impact indique combien de personnes sont touchées.</p>
          <Selecteur
            label="Urgence"
            value={urgence}
            onChange={(event) => setUrgence(Number(event.target.value))}
          >
            {URGENCES.map((item) => (
              <option key={item.valeur} value={item.valeur}>
                {item.texte}
              </option>
            ))}
          </Selecteur>
          <p className="text-xs text-texte-sec">L'urgence indique si le travail peut continuer.</p>
          <Champ
            label="Essais déjà réalisés"
            multiligne
            rows={3}
            value={essais}
            onChange={(event) => setEssais(event.target.value)}
          />
          {evaluation ? (
            <Carte className="bg-surface-haute p-3">
              <p className="text-[15px] text-texte">
                Priorité calculée : {evaluation.priorite}, échéance {formaterDate(evaluation.echeance)}.
              </p>
              <p className="mt-1 text-sm text-texte-sec">{evaluation.explication}</p>
            </Carte>
          ) : null}
        </Carte>
        <Bouton type="submit" variante="principal" disabled={envoi}>
          Créer le ticket
        </Bouton>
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
