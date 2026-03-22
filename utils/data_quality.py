import pandas as pd


def get_quality_level(score: float) -> str:
    if score >= 90:
        return "A"
    elif score >= 75:
        return "B"
    elif score >= 60:
        return "C"
    return "D"


def detect_numeric_outliers(df: pd.DataFrame) -> dict:
    outlier_counts = {}
    numeric_cols = df.select_dtypes(include=["number"]).columns

    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 4:
            outlier_counts[col] = 0
            continue

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1

        if iqr == 0:
            outlier_counts[col] = 0
            continue

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        count = ((series < lower) | (series > upper)).sum()
        outlier_counts[col] = int(count)

    return outlier_counts


def analyze_dataframe(df: pd.DataFrame) -> dict:
    rows = len(df)
    cols = len(df.columns)

    missing_values = df.isnull().sum().to_dict()
    duplicate_rows = int(df.duplicated().sum())
    column_types = df.dtypes.astype(str).to_dict()
    outlier_counts = detect_numeric_outliers(df)

    total_cells = rows * cols if rows > 0 and cols > 0 else 0
    total_missing = int(df.isnull().sum().sum()) if total_cells > 0 else 0
    total_outliers = sum(outlier_counts.values())

    missing_rate = (total_missing / total_cells) if total_cells > 0 else 0
    duplicate_rate = (duplicate_rows / rows) if rows > 0 else 0
    outlier_rate = (total_outliers / rows) if rows > 0 else 0

    # 缺失最多扣50，重复最多扣30，异常最多扣20
    missing_penalty = min(missing_rate * 100 * 0.5, 50)
    duplicate_penalty = min(duplicate_rate * 100 * 0.3, 30)
    outlier_penalty = min(outlier_rate * 10 * 0.2, 20)

    quality_score = round(max(0, 100 - missing_penalty - duplicate_penalty - outlier_penalty), 2)
    quality_level = get_quality_level(quality_score)

    return {
        "rows": rows,
        "cols": cols,
        "missing_values": missing_values,
        "duplicate_rows": duplicate_rows,
        "column_types": column_types,
        "outlier_counts": outlier_counts,
        "missing_rate": round(missing_rate * 100, 2),
        "duplicate_rate": round(duplicate_rate * 100, 2),
        "quality_score": quality_score,
        "quality_level": quality_level,
        "chart_labels": list(missing_values.keys()),
        "chart_values": list(missing_values.values())
    }


def clean_dataframe(df: pd.DataFrame, drop_na: bool = False) -> pd.DataFrame:
    cleaned_df = df.drop_duplicates()

    if drop_na:
        cleaned_df = cleaned_df.dropna()

    return cleaned_df