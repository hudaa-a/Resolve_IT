import { useState, type FormEvent } from "react";
import { Eye, EyeOff, Lock, User } from "lucide-react";
import { api, ErreurRequete } from "./api";
import ArcLumineux from "./ArcLumineux";
import Bouton from "./Bouton";
import BoutonIcone from "./BoutonIcone";
import Champ from "./Champ";
import MessageErreur from "./MessageErreur";
import type { ReponseConnexion } from "./types";

type Props = {
  onConnecte: (reponse: ReponseConnexion) => void;
};

export default function PageConnexion({ onConnecte }: Props) {
  const [identifiant, setIdentifiant] = useState("");
  const [motDePasse, setMotDePasse] = useState("");
  const [visible, setVisible] = useState(false);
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
    <div className="page-connexion grid lg:grid-cols-2">
      <section className="page-connexion-visuel relative flex min-h-[46vh] items-center justify-center px-6 py-10 lg:min-h-0">
        <ArcLumineux variante="connexion" className="arc-connexion" />
        <div className="relative z-10 max-w-[200px] text-center sm:max-w-[240px] lg:max-w-[280px]">
          <p className="text-[11px] tracking-[0.28em] text-accent uppercase">Support informatique</p>
          <h1 className="titre-connexion mt-3">ResolvIT</h1>
          <p className="mt-3 text-[14px] text-texte-sec lg:text-[15px]">Décrivez la panne, l’assistant vous guide.</p>
        </div>
      </section>

      <section className="page-connexion-formulaire relative flex items-center justify-center px-6 py-10 lg:min-h-0">
        <div className="lueur-connexion hidden lg:block" />
        <form className="relative z-10 flex w-full max-w-[400px] flex-col gap-4" onSubmit={soumettre}>
          <div>
            <h2 className="titre-formulaire">Connexion</h2>
            <p className="mt-2 text-[15px] text-texte-sec">Connectez-vous pour accéder au support.</p>
          </div>
          <Champ
            label="Identifiant"
            icone={<User size={18} strokeWidth={1.5} />}
            value={identifiant}
            onChange={(event) => setIdentifiant(event.target.value)}
            autoComplete="username"
            required
          />
          <Champ
            label="Mot de passe"
            icone={<Lock size={18} strokeWidth={1.5} />}
            type={visible ? "text" : "password"}
            value={motDePasse}
            onChange={(event) => setMotDePasse(event.target.value)}
            autoComplete="current-password"
            required
            suffixe={
              <BoutonIcone
                label={visible ? "Masquer le mot de passe" : "Afficher le mot de passe"}
                onClick={() => setVisible((valeur) => !valeur)}
              >
                {visible ? <EyeOff size={18} strokeWidth={1.5} /> : <Eye size={18} strokeWidth={1.5} />}
              </BoutonIcone>
            }
          />
          {erreur ? <MessageErreur message={erreur} /> : null}
          <Bouton type="submit" variante="principal" className="bouton-pilule w-full" disabled={envoi}>
            {envoi ? "Connexion…" : "Se connecter"}
          </Bouton>
        </form>
      </section>
    </div>
  );
}
