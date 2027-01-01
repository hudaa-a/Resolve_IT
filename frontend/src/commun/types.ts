export type Role = "utilisateur" | "technicien" | "administrateur";

export type UtilisateurSession = {
  id: string;
  identifiant: string;
  nom: string;
  role: Role;
  site: string;
  teletravail: boolean;
  actif?: boolean;
};

export type CompteAdmin = {
  id: string;
  identifiant: string;
  nom: string;
  role: Role;
  site_id: string;
  site: string | null;
  teletravail: boolean;
  actif: boolean;
  cree_le: string | null;
};

export type LigneJournalAgent = {
  id: number;
  conversation_id: string;
  utilisateur_id: string;
  utilisateur: string | null;
  nom_outil: string;
  parametres: Record<string, unknown>;
  resultat: string;
  succes: boolean;
  duree_ms: number;
  confirmation_id: string | null;
  cree_le: string | null;
};

export type StatistiquesTickets = {
  total: number;
  par_categorie: Record<string, number>;
  par_priorite: Record<string, number>;
  par_statut: Record<string, number>;
};

export type ReponseConnexion = {
  jeton: string;
  utilisateur: UtilisateurSession;
};

export type StatutTicket = "ouvert" | "en_cours" | "resolu" | "cloture" | "rouvert";

export type Priorite = "P1" | "P2" | "P3" | "P4";

export type Categorie =
  | "reseau"
  | "vpn"
  | "messagerie"
  | "imprimante"
  | "compte"
  | "logiciel"
  | "materiel"
  | "securite";

export type EtatService = "operationnel" | "degrade" | "en_panne";

export type StatutIncident = "en_cours" | "resolu";

export type StatutDocument = "propose" | "actif" | "obsolete";

export type Systeme = "windows" | "macos" | "linux" | "tous";

export type TypeDocument = "procedure" | "guide" | "politique" | "reference" | "faq";

export type DocumentCorpus = {
  id: string;
  titre: string;
  type: TypeDocument | string;
  categorie: string;
  systeme: Systeme;
  version: string;
  statut: StatutDocument;
  format: string;
};

export type ErreurApi = {
  code: string;
  message: string;
  details: Record<string, unknown>;
};

export type LogicielInstalle = {
  id: string;
  nom: string;
  version: string;
};

export type Equipement = {
  id: string;
  nom: string;
  type: string;
  systeme: Systeme;
  site_id: string;
  site: string | null;
  utilisateur_id: string | null;
  utilisateur: string | null;
  emplacement: string | null;
  etat: EtatService;
  logiciels?: LogicielInstalle[];
};

export type ServiceInfo = {
  id: string;
  nom: string;
  critique: boolean;
  etat: EtatService;
};

export type IncidentGlobal = {
  id: string;
  titre: string;
  service_id: string;
  service: string | null;
  site_id: string;
  site: string | null;
  statut: StatutIncident;
  debut: string | null;
  fin: string | null;
  personnes_touchees: number;
  deja_signale: boolean;
};

export type TicketResume = {
  numero: string;
  titre: string;
  priorite: Priorite;
  statut: StatutTicket;
  categorie: Categorie;
  echeance: string | null;
};

export type TableauDeBord = {
  equipements: Equipement[];
  services: ServiceInfo[];
  tickets_ouverts: TicketResume[];
  incidents: IncidentGlobal[];
};

export type Source = {
  document_id: string;
  titre: string;
  version: string;
  etape: string | null;
  extrait: string;
};

export type AppelOutil = {
  nom: string;
  parametres: Record<string, unknown>;
  resultat: string;
  succes: boolean;
  duree_ms: number;
};

export type Confirmation = {
  id: string;
  operation: string;
  resume: string;
  parametres: Record<string, unknown>;
};

export type ReponseAgent = {
  message: string;
  sources: Source[];
  outils: AppelOutil[];
  confirmation: Confirmation | null;
};
