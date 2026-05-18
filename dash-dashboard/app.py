"""Excel Dashboard - Plotly Dash version."""
import os
import json
import dash
from dash import dcc, html, dash_table, Input, Output, State, callback, no_update
import dash_bootstrap_components as dbc
import pandas as pd

from excel_processor import load_excel, get_column_metadata
from filter_engine import apply_filters
from chart_engine import create_chart, check_chart_compatibility, CHART_TYPES
from exporter import export_csv, export_chart_png

# --- Configuración ---
EXCEL_FILE = os.path.join(os.path.dirname(__file__), "..", "Abril2026.xlsx")

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    title="Excel Dashboard - Abril 2026",
)

# --- Cargar datos al iniciar ---
try:
    DF = load_excel(EXCEL_FILE)
    METADATA = get_column_metadata(DF)
    ALL_COLUMNS = list(DF.columns)
    LOAD_ERROR = None
except (FileNotFoundError, ValueError) as e:
    DF = pd.DataFrame()
    METADATA = []
    ALL_COLUMNS = []
    LOAD_ERROR = str(e)

# --- Helpers ---
TYPE_MAP = {m["name"]: m["type"] for m in METADATA}
DEFAULT_COLUMNS = ALL_COLUMNS[: min(5, len(ALL_COLUMNS))]
CHART_OPTIONS = [{"label": v["label"], "value": k} for k, v in CHART_TYPES.items()]


# =============================================================================
# LAYOUT
# =============================================================================

sidebar = dbc.Card(
    dbc.CardBody([
        html.H5("⚙️ Controles", className="mb-3"),

        # Selector de columnas
        html.Label("Columnas a visualizar", htmlFor="column-selector"),
        dcc.Dropdown(
            id="column-selector",
            options=[{"label": c, "value": c} for c in ALL_COLUMNS],
            value=DEFAULT_COLUMNS,
            multi=True,
            placeholder="Selecciona columnas...",
        ),
        html.Hr(),

        # Tipo de gráfico
        html.Label("Tipo de gráfico", htmlFor="chart-type"),
        dcc.Dropdown(
            id="chart-type",
            options=CHART_OPTIONS,
            value="bar",
        ),
        html.Hr(),

        # Filtros
        html.H6("Filtros"),
        html.Label("Columna", htmlFor="filter-column"),
        dcc.Dropdown(
            id="filter-column",
            options=[{"label": c, "value": c} for c in ALL_COLUMNS],
            value=ALL_COLUMNS[0] if ALL_COLUMNS else None,
        ),
        html.Label("Tipo de filtro", htmlFor="filter-type", className="mt-2"),
        dcc.Dropdown(
            id="filter-type",
            options=[
                {"label": "Valor exacto", "value": "exact"},
                {"label": "Rango numérico", "value": "range"},
                {"label": "Búsqueda de texto", "value": "text_search"},
            ],
            value="exact",
        ),
        html.Div(id="filter-value-container", className="mt-2"),
        dbc.Button("➕ Aplicar filtro", id="add-filter-btn", color="primary",
                   size="sm", className="mt-2 me-2"),
        dbc.Button("🗑️ Limpiar todos", id="clear-filters-btn", color="secondary",
                   size="sm", className="mt-2"),
        html.Hr(),
        html.H6("Filtros activos"),
        html.Div(id="active-filters-display"),
    ]),
    className="h-100",
)

main_area = html.Div([
    # Métricas
    dbc.Row([
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("Filas totales"), html.H4(id="total-rows")
        ])), width=6),
        dbc.Col(dbc.Card(dbc.CardBody([
            html.H6("Filas filtradas"), html.H4(id="filtered-rows")
        ])), width=6),
    ], className="mb-3"),

    # Alertas
    html.Div(id="alert-container"),

    # Gráfico
    dcc.Loading(
        dcc.Graph(id="main-chart", style={"display": "none"}),
        type="circle",
    ),

    # Tabla
    html.Div(id="table-container", style={"display": "none"}),

    # Exportación
    html.Hr(),
    dbc.Row([
        dbc.Col(dbc.Button("📥 Descargar CSV", id="export-csv-btn",
                           color="success", size="sm"), width=6),
        dbc.Col(dbc.Button("🖼️ Descargar PNG", id="export-png-btn",
                           color="info", size="sm"), width=6),
    ]),
    dcc.Download(id="download-csv"),
    dcc.Download(id="download-png"),
])

# Error layout si no se pudo cargar
if LOAD_ERROR:
    app.layout = dbc.Container([
        html.H2("📊 Excel Dashboard - Abril 2026", className="mt-3"),
        dbc.Alert(f"🚫 {LOAD_ERROR}", color="danger", className="mt-3"),
        dbc.Alert("Coloca el archivo 'Abril2026.xlsx' en la raíz del proyecto.",
                  color="info"),
    ], fluid=True)
else:
    app.layout = dbc.Container([
        html.H2("📊 Excel Dashboard - Abril 2026", className="mt-3 mb-3"),
        dbc.Row([
            dbc.Col(sidebar, width=3),
            dbc.Col(main_area, width=9),
        ]),
        # Store para filtros activos
        dcc.Store(id="filters-store", data=[]),
    ], fluid=True)


# =============================================================================
# CALLBACKS
# =============================================================================

