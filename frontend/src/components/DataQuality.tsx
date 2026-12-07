import { useState } from "react";
import { api } from "../api";
import type { CleanResult, Profile } from "../types";

interface Props {
  datasetId: string;
  profile: Profile | null;
  onCleaned: () => void;
}

function show(v: unknown): string {
  return v === undefined || v === null ? "—" : String(v);
}

export default function DataQuality({ datasetId, profile, onCleaned }: Props) {
  const [result, setResult] = useState<CleanResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!profile) return <p className="muted">Loading data profile…</p>;

  async function runCleaning() {
    setBusy(true);
    setError(null);
    try {
      setResult(await api.clean(datasetId));
      onCleaned();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Cleaning failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="stack">
      <div className="kpi-grid">
        <div className="card kpi"><span className="muted">Quality score</span><strong>{profile.quality_score}</strong></div>
        <div className="card kpi"><span className="muted">Rows × columns</span><strong>{profile.total_rows} × {profile.total_columns}</strong></div>
        <div className="card kpi"><span className="muted">Missing values</span><strong>{profile.missing_values}</strong></div>
        <div className="card kpi"><span className="muted">Duplicate rows</span><strong>{profile.duplicate_rows}</strong></div>
      </div>

      {(profile.date_issues.length > 0 || profile.empty_columns.length > 0) && (
        <div className="card warn">
          {profile.date_issues.length > 0 && <p>Date-like columns that could not be parsed: {profile.date_issues.join(", ")}</p>}
          {profile.empty_columns.length > 0 && <p>Empty columns: {profile.empty_columns.join(", ")}</p>}
        </div>
      )}

      <div className="card">
        <div className="row-between">
          <h3>Column statistics</h3>
          <button onClick={runCleaning} disabled={busy}>{busy ? "Cleaning…" : "Run safe cleaning"}</button>
        </div>
        {error && <p className="error">{error}</p>}
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Column</th><th>Type</th><th>Missing</th><th>Unique</th><th>Mean</th><th>Min</th><th>Max</th><th>Outliers</th><th>Text variants</th></tr>
            </thead>
            <tbody>
              {profile.columns.map((c) => (
                <tr key={c.name}>
                  <td>{c.name}</td><td>{c.dtype}</td><td>{c.missing}</td><td>{c.unique}</td>
                  <td>{show(c.mean)}</td><td>{show(c.min)}</td><td>{show(c.max)}</td>
                  <td>{c.outliers}</td><td>{c.inconsistent_text}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {result && (
        <div className="card">
          <h3>Cleaning summary</h3>
          <p className="muted">Rows: {result.rows_before} → {result.rows_after}. The original file is preserved.</p>
          <ul>{result.actions.map((a) => <li key={a}>{a}</li>)}</ul>
          {result.actions.length === 0 && <p>No changes were needed.</p>}
          <div className="row-gap">
            <a className="button-link" href={api.cleanedUrl(datasetId, "csv")}>Download cleaned CSV</a>
            <a className="button-link" href={api.cleanedUrl(datasetId, "xlsx")}>Download cleaned Excel</a>
          </div>
        </div>
      )}
    </div>
  );
}
