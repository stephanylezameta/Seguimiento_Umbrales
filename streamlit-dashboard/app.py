import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO, StringIO
import os

# --- Configuración de página ---
st.set_page_config(
    page_title="Excel Dashboard - Abril 2026",
    page_icon="📊",
    layout="wide",
)

# --- Constantes ---
EXCEL_FILE = os.path.join(os.path.dirname(__file__), "..", "Abril2026.xlsx")
CHART_TYPES = {
    "Barras": "bar",
    "Líneas": "line",
    "Torta": "pie",
    "Tabla": "table",
}


# =============================================================================
# LÓGICA DE NEGOCIO (funciones puras)
# =============================================================================

@st.cache_data(show_spinner="Cargando archivo Excel...")
def load_excel(filepath: str) -> pd.DataFrame:
    """Carga el archivo Excel y retorna un DataFrame. Cacheado por Streamlit."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"No se encontró el archivo: {os.path.abspath(filepath)}"
        )
    try:
        df = pd.read_excel(filepath, engine="openpyxl")
    except Exception as e:
        raise ValueError(f"Error al leer el archivo Excel: {e}")
    return df


def get_column_metadata(df: pd.DataFrame) -> dict[str, str]:
    """Retorna dict {nombre_columna: tipo_inferido} donde tipo es 'numeric', 'text' o 'date'."""
    metadata = {}
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            metadata[col] = "numeric"
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            metadata[col] = "date"
        else:
            metadata[col] = "text"
    return metadata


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
            min_val = value.get("min")
            max_val = value.get("max")
            if min_val is not None:
                result = result[result[col] >= min_val]
            if max_val is not None:
                result = result[result[col] <= max_val]
        elif ftype == "text_search":
            result = result[
                result[col].astype(str).str.contains(str(value), case=False, na=False)
            ]

    return result


def check_chart_compatibility(
    metadata: dict[str, str], columns: list[str], chart_type: str
) -> str | None:
    """Retorna None si compatible, o string con sugerencia de tipo alternativo."""
    selected_types = [metadata.get(c, "text") for c in columns]
    has_numeric = "numeric" in selected_types

    if chart_type in ("bar", "line") and not has_numeric:
        return "Tabla"
    if chart_type == "pie":
        if not has_numeric:
            return "Tabla"
        if len(columns) > 2:
            return "Barras"
    return None


def export_csv(df: pd.DataFrame, columns: list[str]) -> bytes:
    """Genera bytes CSV del DataFrame filtrado con columnas seleccionadas."""
    return df[columns].to_csv(index=False).encode("utf-8")


def export_chart_png(fig: go.Figure) -> bytes:
    """Genera bytes PNG del gráfico Plotly actual."""
    return fig.to_image(format="png", width=1200, height=600)



# =============================================================================
# INTERFAZ STREAMLIT
# =============================================================================

def main():
    st.title("📊 Excel Dashboard - Abril 2026")

    # --- Cargar datos ---
    try:
        df = load_excel(EXCEL_FILE)
    except FileNotFoundError as e:
        st.error(f"🚫 {e}")
        st.info("Coloca el archivo 'Abril2026.xlsx' en la raíz del proyecto.")
        return
    except ValueError as e:
        st.error(f"🚫 {e}")
        return

    metadata = get_column_metadata(df)
    all_columns = list(df.columns)

    # --- Inicializar session_state ---
    if "active_filters" not in st.session_state:
        st.session_state.active_filters = []

    # --- SIDEBAR: Controles ---
    with st.sidebar:
        st.header("⚙️ Controles")

        # Selector de columnas
        st.subheader("Columnas")
        default_cols = all_columns[: min(5, len(all_columns))]
        selected_columns = st.multiselect(
            "Selecciona columnas a visualizar",
            options=all_columns,
            default=default_cols,
            help="Mínimo 1 columna",
        )

        if not selected_columns:
            st.warning("Selecciona al menos 1 columna.")
            return

        # Tipo de gráfico
        st.subheader("Tipo de gráfico")
        chart_label = st.selectbox(
            "Selecciona tipo",
            options=list(CHART_TYPES.keys()),
        )
        chart_type = CHART_TYPES[chart_label]

        # Filtros
        st.subheader("Filtros")
        st.caption("Agrega filtros para refinar los datos")

        filter_col = st.selectbox(
            "Columna a filtrar",
            options=selected_columns,
            key="filter_col",
        )

        col_type = metadata.get(filter_col, "text")

        if col_type == "numeric":
            filter_type = st.radio(
                "Tipo de filtro",
                ["Rango numérico", "Valor exacto"],
                key="filter_type",
            )
        elif col_type == "date":
            filter_type = "Rango numérico"
        else:
            filter_type = st.radio(
                "Tipo de filtro",
                ["Búsqueda de texto", "Valor exacto"],
                key="filter_type_text",
            )

        # Input de valor según tipo
        new_filter = None
        if filter_type == "Rango numérico" and col_type == "numeric":
            col_min = float(df[filter_col].min())
            col_max = float(df[filter_col].max())
            if col_min < col_max:
                range_vals = st.slider(
                    f"Rango para {filter_col}",
                    min_value=col_min,
                    max_value=col_max,
                    value=(col_min, col_max),
                )
                new_filter = {
                    "column": filter_col,
                    "type": "range",
                    "value": {"min": range_vals[0], "max": range_vals[1]},
                }
            else:
                st.info(f"La columna '{filter_col}' tiene un solo valor: {col_min}")
        elif filter_type == "Valor exacto":
            unique_vals = df[filter_col].dropna().unique()
            if len(unique_vals) <= 50:
                exact_val = st.selectbox(
                    f"Valor para {filter_col}",
                    options=sorted(unique_vals, key=str),
                )
            else:
                exact_val = st.text_input(f"Valor exacto para {filter_col}")
            if exact_val:
                new_filter = {
                    "column": filter_col,
                    "type": "exact",
                    "value": exact_val,
                }
        elif filter_type == "Búsqueda de texto":
            text_val = st.text_input(f"Buscar en {filter_col}")
            if text_val:
                new_filter = {
                    "column": filter_col,
                    "type": "text_search",
                    "value": text_val,
                }

        col1, col2 = st.columns(2)
        with col1:
            if st.button("➕ Aplicar filtro", use_container_width=True):
                if new_filter:
                    st.session_state.active_filters.append(new_filter)
                    st.rerun()
        with col2:
            if st.button("🗑️ Limpiar todos", use_container_width=True):
                st.session_state.active_filters = []
                st.rerun()

        # Mostrar filtros activos
        if st.session_state.active_filters:
            st.subheader("Filtros activos")
            for i, f in enumerate(st.session_state.active_filters):
                label = f"{f['column']} ({f['type']}): {f['value']}"
                if st.button(f"❌ {label}", key=f"remove_{i}"):
                    st.session_state.active_filters.pop(i)
                    st.rerun()

    # --- MAIN AREA: Visualización ---
    # Aplicar filtros
    filtered_df = apply_filters(df, st.session_state.active_filters)

    # Info de datos
    col_info1, col_info2 = st.columns(2)
    with col_info1:
        st.metric("Filas totales", len(df))
    with col_info2:
        st.metric("Filas filtradas", len(filtered_df))

    if filtered_df.empty:
        st.info("📭 No hay datos que coincidan con los filtros aplicados.")
        return

    # Verificar compatibilidad
    suggestion = check_chart_compatibility(metadata, selected_columns, chart_type)
    if suggestion:
        st.warning(
            f"⚠️ Las columnas seleccionadas no son compatibles con el gráfico '{chart_label}'. "
            f"Sugerencia: usa '{suggestion}'."
        )

    # Renderizar gráfico
    display_df = filtered_df[selected_columns]
    fig = None

    if chart_type == "table":
        st.subheader("📋 Tabla de datos")
        st.dataframe(display_df, use_container_width=True, height=400)
    elif chart_type == "bar":
        numeric_cols = [c for c in selected_columns if metadata.get(c) == "numeric"]
        non_numeric = [c for c in selected_columns if metadata.get(c) != "numeric"]
        if numeric_cols:
            x_col = non_numeric[0] if non_numeric else display_df.index
            fig = px.bar(display_df, x=x_col if isinstance(x_col, str) else None, y=numeric_cols)
        else:
            fig = px.bar(display_df.head(50))
    elif chart_type == "line":
        numeric_cols = [c for c in selected_columns if metadata.get(c) == "numeric"]
        if numeric_cols:
            fig = px.line(display_df, y=numeric_cols)
        else:
            fig = px.line(display_df.head(50))
    elif chart_type == "pie":
        numeric_cols = [c for c in selected_columns if metadata.get(c) == "numeric"]
        non_numeric = [c for c in selected_columns if metadata.get(c) != "numeric"]
        if numeric_cols and non_numeric:
            fig = px.pie(
                display_df.head(20),
                values=numeric_cols[0],
                names=non_numeric[0],
            )
        elif numeric_cols:
            fig = px.pie(display_df.head(20), values=numeric_cols[0])

    if fig:
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

    # --- Exportación ---
    st.divider()
    exp_col1, exp_col2 = st.columns(2)
    with exp_col1:
        csv_data = export_csv(filtered_df, selected_columns)
        st.download_button(
            "📥 Descargar CSV",
            data=csv_data,
            file_name="datos_filtrados.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with exp_col2:
        if fig:
            try:
                png_data = export_chart_png(fig)
                st.download_button(
                    "🖼️ Descargar gráfico PNG",
                    data=png_data,
                    file_name="grafico.png",
                    mime="image/png",
                    use_container_width=True,
                )
            except Exception:
                st.caption("(Exportar PNG requiere kaleido instalado)")


if __name__ == "__main__":
    main()
