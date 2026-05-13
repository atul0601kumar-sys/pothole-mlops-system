import { StatusPill } from "@/components/status-pill";

type Column<T> = {
  key: keyof T | string;
  label: string;
  render?: (item: T) => React.ReactNode;
};

export function DataTable<T extends Record<string, unknown>>({
  columns,
  rows
}: {
  columns: Column<T>[];
  rows: T[];
}) {
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full border-separate border-spacing-y-3">
        <thead>
          <tr className="text-left text-xs uppercase tracking-[0.22em] text-slate">
            {columns.map((column) => (
              <th key={String(column.key)} className="px-3 pb-2 font-medium">
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index} className="rounded-2xl bg-white/80 shadow-soft">
              {columns.map((column) => (
                <td key={String(column.key)} className="px-3 py-4 text-sm text-ink first:rounded-l-2xl last:rounded-r-2xl">
                  {column.render ? column.render(row) : String(row[column.key as keyof T] ?? "—")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
