import type { Insight } from "../types";

export default function Insights({ items }: { items: Insight[] }) {
  if (!items.length) {
    return <p className="muted">No insights could be derived from the detected columns.</p>;
  }
  return (
    <div className="insight-grid">
      {items.map((i) => (
        <article className="card insight" key={i.title}>
          <h3>{i.title}</h3>
          <p>{i.explanation}</p>
          <p><strong>Metric:</strong> {i.metric}</p>
          <p><strong>Business implication:</strong> {i.implication}</p>
          <p><strong>Recommendation:</strong> {i.recommendation}</p>
        </article>
      ))}
    </div>
  );
}
