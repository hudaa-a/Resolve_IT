const LIBELLES: Record<string, string> = {
  ouvert: "Ouvert",
  en_cours: "En cours",
  resolu: "Résolu",
  cloture: "Clôturé",
  rouvert: "Rouvert",
  operationnel: "Opérationnel",
  degrade: "Dégradé",
  en_panne: "En panne",
  propose: "Proposé",
  actif: "Actif",
  obsolete: "Obsolète",
  windows: "Windows",
  macos: "macOS",
  linux: "Linux",
  tous: "Tous",
  utilisateur: "Utilisateur",
  technicien: "Technicien",
  administrateur: "Administrateur",
  reseau: "Réseau",
  vpn: "VPN",
  messagerie: "Messagerie",
  imprimante: "Imprimante",
  compte: "Compte",
  logiciel: "Logiciel",
  materiel: "Matériel",
  securite: "Sécurité",
  generale: "Générale",
  procedure: "Procédure",
  guide: "Guide",
  politique: "Politique",
  reference: "Référence",
  faq: "FAQ",
  creation: "Création",
  completion: "Complément",
  commentaire: "Commentaire",
  intervention: "Intervention",
  statut: "Changement de statut",
  changement_statut: "Changement de statut",
  affectation: "Affectation",
  priorite: "Priorité",
  reouverture: "Réouverture",
  cloture_ticket: "Clôture",
};

export function libelle(valeur: string | null | undefined): string {
  if (!valeur) {
    return "—";
  }
  return LIBELLES[valeur] ?? valeur.replaceAll("_", " ");
}

export function initiales(nom: string): string {
  const morceaux = nom.trim().split(/\s+/).filter(Boolean);
  if (morceaux.length === 0) {
    return "?";
  }
  if (morceaux.length === 1) {
    return morceaux[0].slice(0, 2).toUpperCase();
  }
  return `${morceaux[0][0]}${morceaux[morceaux.length - 1][0]}`.toUpperCase();
}

export function sansMarkdown(texte: string): string {
  return texte
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/[*_`#]+/g, "")
    .replace(/\s+/g, " ")
    .trim();
}
