import pandas as pd


def analyze_dataframe(df: pd.DataFrame) -> dict:
    analysis = {
        'rows': len(df),
        'cols': len(df.columns),
        'missing_values': df.isnull().sum().to_dict(),
        'duplicate_rows': int(df.duplicated().sum()),
        'column_types': df.dtypes.astype(str).to_dict()
    }
    return analysis


def clean_dataframe(df: pd.DataFrame, drop_na: bool = False) -> pd.DataFrame:
    cleaned_df = df.drop_duplicates()

    if drop_na:
        cleaned_df = cleaned_df.dropna()

    return cleaned_df