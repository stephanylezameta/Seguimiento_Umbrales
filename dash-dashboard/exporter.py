"""Exportador CSV/PNG para el dashboard Dash."""
import pandas as pd
import plotly.graph_objects as go


def export_csv(df: pd.DataFrame, columns: list[str]) -> str:
    """Genera contenido CSV del DataFrame filtrado con columnas seleccionadas."""
    return df[columns].to_csv(index=False)


def export_chart_png(fig: go.Figure) -> bytes:
    """Genera bytes PNG del gráfico Plotly (requiere kaleido)."""
    return fig.to_image(format="png", width=1200, height=600)
