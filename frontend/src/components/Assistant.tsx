import { useState } from "react";
import type { FormEvent } from "react";
import { api } from "../api";
import type { Answer } from "../types";
import { BarChartView, LineChartView } from "./Charts";

const SUGGESTED = [
  "What are the top 5 selling products?",
  "Which region generates the highest revenue?",
  "What is the average order value?",
  "Show monthly revenue trends.",
  "Which category has the highest profit?",
  "Are there any unusual patterns in the data?",
  "Summarize the overall business performance.",
  "Give me three recommendations based on this dataset.",
];

interface Turn {
  question: string;
  answer?: Answer;
  error?: string;
}

export default function Assistant({ datasetId }: { datasetId: string }) {
  const [input, setInput] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);

  async function ask(question: string) {
    const q = question.trim();
    if (q.length < 3 || busy) return;
    setBusy(true);
    setInput("");
    setTurns((t) => [...t, { question: q }]);
    try {
      const answer = await api.ask(datasetId, q);
      setTurns((t) => [...t.slice(0, -1), { question: q, answer }]);
    } catch (e) {
      const error = e instanceof Error ? e.message : "Request failed.";
      setTurns((t) => [...t.slice(0, -1), { question: q, error }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="stack">
      <div className="chips">
        {SUGGESTED.map((s) => (
          <button key={s} className="chip" onClick={() => void ask(s)} disabled={busy}>{s}</button>
        ))}
      </div>

      <div className="thread">
        {turns.map((t, i) => (
          <div key={i} className="turn">
            <div className="bubble user">{t.question}</div>
            {t.error && <p className="error">{t.error}</p>}
            {t.answer && (
              <div className="bubble bot">
                <p className="label">Calculated from your data</p>
                <p>{t.answer.answer}</p>
                {t.answer.chart && (
                  <div className="chart">
                    {t.answer.chart.type === "line" ? (
                      <LineChartView data={t.answer.chart.data} label={t.answer.chart.label} />
                    ) : (
                      <BarChartView data={t.answer.chart.data} label={t.answer.chart.label} vertical />
                    )}
                  </div>
                )}
                {t.answer.interpretation && (
                  <p className="interp"><strong>AI interpretation:</strong> {t.answer.interpretation}</p>
                )}
                <p className="muted small">{t.answer.source_note}</p>
              </div>
            )}
          </div>
        ))}
      </div>

      <form
        className="ask-form"
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          void ask(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about your data…"
          maxLength={500}
        />
        <button disabled={busy || input.trim().length < 3}>{busy ? "Thinking…" : "Ask"}</button>
      </form>
    </div>
  );
}
