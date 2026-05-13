type MetricCardProps = {
  label: string;
  value: string | number;
  note?: string;
};

export function MetricCard({ label, value, note }: MetricCardProps) {
  return (
    <div className="mesh-card rounded-3xl border border-white/60 p-5 shadow-soft">
      <p className="text-xs uppercase tracking-[0.24em] text-slate">{label}</p>
      <p className="mt-4 text-3xl font-semibold text-ink">{value}</p>
      {note ? <p className="mt-2 text-sm text-slate">{note}</p> : null}
    </div>
  );
}
