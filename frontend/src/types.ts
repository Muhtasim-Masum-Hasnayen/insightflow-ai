export interface Dataset {
  id: string;
  filename: string;
  rows: number;
  columns: number;
  size_bytes: number;
  created_at: number;
  has_clean: boolean;
}

export interface Point {
  name: string;
  value: number;
}

export interface Kpi {
  label: string;
  value: number;
  format: "currency" | "number" | "percent";
}

export interface Dashboard {
  empty: boolean;
  kpis: Kpi[];
  trend: Point[];
  by_category: Point[];
  profit_by_region: Point[];
  top_products: Point[];
  customers: Point[];
  options: { category: string[]; region: string[] };
  roles: Record<string, string>;
}

export interface ColumnStat {
  name: string;
  dtype: string;
  missing: number;
  unique: number;
  inconsistent_text: number;
  outliers: number;
  mean?: number;
  median?: number;
  min?: number | string | null;
  max?: number | string | null;
}

export interface Profile {
  total_rows: number;
  total_columns: number;
  missing_values: number;
  duplicate_rows: number;
  empty_columns: string[];
  date_issues: string[];
  quality_score: number;
  columns: ColumnStat[];
}

export interface CleanResult {
  actions: string[];
  rows_before: number;
  rows_after: number;
  profile_after: Profile;
}

export interface Insight {
  title: string;
  explanation: string;
  metric: string;
  implication: string;
  recommendation: string;
}

export interface Answer {
  supported: boolean;
  answer: string;
  calculation: Record<string, unknown> | null;
  chart: { type: "bar" | "line"; label: string; data: Point[] } | null;
  interpretation: string | null;
  source_note: string;
}
