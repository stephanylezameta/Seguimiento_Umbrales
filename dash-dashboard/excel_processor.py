"""Procesador Excel con caché para el dashboard Dash."""
import functools
import os
import pandas as pd


@functools.lru_cache(maxsize=1)
def load_excel(filepath: str) -> pd.DataFrame:
    """Carga el archivo Excel y retorna un DataFrame. Cacheado con lru_cache."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"No se encontró el archivo: {os.path.abspath(filepath)}"
        )
    try:
        df = pd.read_excel(filepath, engine="openpyxl")
    except Exception as e:
        raise ValueError(f"Error al leer el archivo Excel: {e}")
    return df


def get_column_metadata(df: pd.DataFrame) -> list[dict]:
    """Retorna lista de dicts con {name, type} donde type es 'numeric', 'text' o 'date'."""
    metadata = []
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            col_type = "numeric"
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            col_type = "date"
        else:
            col_type = "text"
        metadata.append({"name": col, "type": col_type})
    return metadata
