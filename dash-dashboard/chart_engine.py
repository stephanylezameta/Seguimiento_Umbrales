"""Motor de gráficos para el dashboard Dash."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


CHART_TYPES = {
    "bar": {"label": "Barras", "requires_numeric": True},
    "line": {"label": "Líneas", "requires_numeric": True},
    "pie": {"label": "Torta", "requires_numeric": True, "max_columns": 2},
    "table": {"label": "Tabla resumen", "requires_numeric": False},
}


def check_chart_compatibility(
    metadata: list[dict], columns: list[str], chart_type: str
) -> str | None:
    """Retorna None si compatible, o string con sugerencia de tipo alternativo."""
    type_map = {m["name"]: m["type"] for m in metadata}
    selected_types = [type_map.get(c, "text") for c in columns]
    has_numeric = "numeric" in selected_types

    if chart_type in ("bar", "line") and not has_numeric:
        return "table"
    if chart_type == "pie":
        if not has_numeric:
            return "table"
        if len(columns) > 2:
            return "bar"
    return None


def create_chart(
    df: pd.DataFrame, columns: list[str], chart_type: str, metadata: list[dict]
) -> go.Figure | None:
    """Genera una figura Plotly según el tipo de gráfico seleccionado."""
    if df.empty or not columns:
        return None

    type_map = {m["name"]: m["type"] for m in metadata}
    display_df = df[columns]
    numeric_cols = [c for c in columns if type_map.get(c) == "numeric"]
    non_numeric = [c for c in columns if type_map.get(c) != "numeric"]

    if chart_type == "bar":
        if numeric_cols:
            x_col = non_numeric[0] if non_numeric else None
            fig = px.bar(display_df, x=x_col, y=numeric_cols)
        else:
            fig = px.bar(display_df.head(50))
    elif chart_type == "line":
        if numeric_cols:
            fig = px.line(display_df, y=numeric_cols)
        else:
            fig = px.line(display_df.head(50))
    elif chart_type == "pie":
        if numeric_cols and non_numeric:
            fig = px.pie(display_df.head(20), values=numeric_cols[0], names=non_numeric[0])
        elif numeric_cols:
            fig = px.pie(display_df.head(20), values=numeric_cols[0])
        else:
            return None
    else:
        return None

    fig.update_layout(height=500)
    return fig
