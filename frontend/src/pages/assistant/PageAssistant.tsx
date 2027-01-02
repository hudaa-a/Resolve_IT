import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { Link } from "react-router-dom";
import {
  ArrowUp,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  FileText,
  Printer,
  Shield,
  Ticket,
  Wifi,
  XCircle,
} from "lucide-react";
import { api, ErreurRequete } from "../../commun/api";
import ArcLumineux from "../../commun/ArcLumineux";
import Bouton from "../../commun/Bouton";
import Carte from "../../commun/Carte";
import Chargement from "../../commun/Chargement";
import {
  useConversations,
  type ConversationDetail,
} from "../../commun/ConversationsContexte";
import MessageErreur from "../../commun/MessageErreur";
import type { AppelOutil, ReponseAgent, Source, UtilisateurSession } from "../../commun/types";
import MarkdownSur from "./MarkdownSur";

const EXEMPLES = [
  { texte: "Mon VPN Windows ne se connecte plus.", icone: Wifi },
  { texte: "Où en est mon ticket INC-1038 ?", icone: Ticket },
  { texte: "L'imprimante du 2e étage ne répond pas.", icone: Printer },
];

function messageErreur(err: unknown): string {
  if (err instanceof ErreurRequete) {
    return err.message;
  }
  return "L'assistant est indisponible. Réessayez dans un instant.";
}

type GroupeSource = {
  document_id: string;
  titre: string;
  version: string;
  etapes: string[];
  extraits: string[];
};

function grouperSources(sources: Source[]): GroupeSource[] {
  const groupes: GroupeSource[] = [];
  const index = new Map<string, GroupeSource>();
  for (const source of sources) {
    let groupe = index.get(source.document_id);
    if (!groupe) {
      groupe = {
        document_id: source.document_id,
        titre: source.titre,
        version: source.version,
        etapes: [],
        extraits: [],
      };
      index.set(source.document_id, groupe);
      groupes.push(groupe);
    }
    if (source.etape && !groupe.etapes.includes(source.etape)) {
      groupe.etapes.push(source.etape);
    }
    if (source.extrait && !groupe.extraits.includes(source.extrait)) {
      groupe.extraits.push(source.extrait);
    }
  }
  return groupes;
}

function libelleEtapes(etapes: string[]): string {
  if (etapes.length === 0) {
    return "";
  }
  if (etapes.length === 1) {
    return etapes[0];
  }
  return etapes.join(" · ");
}

function Sources({ sources }: { sources: Source[] }) {
  const [ouverte, setOuverte] = useState<string | null>(null);
  const groupes = grouperSources(sources);
  if (groupes.length === 0) {
    return null;
  }
  const detail = groupes.find((groupe) => groupe.document_id === ouverte) ?? null;
  return (
    <div className="mt-4 flex flex-col gap-2">
      <div className="flex flex-wrap gap-2">
        {groupes.map((groupe) => {
          const etapes = libelleEtapes(groupe.etapes);
          return (
            <button
              key={groupe.document_id}
              type="button"
              className="inline-flex items-center gap-2 rounded-full border border-bordure bg-surface-haute px-3 py-1 text-xs text-texte"
              onClick={() =>
                setOuverte(ouverte === groupe.document_id ? null : groupe.document_id)
              }
            >
              <FileText size={14} strokeWidth={1.5} />
              {groupe.document_id} · version {groupe.version}
              {etapes ? ` · ${etapes}` : ""}
            </button>
          );
        })}
      </div>
      {detail ? (
        <Carte className="p-3">
          <p className="text-sm text-texte">
            {detail.document_id} · {detail.titre} · version {detail.version}
          </p>
          {detail.etapes.map((etape) => (
            <p key={etape} className="mt-1 text-xs text-texte-sec">
              {etape}
            </p>
          ))}
          {detail.extraits.map((extrait) => (
            <p key={extrait} className="mt-2 text-sm text-texte-sec">
              {extrait}
            </p>
          ))}
        </Carte>
      ) : null}
    </div>
  );
}

function SymboleResolvIT() {
  return (
    <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true" className="shrink-0">
      <rect width="28" height="28" rx="8" className="fill-surface-haute" />
      <path
        d="M8 18.5c2.2-5 4.2-7.5 6-7.5s3.8 2.5 6 7.5"
        fill="none"
        className="stroke-accent"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
      <circle cx="14" cy="10" r="1.6" className="fill-accent" />
    </svg>
  );
}

