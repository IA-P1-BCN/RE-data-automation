"""Filtros del dashboard (#18): año y estado en la barra lateral.

Uso en app.py:
    anio, estado = mostrar_filtros(datos)
    filtrados = aplicar_filtros(datos, anio, estado)
"""
import streamlit as st

from dashboard.graficos import NOMBRES_ESTADOS

TODOS = "Todos"

# Filtros más grandes y fáciles de pulsar (Streamlit no tiene opción de tamaño para st.selectbox).
# Las opciones de la lista desplegable también, para elegir un estado sin afinar con el ratón.
ESTILO_FILTROS = """
<style>
/* Streamlit 1.67 ya no usa data-baseweb: se apunta a sus data-testid */
section[data-testid="stSidebar"] [data-testid="stSelectbox"] * {
    font-size: 16px !important;
    color: #1a1a1a !important;               /* texto casi negro (COLOR_TEXTO) */
    -webkit-text-fill-color: #1a1a1a;
    font-weight: 600;        /* el valor elegido es un campo de texto: Chrome/Safari usan esto */
}
section[data-testid="stSidebar"] [data-testid="stSelectbox"] div:has(> input) {
    min-height: 44px;
    border: 2px solid #012169 !important;   /* azul oscuro (COLOR_PRINCIPAL) */
    border-radius: 8px;
}
[data-testid="stSelectboxVirtualDropdown"] * {
    font-size: 16px !important;
    color: #1a1a1a !important;
    font-weight: 500;
}
</style>
"""

# El estado de estos datasets es el del CLIENTE. En vendedores es el del vendedor y
# catalogo_productos no tiene estado: el filtro de estado no se les aplica (decisión #3).
DATASETS_CON_ESTADO_CLIENTE = ["clientes_actividad", "entregas_retrasos"]


def _etiqueta_estado(sigla):
    """'SP' -> 'São Paulo (SP)'."""
    return sigla if sigla == TODOS else f"{NOMBRES_ESTADOS.get(sigla, sigla)} ({sigla})"


def mostrar_filtros(datos):
    """Pinta los filtros en la barra lateral y devuelve (anio, estado).
    None significa 'Todos' (mismo criterio que anio_filtro en los KPIs)."""
    clientes = datos["clientes_actividad"]
    st.sidebar.header(":blue[Filtros]", divider="blue")
    st.html(ESTILO_FILTROS)

    anios = sorted(int(a) for a in clientes["anio"].unique())
    # Título grande encima de cada filtro (st.selectbox no deja cambiar el tamaño de su etiqueta)
    st.sidebar.markdown("### :blue[:material/calendar_month: Año]")
    anio = st.sidebar.selectbox("Año", [TODOS] + anios, label_visibility="collapsed")

    estados = sorted(clientes["estado"].unique(), key=lambda e: NOMBRES_ESTADOS.get(e, e))
    st.sidebar.markdown("### :blue[:material/location_on: Estado del cliente]")
    estado = st.sidebar.selectbox("Estado del cliente", [TODOS] + estados, format_func=_etiqueta_estado,
                                  label_visibility="collapsed")
    # Nota visible (#18): con un estado elegido, catálogo y vendedores no cambian
    st.sidebar.caption("No se aplica a catálogo ni a vendedores.")

    return (None if anio == TODOS else anio), (None if estado == TODOS else estado)


def aplicar_filtros(datos, anio=None, estado=None):
    """Devuelve {nombre: DataFrame} filtrado, sin modificar los originales.
    - Año: a los 4 datasets (columna anio, o los 4 primeros caracteres de anio_mes).
    - Estado: solo a los datasets con el estado del cliente."""
    filtrados = {}
    for nombre, df in datos.items():
        if anio is not None:
            if "anio" in df.columns:
                df = df[df["anio"] == anio]
            elif "anio_mes" in df.columns:
                df = df[df["anio_mes"].astype(str).str[:4] == str(anio)]
        if estado is not None and nombre in DATASETS_CON_ESTADO_CLIENTE:
            df = df[df["estado"] == estado]
        filtrados[nombre] = df
    return filtrados
