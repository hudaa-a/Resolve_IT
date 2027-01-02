type Props = {
  intensite?: "fort" | "discret";
};

export default function Halo({ intensite = "discret" }: Props) {
  return (
    <div className={`halo halo-${intensite}`} aria-hidden="true">
      <div className="halo-couche halo-bleu" />
      <div className="halo-couche halo-turquoise" />
      <div className="halo-couche halo-vert" />
      <div className="halo-couche halo-bas" />
    </div>
  );
}
