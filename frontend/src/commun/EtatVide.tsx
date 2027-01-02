import type { ReactNode } from "react";

type Props = {
  icone: ReactNode;
  texte: string;
  action?: ReactNode;
};

export default function EtatVide({ icone, texte, action }: Props) {
  return (
    <div className="carte flex flex-col items-center gap-3 px-6 py-10 text-center">
      <span className="text-texte-sec">{icone}</span>
      <p className="text-[15px] text-texte-sec">{texte}</p>
      {action}
    </div>
  );
}
