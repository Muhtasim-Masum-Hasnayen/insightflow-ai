import type { Kpi } from "../types";

export default function KpiCards({ kpis }: { kpis: Kpi[] }) {
  if (!kpis.length) {
    return <p className="muted">No KPIs can be calculated from this dataset's columns.</p>;
  }
  return (
    <div className="kpi-grid">
      {kpis.map((k) => (
        <div className="card kpi" key={k.label}>
          <span className="muted">{k.label}</span>
          <strong>
            {k.value.toLocaleString(undefined, { maximumFractionDigits: 2 })}
            {k.format === "percent" ? "%" : ""}
          </strong>
        </div>
      ))}
    </div>
  );
}
