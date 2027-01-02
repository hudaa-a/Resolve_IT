export function formaterDate(valeur: string | null | undefined): string {
  if (!valeur) {
    return "—";
  }
  const date = new Date(valeur);
  if (Number.isNaN(date.getTime())) {
    return valeur;
  }
  const jour = date.toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
  const heure = date.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  return `${jour}, ${heure}`;
}

export function groupeConversation(valeur: string): "Aujourd'hui" | "Hier" | "Plus ancien" {
  const date = new Date(valeur);
  if (Number.isNaN(date.getTime())) {
    return "Plus ancien";
  }
  const maintenant = new Date();
  const debutJour = new Date(maintenant.getFullYear(), maintenant.getMonth(), maintenant.getDate());
  const debutHier = new Date(debutJour);
  debutHier.setDate(debutHier.getDate() - 1);
  if (date >= debutJour) {
    return "Aujourd'hui";
  }
  if (date >= debutHier) {
    return "Hier";
  }
  return "Plus ancien";
}
