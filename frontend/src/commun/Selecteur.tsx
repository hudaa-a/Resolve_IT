import type { ReactNode, SelectHTMLAttributes } from "react";

type Props = SelectHTMLAttributes<HTMLSelectElement> & {
  label: string;
  children: ReactNode;
};

export default function Selecteur({ label, className = "", children, ...reste }: Props) {
  return (
    <label className="block text-[15px] text-texte-sec">
      {label}
      <select className={`selecteur mt-1 ${className}`.trim()} {...reste}>
        {children}
      </select>
    </label>
  );
}
