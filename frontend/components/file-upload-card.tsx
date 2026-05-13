"use client";

import { useState } from "react";

type FileUploadCardProps = {
  title: string;
  description: string;
  accept: string;
  onSubmit: (file: File, payload: Record<string, string>) => Promise<void>;
  extraFields?: React.ReactNode;
};

export function FileUploadCard({ title, description, accept, onSubmit, extraFields }: FileUploadCardProps) {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  return (
    <div className="glass-panel rounded-[28px] p-6 shadow-panel">
      <h3 className="text-2xl font-semibold text-ink">{title}</h3>
      <p className="mt-2 text-sm text-slate">{description}</p>
      <label className="mt-6 flex cursor-pointer flex-col items-center justify-center rounded-[24px] border border-dashed border-slate/30 bg-white/70 px-6 py-10 text-center">
        <span className="text-sm font-medium text-ink">{file ? file.name : "Drop a file here or click to browse"}</span>
        <span className="mt-2 text-xs uppercase tracking-[0.2em] text-slate">Accepted: {accept}</span>
        <input
          type="file"
          accept={accept}
          className="hidden"
          onChange={(event) => {
            setError(null);
            setSuccess(null);
            setFile(event.target.files?.[0] ?? null);
          }}
        />
      </label>
      {extraFields}
      <button
        className="mt-6 rounded-2xl bg-ink px-5 py-3 text-sm font-semibold text-paper transition hover:bg-moss disabled:cursor-not-allowed disabled:opacity-50"
        disabled={!file || loading}
        onClick={async () => {
          if (!file) return;
          setLoading(true);
          setError(null);
          setSuccess(null);
          try {
            await onSubmit(file, {});
            setSuccess("Upload complete.");
          } catch (submitError) {
            setError(submitError instanceof Error ? submitError.message : "Upload failed.");
          } finally {
            setLoading(false);
          }
        }}
      >
        {loading ? "Processing..." : "Start Detection"}
      </button>
      {error ? <p className="mt-4 text-sm text-rose-600">{error}</p> : null}
      {success ? <p className="mt-4 text-sm text-emerald-700">{success}</p> : null}
    </div>
  );
}
