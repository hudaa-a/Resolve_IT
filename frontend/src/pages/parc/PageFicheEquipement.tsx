import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Bouton from "../../commun/Bouton";
import Carte from "../../commun/Carte";
import Champ from "../../commun/Champ";
import Chargement from "../../commun/Chargement";
import EntetePage from "../../commun/EntetePage";
import { libelle } from "../../commun/libelles";
import MessageErreur from "../../commun/MessageErreur";
import Selecteur from "../../commun/Selecteur";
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
        <Link to="/parc" className="text-sm text-accent">
          Retour au parc
        </Link>
      </section>
    );
  }

  const infos = [
    ["Type", fiche.type],
    ["Système", libelle(fiche.systeme)],
    ["Site", fiche.site ?? "—"],
    ["Emplacement", fiche.emplacement ?? "—"],
    ["Attribué à", fiche.utilisateur ?? "Non attribué"],
  ];

  return (
    <section className="flex flex-col gap-6">
      <EntetePage
        titre={`${fiche.id} · ${fiche.nom}`}
        description="Fiche de l’équipement et logiciels installés."
        action={
          <div className="flex flex-wrap items-center gap-3">
            <Badge texte={libelle(fiche.etat)} ton={tonEtat(fiche.etat)} />
            <Link to="/parc" className="bouton bouton-secondaire">
              Retour au parc
            </Link>
          </div>
        }
      />
      {erreur ? <MessageErreur message={erreur} /> : null}

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {infos.map(([nomInfo, valeur]) => (
          <Carte key={nomInfo} className="p-4">
            <p className="fiche-label">{nomInfo}</p>
            <p className="mt-2 text-[15px] text-texte">{valeur}</p>
          </Carte>
        ))}
      </div>

      <div>
        <h2 className="mb-3 text-base font-medium text-texte">Logiciels installés</h2>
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
        <Carte className="p-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={enregistrer}>
            <h2 className="text-base font-medium text-texte sm:col-span-2">Modifier et attribuer</h2>
            <Champ label="Nom" value={nom} onChange={(event) => setNom(event.target.value)} required />
            <Champ label="Type" value={type} onChange={(event) => setType(event.target.value)} required />
            <Selecteur
              label="Système"
              value={systeme}
              onChange={(event) => setSysteme(event.target.value as Systeme)}
            >
              {SYSTEMES.map((valeur) => (
                <option key={valeur} value={valeur}>
                  {libelle(valeur)}
                </option>
              ))}
            </Selecteur>
            <Selecteur label="Site" value={siteId} onChange={(event) => setSiteId(event.target.value)}>
              {SITES.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.nom}
                </option>
              ))}
            </Selecteur>
            <Selecteur
              label="État"
              value={etat}
              onChange={(event) => setEtat(event.target.value as EtatService)}
            >
              {ETATS.map((valeur) => (
                <option key={valeur} value={valeur}>
                  {libelle(valeur)}
                </option>
              ))}
            </Selecteur>
            <Champ
              label="Utilisateur (identifiant, vide pour détacher)"
              value={utilisateurId}
              onChange={(event) => setUtilisateurId(event.target.value)}
            />
            <div className="sm:col-span-2">
              <Champ
                label="Emplacement"
                value={emplacement}
                onChange={(event) => setEmplacement(event.target.value)}
              />
            </div>
            <div className="sm:col-span-2">
              <Bouton type="submit" variante="principal" disabled={envoi}>
                {envoi ? "Enregistrement…" : "Enregistrer"}
              </Bouton>
            </div>
          </form>
        </Carte>
      ) : null}
    </section>
  );
}
