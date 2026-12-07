"""Rule-based question answering. Only controlled, pre-written analyses run; no LLM-written code is executed."""
import re

import pandas as pd

from app.services import analytics as an
from app.services import profiling

SUPPORTED = [
    "What are the top 5 selling products?",
    "Which region generates the highest revenue?",
    "What is the average order value?",
    "Show monthly revenue trends.",
    "Which category has the highest profit?",
    "Are there any unusual patterns in the data?",
    "Summarize the overall business performance.",
    "Give me three recommendations based on this dataset.",
]


def _ok(text, calc=None, chart=None):
    return {"supported": True, "answer": text, "calculation": calc, "chart": chart}


def _unsupported(text):
    return {"supported": False, "answer": text, "calculation": None, "chart": None}


def _chart(kind, label, data):
    return {"type": kind, "label": label, "data": data}


def answer(df: pd.DataFrame, roles: dict, question: str) -> dict:
    q = question.lower()
    rev, cat, reg, prod = roles.get("revenue"), roles.get("category"), roles.get("region"), roles.get("product")
    prof = an.profit_series(df, roles)
    need_rev = "This question needs a revenue or sales column, which was not detected in this dataset."

    if re.search(r"average order|\baov\b", q):
        if not rev:
            return _unsupported(need_rev)
        orders = int(df[roles["orders"]].nunique()) if roles.get("orders") else len(df)
        total = float(df[rev].sum())
        if orders == 0:
            return _unsupported("There are no orders in this dataset.")
        return _ok(
            f"The average order value is {total / orders:,.2f} across {orders:,} orders.",
            {"total_revenue": round(total, 2), "orders": orders},
        )

    if re.search(r"total (revenue|sales)", q) and rev:
        total = float(df[rev].sum())
        return _ok(f"Total revenue is {total:,.2f}.", {"total_revenue": round(total, 2)})

    if re.search(r"total profit", q) and prof is not None:
        total = float(prof.sum())
        return _ok(f"Total profit is {total:,.2f}.", {"total_profit": round(total, 2)})

    if re.search(r"\btop\b|best.?sell|selling", q) and prod and rev:
        m = re.search(r"top\s*(\d+)", q)
        n = int(m.group(1)) if m else 5
        series = df.groupby(prod)[rev].sum().sort_values(ascending=False).head(n)
        if series.empty:
            return _unsupported("No product revenue could be calculated.")
        return _ok(
            f"The top {len(series)} products by revenue are led by {series.index[0]} with {series.iloc[0]:,.2f}.",
            {k: round(float(v), 2) for k, v in series.items()},
            _chart("bar", "Revenue by product", an.points(series)),
        )

    if "region" in q and reg and re.search(r"revenue|profit|highest|best|lowest|worst", q):
        measure = prof if "profit" in q else (df[rev] if rev else None)
        if measure is None:
            return _unsupported(need_rev)
        s = measure.groupby(df[reg]).sum().sort_values(ascending=False)
        metric = "profit" if "profit" in q else "revenue"
        return _ok(
            f"{s.index[0]} has the highest {metric} at {s.iloc[0]:,.2f}.",
            {k: round(float(v), 2) for k, v in s.items()},
            _chart("bar", f"{metric.title()} by region", an.points(s)),
        )

    if "category" in q and cat:
        measure = prof if "profit" in q else (df[rev] if rev else None)
        if measure is None:
            return _unsupported(need_rev)
        s = measure.groupby(df[cat]).sum().sort_values(ascending=False)
        metric = "profit" if "profit" in q else "revenue"
        return _ok(
            f"{s.index[0]} has the highest {metric} at {s.iloc[0]:,.2f}.",
            {k: round(float(v), 2) for k, v in s.items()},
            _chart("bar", f"{metric.title()} by category", an.points(s)),
        )

    if re.search(r"trend|monthly|over time|by month", q):
        if not (rev and roles.get("date")):
            return _unsupported("A trend needs both a date column and a revenue column.")
        m = an.monthly(df, roles, df[rev])
        if m.empty:
            return _unsupported("No valid dates were found to build a monthly trend.")
        data = [{"name": str(k), "value": round(float(v), 2)} for k, v in m.items()]
        return _ok(
            f"Monthly revenue ranges from {m.min():,.2f} to {m.max():,.2f} across {len(m)} months.",
            {"months": len(m)},
            _chart("line", "Monthly revenue", data),
        )

    if re.search(r"unusual|anomal|outlier|pattern", q):
        counts = profiling.outlier_summary(df)
        if not counts:
            return _ok("No numeric outliers were detected using the 1.5 × IQR rule.", {})
        text = "Outliers detected with the 1.5 × IQR rule: " + ", ".join(f"{c} ({n})" for c, n in counts.items()) + "."
        return _ok(text, counts)

    if re.search(r"summar|overview|overall|performance", q):
        kpis = an.compute_kpis(df, roles)
        if not kpis:
            return _unsupported("No KPIs can be calculated because the needed columns were not detected.")
        text = "; ".join(f"{k['label']}: {k['value']:,.2f}" + ("%" if k["format"] == "percent" else "") for k in kpis)
        return _ok(text + ".", {k["label"]: k["value"] for k in kpis})

    if "recommend" in q:
        items = an.insights(df, roles, profiling.profile(df))
        if not items:
            return _unsupported("No recommendations can be derived from the detected columns.")
        text = " ".join(f"{i['title']}: {i['recommendation']}" for i in items[:3])
        return _ok(text, {"insights_used": len(items)})

    return _unsupported(
        "I can't answer that from the dataset's columns. Questions about causes (such as why sales fell) need "
        "information this file does not contain. Try one of these: " + " ".join(SUPPORTED)
    )
