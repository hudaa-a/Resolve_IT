import { useEffect, useState, type FormEvent } from "react";
import { api, ErreurRequete } from "../../commun/api";
import Badge from "../../commun/Badge";
import Chargement from "../../commun/Chargement";
import FenetreConfirmation from "../../commun/FenetreConfirmation";
import MessageErreur from "../../commun/MessageErreur";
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
    <section className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">Documents</h1>
      {erreur ? <MessageErreur message={erreur} /> : null}

      <form className="grid gap-3 rounded border border-slate-200 p-3 sm:grid-cols-2" onSubmit={importer}>
        <h2 className="text-base font-semibold sm:col-span-2">Importer un document</h2>
        <label className="block text-sm text-slate-700">
          Identifiant
          <input
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={documentId}
            onChange={(event) => setDocumentId(event.target.value)}
            placeholder="DOC-VPN-03"
            required
          />
        </label>
        <label className="block text-sm text-slate-700">
          Titre
          <input
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={titre}
            onChange={(event) => setTitre(event.target.value)}
            required
          />
        </label>
        <label className="block text-sm text-slate-700">
          Type
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={type}
            onChange={(event) => setType(event.target.value as TypeDocument)}
          >
            {TYPES.map((valeur) => (
              <option key={valeur} value={valeur}>
                {valeur}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm text-slate-700">
          Catégorie
          <select
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={categorie}
            onChange={(event) => setCategorie(event.target.value)}
          >
            {CATEGORIES.map((valeur) => (
              <option key={valeur} value={valeur}>
                {valeur}
              </option>
            ))}
          </select>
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
          Version
          <input
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={version}
            onChange={(event) => setVersion(event.target.value)}
            required
          />
        </label>
        <label className="block text-sm text-slate-700 sm:col-span-2">
          Fichier (PDF, DOCX ou TXT, 5 Mo maximum)
          <input
            className="mt-1 w-full text-sm"
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={(event) => setFichier(event.target.files?.[0] ?? null)}
            required
          />
        </label>
        <div className="sm:col-span-2">
          <button
            type="submit"
            className="rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-60"
            disabled={envoi}
          >
            {envoi ? "Import en cours…" : "Importer"}
          </button>
        </div>
      </form>

      <Tableau
        vide="Aucun document."
        lignes={documents}
        colonnes={[
          { cle: "id", titre: "Identifiant", rendu: (ligne) => ligne.id },
          { cle: "titre", titre: "Titre", rendu: (ligne) => ligne.titre },
          { cle: "type", titre: "Type", rendu: (ligne) => ligne.type },
          { cle: "systeme", titre: "Système", rendu: (ligne) => ligne.systeme },
          { cle: "version", titre: "Version", rendu: (ligne) => ligne.version },
          {
            cle: "statut",
            titre: "Statut",
            rendu: (ligne) => <Badge texte={ligne.statut} ton={tonStatut(ligne.statut)} />,
          },
          {
            cle: "actions",
            titre: "Actions",
            rendu: (ligne) =>
              admin ? (
                <div className="flex flex-wrap gap-2">
                  {ligne.statut === "propose" ? (
                    <button
                      type="button"
                      className="rounded border border-slate-300 px-2 py-1 text-xs"
                      disabled={actionId === ligne.id}
                      onClick={() => publier(ligne)}
                    >
                      Publier
                    </button>
                  ) : null}
                  {ligne.statut === "actif" ? (
                    <button
                      type="button"
                      className="rounded border border-slate-300 px-2 py-1 text-xs"
                      disabled={actionId === ligne.id}
                      onClick={() => reindexer(ligne)}
                    >
                      Réindexer
                    </button>
                  ) : null}
                  {ligne.statut !== "obsolete" ? (
                    <button
                      type="button"
                      className="rounded border border-slate-300 px-2 py-1 text-xs"
                      disabled={actionId === ligne.id}
                      onClick={() => setObsolete(ligne)}
                    >
                      Obsolète
                    </button>
                  ) : null}
                </div>
              ) : (
                "—"
              ),
          },
        ]}
      />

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
