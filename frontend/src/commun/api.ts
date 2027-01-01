import type { ErreurApi } from "./types";

const BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export class ErreurRequete extends Error {
  code: string;
  details: Record<string, unknown>;

  constructor(erreur: ErreurApi) {
    super(erreur.message);
    this.code = erreur.code;
    this.details = erreur.details ?? {};
  }
}

export async function api<T>(chemin: string, options: RequestInit = {}): Promise<T> {
  const jeton = sessionStorage.getItem("jeton");
  const headers = new Headers(options.headers);
  if (
    !headers.has("Content-Type") &&
    options.body &&
    !(options.body instanceof FormData)
  ) {
    headers.set("Content-Type", "application/json");
  }
  if (jeton) {
    headers.set("Authorization", `Bearer ${jeton}`);
  }

  const reponse = await fetch(`${BASE}${chemin}`, { ...options, headers });
  const texte = await reponse.text();
  const data = texte ? JSON.parse(texte) : null;

  if (!reponse.ok) {
    const erreur = (data ?? {
      code: "DONNEES_INVALIDES",
      message: "La requête a échoué.",
      details: {},
    }) as ErreurApi;
    throw new ErreurRequete(erreur);
  }

  return data as T;
}
