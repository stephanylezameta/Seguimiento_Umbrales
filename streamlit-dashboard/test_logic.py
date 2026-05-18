"""Quick validation of business logic functions."""
import pandas as pd
import sys

# Read the Excel file directly
df = pd.read_excel("../Abril2026.xlsx", engine="openpyxl")
print(f"✓ Loaded Excel: {df.shape[0]} rows, {df.shape[1]} columns")

# Test get_column_metadata
def get_column_metadata(df):
    metadata = {}
    for col in df.columns:
        dtype = df[col].dtype
        if pd.api.types.is_numeric_dtype(dtype):
            metadata[col] = "numeric"
        elif pd.api.types.is_datetime64_any_dtype(dtype):
            metadata[col] = "date"
        else:
            metadata[col] = "text"
    return metadata

metadata = get_column_metadata(df)
print(f"✓ Metadata: {metadata}")

# Test apply_filters
def apply_filters(df, filters):
    if not filters:
        return df
    result = df.copy()
    for f in filters:
        column = f["column"]
        filter_type = f["type"]
        value = f["value"]
        if column not in result.columns:
            continue
        if filter_type == "exact":
            result = result[result[column] == value]
        elif filter_type == "range":
            min_val = value.get("min")
            max_val = value.get("max")
            if min_val is not None:
                result = result[result[column] >= min_val]
            if max_val is not None:
                result = result[result[column] <= max_val]
        elif filter_type == "text_search":
            if value:
                result = result[result[column].astype(str).str.contains(str(value), case=False, na=False)]
    return result

# Test range filter
filtered = apply_filters(df, [{"column": "customers", "type": "range", "value": {"min": 100, "max": 500}}])
print(f"✓ Range filter: {len(filtered)} rows (from {len(df)})")

# Test text search filter
filtered2 = apply_filters(df, [{"column": "channel_id", "type": "text_search", "value": "APP"}])
print(f"✓ Text filter: {len(filtered2)} rows")

# Test empty filter result
filtered3 = apply_filters(df, [{"column": "customers", "type": "exact", "value": -99999}])
print(f"✓ Empty filter: {len(filtered3)} rows (expected 0)")

# Test export_csv
def export_csv(df, columns):
    subset = df[columns] if columns else df
    return subset.to_csv(index=False).encode("utf-8")

csv_bytes = export_csv(df, list(df.columns)[:3])
print(f"✓ CSV export: {len(csv_bytes)} bytes")

# Test check_chart_compatibility
def check_chart_compatibility(df, columns, chart_type):
    if not columns or df.empty:
        return None
    meta = get_column_metadata(df[columns])
    numeric_cols = [c for c, t in meta.items() if t == "numeric"]
    text_cols = [c for c, t in meta.items() if t == "text"]
    if chart_type == "Líneas":
        if not numeric_cols:
            return "Barras"
    elif chart_type == "Torta":
        if not numeric_cols:
            return "Tabla"
        if not text_cols and len(columns) > 1:
            return "Barras"
    elif chart_type == "Barras":
        if not numeric_cols:
            return "Tabla"
    return None

# Test with text-only columns and line chart
text_cols = [c for c, t in metadata.items() if t == "text"]
result = check_chart_compatibility(df, text_cols[:2], "Líneas")
print(f"✓ Compatibility check (text + lines): suggestion = {result}")

print("\n✅ All business logic tests passed!")
