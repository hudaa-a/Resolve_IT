import { useEffect, useState, type DragEvent, type FormEvent } from "react";
import { FileText, Upload } from "lucide-react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Bouton from "../../commun/Bouton";
import Carte from "../../commun/Carte";
import Champ from "../../commun/Champ";
import Chargement from "../../commun/Chargement";
import EntetePage from "../../commun/EntetePage";
import EtatVide from "../../commun/EtatVide";
import FenetreConfirmation from "../../commun/FenetreConfirmation";
import { libelle } from "../../commun/libelles";
import MessageErreur from "../../commun/MessageErreur";
import Selecteur from "../../commun/Selecteur";
import Tableau from "../../commun/Tableau";
import type {
  DocumentCorpus,
  Role,
  StatutDocument,
  Systeme,
  TypeDocument,
  UtilisateurSession,
} from "../../commun/types";

const TYPES: TypeDocument[] = ["procedure", "guide", "politique", "reference", "faq"];
const SYSTEMES: Systeme[] = ["windows", "macos", "linux", "tous"];
const CATEGORIES = [
  "generale",
  "reseau",
  "vpn",
  "messagerie",
  "imprimante",
  "compte",
  "logiciel",
  "materiel",
  "securite",
];

function tonStatut(statut: StatutDocument): "neutre" | "ok" | "alerte" | "danger" {
  if (statut === "actif") return "ok";
  if (statut === "propose") return "alerte";
  return "danger";
}

