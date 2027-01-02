import type { ButtonHTMLAttributes, ReactNode } from "react";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  label: string;
  danger?: boolean;
  children: ReactNode;
};

export default function BoutonIcone({
  label,
  danger = false,
  className = "",
  children,
  type = "button",
  ...reste
}: Props) {
  return (
    <button
      type={type}
      title={label}
      aria-label={label}
      className={`bouton-icone ${danger ? "bouton-icone-danger" : ""} ${className}`.trim()}
      {...reste}
    >
      {children}
    </button>
  );
}
