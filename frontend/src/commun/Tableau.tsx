import type { ReactNode } from "react";
import EtatVide from "./EtatVide";
import { Inbox } from "lucide-react";

type Colonne<T> = {
  cle: string;
  titre: string;
  rendu: (ligne: T) => ReactNode;
};

type Props<T> = {
  colonnes: Colonne<T>[];
  lignes: T[];
  vide?: string;
  onLigne?: (ligne: T) => void;
};

export default function Tableau<T>({
  colonnes,
  lignes,
  vide = "Aucun élément.",
  onLigne,
}: Props<T>) {
  if (lignes.length === 0) {
    return <EtatVide icone={<Inbox size={20} strokeWidth={1.5} />} texte={vide} />;
  }

  return (
    <div className="carte overflow-x-auto">
      <table className="tableau min-w-full text-left text-[15px] text-texte">
        <thead className="text-texte-sec">
          <tr>
            {colonnes.map((colonne) => (
              <th key={colonne.cle} className="px-4 py-3.5 font-medium">
                {colonne.titre}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {lignes.map((ligne, index) => (
            <tr
              key={index}
              className={`border-t border-bordure ${onLigne ? "cursor-pointer hover:bg-surface-haute" : "hover:bg-surface-haute"}`}
              onClick={onLigne ? () => onLigne(ligne) : undefined}
            >
              {colonnes.map((colonne) => (
                <td key={colonne.cle} className="px-4 py-3.5 align-middle">
                  {colonne.rendu(ligne)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
