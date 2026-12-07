import type { ReactNode } from "react";
import {
  Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { Dashboard, Point } from "../types";

export const PALETTE = ["#6366f1", "#06b6d4", "#8b5cf6", "#14b8a6", "#f59e0b", "#ef4444", "#64748b", "#22c55e", "#ec4899"];

function ChartCard({ title, empty, children }: { title: string; empty: boolean; children: ReactNode }) {
  return (
    <section className="card">
      <h3>{title}</h3>
      {empty ? <p className="muted">Not available for this dataset.</p> : children}
    </section>
  );
}

export function BarChartView({ data, label, vertical = false }: { data: Point[]; label: string; vertical?: boolean }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} layout={vertical ? "vertical" : "horizontal"} margin={{ left: 10, right: 16 }}>
        <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
        {vertical ? <XAxis type="number" /> : <XAxis dataKey="name" />}
        {vertical ? <YAxis type="category" dataKey="name" width={130} /> : <YAxis />}
        <Tooltip />
        <Bar dataKey="value" name={label} fill={PALETTE[0]} radius={4} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function LineChartView({ data, label }: { data: Point[]; label: string }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={data} margin={{ left: 10, right: 16 }}>
        <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
        <XAxis dataKey="name" />
        <YAxis />
        <Tooltip />
        <Line type="monotone" dataKey="value" name={label} stroke={PALETTE[1]} strokeWidth={2} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function PieView({ data }: { data: Point[] }) {
  return (
    <ResponsiveContainer width="100%" height={260}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={55} outerRadius={95}>
          {data.map((_, i) => (
            <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
          ))}
        </Pie>
        <Tooltip />
      </PieChart>
    </ResponsiveContainer>
  );
}

export default function ChartsGrid({ dash }: { dash: Dashboard }) {
  return (
    <div className="chart-grid">
      <ChartCard title="Revenue trend" empty={!dash.trend.length}>
        <LineChartView data={dash.trend} label="Revenue" />
      </ChartCard>
      <ChartCard title="Revenue by category" empty={!dash.by_category.length}>
        <BarChartView data={dash.by_category} label="Revenue" />
      </ChartCard>
      <ChartCard title="Profit by region" empty={!dash.profit_by_region.length}>
        <BarChartView data={dash.profit_by_region} label="Profit" />
      </ChartCard>
      <ChartCard title="Top products by revenue" empty={!dash.top_products.length}>
        <BarChartView data={dash.top_products} label="Revenue" vertical />
      </ChartCard>
      <ChartCard title="Customer distribution" empty={!dash.customers.length}>
        <PieView data={dash.customers} />
      </ChartCard>
    </div>
  );
}
