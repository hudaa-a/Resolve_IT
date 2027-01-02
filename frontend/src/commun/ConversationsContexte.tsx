import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { api, ErreurRequete } from "./api";
import type { AppelOutil, Confirmation, Source } from "./types";

export type ConversationResume = {
  id: string;
  cree_le: string;
  apercu: string;
};

export type MessageFil = {
  id: number;
  role: string;
  contenu: string;
  sources: Source[];
  outils: AppelOutil[];
  confirmation: Confirmation | null;
  ticket_numero: string | null;
  cree_le: string;
};

export type ConversationDetail = {
  id: string;
  cree_le: string;
  messages: MessageFil[];
  confirmation: Confirmation | null;
};

type ConversationsValeur = {
  conversations: ConversationResume[];
  conversation: ConversationDetail | null;
  chargementListe: boolean;
  chargementFil: boolean;
  erreur: string;
  setErreur: (valeur: string) => void;
  setConversation: (valeur: ConversationDetail | null) => void;
  chargerListe: () => Promise<void>;
  ouvrir: (id: string) => Promise<void>;
  nouvelleConversation: () => void;
};

const ConversationsContexte = createContext<ConversationsValeur | null>(null);

function messageErreur(err: unknown): string {
  if (err instanceof ErreurRequete) {
    return err.message;
  }
  return "L'assistant est indisponible. Réessayez dans un instant.";
}

export function ConversationsProvider({ children }: { children: ReactNode }) {
  const [conversations, setConversations] = useState<ConversationResume[]>([]);
  const [conversation, setConversation] = useState<ConversationDetail | null>(null);
  const [chargementListe, setChargementListe] = useState(true);
  const [chargementFil, setChargementFil] = useState(false);
  const [erreur, setErreur] = useState("");

  const chargerListe = useCallback(async () => {
    const liste = await api<ConversationResume[]>("/api/conversations");
    setConversations(liste.filter((item) => item.apercu.trim()));
  }, []);

  const ouvrir = useCallback(async (id: string) => {
    setChargementFil(true);
    setErreur("");
    try {
      const detail = await api<ConversationDetail>(`/api/conversations/${id}`);
      setConversation(detail);
    } catch (err) {
      setErreur(messageErreur(err));
    } finally {
      setChargementFil(false);
    }
  }, []);

  const nouvelleConversation = useCallback(() => {
    setErreur("");
    setConversation(null);
    setChargementFil(false);
  }, []);

  useEffect(() => {
    chargerListe()
      .catch((err) => setErreur(messageErreur(err)))
      .finally(() => setChargementListe(false));
  }, [chargerListe]);

  const valeur = useMemo(
    () => ({
      conversations,
      conversation,
      chargementListe,
      chargementFil,
      erreur,
      setErreur,
      setConversation,
      chargerListe,
      ouvrir,
      nouvelleConversation,
    }),
    [
      conversations,
      conversation,
      chargementListe,
      chargementFil,
      erreur,
      chargerListe,
      ouvrir,
      nouvelleConversation,
    ],
  );

  return <ConversationsContexte.Provider value={valeur}>{children}</ConversationsContexte.Provider>;
}

export function useConversations(): ConversationsValeur {
  const valeur = useContext(ConversationsContexte);
  if (!valeur) {
    throw new Error("ConversationsProvider manquant.");
  }
  return valeur;
}
