import type { ReactNode } from "react";

function lienSur(url: string): string | null {
  const propre = url.trim();
  if (propre.startsWith("https://") || propre.startsWith("http://") || propre.startsWith("/")) {
    return propre;
  }
  return null;
}

function renduInline(texte: string, cle: string): ReactNode[] {
  const motif = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g;
  const morceaux = texte.split(motif);
  return morceaux.map((morceau, index) => {
    const id = `${cle}-${index}`;
    if (morceau.startsWith("**") && morceau.endsWith("**")) {
      return <strong key={id}>{morceau.slice(2, -2)}</strong>;
    }
    if (morceau.startsWith("*") && morceau.endsWith("*") && morceau.length > 2) {
      return <em key={id}>{morceau.slice(1, -1)}</em>;
    }
    if (morceau.startsWith("`") && morceau.endsWith("`")) {
      return (
        <code key={id} className="rounded bg-slate-100 px-1 text-[0.85em]">
          {morceau.slice(1, -1)}
        </code>
      );
    }
    const lien = morceau.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
    if (lien) {
      const href = lienSur(lien[2]);
      if (!href) {
        return <span key={id}>{lien[1]}</span>;
      }
      return (
        <a key={id} href={href} className="text-slate-800 underline" rel="noreferrer">
          {lien[1]}
        </a>
      );
    }
    return <span key={id}>{morceau}</span>;
  });
}

export default function MarkdownSur({ texte }: { texte: string }) {
  const lignes = texte.split(/\r?\n/);
  const blocs: ReactNode[] = [];
  let liste: string[] = [];

  function viderListe() {
    if (liste.length === 0) {
      return;
    }
    const items = liste;
    liste = [];
    blocs.push(
      <ul key={`ul-${blocs.length}`} className="my-2 list-disc pl-5">
        {items.map((item, index) => (
          <li key={index}>{renduInline(item, `li-${blocs.length}-${index}`)}</li>
        ))}
      </ul>,
    );
  }

  for (const ligne of lignes) {
    const item = ligne.match(/^\s*[-*]\s+(.*)$/);
    if (item) {
      liste.push(item[1]);
      continue;
    }
    viderListe();
    if (!ligne.trim()) {
      continue;
    }
    blocs.push(
      <p key={`p-${blocs.length}`} className="my-1 whitespace-pre-wrap">
        {renduInline(ligne, `p-${blocs.length}`)}
      </p>,
    );
  }
  viderListe();

  return <div className="text-sm text-slate-800">{blocs}</div>;
}
