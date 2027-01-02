export default function MessageErreur({ message }: { message: string }) {
  return (
    <p className="rounded-[10px] border border-danger/30 bg-danger-fond px-3 py-2 text-[15px] text-danger" role="alert">
      {message}
    </p>
  );
}
