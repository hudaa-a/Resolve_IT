import Bouton from "./Bouton";
import Carte from "./Carte";

type Props = {
  titre: string;
  resume: string;
  onAccepter: () => void;
  onRefuser: () => void;
};

export default function FenetreConfirmation({ titre, resume, onAccepter, onRefuser }: Props) {
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-fond/70 p-4 sm:items-center">
      <Carte className="w-full max-w-md p-5">
        <h2 className="text-base font-medium text-texte">{titre}</h2>
        <p className="mt-2 text-[15px] text-texte-sec">{resume}</p>
        <div className="mt-4 flex flex-col gap-2 sm:flex-row sm:justify-end">
          <Bouton variante="secondaire" onClick={onRefuser}>
            Annuler
          </Bouton>
          <Bouton variante="principal" onClick={onAccepter}>
            Confirmer
          </Bouton>
        </div>
      </Carte>
    </div>
  );
}
