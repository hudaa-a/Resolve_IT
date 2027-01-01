import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Chargement from "../../commun/Chargement";
import MessageErreur from "../../commun/MessageErreur";
import Tableau from "../../commun/Tableau";
import type { Equipement, EtatService, Role, Systeme, UtilisateurSession } from "../../commun/types";
import { ETATS, SITES, SYSTEMES } from "./constantes";

function tonEtat(etat: EtatService): "ok" | "alerte" | "danger" {
  if (etat === "operationnel") return "ok";
  if (etat === "degrade") return "alerte";
  return "danger";
}

export default function PageParc() {
  const [role, setRole] = useState<Role | null>(null);
  const [equipements, setEquipements] = useState<Equipement[]>([]);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);

  const [site, setSite] = useState("");
  const [etat, setEtat] = useState("");
  const [texte, setTexte] = useState("");

  const [nom, setNom] = useState("");
  const [type, setType] = useState("portable");
  const [systeme, setSysteme] = useState<Systeme>("windows");
  const [siteId, setSiteId] = useState("CAS");
  const [utilisateurId, setUtilisateurId] = useState("");
  const [emplacement, setEmplacement] = useState("");

  const admin = role === "administrateur";

  async function charger(filtres?: { site: string; etat: string; texte: string }) {
    const params = new URLSearchParams();
    const siteFiltre = filtres?.site ?? site;
    const etatFiltre = filtres?.etat ?? etat;
    const texteFiltre = filtres?.texte ?? texte;
    if (siteFiltre) params.set("site", siteFiltre);
    if (etatFiltre) params.set("etat", etatFiltre);
    if (texteFiltre) params.set("texte", texteFiltre);
    const suffixe = params.toString() ? `?${params.toString()}` : "";
    const [moi, liste] = await Promise.all([
      api<UtilisateurSession>("/api/auth/moi"),
      api<Equipement[]>(`/api/equipements${suffixe}`),
    ]);
    setRole(moi.role);
    setEquipements(liste);
  }

  useEffect(() => {
    charger()
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger le parc.");
      })
      .finally(() => setChargement(false));
  }, []);

  async function filtrer(event: FormEvent) {
    event.preventDefault();
    setErreur("");
    try {
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "Le filtre a échoué.");
    }
  }

  async function ajouter(event: FormEvent) {
    event.preventDefault();
    setErreur("");
    setEnvoi(true);
    try {
      await api<Equipement>("/api/equipements", {
        method: "POST",
        body: JSON.stringify({
          nom,
          type,
          systeme,
          site_id: siteId,
          utilisateur_id: utilisateurId.trim() || null,
          emplacement: emplacement.trim() || null,
        }),
      });
      setNom("");
      setUtilisateurId("");
      setEmplacement("");
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "L'ajout a échoué.");
    } finally {
      setEnvoi(false);
    }
  }

  if (chargement) {
    return <Chargement texte="Chargement du parc…" />;
  }

  return (
    <section className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">Parc</h1>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <form className="grid gap-3 rounded border border-slate-200 p-3 sm:grid-cols-3" onSubmit={filtrer}>
        <label className="block text-sm text-slate-700">
          Site
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={site}
            onChange={(event) => setSite(event.target.value)}
          >
            <option value="">Tous</option>
            {SITES.map((item) => (
              <option key={item.id} value={item.id}>
                {item.nom}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-slate-700">
          État
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={etat}
            onChange={(event) => setEtat(event.target.value)}
          >
            <option value="">Tous</option>
            {ETATS.map((valeur) => (
              <option key={valeur} value={valeur}>
                {valeur}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-slate-700">
          Recherche
          <input
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={texte}
            onChange={(event) => setTexte(event.target.value)}
            placeholder="Nom de l’équipement"
          />
        </label>
        <div className="sm:col-span-3">
          <button type="submit" className="rounded bg-slate-800 px-3 py-2 text-sm text-white">
            Filtrer
          </button>
        </div>
      </form>

      {admin ? (
        <form className="grid gap-3 rounded border border-slate-200 p-3 sm:grid-cols-2" onSubmit={ajouter}>
          <h2 className="text-base font-semibold sm:col-span-2">Ajouter un équipement</h2>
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
            Type
            <input
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={type}
              onChange={(event) => setType(event.target.value)}
              required
            />
          </label>
          <label className="block text-sm text-slate-700">
            Système
            <select
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={systeme}
              onChange={(event) => setSysteme(event.target.value as Systeme)}
            >
              {SYSTEMES.map((valeur) => (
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
              {SITES.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nom}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-sm text-slate-700">
            Utilisateur (identifiant)
            <input
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={utilisateurId}
              onChange={(event) => setUtilisateurId(event.target.value)}
              placeholder="imane"
            />
          </label>
          <label className="block text-sm text-slate-700">
            Emplacement
            <input
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={emplacement}
              onChange={(event) => setEmplacement(event.target.value)}
            />
          </label>
          <div className="sm:col-span-2">
            <button
              type="submit"
              className="rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-60"
              disabled={envoi}
            >
              {envoi ? "Ajout en cours…" : "Ajouter"}
            </button>
          </div>
        </form>
      ) : null}

      <Tableau
        vide="Aucun équipement."
        lignes={equipements}
        colonnes={[
          {
            cle: "id",
            titre: "Identifiant",
            rendu: (ligne) => (
              <Link to={`/parc/${ligne.id}`} className="underline">
                {ligne.id}
              </Link>
            ),
          },
          { cle: "nom", titre: "Nom", rendu: (ligne) => ligne.nom },
          { cle: "type", titre: "Type", rendu: (ligne) => ligne.type },
          { cle: "site", titre: "Site", rendu: (ligne) => ligne.site ?? "—" },
          { cle: "utilisateur", titre: "Attribué à", rendu: (ligne) => ligne.utilisateur ?? "—" },
          {
            cle: "etat",
            titre: "État",
            rendu: (ligne) => <Badge texte={ligne.etat} ton={tonEtat(ligne.etat)} />,
          },
        ]}
      />
    </section>
  );
}
