import { useState, type FormEvent } from "react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Bouton from "../../commun/Bouton";
import Carte from "../../commun/Carte";
import Champ from "../../commun/Champ";
import EntetePage from "../../commun/EntetePage";
import FenetreConfirmation from "../../commun/FenetreConfirmation";
import MessageErreur from "../../commun/MessageErreur";
import Selecteur from "../../commun/Selecteur";
import type { Priorite, Role, StatutTicket } from "../../commun/types";
import { libelle } from "../../commun/libelles";
import {
  LIBELLE_CATEGORIE,
  LIBELLE_STATUT,
  PRIORITES,
  estTechnicien,
  formaterDate,
  nomPersonne,
  tonPriorite,
  tonStatut,
  type FicheTicket as Fiche,
} from "./typesTickets";

const TECHNICIENS = [
  { id: "amal", nom: "Amal" },
  { id: "yanis", nom: "Yanis" },
  { id: "sofia", nom: "Sofia" },
  { id: "admin", nom: "Nadia" },
];

type ConfirmationEnCours = {
  titre: string;
  resume: string;
  executer: () => Promise<void>;
};

type Props = {
  fiche: Fiche;
  role: Role;
  utilisateurId: string;
  onRetour: () => void;
  onMaj: (fiche: Fiche) => void;
};

