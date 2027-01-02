import type { ButtonHTMLAttributes, ReactNode } from "react";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: "principal" | "secondaire" | "discret" | "danger";
  children: ReactNode;
};

export default function Bouton({
  variante = "principal",
  className = "",
  children,
  type = "button",
  ...reste
}: Props) {
  return (
    <button type={type} className={`bouton bouton-${variante} ${className}`.trim()} {...reste}>
      {children}
    </button>
  );
}
