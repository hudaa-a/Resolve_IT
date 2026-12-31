type Props = {
  texte: string;
  ton?: "neutre" | "ok" | "alerte" | "danger";
};

const tons: Record<NonNullable<Props["ton"]>, string> = {
  neutre: "bg-slate-100 text-slate-700",
  ok: "bg-emerald-50 text-emerald-800",
  alerte: "bg-amber-50 text-amber-800",
  danger: "bg-red-50 text-red-800",
};

export default function Badge({ texte, ton = "neutre" }: Props) {
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${tons[ton]}`}>
      {texte}
    </span>
  );
}
