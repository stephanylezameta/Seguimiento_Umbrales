"""Motor de filtros para el dashboard Dash."""
import pandas as pd


def apply_filters(df: pd.DataFrame, filters: list[dict]) -> pd.DataFrame:
    """Aplica filtros al DataFrame con lógica AND.

    Cada filtro es un dict con:
    - column: str
    - type: "exact" | "range" | "text_search"
    - value: str | dict con min/max
    """
    result = df.copy()
    for f in filters:
        col = f["column"]
        ftype = f["type"]
        value = f["value"]

        if col not in result.columns:
            continue

        if ftype == "exact":
            result = result[result[col].astype(str) == str(value)]
        elif ftype == "range":
            min_val = value.get("min") if isinstance(value, dict) else None
            max_val = value.get("max") if isinstance(value, dict) else None
            if min_val is not None:
                result = result[result[col] >= min_val]
            if max_val is not None:
                result = result[result[col] <= max_val]
        elif ftype == "text_search":
            result = result[
                result[col].astype(str).str.contains(str(value), case=False, na=False)
            ]

    return result
