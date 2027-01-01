export type Role = "utilisateur" | "technicien" | "administrateur";

export type UtilisateurSession = {
  id: string;
  identifiant: string;
  nom: string;
  role: Role;
  site: string;
  teletravail: boolean;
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
