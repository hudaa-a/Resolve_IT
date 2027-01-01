import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api, ErreurRequete } from "../../commun/api";
import Chargement from "../../commun/Chargement";
import MessageErreur from "../../commun/MessageErreur";
import type { AppelOutil, Confirmation, ReponseAgent, Source } from "../../commun/types";
import MarkdownSur from "./MarkdownSur";

type ConversationResume = {
  id: string;
  cree_le: string;
  apercu: string;
};

type MessageFil = {
  id: number;
  role: string;
  contenu: string;
  sources: Source[];
  outils: AppelOutil[];
  confirmation: Confirmation | null;
  ticket_numero: string | null;
  cree_le: string;
};

type ConversationDetail = {
  id: string;
  cree_le: string;
  messages: MessageFil[];
  confirmation: Confirmation | null;
};

const EXEMPLES = [
  "Mon VPN Windows ne se connecte plus.",
  "Où en est mon ticket INC-1038 ?",
  "L'imprimante du 2e étage ne répond pas.",
];

function messageErreur(err: unknown): string {
  if (err instanceof ErreurRequete) {
    return err.message;
  }
  return "L'assistant est indisponible. Réessayez dans un instant.";
}

function Sources({ sources }: { sources: Source[] }) {
  if (sources.length === 0) {
    return null;
  }
  return (
    <div className="mt-2 space-y-2">
      <p className="text-xs font-medium text-slate-600">Sources</p>
      {sources.map((source, index) => (
        <article key={`${source.document_id}-${index}`} className="rounded border border-slate-200 bg-slate-50 p-2">
          <p className="text-sm font-medium text-slate-800">
            {source.titre} · version {source.version}
          </p>
          {source.etape ? <p className="text-xs text-slate-600">{source.etape}</p> : null}
          <p className="mt-1 text-xs text-slate-700">{source.extrait}</p>
        </article>
      ))}
    </div>
  );
}

function Outils({ outils }: { outils: AppelOutil[] }) {
  if (outils.length === 0) {
    return null;
  }
  return (
    <details className="mt-2 rounded border border-slate-200 bg-white p-2">
      <summary className="cursor-pointer text-xs font-medium text-slate-600">
        Outils appelés ({outils.length})
      </summary>
      <ul className="mt-2 space-y-2">
        {outils.map((outil, index) => (
          <li key={`${outil.nom}-${index}`} className="text-xs text-slate-700">
            <p className="font-medium">
              {outil.nom} · {outil.duree_ms} ms · {outil.succes ? "succès" : "échec"}
            </p>
            <p>Paramètres : {JSON.stringify(outil.parametres)}</p>
            <p>Résultat : {outil.resultat}</p>
          </li>
        ))}
      </ul>
    </details>
  );
}