if not LOAD_ERROR:

    @callback(
        Output("filter-value-container", "children"),
        Input("filter-column", "value"),
        Input("filter-type", "value"),
    )
    def update_filter_controls(column, filter_type):
        """Muestra controles dinámicos según tipo de filtro."""
        if not column:
            return []

        if filter_type == "range" and TYPE_MAP.get(column) == "numeric":
            col_min = float(DF[column].min())
            col_max = float(DF[column].max())
            return html.Div([
                html.Label(f"Rango para {column}"),
                dcc.RangeSlider(
                    id="filter-range-slider",
                    min=col_min, max=col_max,
                    value=[col_min, col_max],
                    marks={col_min: str(round(col_min, 1)),
                           col_max: str(round(col_max, 1))},
                    tooltip={"placement": "bottom", "always_visible": True},
                ),
            ])
        elif filter_type == "exact":
            unique_vals = DF[column].dropna().unique()
            if len(unique_vals) <= 50:
                options = [{"label": str(v), "value": str(v)}
                           for v in sorted(unique_vals, key=str)]
                return dcc.Dropdown(id="filter-exact-dropdown", options=options,
                                    placeholder="Selecciona valor...")
            else:
                return dcc.Input(id="filter-exact-input", type="text",
                                 placeholder="Escribe valor exacto...")
        else:
            return dcc.Input(id="filter-text-input", type="text",
                             placeholder="Buscar texto...")

    @callback(
        Output("filters-store", "data"),
        Output("active-filters-display", "children"),
        Input("add-filter-btn", "n_clicks"),
        Input("clear-filters-btn", "n_clicks"),
        State("filters-store", "data"),
        State("filter-column", "value"),
        State("filter-type", "value"),
        State("filter-value-container", "children"),
        prevent_initial_call=True,
    )
    def manage_filters(add_clicks, clear_clicks, current_filters, column, filter_type, value_container):
        """Gestiona agregar/eliminar filtros."""
        ctx = dash.callback_context
        triggered = ctx.triggered[0]["prop_id"] if ctx.triggered else ""

        if "clear-filters" in triggered:
            return [], []

        if "add-filter" in triggered and column:
            # Extraer valor del contenedor dinámico
            new_filter = {"column": column, "type": filter_type, "value": None}

            if filter_type == "range":
                # Valor por defecto del rango completo
                col_min = float(DF[column].min())
                col_max = float(DF[column].max())
                new_filter["value"] = {"min": col_min, "max": col_max}
            elif filter_type == "exact":
                new_filter["value"] = ""
            else:
                new_filter["value"] = ""

            if new_filter["value"] is not None:
                current_filters = current_filters or []
                current_filters.append(new_filter)

        # Generar badges de filtros activos
        badges = []
        for i, f in enumerate(current_filters or []):
            badges.append(
                dbc.Badge(
                    f"{f['column']} ({f['type']}): {f['value']}",
                    color="primary", className="me-1 mb-1",
                )
            )

        return current_filters or [], badges

    @callback(
        Output("main-chart", "figure"),
        Output("main-chart", "style"),
        Output("table-container", "children"),
        Output("table-container", "style"),
        Output("alert-container", "children"),
        Output("total-rows", "children"),
        Output("filtered-rows", "children"),
        Input("column-selector", "value"),
        Input("chart-type", "value"),
        Input("filters-store", "data"),
    )
    def update_visualization(columns, chart_type, filters):
        """Actualiza gráfico/tabla según selección."""
        if not columns:
            return (no_update, {"display": "none"}, [], {"display": "none"},
                    dbc.Alert("Selecciona al menos 1 columna.", color="warning"),
                    str(len(DF)), "0")

        # Aplicar filtros
        filtered_df = apply_filters(DF, filters or [])
        alerts = []

        if filtered_df.empty:
            alerts.append(dbc.Alert("📭 No hay datos que coincidan con los filtros.",
                                    color="info"))
            return (go.Figure(), {"display": "none"}, [], {"display": "none"},
                    alerts, str(len(DF)), "0")

        # Verificar compatibilidad
        suggestion = check_chart_compatibility(METADATA, columns, chart_type)
        if suggestion:
            label = CHART_TYPES.get(suggestion, {}).get("label", suggestion)
            alerts.append(dbc.Alert(
                f"⚠️ Columnas incompatibles con este gráfico. Sugerencia: {label}.",
                color="warning"))

        # Renderizar
        if chart_type == "table":
            table = dash_table.DataTable(
                data=filtered_df[columns].head(500).to_dict("records"),
                columns=[{"name": c, "id": c} for c in columns],
                page_size=20,
                style_table={"overflowX": "auto"},
            )
            return (go.Figure(), {"display": "none"}, table, {"display": "block"},
                    alerts, str(len(DF)), str(len(filtered_df)))
        else:
            fig = create_chart(filtered_df, columns, chart_type, METADATA)
            if fig is None:
                fig = go.Figure()
            return (fig, {"display": "block"}, [], {"display": "none"},
                    alerts, str(len(DF)), str(len(filtered_df)))

    @callback(
        Output("download-csv", "data"),
        Input("export-csv-btn", "n_clicks"),
        State("column-selector", "value"),
        State("filters-store", "data"),
        prevent_initial_call=True,
    )
    def download_csv(n_clicks, columns, filters):
        """Genera descarga CSV."""
        if not columns:
            return no_update
        filtered_df = apply_filters(DF, filters or [])
        csv_content = export_csv(filtered_df, columns)
        return dict(content=csv_content, filename="datos_filtrados.csv")

    @callback(
        Output("download-png", "data"),
        Input("export-png-btn", "n_clicks"),
        State("main-chart", "figure"),
        prevent_initial_call=True,
    )
    def download_png(n_clicks, figure):
        """Genera descarga PNG del gráfico."""
        if not figure or not figure.get("data"):
            return no_update
        try:
            fig = go.Figure(figure)
            png_bytes = export_chart_png(fig)
            import base64
            b64 = base64.b64encode(png_bytes).decode()
            return dict(content=b64, filename="grafico.png", base64=True)
        except Exception:
            return no_update


if __name__ == "__main__":
    app.run(debug=True, port=8050)
