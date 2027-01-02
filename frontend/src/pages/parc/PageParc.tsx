import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Monitor, Search } from "lucide-react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Bouton from "../../commun/Bouton";
import Carte from "../../commun/Carte";
import Champ from "../../commun/Champ";
import Chargement from "../../commun/Chargement";
import EntetePage from "../../commun/EntetePage";
import EtatVide from "../../commun/EtatVide";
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
    <section className="flex flex-col gap-6">
      <EntetePage titre="Parc" description="Consultez les équipements et leur état." />
      {erreur ? <MessageErreur message={erreur} /> : null}

      <form className="carte barre-filtres grid gap-3 md:grid-cols-4 md:items-end" onSubmit={filtrer}>
        <Selecteur label="Site" value={site} onChange={(event) => setSite(event.target.value)}>
          <option value="">Tous</option>
          {SITES.map((item) => (
            <option key={item.id} value={item.id}>
              {item.nom}
            </option>
          ))}
        </Selecteur>
        <Selecteur label="État" value={etat} onChange={(event) => setEtat(event.target.value)}>
          <option value="">Tous</option>
          {ETATS.map((valeur) => (
            <option key={valeur} value={valeur}>
              {libelle(valeur)}
            </option>
          ))}
        </Selecteur>
        <Champ
          label="Recherche"
          icone={<Search size={18} strokeWidth={1.5} />}
          value={texte}
          onChange={(event) => setTexte(event.target.value)}
          placeholder="Nom de l’équipement"
        />
        <Bouton type="submit" variante="secondaire">
          Filtrer
        </Bouton>
      </form>

      {admin ? (
        <Carte className="p-4">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={ajouter}>
            <h2 className="text-base font-medium text-texte sm:col-span-2">Ajouter un équipement</h2>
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
            <Champ
              label="Utilisateur (identifiant)"
              value={utilisateurId}
              onChange={(event) => setUtilisateurId(event.target.value)}
              placeholder="imane"
            />
            <Champ
              label="Emplacement"
              value={emplacement}
              onChange={(event) => setEmplacement(event.target.value)}
            />
            <div className="sm:col-span-2">
              <Bouton type="submit" variante="principal" disabled={envoi}>
                {envoi ? "Ajout en cours…" : "Ajouter"}
              </Bouton>
            </div>
          </form>
        </Carte>
      ) : null}

      {equipements.length === 0 ? (
        <EtatVide icone={<Monitor size={20} strokeWidth={1.5} />} texte="Aucun équipement." />
      ) : (
        <Tableau
          lignes={equipements}
          colonnes={[
            {
              cle: "id",
              titre: "Identifiant",
              rendu: (ligne) => (
                <Link to={`/parc/${ligne.id}`} className="text-accent">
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
              rendu: (ligne) => <Badge texte={libelle(ligne.etat)} ton={tonEtat(ligne.etat)} />,
            },
          ]}
        />
      )}
    </section>
  );
}