export default function PageAssistant() {
  const [conversations, setConversations] = useState<ConversationResume[]>([]);
  const [conversation, setConversation] = useState<ConversationDetail | null>(null);
  const [texte, setTexte] = useState("");
  const [erreur, setErreur] = useState("");
  const [chargementListe, setChargementListe] = useState(true);
  const [chargementFil, setChargementFil] = useState(false);
  const [envoi, setEnvoi] = useState(false);
  const [confirmationDesactivee, setConfirmationDesactivee] = useState(false);

  async function chargerListe() {
    const liste = await api<ConversationResume[]>("/api/conversations");
    setConversations(liste);
  }

  async function ouvrir(id: string) {
    setChargementFil(true);
    setErreur("");
    setConfirmationDesactivee(false);
    try {
      const detail = await api<ConversationDetail>(`/api/conversations/${id}`);
      setConversation(detail);
    } catch (err) {
      setErreur(messageErreur(err));
    } finally {
      setChargementFil(false);
    }
  }

  useEffect(() => {
    chargerListe()
      .catch((err) => setErreur(messageErreur(err)))
      .finally(() => setChargementListe(false));
  }, []);

  async function nouvelleConversation() {
    setErreur("");
    try {
      const creee = await api<ConversationDetail>("/api/conversations", { method: "POST" });
      await chargerListe();
      setConversation({ ...creee, messages: creee.messages ?? [], confirmation: null });
      setConfirmationDesactivee(false);
    } catch (err) {
      setErreur(messageErreur(err));
    }
  }

  async function envoyer(event?: FormEvent) {
    event?.preventDefault();
    const message = texte.trim();
    if (!message || envoi) {
      return;
    }
    setErreur("");
    setEnvoi(true);
    try {
      let id = conversation?.id;
      if (!id) {
        const creee = await api<ConversationDetail>("/api/conversations", { method: "POST" });
        id = creee.id;
      }
      await api<ReponseAgent>(`/api/conversations/${id}/messages`, {
        method: "POST",
        body: JSON.stringify({ message }),
      });
      setTexte("");
      await chargerListe();
      await ouvrir(id);
    } catch (err) {
      setErreur(messageErreur(err));
    } finally {
      setEnvoi(false);
    }
  }

  async function repondreConfirmation(accepte: boolean) {
    if (!conversation?.confirmation || confirmationDesactivee) {
      return;
    }
    setConfirmationDesactivee(true);
    setErreur("");
    setEnvoi(true);
    try {
      await api<ReponseAgent>(`/api/conversations/${conversation.id}/confirmation`, {
        method: "POST",
        body: JSON.stringify({
          confirmation_id: conversation.confirmation.id,
          accepte,
        }),
      });
      await chargerListe();
      await ouvrir(conversation.id);
    } catch (err) {
      setErreur(messageErreur(err));
      setConfirmationDesactivee(false);
    } finally {
      setEnvoi(false);
    }
  }

  const confirmation = conversation?.confirmation ?? null;

  return (
    <section className="flex flex-col gap-4">
      <div>
        <h1 className="text-xl font-semibold">Assistant</h1>
        <p className="mt-1 text-sm text-slate-600">
          Décrivez la panne. L’assistant s’appuie sur les procédures documentées, puis propose un
          ticket si besoin.
        </p>
        <p className="mt-2 rounded border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900">
          N’écrivez jamais votre mot de passe dans ce chat. L’assistant ne vous le demandera pas.
        </p>
      </div>

      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="flex flex-col gap-4 md:flex-row">
        <aside className="md:w-56">
          <button
            type="button"
            className="w-full rounded bg-slate-800 px-3 py-2 text-sm text-white"
            onClick={nouvelleConversation}
          >
            Nouvelle conversation
          </button>
          <div className="mt-3 space-y-1">
            {chargementListe ? <Chargement texte="Chargement des conversations…" /> : null}
            {!chargementListe && conversations.length === 0 ? (
              <p className="text-sm text-slate-600">Aucune conversation.</p>
            ) : null}
            {conversations.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`block w-full rounded px-2 py-2 text-left text-sm ${
                  conversation?.id === item.id ? "bg-slate-800 text-white" : "hover:bg-slate-100"
                }`}
                onClick={() => ouvrir(item.id)}
              >
                <span className="block truncate">{item.apercu || "Conversation vide"}</span>
              </button>
            ))}
          </div>
        </aside>

        <div className="min-w-0 flex-1">
          {chargementFil ? <Chargement texte="Chargement de la conversation…" /> : null}

          <div className="space-y-3">
            {(conversation?.messages ?? []).map((message) => (
              <article
                key={message.id}
                className={`rounded border p-3 ${
                  message.role === "assistant"
                    ? "border-slate-200 bg-slate-50"
                    : "border-slate-200 bg-white"
                }`}
              >
                <p className="mb-1 text-xs font-medium text-slate-500">
                  {message.role === "assistant" ? "Assistant" : "Vous"}
                </p>
                {message.role === "assistant" ? (
                  <MarkdownSur texte={message.contenu} />
                ) : (
                  <p className="whitespace-pre-wrap text-sm text-slate-800">{message.contenu}</p>
                )}
                {message.role === "assistant" ? (
                  <>
                    <Sources sources={message.sources} />
                    <Outils outils={message.outils} />
                    {message.ticket_numero ? (
                      <p className="mt-2 text-sm">
                        <Link to="/tickets" className="text-slate-800 underline">
                          Voir le ticket {message.ticket_numero}
                        </Link>
                      </p>
                    ) : null}
                  </>
                ) : null}
              </article>
            ))}
          </div>

          {confirmation ? (
            <div className="mt-3 rounded border border-slate-300 bg-white p-3">
              <p className="text-sm font-medium text-slate-900">Confirmation demandée</p>
              <p className="mt-1 text-sm text-slate-700">{confirmation.resume}</p>
              <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                <button
                  type="button"
                  className="rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-60"
                  disabled={confirmationDesactivee || envoi}
                  onClick={() => repondreConfirmation(true)}
                >
                  Confirmer
                </button>
                <button
                  type="button"
                  className="rounded border border-slate-300 px-3 py-2 text-sm disabled:opacity-60"
                  disabled={confirmationDesactivee || envoi}
                  onClick={() => repondreConfirmation(false)}
                >
                  Annuler
                </button>
              </div>
            </div>
          ) : null}

          {envoi ? (
            <div className="mt-3">
              <Chargement texte="L'assistant prépare une réponse…" />
            </div>
          ) : null}

          <div className="mt-4">
            <p className="text-xs font-medium text-slate-600">Exemples de questions</p>
            <div className="mt-2 flex flex-col gap-2">
              {EXEMPLES.map((exemple) => (
                <button
                  key={exemple}
                  type="button"
                  className="rounded border border-slate-200 px-3 py-2 text-left text-sm text-slate-700 hover:bg-slate-50"
                  onClick={() => setTexte(exemple)}
                >
                  {exemple}
                </button>
              ))}
            </div>
          </div>

          <form className="mt-3" onSubmit={envoyer}>
            <label className="block text-sm text-slate-700">
              Votre message
              <textarea
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                rows={3}
                value={texte}
                onChange={(event) => setTexte(event.target.value)}
                disabled={envoi}
              />
            </label>
            <button
              type="submit"
              className="mt-2 rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-60"
              disabled={envoi || !texte.trim()}
            >
              Envoyer
            </button>
          </form>
        </div>
      </div>
    </section>
  );
}
