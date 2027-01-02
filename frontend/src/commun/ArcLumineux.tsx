type Props = {
  className?: string;
  variante?: "connexion" | "assistant";
};

export default function ArcLumineux({ className = "", variante = "connexion" }: Props) {
  return (
    <div className={`arc-lumineux arc-${variante} ${className}`.trim()} aria-hidden="true">
      <div className="arc-lumineux-halo" />
      <div className="arc-lumineux-disque" />
    </div>
  );
}
