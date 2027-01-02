type Props = {
  lignes?: number;
};

export default function Squelette({ lignes = 4 }: Props) {
  return (
    <div className="flex flex-col gap-3" aria-busy="true" aria-live="polite">
      {Array.from({ length: lignes }, (_, index) => (
        <div key={index} className="squelette h-10 w-full" />
      ))}
    </div>
  );
}
