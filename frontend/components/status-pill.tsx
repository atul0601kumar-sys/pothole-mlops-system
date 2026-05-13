type StatusPillProps = {
  value: string;
};

const palette: Record<string, string> = {
  detected: "bg-amber-100 text-amber-800",
  verified: "bg-sky-100 text-sky-800",
  assigned: "bg-indigo-100 text-indigo-800",
  in_progress: "bg-orange-100 text-orange-800",
  repaired: "bg-emerald-100 text-emerald-800",
  rejected: "bg-rose-100 text-rose-800",
  success: "bg-emerald-100 text-emerald-800",
  failed: "bg-rose-100 text-rose-800",
  active: "bg-emerald-100 text-emerald-800"
};

export function StatusPill({ value }: StatusPillProps) {
  return (
    <span
      className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.16em] ${
        palette[value] ?? "bg-slate-200 text-slate-800"
      }`}
    >
      {value.replaceAll("_", " ")}
    </span>
  );
}
