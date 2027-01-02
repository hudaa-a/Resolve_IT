import { useEffect, useState, type FormEvent } from "react";
import { Search } from "lucide-react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Bouton from "../../commun/Bouton";
import Carte from "../../commun/Carte";
import Champ from "../../commun/Champ";
import Chargement from "../../commun/Chargement";
import { formaterDate } from "../../commun/dates";
import EntetePage from "../../commun/EntetePage";
import { libelle } from "../../commun/libelles";
import MessageErreur from "../../commun/MessageErreur";
import Selecteur from "../../commun/Selecteur";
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

function Compteurs({ titre, valeurs }: { titre: string; valeurs: Record<string, number> }) {
  return (
    <div>
      <h2 className="mb-3 text-base font-medium text-texte">{titre}</h2>
      <Tableau
        colonnes={[
          {
            cle: "nom",
            titre: "Valeur",
            rendu: (ligne: { nom: string; nombre: number }) => libelle(ligne.nom),
          },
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
  const [recherche, setRecherche] = useState("");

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

  const q = recherche.trim().toLowerCase();
  const comptesVisibles = q
    ? comptes.filter(
        (compte) =>
          compte.identifiant.toLowerCase().includes(q) || compte.nom.toLowerCase().includes(q),
      )
    : comptes;
  const journalVisible = q
    ? journal.filter(
        (ligne) =>
          (ligne.utilisateur ?? "").toLowerCase().includes(q) ||
          ligne.nom_outil.toLowerCase().includes(q),
      )
    : journal;

  return (
    <section className="flex flex-col gap-6">
      <EntetePage
        titre={admin ? "Administration" : "Statistiques"}
        description="Statistiques des tickets, comptes et journal de l’agent."
      />
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="flex flex-wrap gap-2">
        {onglets.map((item) => (
          <Bouton
            key={item.id}
            variante={onglet === item.id ? "principal" : "secondaire"}
            onClick={() => setOnglet(item.id)}
          >
            {item.label}
          </Bouton>
        ))}
      </div>

      {onglet === "statistiques" && stats ? (
        <div className="flex flex-col gap-6">
          <p className="text-[15px] text-texte-sec">{stats.total} tickets au total.</p>
          <Compteurs titre="Par catégorie" valeurs={stats.par_categorie} />
          <Compteurs titre="Par priorité" valeurs={stats.par_priorite} />
          <Compteurs titre="Par statut" valeurs={stats.par_statut} />
        </div>
      ) : null}

      {admin && onglet === "comptes" ? (
        <div className="flex flex-col gap-6">
          <Carte className="p-4">
            <form className="grid gap-3 sm:grid-cols-2" onSubmit={creer}>
              <Champ
                label="Identifiant"
                value={identifiant}
                onChange={(event) => setIdentifiant(event.target.value)}
                required
              />
              <Champ label="Nom" value={nom} onChange={(event) => setNom(event.target.value)} required />
              <Champ
                label="Mot de passe"
                type="password"
                value={motDePasse}
                onChange={(event) => setMotDePasse(event.target.value)}
                required
              />
              <Selecteur
                label="Rôle"
                value={roleNouveau}
                onChange={(event) => setRoleNouveau(event.target.value as Role)}
              >
                {ROLES.map((valeur) => (
                  <option key={valeur} value={valeur}>
                    {libelle(valeur)}
                  </option>
                ))}
              </Selecteur>
              <Selecteur label="Site" value={siteId} onChange={(event) => setSiteId(event.target.value)}>
                {SITES.map((site) => (
                  <option key={site.id} value={site.id}>
                    {site.nom}
                  </option>
                ))}
              </Selecteur>
              <label className="flex items-center gap-2 text-[15px] text-texte">
                <input
                  type="checkbox"
                  checked={teletravail}
                  onChange={(event) => setTeletravail(event.target.checked)}
                />
                Télétravail
              </label>
              <div className="sm:col-span-2">
                <Bouton type="submit" variante="principal" disabled={envoi}>
                  Créer le compte
                </Bouton>
              </div>
            </form>
          </Carte>

          <label className="relative block max-w-md">
            <span className="sr-only">Recherche</span>
            <Search size={18} strokeWidth={1.5} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-texte-sec" />
            <input
              className="champ champ-avec-icone"
              value={recherche}
              onChange={(event) => setRecherche(event.target.value)}
              placeholder="Identifiant ou nom"
            />
          </label>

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
                    className="selecteur"
                    value={compte.role}
                    onChange={(event) => changerRole(compte, event.target.value as Role)}
                  >
                    {ROLES.map((valeur) => (
                      <option key={valeur} value={valeur}>
                        {libelle(valeur)}
                      </option>
                    ))}
                  </select>
                ),
              },
              {
                cle: "actif",
                titre: "État",
                rendu: (compte: CompteAdmin) => (
                  <Badge texte={compte.actif ? "Actif" : "Désactivé"} ton={compte.actif ? "ok" : "danger"} />
                ),
              },
              {
                cle: "action",
                titre: "",
                rendu: (compte: CompteAdmin) => (
                  <Bouton variante="secondaire" onClick={() => basculerActif(compte)}>
                    {compte.actif ? "Désactiver" : "Réactiver"}
                  </Bouton>
                ),
              },
            ]}
            lignes={comptesVisibles}
            vide="Aucun compte."
          />
        </div>
      ) : null}

      {admin && onglet === "journal" ? (
        <div className="flex flex-col gap-4">
          <label className="relative block max-w-md">
            <span className="sr-only">Recherche</span>
            <Search size={18} strokeWidth={1.5} className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-texte-sec" />
            <input
              className="champ champ-avec-icone"
              value={recherche}
              onChange={(event) => setRecherche(event.target.value)}
              placeholder="Utilisateur ou outil"
            />
          </label>
          <Tableau
            colonnes={[
              { cle: "date", titre: "Date", rendu: (ligne: LigneJournalAgent) => formaterDate(ligne.cree_le) },
              { cle: "utilisateur", titre: "Utilisateur", rendu: (ligne: LigneJournalAgent) => ligne.utilisateur },
              { cle: "outil", titre: "Outil", rendu: (ligne: LigneJournalAgent) => ligne.nom_outil },
              {
                cle: "succes",
                titre: "Succès",
                rendu: (ligne: LigneJournalAgent) => (
                  <Badge texte={ligne.succes ? "Oui" : "Non"} ton={ligne.succes ? "ok" : "danger"} />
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
            lignes={journalVisible}
            vide="Aucun appel d'outil enregistré."
          />
        </div>
      ) : null}
    </section>
  );
}
