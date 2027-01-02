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
        <code key={id} className="rounded bg-surface-haute px-1 text-[0.9em] text-accent">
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
        <a key={id} href={href} className="text-accent underline" rel="noreferrer">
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
  let numerotee = false;

  function viderListe() {
    if (liste.length === 0) {
      return;
    }
    const items = liste;
    const ordonnee = numerotee;
    liste = [];
    numerotee = false;
    const Liste = ordonnee ? "ol" : "ul";
    blocs.push(
      <Liste
        key={`l-${blocs.length}`}
        className={`my-3 space-y-1 pl-5 ${ordonnee ? "list-decimal" : "list-disc"}`}
      >
        {items.map((item, index) => (
          <li key={index}>{renduInline(item, `li-${blocs.length}-${index}`)}</li>
        ))}
      </Liste>,
    );
  }

  for (const ligne of lignes) {
    const puce = ligne.match(/^\s*[-*]\s+(.*)$/);
    const numero = ligne.match(/^\s*\d+[.)]\s+(.*)$/);
    if (puce) {
      if (numerotee) {
        viderListe();
      }
      liste.push(puce[1]);
      continue;
    }
    if (numero) {
      if (liste.length > 0 && !numerotee) {
        viderListe();
      }
      numerotee = true;
      liste.push(numero[1]);
      continue;
    }
    viderListe();
    if (!ligne.trim()) {
      continue;
    }
    blocs.push(
      <p key={`p-${blocs.length}`} className="my-2 whitespace-pre-wrap">
        {renduInline(ligne, `p-${blocs.length}`)}
      </p>,
    );
  }
  viderListe();

  return <div className="text-[15px] leading-7 text-texte">{blocs}</div>;
}
