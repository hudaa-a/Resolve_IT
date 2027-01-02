import type { ReactNode } from "react";

type Props = {
  titre: string;
  description?: string;
  action?: ReactNode;
};

export default function EntetePage({ titre, description, action }: Props) {
  return (
    <div className="bandeau-lumiere bandeau-court px-5 py-6 sm:px-8 sm:py-7">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <h1 className="titre-page">{titre}</h1>
          {description ? <p className="mt-3 max-w-2xl text-[15px] text-texte-sec">{description}</p> : null}
        </div>
        {action ? <div className="shrink-0">{action}</div> : null}
      </div>
    </div>
  );
}
