import { useEffect, useState, type FormEvent } from "react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Chargement from "../../commun/Chargement";
import MessageErreur from "../../commun/MessageErreur";
import Tableau from "../../commun/Tableau";
import type {
  CompteAdmin,
  LigneJournalAgent,
  Role,
  StatistiquesTickets,
  UtilisateurSession,
} from "../../commun/types";

const SITES = [
  { id: "CAS", nom: "Casablanca" },
  { id: "RAB", nom: "Rabat" },
  { id: "MAR", nom: "Marrakech" },
];
const ROLES: Role[] = ["utilisateur", "technicien", "administrateur"];

type Onglet = "statistiques" | "comptes" | "journal";

function libelle(valeur: string): string {
  return valeur.replaceAll("_", " ");
}

function Compteurs({ titre, valeurs }: { titre: string; valeurs: Record<string, number> }) {
  return (
    <div>
      <h2 className="mb-2 text-sm font-semibold text-slate-800">{titre}</h2>
      <Tableau
        colonnes={[
          { cle: "nom", titre: "Valeur", rendu: (ligne: { nom: string; nombre: number }) => libelle(ligne.nom) },
          { cle: "nombre", titre: "Tickets", rendu: (ligne: { nom: string; nombre: number }) => ligne.nombre },
        ]}
        lignes={Object.entries(valeurs).map(([nom, nombre]) => ({ nom, nombre }))}
      />
    </div>
  );
}

