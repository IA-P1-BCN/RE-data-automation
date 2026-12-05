"""Dashboard de Olist: streamlit run dashboard/app.py"""
from pathlib import Path

import pandas as pd
import streamlit as st

# Carpeta output/ construida desde este archivo: funciona se lance desde donde se lance
CARPETA_OUTPUT = Path(__file__).resolve().parent.parent / "output"

# CSV que genera el ETL y sus columnas de fecha (lista vacía = ninguna).
# anio_mes se queda como texto: es la clave del grano de catalogo_productos.
COLUMNAS_FECHA = {
    "clientes_actividad": ["fecha_compra"],
    "entregas_retrasos": ["fecha_compra", "fecha_entrega", "fecha_estimada"],
    "catalogo_productos": [],
    "vendedores": [],
}

st.set_page_config(page_title="Olist", layout="wide")


@st.cache_data
def cargar_datos():
    """Lee los 4 CSV de output/ con las fechas convertidas y devuelve {nombre: DataFrame}.

    Cacheada: lee los archivos solo la primera vez. Después de ejecutar el ETL,
    cargar_datos.clear() obliga a leerlos de nuevo (lo usará el botón de la #21).
    """
    return {
        nombre: pd.read_csv(
            CARPETA_OUTPUT / f"{nombre}.csv", parse_dates=fechas)
        for nombre, fechas in COLUMNAS_FECHA.items()
    }


# Sin los CSV no hay dashboard: aviso claro y se detiene la página
faltan = [nombre for nombre in COLUMNAS_FECHA if not (
    CARPETA_OUTPUT / f"{nombre}.csv").exists()]
if faltan:
    st.error(
        f"Faltan datos en output/: {', '.join(f'{n}.csv' for n in faltan)}. "
        "Ejecuta `python main.py` desde la raíz del proyecto para generarlos y recarga la página."
    )
    st.stop()

datos = cargar_datos()

st.title("Olist")
# Comprobación temporal de la carga (se puede quitar cuando estén los KPIs y gráficos)
st.caption(" · ".join(
    f"{nombre}: {len(df):,} filas" for nombre, df in datos.items()))
