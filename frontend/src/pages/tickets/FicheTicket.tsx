import { useState, type FormEvent } from "react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import FenetreConfirmation from "../../commun/FenetreConfirmation";
import MessageErreur from "../../commun/MessageErreur";
import type { Priorite, Role, StatutTicket } from "../../commun/types";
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

  return (
    <section className="flex flex-col gap-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-xl font-semibold">
          {fiche.numero} · {fiche.titre}
        </h1>
        <button type="button" className="rounded border border-slate-300 px-3 py-2 text-sm" onClick={onRetour}>
          Retour
        </button>
      </div>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="flex flex-wrap gap-2">
        <Badge texte={LIBELLE_STATUT[fiche.statut]} ton={tonStatut(fiche.statut)} />
        <Badge texte={fiche.priorite} ton={tonPriorite(fiche.priorite)} />
        <Badge texte={LIBELLE_CATEGORIE[fiche.categorie]} />
      </div>

      <dl className="grid gap-2 text-sm sm:grid-cols-2">
        <div>
          <dt className="text-slate-500">Demandeur</dt>
          <dd>{nomPersonne(fiche.demandeur)}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Technicien</dt>
          <dd>{nomPersonne(fiche.technicien)}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Équipement</dt>
          <dd>{fiche.equipement ? `${fiche.equipement.id} · ${fiche.equipement.nom}` : "—"}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Service</dt>
          <dd>{fiche.service ? `${fiche.service.id} · ${fiche.service.nom}` : "—"}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Impact / urgence</dt>
          <dd>
            {fiche.impact} / {fiche.urgence}
          </dd>
        </div>
        <div>
          <dt className="text-slate-500">Échéance</dt>
          <dd>{formaterDate(fiche.echeance)}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Créé le</dt>
          <dd>{formaterDate(fiche.cree_le)}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Clôturé le</dt>
          <dd>{formaterDate(fiche.cloture_le)}</dd>
        </div>
      </dl>

      <div>
        <h2 className="text-base font-semibold">Description</h2>
        <p className="mt-1 whitespace-pre-wrap text-sm text-slate-700">{fiche.description}</p>
      </div>

      <div>
        <h2 className="text-base font-semibold">Essais réalisés</h2>
        <p className="mt-1 whitespace-pre-wrap text-sm text-slate-700">
          {fiche.essais_realises || "Aucun essai consigné."}
        </p>
      </div>

      {fiche.transitions_autorisees.length > 0 ? (
        <div className="flex flex-wrap gap-2">
          {fiche.transitions_autorisees.map((statut) => (
            <button
              key={statut}
              type="button"
              className="rounded border border-slate-300 px-3 py-2 text-sm"
              disabled={envoi}
              onClick={() => demanderStatut(statut)}
            >
              Passer à {LIBELLE_STATUT[statut]}
            </button>
          ))}
        </div>
      ) : null}

      {technicien ? (
        <div className="grid gap-3 rounded border border-slate-200 p-3">
          <h2 className="text-base font-semibold">Actions technicien</h2>
          {fiche.technicien?.id !== utilisateurId && fiche.statut !== "cloture" ? (
            <button
              type="button"
              className="w-full rounded bg-slate-800 px-3 py-2 text-sm text-white sm:w-auto"
              disabled={envoi}
              onClick={() => void prendreEnCharge()}
            >
              Prendre en charge
            </button>
          ) : null}
          <form className="grid gap-2" onSubmit={envoyerIntervention}>
            <label className="block text-sm text-slate-700">
              Compte rendu d'intervention
              <textarea
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                rows={3}
                value={compteRendu}
                onChange={(event) => setCompteRendu(event.target.value)}
              />
            </label>
            <button
              type="submit"
              className="w-full rounded border border-slate-300 px-3 py-2 text-sm sm:w-auto"
              disabled={envoi}
            >
              Consigner l'intervention
            </button>
          </form>
          <div className="grid gap-2 sm:grid-cols-[1fr_auto] sm:items-end">
            <label className="block text-sm text-slate-700">
              Priorité
              <select
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={priorite}
                onChange={(event) => setPriorite(event.target.value as Priorite)}
              >
                {PRIORITES.map((valeur) => (
                  <option key={valeur} value={valeur}>
                    {valeur}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              className="rounded border border-slate-300 px-3 py-2 text-sm"
              disabled={envoi}
              onClick={demanderPriorite}
            >
              Modifier la priorité
            </button>
          </div>
          <div className="grid gap-2 sm:grid-cols-[1fr_auto] sm:items-end">
            <label className="block text-sm text-slate-700">
              Réaffecter à
              <select
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={technicienId}
                onChange={(event) => setTechnicienId(event.target.value)}
              >
                <option value="">File non affectée</option>
                {TECHNICIENS.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.nom}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              className="rounded border border-slate-300 px-3 py-2 text-sm"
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
            </button>
          </div>
        </div>
      ) : null}

      <form className="grid gap-2" onSubmit={envoyerCommentaire}>
        <label className="block text-sm text-slate-700">
          Commentaire
          <textarea
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            rows={3}
            value={commentaire}
            onChange={(event) => setCommentaire(event.target.value)}
          />
        </label>
        <button
          type="submit"
          className="w-full rounded border border-slate-300 px-3 py-2 text-sm sm:w-auto"
          disabled={envoi}
        >
          Ajouter le commentaire
        </button>
      </form>

      <div>
        <h2 className="text-base font-semibold">Historique</h2>
        <ul className="mt-2 space-y-2">
          {fiche.historique.map((ligne) => (
            <li key={ligne.id} className="rounded border border-slate-200 p-2 text-sm">
              <p className="text-xs text-slate-500">{formaterDate(ligne.cree_le)}</p>
              <p>
                {ligne.auteur} · {ligne.action}
                {ligne.ancien_statut || ligne.nouveau_statut
                  ? ` · ${ligne.ancien_statut ?? "—"} → ${ligne.nouveau_statut ?? "—"}`
                  : ""}
              </p>
              {ligne.commentaire ? <p className="text-slate-700">{ligne.commentaire}</p> : null}
            </li>
          ))}
        </ul>
      </div>

      <div>
        <h2 className="text-base font-semibold">Commentaires</h2>
        {fiche.commentaires.length === 0 ? (
          <p className="mt-1 text-sm text-slate-600">Aucun commentaire.</p>
        ) : (
          <ul className="mt-2 space-y-2">
            {fiche.commentaires.map((ligne) => (
              <li key={ligne.id} className="rounded border border-slate-200 p-2 text-sm">
                <p className="text-xs text-slate-500">
                  {formaterDate(ligne.cree_le)} · {ligne.auteur}
                </p>
                <p>{ligne.texte}</p>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div>
        <h2 className="text-base font-semibold">Interventions</h2>
        {fiche.interventions.length === 0 ? (
          <p className="mt-1 text-sm text-slate-600">Aucune intervention.</p>
        ) : (
          <ul className="mt-2 space-y-2">
            {fiche.interventions.map((ligne) => (
              <li key={ligne.id} className="rounded border border-slate-200 p-2 text-sm">
                <p className="text-xs text-slate-500">
                  {formaterDate(ligne.cree_le)} · {ligne.technicien}
                </p>
                <p>{ligne.compte_rendu}</p>
              </li>
            ))}
          </ul>
        )}
      </div>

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
