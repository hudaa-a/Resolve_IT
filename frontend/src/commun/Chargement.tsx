export default function Chargement({ texte = "Chargement…" }: { texte?: string }) {
  return <p className="text-sm text-slate-600">{texte}</p>;
}
