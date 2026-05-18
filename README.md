# Excel Dashboard - Abril 2026

Dos implementaciones del mismo dashboard para comparar. Elige la que más te guste.

## Opción 1: Streamlit (más simple)

```bash
cd streamlit-dashboard
pip install -r requirements.txt
streamlit run app.py
```

Se abre en http://localhost:8501

### Deploy en Streamlit Cloud (gratis)

1. Sube este repo a GitHub
2. Ve a [share.streamlit.io](https://share.streamlit.io)
3. Conecta tu repo de GitHub
4. Configura:
   - Branch: `main`
   - Main file path: `streamlit-dashboard/app.py`
5. Click "Deploy"

El archivo Excel se sube con el repo. Streamlit Cloud lo lee directamente.

## Opción 2: Plotly Dash (más control)

```bash
cd dash-dashboard
pip install -r requirements.txt
python app.py
```

Se abre en http://localhost:8050

### Deploy en Render (gratis)

1. Sube este repo a GitHub
2. Ve a [render.com](https://render.com)
3. Crea un nuevo "Web Service"
4. Conecta tu repo
5. Configura:
   - Root directory: `dash-dashboard`
   - Build command: `pip install -r requirements.txt`
   - Start command: `python app.py`

## Subir a GitHub

```bash
git remote add origin https://github.com/TU_USUARIO/excel-dashboard-abril2026.git
git branch -M main
git push -u origin main
```

## Requisito

El archivo `Abril2026.xlsx` debe estar en la raíz del proyecto (donde está este README).
