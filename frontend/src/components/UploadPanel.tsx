import { useRef, useState } from "react";
import type { DragEvent } from "react";
import { api } from "../api";
import type { Dataset } from "../types";

const MAX_MB = 10;
const ALLOWED = [".csv", ".xlsx", ".xls"];

interface Props {
  onUploaded: (ds: Dataset) => void;
  compact?: boolean;
}

export default function UploadPanel({ onUploaded, compact = false }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleFile(file: File | undefined) {
    if (!file) return;
    const ext = file.name.slice(file.name.lastIndexOf(".")).toLowerCase();
    if (!ALLOWED.includes(ext)) {
      setError("Unsupported file type. Use .csv, .xlsx or .xls.");
      return;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(`File is larger than ${MAX_MB} MB.`);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      onUploaded(await api.upload(file));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed.");
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    void handleFile(e.dataTransfer.files[0]);
  }

  return (
    <div
      className={`dropzone${dragging ? " dragging" : ""}${compact ? " compact" : ""}`}
      role="button"
      tabIndex={0}
      onClick={() => inputRef.current?.click()}
      onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".csv,.xlsx,.xls"
        hidden
        onChange={(e) => void handleFile(e.target.files?.[0])}
      />
      <strong>{busy ? "Processing…" : "Drop a CSV or Excel file here"}</strong>
      <span className="muted">or click to choose · max {MAX_MB} MB · the original file is never modified</span>
      {error && <p className="error">{error}</p>}
    </div>
  );
}