export default function FicheTicket({ fiche, role, utilisateurId, onRetour, onMaj }: Props) {
  const [erreur, setErreur] = useState("");
  const [commentaire, setCommentaire] = useState("");
  const [compteRendu, setCompteRendu] = useState("");
  const [priorite, setPriorite] = useState<Priorite>(fiche.priorite);
  const [technicienId, setTechnicienId] = useState(fiche.technicien?.id ?? "");
  const [confirmation, setConfirmation] = useState<ConfirmationEnCours | null>(null);
  const [envoi, setEnvoi] = useState(false);
  const technicien = estTechnicien(role);

  async function executer(action: () => Promise<Fiche>) {
    setErreur("");
    setEnvoi(true);
    try {
      const maj = await action();
      onMaj(maj);
      setPriorite(maj.priorite);
      setTechnicienId(maj.technicien?.id ?? "");
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "L'action a échoué.");
    } finally {
      setEnvoi(false);
    }
  }

  function demanderStatut(statut: StatutTicket) {
    const lancer = () =>
      executer(() =>
        api<Fiche>(`/api/tickets/${fiche.numero}/statut`, {
          method: "POST",
          body: JSON.stringify({ statut }),
        }),
      );
    if (statut === "cloture") {
      setConfirmation({
        titre: "Clôturer le ticket",
        resume: `Le ticket ${fiche.numero} sera clôturé.`,
        executer: lancer,
      });
      return;
    }
    if (statut === "rouvert") {
      setConfirmation({
        titre: "Rouvrir le ticket",
        resume: `Le ticket ${fiche.numero} sera rouvert.`,
        executer: lancer,
      });
      return;
    }
    void lancer();
  }

  async function envoyerCommentaire(event: FormEvent) {
    event.preventDefault();
    if (!commentaire.trim()) return;
    await executer(() =>
      api<Fiche>(`/api/tickets/${fiche.numero}/commentaires`, {
        method: "POST",
        body: JSON.stringify({ texte: commentaire.trim() }),
      }),
    );
    setCommentaire("");
  }

  async function envoyerIntervention(event: FormEvent) {
    event.preventDefault();
    if (!compteRendu.trim()) return;
    await executer(() =>
      api<Fiche>(`/api/tickets/${fiche.numero}/interventions`, {
        method: "POST",
        body: JSON.stringify({ compte_rendu: compteRendu.trim() }),
      }),
    );
    setCompteRendu("");
  }

  function demanderPriorite() {
    setConfirmation({
      titre: "Changer la priorité",
      resume: `La priorité du ticket ${fiche.numero} passera à ${priorite}.`,
      executer: () =>
        executer(() =>
          api<Fiche>(`/api/tickets/${fiche.numero}/priorite`, {
            method: "PATCH",
            body: JSON.stringify({ priorite }),
          }),
        ),
    });
  }

  function demanderAffectation(cible: string | null, titre: string, resume: string) {
    setConfirmation({
      titre,
      resume,
      executer: () =>
        executer(() =>
          api<Fiche>(`/api/tickets/${fiche.numero}/affectation`, {
            method: "PATCH",
            body: JSON.stringify({ technicien_id: cible }),
          }),
        ),
    });
  }

  async function prendreEnCharge() {
    setConfirmation({
      titre: "Prendre en charge",
      resume: `Le ticket ${fiche.numero} vous sera affecté.`,
      executer: async () => {
        await executer(() =>
          api<Fiche>(`/api/tickets/${fiche.numero}/affectation`, {
            method: "PATCH",
            body: JSON.stringify({ technicien_id: utilisateurId }),
          }),
        );
        if (fiche.transitions_autorisees.includes("en_cours")) {
          await executer(() =>
            api<Fiche>(`/api/tickets/${fiche.numero}/statut`, {
              method: "POST",
              body: JSON.stringify({ statut: "en_cours" }),
            }),
          );
        }
      },
    });
  }

  const infos = [
    ["Demandeur", nomPersonne(fiche.demandeur)],
    ["Technicien", nomPersonne(fiche.technicien)],
    ["Équipement", fiche.equipement ? `${fiche.equipement.id} · ${fiche.equipement.nom}` : "—"],
    ["Service", fiche.service ? `${fiche.service.id} · ${fiche.service.nom}` : "—"],
    ["Impact / urgence", `${fiche.impact} / ${fiche.urgence}`],
    ["Échéance", formaterDate(fiche.echeance)],
    ["Créé le", formaterDate(fiche.cree_le)],
    ["Clôturé le", formaterDate(fiche.cloture_le)],
  ];

  return (
    <section className="flex flex-col gap-6">
      <EntetePage
        titre={`${fiche.numero} · ${fiche.titre}`}
        description="Détail du ticket, actions possibles et historique."
        action={
          <Bouton variante="secondaire" onClick={onRetour}>
            Retour
          </Bouton>
        }
      />
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="flex flex-wrap gap-2">
        <Badge texte={LIBELLE_STATUT[fiche.statut]} ton={tonStatut(fiche.statut)} />
        <Badge texte={fiche.priorite} ton={tonPriorite(fiche.priorite)} />
        <Badge texte={LIBELLE_CATEGORIE[fiche.categorie]} />
      </div>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {infos.map(([nom, valeur]) => (
          <Carte key={nom} className="p-4">
            <p className="fiche-label">{nom}</p>
            <p className="mt-2 text-[15px] text-texte">{valeur}</p>
          </Carte>
        ))}
      </div>

      <Carte className="p-4">
        <h2 className="text-base font-medium text-texte">Description</h2>
        <p className="mt-2 whitespace-pre-wrap text-[15px] text-texte">{fiche.description}</p>
      </Carte>

      <Carte className="p-4">
        <h2 className="text-base font-medium text-texte">Essais réalisés</h2>
        <p className="mt-2 whitespace-pre-wrap text-[15px] text-texte">
          {fiche.essais_realises || "Aucun essai consigné."}
        </p>
      </Carte>

      {fiche.transitions_autorisees.length > 0 ? (
        <div className="flex flex-wrap gap-2">
          {fiche.transitions_autorisees.map((statut) => (
            <Bouton
              key={statut}
              variante="secondaire"
              disabled={envoi}
              onClick={() => demanderStatut(statut)}
            >
              Passer à {LIBELLE_STATUT[statut]}
            </Bouton>
          ))}
        </div>
      ) : null}

      {technicien ? (
        <Carte className="grid gap-4 p-4">
          <h2 className="text-base font-medium text-texte">Actions technicien</h2>
          {fiche.technicien?.id !== utilisateurId && fiche.statut !== "cloture" ? (
            <Bouton variante="principal" disabled={envoi} onClick={() => void prendreEnCharge()}>
              Prendre en charge
            </Bouton>
          ) : null}
          <form className="grid gap-3" onSubmit={envoyerIntervention}>
            <Champ
              label="Compte rendu d'intervention"
              multiligne
              rows={3}
              value={compteRendu}
              onChange={(event) => setCompteRendu(event.target.value)}
            />
            <Bouton type="submit" variante="secondaire" disabled={envoi}>
              Consigner l'intervention
            </Bouton>
          </form>
          <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end">
            <Selecteur
              label="Priorité"
              value={priorite}
              onChange={(event) => setPriorite(event.target.value as Priorite)}
            >
              {PRIORITES.map((valeur) => (
                <option key={valeur} value={valeur}>
                  {valeur}
                </option>
              ))}
            </Selecteur>
            <Bouton variante="secondaire" disabled={envoi} onClick={demanderPriorite}>
              Modifier la priorité
            </Bouton>
          </div>
          <div className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end">
            <Selecteur
              label="Réaffecter à"
              value={technicienId}
              onChange={(event) => setTechnicienId(event.target.value)}
            >
              <option value="">File non affectée</option>
              {TECHNICIENS.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nom}
                </option>
              ))}
            </Selecteur>
            <Bouton
              variante="secondaire"
              disabled={envoi}
              onClick={() =>
                demanderAffectation(
                  technicienId || null,
                  "Réaffecter le ticket",
                  technicienId
                    ? `Le ticket ${fiche.numero} sera affecté à ${technicienId}.`
                    : `Le ticket ${fiche.numero} retournera dans la file non affectée.`,
                )
              }
            >
              Réaffecter
            </Bouton>
          </div>
        </Carte>
      ) : null}

      <Carte className="p-4">
        <form className="grid gap-3" onSubmit={envoyerCommentaire}>
          <Champ
            label="Commentaire"
            multiligne
            rows={3}
            value={commentaire}
            onChange={(event) => setCommentaire(event.target.value)}
          />
          <div>
            <Bouton type="submit" variante="secondaire" disabled={envoi}>
              Ajouter le commentaire
            </Bouton>
          </div>
        </form>
      </Carte>

      <Carte className="p-4">
        <h2 className="mb-4 text-base font-medium text-texte">Historique</h2>
        <ol className="relative ml-3 border-l border-bordure">
          {fiche.historique.map((ligne) => (
            <li key={ligne.id} className="mb-4 ml-4 last:mb-0">
              <span className="absolute -left-1.5 mt-1.5 h-3 w-3 rounded-full bg-accent" />
              <p className="text-xs text-texte-sec">{formaterDate(ligne.cree_le)}</p>
              <p className="text-[15px] text-texte">
                {ligne.auteur} · {libelle(ligne.action)}
                {ligne.ancien_statut || ligne.nouveau_statut
                  ? ` · ${libelle(ligne.ancien_statut)} → ${libelle(ligne.nouveau_statut)}`
                  : ""}
              </p>
              {ligne.commentaire ? <p className="text-sm text-texte-sec">{ligne.commentaire}</p> : null}
            </li>
          ))}
        </ol>
      </Carte>

      <Carte className="p-4">
        <h2 className="mb-3 text-base font-medium text-texte">Commentaires</h2>
        {fiche.commentaires.length === 0 ? (
          <p className="text-sm text-texte-sec">Aucun commentaire.</p>
        ) : (
          <div className="flex flex-col gap-2">
            {fiche.commentaires.map((ligne) => (
              <div key={ligne.id} className="rounded-[12px] border border-bordure bg-surface-haute p-3">
                <p className="text-xs text-texte-sec">
                  {formaterDate(ligne.cree_le)} · {ligne.auteur}
                </p>
                <p className="mt-1 text-[15px] text-texte">{ligne.texte}</p>
              </div>
            ))}
          </div>
        )}
      </Carte>

      <Carte className="p-4">
        <h2 className="mb-3 text-base font-medium text-texte">Interventions</h2>
        {fiche.interventions.length === 0 ? (
          <p className="text-sm text-texte-sec">Aucune intervention.</p>
        ) : (
          <div className="flex flex-col gap-2">
            {fiche.interventions.map((ligne) => (
              <div key={ligne.id} className="rounded-[12px] border border-bordure bg-surface-haute p-3">
                <p className="text-xs text-texte-sec">
                  {formaterDate(ligne.cree_le)} · {ligne.technicien}
                </p>
                <p className="mt-1 text-[15px] text-texte">{ligne.compte_rendu}</p>
              </div>
            ))}
          </div>
        )}
      </Carte>

      {confirmation ? (
        <FenetreConfirmation
          titre={confirmation.titre}
          resume={confirmation.resume}
          onAccepter={() => {
            const action = confirmation.executer;
            setConfirmation(null);
            void action();
          }}
          onRefuser={() => setConfirmation(null)}
        />
      ) : null}
    </section>
  );
}
