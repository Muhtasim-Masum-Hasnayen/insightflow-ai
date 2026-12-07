"""Deterministic business analytics. Every number shown to the user comes from pandas here."""
import pandas as pd

ROLE_KEYWORDS = {
    "revenue": ["revenue", "sales", "amount"],
    "profit": ["profit", "margin"],
    "cost": ["cost", "expense"],
    "quantity": ["quantity", "qty", "units"],
    "orders": ["order_id", "order_count", "orders"],
    "date": ["order_date", "date", "month"],
    "customer": ["customer", "client"],
    "product": ["product", "item", "sku"],
    "category": ["category", "segment"],
    "region": ["region", "country", "state", "city"],
}
NUMERIC_ROLES = {"revenue", "profit", "cost", "quantity"}


def _r(x) -> float:
    return round(float(x), 2)


def detect_roles(df: pd.DataFrame) -> dict[str, str]:
    """Map business roles to column names. Only roles that exist in the data are returned."""
    roles: dict[str, str] = {}
    used: set[str] = set()
    for role, words in ROLE_KEYWORDS.items():
        for col in df.columns:
            if col in used or not any(w in col for w in words):
                continue
            if role in NUMERIC_ROLES and not pd.api.types.is_numeric_dtype(df[col]):
                continue
            if role == "date" and not pd.api.types.is_datetime64_any_dtype(df[col]):
                continue
            roles[role] = col
            used.add(col)
            break
    if "date" not in roles:
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                roles["date"] = col
                break
    return roles


def profit_series(df: pd.DataFrame, roles: dict) -> pd.Series | None:
    if roles.get("profit"):
        return df[roles["profit"]]
    if roles.get("revenue") and roles.get("cost"):
        return df[roles["revenue"]] - df[roles["cost"]]
    return None


def points(series: pd.Series, n: int | None = None) -> list[dict]:
    s = series.sort_values(ascending=False)
    if n:
        s = s.head(n)
    return [{"name": str(k), "value": _r(v)} for k, v in s.items()]


def monthly(df: pd.DataFrame, roles: dict, values: pd.Series) -> pd.Series:
    d = roles.get("date")
    if not d:
        return pd.Series(dtype=float)
    tmp = pd.DataFrame({"d": df[d], "v": values}).dropna(subset=["d"])
    return tmp.groupby(tmp["d"].dt.to_period("M"))["v"].sum().sort_index()


def apply_filters(df, roles, category=None, region=None, start=None, end=None):
    out = df
    if category and roles.get("category"):
        out = out[out[roles["category"]].astype(str) == category]
    if region and roles.get("region"):
        out = out[out[roles["region"]].astype(str) == region]
    d = roles.get("date")
    if d:
        if start:
            out = out[out[d] >= pd.Timestamp(start)]
        if end:
            out = out[out[d] <= pd.Timestamp(end)]
    return out


def _kpi(label: str, value: float, fmt: str) -> dict:
    return {"label": label, "value": _r(value), "format": fmt}


def compute_kpis(df: pd.DataFrame, roles: dict) -> list[dict]:
    """KPIs are only returned when the needed columns exist."""
    kpis = []
    rev = roles.get("revenue")
    prof = profit_series(df, roles)
    if roles.get("orders"):
        orders = int(df[roles["orders"]].nunique())
    else:
        orders = len(df) if rev else 0  # assumption: each row is one order when no order id exists
    if rev:
        total = float(df[rev].sum())
        kpis.append(_kpi("Total Revenue", total, "currency"))
        if orders:
            kpis.append(_kpi("Average Order Value", total / orders, "currency"))
    if prof is not None:
        kpis.append(_kpi("Total Profit", float(prof.sum()), "currency"))
    if roles.get("orders"):
        kpis.append(_kpi("Total Orders", orders, "number"))
    if rev and roles.get("date"):
        m = monthly(df, roles, df[rev])
        if len(m) >= 2 and m.iloc[-2] != 0:
            growth = (m.iloc[-1] - m.iloc[-2]) / abs(m.iloc[-2]) * 100
            kpis.append(_kpi("Growth (last vs previous month)", growth, "percent"))
    return kpis


def options(full: pd.DataFrame, roles: dict) -> dict:
    def uniq(role):
        col = roles.get(role)
        return sorted(full[col].dropna().astype(str).unique().tolist()) if col else []
    return {"category": uniq("category"), "region": uniq("region")}


