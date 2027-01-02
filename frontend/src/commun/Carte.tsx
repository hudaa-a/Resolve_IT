import type { ReactNode } from "react";

type Props = {
  children: ReactNode;
  className?: string;
  survol?: boolean;
  lueur?: boolean;
};

export default function Carte({ children, className = "", survol = false, lueur = false }: Props) {
  return (
    <div
      className={`${lueur ? "carte-lueur" : "carte"} ${survol ? "carte-survol" : ""} ${className}`.trim()}
    >
      {children}
    </div>
  );
}