export default function PageAdministration() {
  const [moi, setMoi] = useState<UtilisateurSession | null>(null);
  const [onglet, setOnglet] = useState<Onglet>("statistiques");
  const [stats, setStats] = useState<StatistiquesTickets | null>(null);
  const [comptes, setComptes] = useState<CompteAdmin[]>([]);
  const [journal, setJournal] = useState<LigneJournalAgent[]>([]);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);

  const [identifiant, setIdentifiant] = useState("");
  const [nom, setNom] = useState("");
  const [motDePasse, setMotDePasse] = useState("");
  const [roleNouveau, setRoleNouveau] = useState<Role>("utilisateur");
  const [siteId, setSiteId] = useState("CAS");
  const [teletravail, setTeletravail] = useState(false);

  const admin = moi?.role === "administrateur";

  async function charger(role: Role) {
    const statistiques = await api<StatistiquesTickets>("/api/statistiques/tickets");
    setStats(statistiques);
    if (role === "administrateur") {
      const [liste, lignes] = await Promise.all([
        api<CompteAdmin[]>("/api/utilisateurs"),
        api<LigneJournalAgent[]>("/api/journal-agent"),
      ]);
      setComptes(liste);
      setJournal(lignes);
    }
  }

  useEffect(() => {
    api<UtilisateurSession>("/api/auth/moi")
      .then(async (session) => {
        setMoi(session);
        await charger(session.role);
      })
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger l'administration.");
      })
      .finally(() => setChargement(false));
  }, []);

  async function creer(event: FormEvent) {
    event.preventDefault();
    setErreur("");
    setEnvoi(true);
    try {
      await api<CompteAdmin>("/api/utilisateurs", {
        method: "POST",
        body: JSON.stringify({
          identifiant,
          nom,
          mot_de_passe: motDePasse,
          role: roleNouveau,
          site_id: siteId,
          teletravail,
        }),
      });
      setIdentifiant("");
      setNom("");
      setMotDePasse("");
      if (moi) await charger(moi.role);
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "La création a échoué.");
    } finally {
      setEnvoi(false);
    }
  }

  async function changerRole(compte: CompteAdmin, role: Role) {
    setErreur("");
    try {
      await api<CompteAdmin>(`/api/utilisateurs/${compte.id}`, {
        method: "PATCH",
        body: JSON.stringify({ role }),
      });
      if (moi) await charger(moi.role);
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "Le changement de rôle a échoué.");
    }
  }

  async function basculerActif(compte: CompteAdmin) {
    setErreur("");
    try {
      await api<CompteAdmin>(`/api/utilisateurs/${compte.id}`, {
        method: "PATCH",
        body: JSON.stringify({ actif: !compte.actif }),
      });
      if (moi) await charger(moi.role);
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "La mise à jour du compte a échoué.");
    }
  }

  if (chargement) {
    return <Chargement />;
  }

  const onglets: { id: Onglet; label: string }[] = admin
    ? [
        { id: "statistiques", label: "Statistiques" },
        { id: "comptes", label: "Comptes" },
        { id: "journal", label: "Journal" },
      ]
    : [{ id: "statistiques", label: "Statistiques" }];

  return (
    <section className="space-y-4">
      <h1 className="text-xl font-semibold">{admin ? "Administration" : "Statistiques"}</h1>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="flex flex-wrap gap-2">
        {onglets.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`rounded px-3 py-1.5 text-sm ${
              onglet === item.id ? "bg-slate-800 text-white" : "border border-slate-300 text-slate-700"
            }`}
            onClick={() => setOnglet(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>

      {onglet === "statistiques" && stats ? (
        <div className="space-y-4">
          <p className="text-sm text-slate-600">{stats.total} tickets au total.</p>
          <Compteurs titre="Par catégorie" valeurs={stats.par_categorie} />
          <Compteurs titre="Par priorité" valeurs={stats.par_priorite} />
          <Compteurs titre="Par statut" valeurs={stats.par_statut} />
        </div>
      ) : null}

      {admin && onglet === "comptes" ? (
        <div className="space-y-4">
          <form className="grid gap-3 rounded border border-slate-200 p-3 sm:grid-cols-2" onSubmit={creer}>
            <label className="block text-sm text-slate-700">
              Identifiant
              <input
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={identifiant}
                onChange={(event) => setIdentifiant(event.target.value)}
                required
              />
            </label>
            <label className="block text-sm text-slate-700">
              Nom
              <input
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={nom}
                onChange={(event) => setNom(event.target.value)}
                required
              />
            </label>
            <label className="block text-sm text-slate-700">
              Mot de passe
              <input
                type="password"
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={motDePasse}
                onChange={(event) => setMotDePasse(event.target.value)}
                required
              />
            </label>
            <label className="block text-sm text-slate-700">
              Rôle
              <select
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={roleNouveau}
                onChange={(event) => setRoleNouveau(event.target.value as Role)}
              >
                {ROLES.map((valeur) => (
                  <option key={valeur} value={valeur}>
                    {valeur}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm text-slate-700">
              Site
              <select
                className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
                value={siteId}
                onChange={(event) => setSiteId(event.target.value)}
              >
                {SITES.map((site) => (
                  <option key={site.id} value={site.id}>
                    {site.nom}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={teletravail}
                onChange={(event) => setTeletravail(event.target.checked)}
              />
              Télétravail
            </label>
            <div className="sm:col-span-2">
              <button
                type="submit"
                className="rounded bg-slate-800 px-3 py-2 text-sm text-white"
                disabled={envoi}
              >
                Créer le compte
              </button>
            </div>
          </form>

          <Tableau
            colonnes={[
              { cle: "identifiant", titre: "Identifiant", rendu: (compte: CompteAdmin) => compte.identifiant },
              { cle: "nom", titre: "Nom", rendu: (compte: CompteAdmin) => compte.nom },
              { cle: "site", titre: "Site", rendu: (compte: CompteAdmin) => compte.site },
              {
                cle: "role",
                titre: "Rôle",
                rendu: (compte: CompteAdmin) => (
                  <select
                    className="rounded border border-slate-300 px-2 py-1 text-sm"
                    value={compte.role}
                    onChange={(event) => changerRole(compte, event.target.value as Role)}
                  >
                    {ROLES.map((valeur) => (
                      <option key={valeur} value={valeur}>
                        {valeur}
                      </option>
                    ))}
                  </select>
                ),
              },
              {
                cle: "actif",
                titre: "État",
                rendu: (compte: CompteAdmin) => (
                  <Badge texte={compte.actif ? "actif" : "désactivé"} ton={compte.actif ? "ok" : "danger"} />
                ),
              },
              {
                cle: "action",
                titre: "",
                rendu: (compte: CompteAdmin) => (
                  <button
                    type="button"
                    className="rounded border border-slate-300 px-2 py-1 text-sm"
                    onClick={() => basculerActif(compte)}
                  >
                    {compte.actif ? "Désactiver" : "Réactiver"}
                  </button>
                ),
              },
            ]}
            lignes={comptes}
            vide="Aucun compte."
          />
        </div>
      ) : null}

      {admin && onglet === "journal" ? (
        <Tableau
          colonnes={[
            { cle: "date", titre: "Date", rendu: (ligne: LigneJournalAgent) => ligne.cree_le ?? "" },
            { cle: "utilisateur", titre: "Utilisateur", rendu: (ligne: LigneJournalAgent) => ligne.utilisateur },
            { cle: "outil", titre: "Outil", rendu: (ligne: LigneJournalAgent) => ligne.nom_outil },
            {
              cle: "succes",
              titre: "Succès",
              rendu: (ligne: LigneJournalAgent) => (
                <Badge texte={ligne.succes ? "oui" : "non"} ton={ligne.succes ? "ok" : "danger"} />
              ),
            },
            { cle: "duree", titre: "Durée (ms)", rendu: (ligne: LigneJournalAgent) => ligne.duree_ms },
            {
              cle: "resultat",
              titre: "Résultat",
              rendu: (ligne: LigneJournalAgent) => (
                <span className="block max-w-xs truncate" title={ligne.resultat}>
                  {ligne.resultat}
                </span>
              ),
            },
          ]}
          lignes={journal}
          vide="Aucun appel d'outil enregistré."
        />
      ) : null}
    </section>
  );
}
