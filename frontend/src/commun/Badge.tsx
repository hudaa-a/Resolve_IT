type Props = {
  texte: string;
  ton?: "neutre" | "ok" | "alerte" | "danger" | "info";
};

const tons: Record<NonNullable<Props["ton"]>, string> = {
  neutre: "border-bordure bg-surface-haute text-texte",
  ok: "border-succes/40 bg-succes/10 text-succes",
  alerte: "border-attention/40 bg-attention/10 text-attention",
  danger: "border-danger/40 bg-danger-fond text-danger",
  info: "border-bleu/40 bg-bleu/10 text-bleu",
};

export default function Badge({ texte, ton = "neutre" }: Props) {
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium ${tons[ton]}`}>
      {texte}
    </span>
  );
}
