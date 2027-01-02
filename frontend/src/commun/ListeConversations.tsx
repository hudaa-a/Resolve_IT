import { useMemo } from "react";
import { Plus } from "lucide-react";
import BoutonIcone from "./BoutonIcone";
import Chargement from "./Chargement";
import { useConversations } from "./ConversationsContexte";
import { groupeConversation } from "./dates";
import { sansMarkdown } from "./libelles";

const GROUPES = ["Aujourd'hui", "Hier", "Plus ancien"] as const;

type Props = {
  onChoisir?: () => void;
};

export default function ListeConversations({ onChoisir }: Props) {
  const { conversations, conversation, chargementListe, ouvrir, nouvelleConversation } =
    useConversations();

  const groupes = useMemo(() => {
    const paquets: Record<(typeof GROUPES)[number], typeof conversations> = {
      "Aujourd'hui": [],
      Hier: [],
      "Plus ancien": [],
    };
    for (const item of conversations) {
      paquets[groupeConversation(item.cree_le)].push(item);
    }
    return paquets;
  }, [conversations]);

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex items-center justify-between gap-2 px-2 pb-2">
        <p className="text-xs font-medium tracking-[0.08em] text-texte-sec uppercase">Conversations</p>
        <BoutonIcone
          label="Nouvelle conversation"
          onClick={() => {
            nouvelleConversation();
            onChoisir?.();
          }}
        >
          <Plus size={16} strokeWidth={1.5} />
        </BoutonIcone>
      </div>
      <div className="historique-conversations min-h-0 flex-1 overflow-y-auto px-1">
        {chargementListe ? <Chargement texte="Chargement des conversations…" /> : null}
        {!chargementListe && conversations.length === 0 ? (
          <p className="px-2 text-sm text-texte-sec">Aucune conversation.</p>
        ) : null}
        {GROUPES.map((groupe) =>
          groupes[groupe].length === 0 ? null : (
            <div key={groupe} className="mb-3">
              <p className="mb-1 px-2 text-[11px] text-texte-sec">{groupe}</p>
              <div className="flex flex-col">
                {groupes[groupe].map((item) => {
                  const titre = sansMarkdown(item.apercu);
                  const active = conversation?.id === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      title={titre}
                      className={`ligne-conversation ${active ? "ligne-conversation-active" : ""}`}
                      onClick={() => {
                        void ouvrir(item.id);
                        onChoisir?.();
                      }}
                    >
                      <span className="truncate">{titre}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ),
        )}
      </div>
    </div>
  );
}