def dashboard(df: pd.DataFrame, roles: dict, full: pd.DataFrame) -> dict:
    rev, cat, reg = roles.get("revenue"), roles.get("category"), roles.get("region")
    prod, cust = roles.get("product"), roles.get("customer")
    prof = profit_series(df, roles)
    out = {
        "kpis": compute_kpis(df, roles),
        "trend": [],
        "by_category": [],
        "profit_by_region": [],
        "top_products": [],
        "customers": [],
        "options": options(full, roles),
    }
    if rev and roles.get("date"):
        out["trend"] = [{"name": str(k), "value": _r(v)} for k, v in monthly(df, roles, df[rev]).items()]
    if rev and cat:
        out["by_category"] = points(df.groupby(cat)[rev].sum())
    if prof is not None and reg:
        out["profit_by_region"] = points(prof.groupby(df[reg]).sum())
    if rev and prod:
        out["top_products"] = points(df.groupby(prod)[rev].sum(), 5)
    if rev and cust:
        s = df.groupby(cust)[rev].sum().sort_values(ascending=False)
        out["customers"] = points(s.head(8))
        rest = float(s.iloc[8:].sum())
        if rest > 0:
            out["customers"].append({"name": "Others", "value": _r(rest)})
    return out


def insights(df: pd.DataFrame, roles: dict, quality: dict) -> list[dict]:
    """Each insight is computed from data; nothing is invented when a column is missing."""
    items = []
    rev, cat, reg, cust = roles.get("revenue"), roles.get("category"), roles.get("region"), roles.get("customer")
    prof = profit_series(df, roles)

    if rev and cat:
        s = df.groupby(cat)[rev].sum().sort_values(ascending=False)
        if len(s) and s.sum() > 0:
            share = float(s.iloc[0] / s.sum() * 100)
            items.append({
                "title": f"'{s.index[0]}' is the top revenue category",
                "explanation": f"It generates {s.iloc[0]:,.2f} of revenue across {len(s)} categories.",
                "metric": f"{share:.1f}% of total revenue",
                "implication": "Revenue depends heavily on this category." if share >= 40
                else "Revenue is spread across several categories.",
                "recommendation": "Review stock and pricing for this category, and test bundles with smaller categories."
                if share >= 40 else "Keep the mix diversified and focus growth on the strongest-margin category.",
            })

    if prof is not None and reg:
        s = prof.groupby(df[reg]).sum().sort_values()
        if len(s) > 1:
            items.append({
                "title": f"'{s.index[0]}' has the lowest profit",
                "explanation": f"Its total profit is {s.iloc[0]:,.2f}, compared with {s.iloc[-1]:,.2f} for the best region.",
                "metric": f"{s.iloc[0]:,.2f} profit",
                "implication": "This region contributes the least profit of all regions in the data.",
                "recommendation": "Review pricing and cost structure in this region before expanding there.",
            })

    if rev and roles.get("date"):
        m = monthly(df, roles, df[rev])
        if len(m) >= 2 and m.iloc[0] != 0:
            change = float((m.iloc[-1] - m.iloc[0]) / abs(m.iloc[0]) * 100)
            items.append({
                "title": "Revenue trend across the period",
                "explanation": f"Monthly revenue moved from {m.iloc[0]:,.2f} to {m.iloc[-1]:,.2f}.",
                "metric": f"{change:+.1f}% first to last month",
                "implication": "Direction only. The last month may be incomplete.",
                "recommendation": "Compare full calendar months before drawing firm conclusions about growth.",
            })

    if rev and cust:
        s = df.groupby(cust)[rev].sum().sort_values(ascending=False)
        if len(s) and s.sum() > 0:
            share = float(s.iloc[0] / s.sum() * 100)
            items.append({
                "title": "Customer concentration",
                "explanation": f"The largest customer, {s.index[0]}, accounts for part of total revenue.",
                "metric": f"{share:.1f}% of total revenue",
                "implication": "High dependence on one customer is a business risk." if share >= 20
                else "No single customer dominates revenue.",
                "recommendation": "Strengthen relationships with top accounts and grow the mid-sized customer base."
                if share >= 20 else "Continue broadening the customer base.",
            })

    if quality["missing_values"] or quality["duplicate_rows"]:
        items.append({
            "title": "Data quality warning",
            "explanation": f"The raw file has {quality['missing_values']} missing values and "
                           f"{quality['duplicate_rows']} duplicate rows.",
            "metric": f"Quality score {quality['quality_score']}/100",
            "implication": "Totals and rankings may be distorted until these issues are resolved.",
            "recommendation": "Run safe cleaning in the Data tab and review the cleaning summary before reporting.",
        })
    return items
