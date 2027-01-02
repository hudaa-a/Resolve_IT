import { initiales } from "./libelles";

type Props = {
  nom: string;
  taille?: "sm" | "md";
};

export default function Avatar({ nom, taille = "md" }: Props) {
  const classe = taille === "sm" ? "h-7 w-7 text-xs" : "h-9 w-9 text-sm";
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-full bg-surface-haute font-medium text-accent ${classe}`}
      aria-hidden="true"
    >
      {initiales(nom)}
    </span>
  );
}
