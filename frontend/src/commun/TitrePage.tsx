type Props = {
  children: string;
};

export default function TitrePage({ children }: Props) {
  return <h1 className="titre-page">{children}</h1>;
}