function Outils({ outils }: { outils: AppelOutil[] }) {
  const [ouvert, setOuvert] = useState(false);
  if (outils.length === 0) {
    return null;
  }
  return (
    <div className="mt-3 text-xs text-texte-sec">
      <button
        type="button"
        className="inline-flex items-center gap-1 text-texte-sec"
        aria-expanded={ouvert}
        onClick={() => setOuvert((valeur) => !valeur)}
      >
        {ouvert ? (
          <ChevronDown size={14} strokeWidth={1.5} />
        ) : (
          <ChevronRight size={14} strokeWidth={1.5} />
        )}
        Outils appelés ({outils.length})
      </button>
      {ouvert ? (
        <ul className="mt-2 space-y-2">
          {outils.map((outil, index) => (
            <li key={`${outil.nom}-${index}`} className="flex flex-col gap-1">
              <p className="flex items-center gap-2 text-texte">
                {outil.succes ? (
                  <CheckCircle2 size={14} strokeWidth={1.5} className="text-succes" />
                ) : (
                  <XCircle size={14} strokeWidth={1.5} className="text-danger" />
                )}
                {outil.nom} · {outil.duree_ms} ms
              </p>
              <p>Paramètres : {JSON.stringify(outil.parametres)}</p>
              <p>Résultat : {outil.resultat}</p>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

type Props = {
  utilisateur: UtilisateurSession;
};

export default function PageAssistant({ utilisateur }: Props) {
  const {
    conversation,
    chargementFil,
    erreur,
    setErreur,
    setConversation,
    chargerListe,
    ouvrir,
  } = useConversations();
  const [texte, setTexte] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const [confirmationDesactivee, setConfirmationDesactivee] = useState(false);
  const [messageLocal, setMessageLocal] = useState<string | null>(null);
  const filRef = useRef<HTMLDivElement>(null);
  const zoneRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    setConfirmationDesactivee(false);
    setMessageLocal(null);
  }, [conversation?.id]);

  useEffect(() => {
    filRef.current?.scrollTo({ top: filRef.current.scrollHeight });
  }, [conversation?.messages, messageLocal, envoi]);

  useEffect(() => {
    const zone = zoneRef.current;
    if (!zone) {
      return;
    }
    zone.style.height = "auto";
    zone.style.height = `${Math.min(zone.scrollHeight, 160)}px`;
  }, [texte]);

  async function envoyer(event?: FormEvent) {
    event?.preventDefault();
    const message = texte.trim();
    if (!message || envoi) {
      return;
    }
    setErreur("");
    setEnvoi(true);
    setTexte("");
    setMessageLocal(message);
    try {
      let id = conversation?.id;
      if (!id) {
        const creee = await api<ConversationDetail>("/api/conversations", { method: "POST" });
        id = creee.id;
        setConversation({ ...creee, messages: creee.messages ?? [], confirmation: null });
      }
      await api<ReponseAgent>(`/api/conversations/${id}/messages`, {
        method: "POST",
        body: JSON.stringify({ message }),
      });
      await chargerListe();
      await ouvrir(id);
      setMessageLocal(null);
    } catch (err) {
      setErreur(messageErreur(err));
      setTexte(message);
      setMessageLocal(null);
    } finally {
      setEnvoi(false);
    }
  }

  function surTouche(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void envoyer();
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
  const messages = conversation?.messages ?? [];
  const vide = messages.length === 0 && !messageLocal;

  return (
    <section className="relative flex min-h-0 flex-1 flex-col overflow-hidden">
      {erreur ? (
        <div className="px-4 pt-3">
          <MessageErreur message={erreur} />
        </div>
      ) : null}

      <div
        ref={filRef}
        className={`fil-assistant min-h-0 flex-1 px-4 ${vide ? "overflow-hidden py-4" : "overflow-y-auto py-6"}`}
      >
        {chargementFil ? <Chargement texte="Chargement de la conversation…" /> : null}

        {vide && !chargementFil ? (
          <div className="mx-auto flex h-full w-full max-w-[760px] flex-col items-center justify-center gap-6 text-center">
            <div className="relative flex h-[220px] w-full items-center justify-center overflow-hidden">
              <div className="pointer-events-none absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2">
                <ArcLumineux variante="assistant" />
              </div>
              <div className="relative z-10 flex flex-col items-center gap-3 px-4">
                <p className="text-xs tracking-[0.28em] text-accent uppercase">Assistant</p>
                <h1 className="titre-ambiance max-w-xl pl-[0.14em]">Bonjour {utilisateur.nom}</h1>
                <p className="text-[15px] text-texte-sec">Quel est le problème ?</p>
              </div>
            </div>
            <div className="grid w-full gap-3 sm:grid-cols-3">
              {EXEMPLES.map((exemple) => {
                const Icone = exemple.icone;
                return (
                  <button
                    key={exemple.texte}
                    type="button"
                    className="carte-lueur carte-survol flex flex-col items-start gap-3 p-4 text-left"
                    onClick={() => setTexte(exemple.texte)}
                  >
                    <Icone size={18} strokeWidth={1.5} className="text-accent" />
                    <span className="text-sm text-texte">{exemple.texte}</span>
                  </button>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="mx-auto flex w-full max-w-[760px] flex-col gap-6">
            {messages.map((message) => {
              const assistant = message.role === "assistant";
              if (!assistant) {
                return (
                  <article key={message.id} className="flex justify-end">
                    <div className="max-w-[80%] rounded-2xl bg-surface-haute px-4 py-3 text-[15px] text-texte">
                      <p className="whitespace-pre-wrap">{message.contenu}</p>
                    </div>
                  </article>
                );
              }
              return (
                <article key={message.id} className="flex gap-3">
                  <SymboleResolvIT />
                  <div className="min-w-0 flex-1">
                    <MarkdownSur texte={message.contenu} />
                    <Sources sources={message.sources} />
                    <Outils outils={message.outils} />
                    {message.ticket_numero ? (
                      <Carte className="mt-3 p-3">
                        <p className="text-sm text-texte">Ticket {message.ticket_numero}</p>
                        <Link to="/tickets" className="mt-1 inline-block text-sm text-accent">
                          Voir le ticket
                        </Link>
                      </Carte>
                    ) : null}
                  </div>
                </article>
              );
            })}

            {messageLocal ? (
              <article className="flex justify-end">
                <div className="max-w-[80%] rounded-2xl bg-surface-haute px-4 py-3 text-[15px] text-texte">
                  <p className="whitespace-pre-wrap">{messageLocal}</p>
                </div>
              </article>
            ) : null}

            {envoi ? (
              <div className="flex items-center gap-3">
                <SymboleResolvIT />
                <div className="points-attente" aria-label="L'assistant prépare une réponse">
                  <span />
                  <span />
                  <span />
                </div>
              </div>
            ) : null}

            {confirmation ? (
              <Carte className="border-accent/50 p-4">
                <p className="flex items-center gap-2 text-sm font-medium text-accent">
                  <Shield size={18} strokeWidth={1.5} />
                  Confirmation demandée
                </p>
                <p className="mt-2 text-[15px] text-texte">{confirmation.resume}</p>
                <div className="mt-4 flex flex-col gap-2 sm:flex-row">
                  <Bouton
                    variante="secondaire"
                    disabled={confirmationDesactivee || envoi}
                    onClick={() => repondreConfirmation(false)}
                  >
                    Annuler
                  </Bouton>
                  <Bouton
                    variante="principal"
                    disabled={confirmationDesactivee || envoi}
                    onClick={() => repondreConfirmation(true)}
                  >
                    Confirmer
                  </Bouton>
                </div>
              </Carte>
            ) : null}
          </div>
        )}
      </div>

      <form className="shrink-0 px-4 py-3" onSubmit={envoyer}>
        <div className="mx-auto flex w-full max-w-[760px] items-end gap-2 rounded-[28px] border border-bordure bg-surface px-3 py-2">
          <textarea
            ref={zoneRef}
            className="max-h-40 min-h-10 flex-1 resize-none bg-transparent py-2 text-[15px] text-texte outline-none"
            rows={1}
            value={texte}
            placeholder="Décrivez le problème"
            onChange={(event) => setTexte(event.target.value)}
            onKeyDown={surTouche}
            disabled={envoi}
          />
          <button
            type="submit"
            className="mb-1 flex h-9 w-9 items-center justify-center rounded-full bg-accent text-fond disabled:opacity-40"
            disabled={envoi || !texte.trim()}
            aria-label="Envoyer"
          >
            <ArrowUp size={18} strokeWidth={1.5} />
          </button>
        </div>
        <p className="mx-auto mt-2 max-w-[760px] text-center text-xs text-texte-sec">
          N’écrivez jamais votre mot de passe dans ce chat. L’assistant ne vous le demandera pas.
        </p>
      </form>
    </section>
  );
}