export default function PageDocuments() {
  const [role, setRole] = useState<Role | null>(null);
  const [documents, setDocuments] = useState<DocumentCorpus[]>([]);
  const [chargement, setChargement] = useState(true);
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const [actionId, setActionId] = useState<string | null>(null);
  const [obsolete, setObsolete] = useState<DocumentCorpus | null>(null);
  const [survolDepot, setSurvolDepot] = useState(false);

  const [documentId, setDocumentId] = useState("");
  const [titre, setTitre] = useState("");
  const [type, setType] = useState<TypeDocument>("procedure");
  const [categorie, setCategorie] = useState("generale");
  const [systeme, setSysteme] = useState<Systeme>("tous");
  const [version, setVersion] = useState("1.0");
  const [fichier, setFichier] = useState<File | null>(null);

  const admin = role === "administrateur";

  async function charger() {
    setErreur("");
    const [moi, liste] = await Promise.all([
      api<UtilisateurSession>("/api/auth/moi"),
      api<DocumentCorpus[]>("/api/documents"),
    ]);
    setRole(moi.role);
    setDocuments(liste);
  }

  useEffect(() => {
    charger()
      .catch((err) => {
        setErreur(err instanceof ErreurRequete ? err.message : "Impossible de charger les documents.");
      })
      .finally(() => setChargement(false));
  }, []);

  function deposer(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setSurvolDepot(false);
    const fichierDepose = event.dataTransfer.files[0];
    if (fichierDepose) {
      setFichier(fichierDepose);
    }
  }

  async function importer(event: FormEvent) {
    event.preventDefault();
    if (!fichier) {
      setErreur("Choisissez un fichier PDF, DOCX ou TXT.");
      return;
    }
    setErreur("");
    setEnvoi(true);
    try {
      const corps = new FormData();
      corps.set("document_id", documentId);
      corps.set("titre", titre);
      corps.set("type", type);
      corps.set("categorie", categorie);
      corps.set("systeme", systeme);
      corps.set("version", version);
      corps.set("fichier", fichier);
      await api<DocumentCorpus>("/api/documents", { method: "POST", body: corps });
      setDocumentId("");
      setTitre("");
      setFichier(null);
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "L'import a échoué.");
    } finally {
      setEnvoi(false);
    }
  }

  async function publier(document: DocumentCorpus) {
    setErreur("");
    setActionId(document.id);
    try {
      await api<DocumentCorpus>(`/api/documents/${document.id}`, {
        method: "PATCH",
        body: JSON.stringify({ statut: "actif" }),
      });
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "La publication a échoué.");
    } finally {
      setActionId(null);
    }
  }

  async function reindexer(document: DocumentCorpus) {
    setErreur("");
    setActionId(document.id);
    try {
      await api<DocumentCorpus>(`/api/documents/${document.id}/reindexer`, { method: "POST" });
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "La réindexation a échoué.");
    } finally {
      setActionId(null);
    }
  }

  async function confirmerObsolete() {
    if (!obsolete) return;
    const document = obsolete;
    setObsolete(null);
    setErreur("");
    setActionId(document.id);
    try {
      await api<DocumentCorpus>(`/api/documents/${document.id}`, {
        method: "PATCH",
        body: JSON.stringify({ statut: "obsolete" }),
      });
      await charger();
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "Le passage en obsolète a échoué.");
    } finally {
      setActionId(null);
    }
  }

  if (chargement) {
    return <Chargement texte="Chargement des documents…" />;
  }

  return (
    <section className="flex flex-col gap-6">
      <EntetePage
        titre="Documents"
        description="Importez les procédures utilisées par l’assistant."
      />
      {erreur ? <MessageErreur message={erreur} /> : null}

      <Carte className="p-4">
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={importer}>
          <h2 className="text-base font-medium text-texte sm:col-span-2">Importer un document</h2>
          <Champ
            label="Identifiant"
            value={documentId}
            onChange={(event) => setDocumentId(event.target.value)}
            placeholder="DOC-VPN-03"
            required
          />
          <Champ label="Titre" value={titre} onChange={(event) => setTitre(event.target.value)} required />
          <Selecteur label="Type" value={type} onChange={(event) => setType(event.target.value as TypeDocument)}>
            {TYPES.map((valeur) => (
              <option key={valeur} value={valeur}>
                {libelle(valeur)}
              </option>
            ))}
          </Selecteur>
          <Selecteur label="Catégorie" value={categorie} onChange={(event) => setCategorie(event.target.value)}>
            {CATEGORIES.map((valeur) => (
              <option key={valeur} value={valeur}>
                {libelle(valeur)}
              </option>
            ))}
          </Selecteur>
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
          <Champ
            label="Version"
            value={version}
            onChange={(event) => setVersion(event.target.value)}
            required
          />
          <label
            className={`sm:col-span-2 flex cursor-pointer flex-col items-center gap-2 rounded-[16px] border border-dashed px-4 py-8 text-center ${
              survolDepot ? "border-accent bg-accent/10" : "border-bordure bg-surface-haute"
            }`}
            onDragOver={(event) => {
              event.preventDefault();
              setSurvolDepot(true);
            }}
            onDragLeave={() => setSurvolDepot(false)}
            onDrop={deposer}
          >
            <Upload size={20} strokeWidth={1.5} className="text-accent" />
            <span className="text-[15px] text-texte">
              {fichier ? fichier.name : "Déposez un fichier PDF, DOCX ou TXT, ou cliquez pour choisir"}
            </span>
            <span className="text-xs text-texte-sec">5 Mo maximum</span>
            <input
              className="sr-only"
              type="file"
              accept=".pdf,.docx,.txt"
              onChange={(event) => setFichier(event.target.files?.[0] ?? null)}
            />
          </label>
          <div className="sm:col-span-2">
            <Bouton type="submit" variante="principal" disabled={envoi}>
              {envoi ? "Import en cours…" : "Importer"}
            </Bouton>
          </div>
        </form>
      </Carte>

      {documents.length === 0 ? (
        <EtatVide icone={<FileText size={20} strokeWidth={1.5} />} texte="Aucun document." />
      ) : (
        <Tableau
          lignes={documents}
          colonnes={[
            { cle: "id", titre: "Identifiant", rendu: (ligne) => <span className="text-accent">{ligne.id}</span> },
            { cle: "titre", titre: "Titre", rendu: (ligne) => ligne.titre },
            { cle: "type", titre: "Type", rendu: (ligne) => libelle(ligne.type) },
            { cle: "systeme", titre: "Système", rendu: (ligne) => libelle(ligne.systeme) },
            { cle: "version", titre: "Version", rendu: (ligne) => ligne.version },
            {
              cle: "statut",
              titre: "Statut",
              rendu: (ligne) => <Badge texte={libelle(ligne.statut)} ton={tonStatut(ligne.statut)} />,
            },
            {
              cle: "actions",
              titre: "Actions",
              rendu: (ligne) =>
                admin ? (
                  <div className="flex flex-wrap gap-2">
                    {ligne.statut === "propose" ? (
                      <Bouton
                        variante="secondaire"
                        disabled={actionId === ligne.id}
                        onClick={() => publier(ligne)}
                      >
                        Publier
                      </Bouton>
                    ) : null}
                    {ligne.statut === "actif" ? (
                      <Bouton
                        variante="secondaire"
                        disabled={actionId === ligne.id}
                        onClick={() => reindexer(ligne)}
                      >
                        Réindexer
                      </Bouton>
                    ) : null}
                    {ligne.statut !== "obsolete" ? (
                      <Bouton
                        variante="discret"
                        disabled={actionId === ligne.id}
                        onClick={() => setObsolete(ligne)}
                      >
                        Obsolète
                      </Bouton>
                    ) : null}
                  </div>
                ) : (
                  "—"
                ),
            },
          ]}
        />
      )}

      {obsolete ? (
        <FenetreConfirmation
          titre="Passer le document en obsolète"
          resume={`Le document ${obsolete.id} ne sera plus proposé par l'assistant.`}
          onAccepter={confirmerObsolete}
          onRefuser={() => setObsolete(null)}
        />
      ) : null}
    </section>
  );
}
