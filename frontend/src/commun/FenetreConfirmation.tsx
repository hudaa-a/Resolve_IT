type Props = {
  titre: string;
  resume: string;
  onAccepter: () => void;
  onRefuser: () => void;
};

export default function FenetreConfirmation({ titre, resume, onAccepter, onRefuser }: Props) {
  return (
    <div className="fixed inset-0 z-10 flex items-end justify-center bg-slate-900/40 p-4 sm:items-center">
      <div className="w-full max-w-md rounded border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="text-base font-semibold text-slate-900">{titre}</h2>
        <p className="mt-2 text-sm text-slate-700">{resume}</p>
        <div className="mt-4 flex flex-col gap-2 sm:flex-row sm:justify-end">
          <button
            type="button"
            className="rounded border border-slate-300 px-3 py-2 text-sm"
            onClick={onRefuser}
          >
            Refuser
          </button>
          <button
            type="button"
            className="rounded bg-slate-800 px-3 py-2 text-sm text-white"
            onClick={onAccepter}
          >
            Confirmer
          </button>
        </div>
      </div>
    </div>
  );
}
