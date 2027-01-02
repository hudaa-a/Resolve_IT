import Squelette from "./Squelette";

export default function Chargement({ texte = "Chargement…" }: { texte?: string }) {
  return (
    <div className="flex flex-col gap-3">
      <p className="text-[15px] text-texte-sec">{texte}</p>
      <Squelette />
    </div>
  );
}
