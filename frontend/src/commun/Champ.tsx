import type { InputHTMLAttributes, ReactNode, TextareaHTMLAttributes } from "react";

type Commun = {
  label: string;
  className?: string;
  icone?: ReactNode;
  suffixe?: ReactNode;
  erreur?: string;
};

type PropsInput = Commun &
  InputHTMLAttributes<HTMLInputElement> & {
    multiligne?: false;
  };

type PropsZone = Commun &
  TextareaHTMLAttributes<HTMLTextAreaElement> & {
    multiligne: true;
  };

export default function Champ(props: PropsInput | PropsZone) {
  const icone = props.icone;
  const suffixe = props.suffixe;
  const erreur = props.erreur;
  let controle: ReactNode;
  if (props.multiligne) {
    const { label: _label, className = "", multiligne: _m, icone: _i, suffixe: _s, erreur: _e, ...reste } =
      props;
    controle = <textarea className={`champ ${className}`.trim()} {...reste} />;
  } else {
    const { label: _label, className = "", multiligne: _m, icone: _i, suffixe: _s, erreur: _e, ...reste } =
      props;
    controle = (
      <input
        className={`champ ${icone ? "champ-avec-icone" : ""} ${suffixe ? "pr-10" : ""} ${className}`.trim()}
        {...reste}
      />
    );
  }
  return (
    <label className="block text-[15px] text-texte-sec">
      {props.label}
      <span className="relative mt-1 block">
        {icone ? (
          <span className="pointer-events-none absolute top-1/2 left-3 -translate-y-1/2 text-texte-sec">
            {icone}
          </span>
        ) : null}
        {controle}
        {suffixe ? <span className="absolute top-1/2 right-1 -translate-y-1/2">{suffixe}</span> : null}
      </span>
      {erreur ? <span className="mt-1 block text-sm text-danger">{erreur}</span> : null}
    </label>
  );
}
