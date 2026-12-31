import { useState, type FormEvent } from "react";
import { api, ErreurRequete } from "./api";
import MessageErreur from "./MessageErreur";
import type { ReponseConnexion } from "./types";

type Props = {
  onConnecte: (reponse: ReponseConnexion) => void;
};

export default function PageConnexion({ onConnecte }: Props) {
  const [identifiant, setIdentifiant] = useState("");
  const [motDePasse, setMotDePasse] = useState("");
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);

  async function soumettre(event: FormEvent) {
    event.preventDefault();
    setErreur("");
    setEnvoi(true);
    try {
      const reponse = await api<ReponseConnexion>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ identifiant, mot_de_passe: motDePasse }),
      });
      onConnecte(reponse);
    } catch (err) {
      setErreur(err instanceof ErreurRequete ? err.message : "Connexion impossible.");
    } finally {
      setEnvoi(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <form
        className="w-full max-w-sm rounded border border-slate-200 bg-white p-5"
        onSubmit={soumettre}
      >
        <h1 className="text-xl font-semibold">ResolvIT</h1>
        <p className="mt-1 text-sm text-slate-600">Connectez-vous pour accéder au support.</p>

        <label className="mt-4 block text-sm text-slate-700">
          Identifiant
          <input
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            value={identifiant}
            onChange={(event) => setIdentifiant(event.target.value)}
            autoComplete="username"
            required
          />
        </label>

        <label className="mt-3 block text-sm text-slate-700">
          Mot de passe
          <input
            className="mt-1 w-full rounded border border-slate-300 px-3 py-2 text-sm"
            type="password"
            value={motDePasse}
            onChange={(event) => setMotDePasse(event.target.value)}
            autoComplete="current-password"
            required
          />
        </label>

        {erreur ? (
          <div className="mt-3">
            <MessageErreur message={erreur} />
          </div>
        ) : null}

        <button
          type="submit"
          className="mt-4 w-full rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-60"
          disabled={envoi}
        >
          {envoi ? "Connexion…" : "Se connecter"}
        </button>
      </form>
    </div>
  );
}
