import type { ReactNode } from "react";

type Colonne<T> = {
  cle: string;
  titre: string;
  rendu: (ligne: T) => ReactNode;
};

type Props<T> = {
  colonnes: Colonne<T>[];
  lignes: T[];
  vide?: string;
};

export default function Tableau<T>({ colonnes, lignes, vide = "Aucun élément." }: Props<T>) {
  if (lignes.length === 0) {
    return <p className="text-sm text-slate-600">{vide}</p>;
  }

  return (
    <div className="overflow-x-auto rounded border border-slate-200 bg-white">
      <table className="min-w-full text-left text-sm">
        <thead className="bg-slate-50 text-slate-600">
          <tr>
            {colonnes.map((colonne) => (
              <th key={colonne.cle} className="px-3 py-2 font-medium">
                {colonne.titre}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {lignes.map((ligne, index) => (
            <tr key={index} className="border-t border-slate-100">
              {colonnes.map((colonne) => (
                <td key={colonne.cle} className="px-3 py-2 align-top">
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
