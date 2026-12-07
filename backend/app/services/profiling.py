"""Data profiling, type coercion and safe cleaning with pandas and numpy.

Every function returns new objects; inputs are never mutated in place.
"""
import re

import numpy as np
import pandas as pd

CURRENCY_CHARS = r"[,$£€₹৳\s]"
DATE_HINT = re.compile(r"date|month|year|time", re.I)


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    names = []
    for i, col in enumerate(df.columns):
        name = re.sub(r"[^0-9a-zA-Z]+", "_", str(col).strip()).strip("_").lower()
        names.append(name or f"column_{i}")
    df.columns = names
    return df


def _parse_numeric(series: pd.Series):
    valid = series.notna()
    if not valid.any():
        return None
    nums = pd.to_numeric(series.astype(str).str.replace(CURRENCY_CHARS, "", regex=True), errors="coerce")
    return nums if nums[valid].notna().mean() >= 0.9 else None


def _parse_dates(series: pd.Series):
    valid = series.notna()
    if not valid.any():
        return None
    parsed = pd.to_datetime(series.astype(str).str.strip(), errors="coerce", format="mixed")
    return parsed if parsed[valid].notna().mean() >= 0.9 else None


def coerce_types(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Standardize names and convert text columns that are clearly numeric or dates."""
    df = standardize_columns(df)
    actions: list[str] = []
    for col in df.columns:
        s = df[col]
        if s.dtype != object:
            continue
        num = _parse_numeric(s)
        if num is not None:
            df[col] = num
            actions.append(f"Converted '{col}' to a number")
            continue
        dt = _parse_dates(s)
        if dt is not None:
            df[col] = dt
            actions.append(f"Parsed '{col}' as dates")
    return df, actions


def _outliers(s: pd.Series) -> int:
    d = s.dropna()
    if len(d) < 4:
        return 0
    q1, q3 = d.quantile(0.25), d.quantile(0.75)
    iqr = q3 - q1
    if iqr == 0:
        return 0
    return int(((d < q1 - 1.5 * iqr) | (d > q3 + 1.5 * iqr)).sum())


def _inconsistent_text(s: pd.Series) -> int:
    """Count values that differ only by case or surrounding spaces (e.g. 'North' vs ' north')."""
    if s.dtype != object:
        return 0
    vals = s.dropna().astype(str)
    if vals.empty:
        return 0
    groups = vals.groupby(vals.str.strip().str.lower()).nunique()
    return int((groups > 1).sum())


def outlier_summary(df: pd.DataFrame) -> dict[str, int]:
    return {c: _outliers(df[c]) for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and _outliers(df[c])}


def profile(df: pd.DataFrame) -> dict:
    total = len(df)
    cells = max(total * len(df.columns), 1)
    dup = int(df.duplicated().sum())
    missing = int(df.isna().sum().sum())
    empty_cols = [c for c in df.columns if df[c].isna().all()]
    date_issues = [
        c for c in df.columns
        if DATE_HINT.search(c) and df[c].dtype == object
    ]

    columns = []
    for col in df.columns:
        s = df[col]
        stat = {
            "name": col,
            "dtype": str(s.dtype),
            "missing": int(s.isna().sum()),
            "unique": int(s.nunique()),
            "inconsistent_text": _inconsistent_text(s),
            "outliers": 0,
        }
        if pd.api.types.is_numeric_dtype(s) and s.notna().any():
            d = s.dropna()
            mode = d.mode()
            stat.update(
                mean=round(float(d.mean()), 2),
                median=round(float(d.median()), 2),
                mode=round(float(mode.iloc[0]), 2) if not mode.empty else None,
                std=round(float(d.std()), 2) if len(d) > 1 else 0.0,
                min=round(float(d.min()), 2),
                max=round(float(d.max()), 2),
                outliers=_outliers(s),
            )
        elif pd.api.types.is_datetime64_any_dtype(s) and s.notna().any():
            stat.update(min=str(s.min().date()), max=str(s.max().date()))
        columns.append(stat)

    missing_pct = missing / cells * 100
    dup_pct = dup / total * 100 if total else 0.0
    empty_pct = len(empty_cols) / max(len(df.columns), 1) * 100
    score = max(0.0, 100 - missing_pct * 0.6 - dup_pct * 0.3 - empty_pct * 0.5 - len(date_issues) * 2)

    return {
        "total_rows": total,
        "total_columns": len(df.columns),
        "missing_values": missing,
        "duplicate_rows": dup,
        "empty_columns": empty_cols,
        "date_issues": date_issues,
        "quality_score": round(score, 1),
        "columns": columns,
    }


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Return a cleaned copy plus a human-readable list of every change made."""
    df, actions = coerce_types(df)

    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    if before - len(df):
        actions.append(f"Removed {before - len(df)} duplicate rows")

    empty = [c for c in df.columns if df[c].isna().all()]
    if empty:
        df = df.drop(columns=empty)
        actions.append(f"Dropped empty columns: {', '.join(empty)}")

    for col in list(df.columns):
        s = df[col]
        n = int(s.isna().sum())
        if n == 0:
            continue
        if pd.api.types.is_numeric_dtype(s):
            median = float(s.median())
            df[col] = s.fillna(median)
            actions.append(f"Filled {n} missing values in '{col}' with the median ({round(median, 2)})")
        elif pd.api.types.is_datetime64_any_dtype(s):
            actions.append(f"Left {n} missing dates in '{col}' unchanged (dates are never guessed)")
        else:
            df[col] = s.fillna("Unknown")
            actions.append(f"Filled {n} missing text values in '{col}' with 'Unknown'")

    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].map(lambda v: v.strip() if isinstance(v, str) else v)
    return df, actions
