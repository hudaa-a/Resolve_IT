import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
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

export default function PageFicheEquipement() {
  const { id } = useParams();
  const [role, setRole] = useState<Role | null>(null);
  const [fiche, setFiche] = useState<Equipement | null>(null);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);

  const [nom, setNom] = useState("");
  const [type, setType] = useState("");
  const [systeme, setSysteme] = useState<Systeme>("windows");
  const [siteId, setSiteId] = useState("CAS");
  const [utilisateurId, setUtilisateurId] = useState("");
  const [emplacement, setEmplacement] = useState("");
  const [etat, setEtat] = useState<EtatService>("operationnel");

  const admin = role === "administrateur";

  function remplir(equipement: Equipement) {
    setFiche(equipement);
    setNom(equipement.nom);
    setType(equipement.type);
    setSysteme(equipement.systeme);
    setSiteId(equipement.site_id);
    setUtilisateurId(equipement.utilisateur_id ?? "");
    setEmplacement(equipement.emplacement ?? "");
    setEtat(equipement.etat);
  }

  useEffect(() => {
    if (!id) return;
    Promise.all([
      api<UtilisateurSession>("/api/auth/moi"),
      api<Equipement>(`/api/equipements/${id}`),
    ])
      .then(([moi, equipement]) => {
        setRole(moi.role);
        remplir(equipement);
      })
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger la fiche.");
      })
      .finally(() => setChargement(false));
  }, [id]);

  async function enregistrer(event: FormEvent) {
    event.preventDefault();
    if (!id) return;
    setErreur("");
    setEnvoi(true);
    try {
      const identifiant = utilisateurId.trim();
      const equipement = await api<Equipement>(`/api/equipements/${id}`, {
        method: "PATCH",
        body: JSON.stringify({
          nom,
          type,
          systeme,
          site_id: siteId,
          emplacement,
          etat,
          utilisateur_id: identifiant || null,
          detacher_utilisateur: identifiant === "",
        }),
      });
      remplir(equipement);
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "La modification a échoué.");
    } finally {
      setEnvoi(false);
    }
  }

  if (chargement) {
    return <Chargement texte="Chargement de la fiche…" />;
  }

  if (!fiche) {
    return (
      <section className="flex flex-col gap-3">
        <MessageErreur message={erreur || "Équipement introuvable."} />
        <Link to="/parc" className="text-sm underline">
          Retour au parc
        </Link>
      </section>
    );
  }

  return (
    <section className="flex flex-col gap-4">
      <p className="text-sm">
        <Link to="/parc" className="underline">
          Retour au parc
        </Link>
      </p>
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-xl font-semibold">
          {fiche.id} · {fiche.nom}
        </h1>
        <Badge texte={fiche.etat} ton={tonEtat(fiche.etat)} />
      </div>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <dl className="grid gap-2 text-sm sm:grid-cols-2">
        <div>
          <dt className="text-slate-500">Type</dt>
          <dd>{fiche.type}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Système</dt>
          <dd>{fiche.systeme}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Site</dt>
          <dd>{fiche.site ?? "—"}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Emplacement</dt>
          <dd>{fiche.emplacement ?? "—"}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Attribué à</dt>
          <dd>{fiche.utilisateur ?? "Non attribué"}</dd>
        </div>
      </dl>

      <div>
        <h2 className="mb-2 text-base font-semibold">Logiciels installés</h2>
        <Tableau
          vide="Aucun logiciel installé."
          lignes={fiche.logiciels ?? []}
          colonnes={[
            { cle: "id", titre: "Identifiant", rendu: (ligne) => ligne.id },
            { cle: "nom", titre: "Nom", rendu: (ligne) => ligne.nom },
            { cle: "version", titre: "Version", rendu: (ligne) => ligne.version },
          ]}
        />
      </div>

      {admin ? (
        <form className="grid gap-3 rounded border border-slate-200 p-3 sm:grid-cols-2" onSubmit={enregistrer}>
          <h2 className="text-base font-semibold sm:col-span-2">Modifier et attribuer</h2>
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
            État
            <select
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={etat}
              onChange={(event) => setEtat(event.target.value as EtatService)}
            >
              {ETATS.map((valeur) => (
                <option key={valeur} value={valeur}>
                  {valeur}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-sm text-slate-700">
            Utilisateur (identifiant, vide pour détacher)
            <input
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
              value={utilisateurId}
              onChange={(event) => setUtilisateurId(event.target.value)}
            />
          </label>
          <label className="block text-sm text-slate-700 sm:col-span-2">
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
              {envoi ? "Enregistrement…" : "Enregistrer"}
            </button>
          </div>
        </form>
      ) : null}
    </section>
  );
}
