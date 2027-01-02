import type { Categorie, Priorite, Role, StatutTicket } from "../../commun/types";
import { formaterDate as formaterDateCommune } from "../../commun/dates";
import { libelle } from "../../commun/libelles";

export type PersonneTicket = {
  id: string;
  nom: string;
};

export type ResumeTicket = {
  numero: string;
  titre: string;
  categorie: Categorie;
  statut: StatutTicket;
  priorite: Priorite;
  demandeur: string | PersonneTicket | null;
  technicien: string | PersonneTicket | null;
  technicien_id: string | null;
  echeance: string;
  cree_le: string;
};

export type LigneHistorique = {
  id: number;
  action: string;
  auteur: string;
  ancien_statut: string | null;
  nouveau_statut: string | null;
  commentaire: string | null;
  cree_le: string;
};

export type LigneCommentaire = {
  id: number;
  auteur: string;
  texte: string;
  cree_le: string;
};

export type LigneIntervention = {
  id: number;
  technicien: string;
  compte_rendu: string;
  cree_le: string;
};

export type FicheTicket = ResumeTicket & {
  description: string;
  impact: number;
  urgence: number;
  demandeur: PersonneTicket | null;
  technicien: PersonneTicket | null;
  equipement: { id: string; nom: string } | null;
  service: { id: string; nom: string } | null;
  incident_id: string | null;
  cloture_le: string | null;
  essais_realises: string | null;
  transitions_autorisees: StatutTicket[];
  historique: LigneHistorique[];
  commentaires: LigneCommentaire[];
  interventions: LigneIntervention[];
  message?: string;
};

export type EquipementListe = {
  id: string;
  nom: string;
};

export type ServiceListe = {
  id: string;
  nom: string;
  critique?: boolean;
};

export type EvaluationPriorite = {
  priorite: Priorite;
  echeance: string;
  explication: string;
};

export const STATUTS: StatutTicket[] = ["ouvert", "en_cours", "resolu", "cloture", "rouvert"];
export const PRIORITES: Priorite[] = ["P1", "P2", "P3", "P4"];
export const CATEGORIES: Categorie[] = [
  "reseau",
  "vpn",
  "messagerie",
  "imprimante",
  "compte",
  "logiciel",
  "materiel",
  "securite",
];

export const LIBELLE_STATUT: Record<StatutTicket, string> = {
  ouvert: libelle("ouvert"),
  en_cours: libelle("en_cours"),
  resolu: libelle("resolu"),
  cloture: libelle("cloture"),
  rouvert: libelle("rouvert"),
};

export const LIBELLE_CATEGORIE: Record<Categorie, string> = {
  reseau: libelle("reseau"),
  vpn: libelle("vpn"),
  messagerie: libelle("messagerie"),
  imprimante: libelle("imprimante"),
  compte: libelle("compte"),
  logiciel: libelle("logiciel"),
  materiel: libelle("materiel"),
  securite: libelle("securite"),
};

export function nomPersonne(valeur: string | PersonneTicket | null | undefined): string {
  if (!valeur) return "—";
  if (typeof valeur === "string") return valeur;
  return valeur.nom;
}

export function formaterDate(valeur: string | null | undefined): string {
  return formaterDateCommune(valeur);
}

export function tonPriorite(priorite: Priorite): "neutre" | "ok" | "alerte" | "danger" | "info" {
  if (priorite === "P1") return "danger";
  if (priorite === "P2") return "alerte";
  if (priorite === "P3") return "info";
  return "neutre";
}

export function tonStatut(statut: StatutTicket): "neutre" | "ok" | "alerte" | "danger" {
  if (statut === "resolu") return "ok";
  if (statut === "ouvert" || statut === "rouvert") return "alerte";
  if (statut === "cloture") return "neutre";
  return "neutre";
}

export function estTechnicien(role: Role): boolean {
  return role === "technicien" || role === "administrateur";
}
