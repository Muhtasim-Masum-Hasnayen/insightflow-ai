import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import type { Filters } from "./api";
import type { Dashboard, Dataset, Insight, Profile } from "./types";
import UploadPanel from "./components/UploadPanel";
import KpiCards from "./components/KpiCards";
import ChartsGrid from "./components/Charts";
import DataQuality from "./components/DataQuality";
import Assistant from "./components/Assistant";
import Insights from "./components/Insights";

type Tab = "dashboard" | "data" | "assistant" | "insights";
const TABS: { id: Tab; label: string }[] = [
  { id: "dashboard", label: "Dashboard" },
  { id: "data", label: "Data Quality" },
  { id: "assistant", label: "AI Assistant" },
  { id: "insights", label: "Insights" },
];
const EMPTY_FILTERS: Filters = { category: "", region: "", start: "", end: "" };
const msg = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong.");

export default function App() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("dashboard");
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const [dash, setDash] = useState<Dashboard | null>(null);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [theme, setTheme] = useState<"light" | "dark">("light");

  const refreshList = useCallback(async () => {
    setDatasets(await api.listDatasets());
  }, []);

  useEffect(() => {
    refreshList().catch((e) => setError(msg(e)));
  }, [refreshList]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    if (!activeId) return;
    Promise.all([api.profile(activeId), api.insights(activeId)])
      .then(([p, i]) => {
        setProfile(p);
        setInsights(i.insights);
      })
      .catch((e) => setError(msg(e)));
  }, [activeId, refreshKey]);

  useEffect(() => {
    if (!activeId) return;
    api.dashboard(activeId, filters).then(setDash).catch((e) => setError(msg(e)));
  }, [activeId, filters, refreshKey]);

  function handleUploaded(ds: Dataset) {
    refreshList().catch((e) => setError(msg(e)));
    setActiveId(ds.id);
    setFilters(EMPTY_FILTERS);
    setTab("dashboard");
  }

  function handleCleaned() {
    refreshList().catch((e) => setError(msg(e)));
    setRefreshKey((k) => k + 1);
  }

  async function handleDelete() {
    if (!activeId || !window.confirm("Delete this dataset and its cleaned copy?")) return;
    try {
      await api.remove(activeId);
      setActiveId(null);
      setDash(null);
      setProfile(null);
      await refreshList();
    } catch (e) {
      setError(msg(e));
    }
  }

  function setFilter(key: keyof Filters, value: string) {
    setFilters((f) => ({ ...f, [key]: value }));
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          InsightFlow AI <span className="muted small">Turn raw data into intelligent decisions</span>
        </div>
        <div className="top-actions">
          <select
            value={activeId ?? ""}
            onChange={(e) => {
              setActiveId(e.target.value || null);
              setFilters(EMPTY_FILTERS);
            }}
          >
            <option value="">Select a dataset</option>
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>{d.filename} ({d.rows} rows)</option>
            ))}
          </select>
          <button className="ghost" onClick={() => setTheme((t) => (t === "light" ? "dark" : "light"))}>
            {theme === "light" ? "Dark" : "Light"} theme
          </button>
          {activeId && <button className="ghost danger" onClick={() => void handleDelete()}>Delete</button>}
        </div>
      </header>

      {error && <div className="banner error" onClick={() => setError(null)}>{error} (click to dismiss)</div>}

      {!activeId ? (
        <main className="empty">
          <h1>Upload a dataset to start</h1>
          <p className="muted">
            Try the synthetic demo files in backend/sample_data: sales_demo.csv (clean) or messy_demo.csv
            (with missing values and duplicates). Both are generated demo data, not real company data.
          </p>
          <UploadPanel onUploaded={handleUploaded} />
        </main>
      ) : (
        <div className="layout">
          <nav className="tabs">
            {TABS.map((t) => (
              <button key={t.id} className={tab === t.id ? "tab active" : "tab"} onClick={() => setTab(t.id)}>
                {t.label}
              </button>
            ))}
          </nav>
          <main>
            {tab === "dashboard" && (
              <>
                <div className="filters">
                  <select value={filters.category} onChange={(e) => setFilter("category", e.target.value)}>
                    <option value="">All categories</option>
                    {dash?.options.category.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                  <select value={filters.region} onChange={(e) => setFilter("region", e.target.value)}>
                    <option value="">All regions</option>
                    {dash?.options.region.map((r) => <option key={r} value={r}>{r}</option>)}
                  </select>
                  <input type="date" value={filters.start} onChange={(e) => setFilter("start", e.target.value)} aria-label="Start date" />
                  <input type="date" value={filters.end} onChange={(e) => setFilter("end", e.target.value)} aria-label="End date" />
                </div>
                {!dash ? (
                  <p className="muted">Loading dashboard…</p>
                ) : dash.empty ? (
                  <p className="muted">No rows match these filters. Try widening the selection.</p>
                ) : (
                  <>
                    <KpiCards kpis={dash.kpis} />
                    <ChartsGrid dash={dash} />
                  </>
                )}
              </>
            )}
            {tab === "data" && (
              <>
                <UploadPanel compact onUploaded={handleUploaded} />
                <DataQuality datasetId={activeId} profile={profile} onCleaned={handleCleaned} />
              </>
            )}
            {tab === "assistant" && <Assistant datasetId={activeId} />}
            {tab === "insights" && <Insights items={insights} />}
          </main>
        </div>
      )}
    </div>
  );
}
