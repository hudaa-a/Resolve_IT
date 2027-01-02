import { useState } from "react";
import {
  AlertTriangle,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  Monitor,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  Ticket,
  Wrench,
  X,
} from "lucide-react";
import { NavLink, useLocation } from "react-router-dom";
import Avatar from "./Avatar";
import BoutonIcone from "./BoutonIcone";
import ListeConversations from "./ListeConversations";
import { libelle } from "./libelles";
import type { Role, UtilisateurSession } from "./types";

export type LienNav = { to: string; label: string; roles: Role[] };

const ICONES: Record<string, typeof LayoutDashboard> = {
  "/": LayoutDashboard,
  "/assistant": MessageSquare,
  "/tickets": Ticket,
  "/parc": Monitor,
  "/incidents": AlertTriangle,
  "/documents": FileText,
  "/technicien": Wrench,
  "/administration": Settings,
};

type Props = {
  utilisateur: UtilisateurSession;
  liens: LienNav[];
  replie: boolean;
  mobileOuvert: boolean;
  onReplier: () => void;
  onMobile: (ouvert: boolean) => void;
  onDeconnecter: () => void;
};

function Marque({ replie }: { replie: boolean }) {
  return (
    <div className="flex items-center gap-3 px-2">
      <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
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
      {replie ? null : <span className="text-[15px] font-medium text-texte">ResolvIT</span>}
    </div>
  );
}

export default function BarreLaterale({
  utilisateur,
  liens,
  replie,
  mobileOuvert,
  onReplier,
  onMobile,
  onDeconnecter,
}: Props) {
  const location = useLocation();
  const assistant = location.pathname === "/assistant";
  const [panneauHistorique, setPanneauHistorique] = useState(false);
  const largeur = replie ? "w-[72px]" : "w-[264px]";

  function contenu(replieLocal: boolean, mobile: boolean) {
    return (
      <div className="flex h-full min-h-0 flex-col overflow-hidden p-3">
        <div className="flex shrink-0 items-center justify-between gap-2">
          <Marque replie={replieLocal} />
          {mobile ? (
            <BoutonIcone label="Fermer le menu" onClick={() => onMobile(false)}>
              <X size={18} strokeWidth={1.5} />
            </BoutonIcone>
          ) : (
            <div className="hidden lg:block">
              <BoutonIcone label={replieLocal ? "Déplier le menu" : "Replier le menu"} onClick={onReplier}>
                {replieLocal ? (
                  <PanelLeftOpen size={18} strokeWidth={1.5} />
                ) : (
                  <PanelLeftClose size={18} strokeWidth={1.5} />
                )}
              </BoutonIcone>
            </div>
          )}
        </div>

        <nav className="mt-4 flex shrink-0 flex-col gap-1">
          {liens.map((lien) => {
            const Icone = ICONES[lien.to] ?? LayoutDashboard;
            return (
              <NavLink
                key={lien.to}
                to={lien.to}
                end={lien.to === "/"}
                title={lien.label}
                onClick={() => onMobile(false)}
                className={({ isActive }) =>
                  `lien-nav ${isActive ? "lien-nav-actif" : ""} ${replieLocal ? "justify-center px-0" : ""}`
                }
              >
                <Icone size={18} strokeWidth={1.5} />
                {replieLocal ? <span className="sr-only">{lien.label}</span> : lien.label}
              </NavLink>
            );
          })}
        </nav>

        {assistant ? (
          <>
            <div className="my-3 border-t border-bordure" />
            {replieLocal && !mobile ? (
              <>
                <div className="flex justify-center">
                  <BoutonIcone
                    label="Conversations"
                    onClick={() => setPanneauHistorique((valeur) => !valeur)}
                  >
                    <History size={18} strokeWidth={1.5} />
                  </BoutonIcone>
                </div>
                <div className="flex-1" />
              </>
            ) : (
              <ListeConversations onChoisir={() => onMobile(false)} />
            )}
          </>
        ) : (
          <div className="flex-1" />
        )}

        <div className={`mt-3 flex shrink-0 items-center gap-2 border-t border-bordure pt-3 ${replieLocal ? "flex-col" : ""}`}>
          <Avatar nom={utilisateur.nom} />
          {replieLocal ? null : (
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-texte">{utilisateur.nom}</p>
              <p className="truncate text-xs text-texte-sec">
                {libelle(utilisateur.role)} · {utilisateur.site}
              </p>
            </div>
          )}
          <BoutonIcone label="Se déconnecter" danger onClick={onDeconnecter}>
            <LogOut size={18} strokeWidth={1.5} />
          </BoutonIcone>
        </div>
      </div>
    );
  }

  return (
    <>
      <div className="flex shrink-0 items-center justify-between border-b border-bordure px-4 py-3 lg:hidden">
        <Marque replie={false} />
        <BoutonIcone label="Ouvrir le menu" onClick={() => onMobile(true)}>
          <Menu size={18} strokeWidth={1.5} />
        </BoutonIcone>
      </div>

      <aside className={`fixed inset-y-0 left-0 z-30 hidden h-dvh overflow-hidden border-r border-bordure bg-surface lg:block ${largeur}`}>
        {contenu(replie, false)}
      </aside>

      {replie && assistant && panneauHistorique ? (
        <div className="fixed inset-y-0 left-[72px] z-40 hidden h-dvh w-[264px] overflow-hidden border-r border-bordure bg-surface p-3 lg:flex lg:flex-col">
          <ListeConversations onChoisir={() => setPanneauHistorique(false)} />
        </div>
      ) : null}

      {mobileOuvert ? (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button
            type="button"
            className="absolute inset-0 bg-fond/70"
            aria-label="Fermer le menu"
            onClick={() => onMobile(false)}
          />
          <aside className="relative h-dvh w-[264px] overflow-hidden border-r border-bordure bg-surface">
            {contenu(false, true)}
          </aside>
        </div>
      ) : null}
    </>
  );
}
