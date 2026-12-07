"""Dashboard de Olist: streamlit run dashboard/app.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Raíz del proyecto, construida desde este archivo
RAIZ = Path(__file__).resolve().parent.parent
# streamlit run dashboard/app.py solo ve la carpeta dashboard/: añadimos la raíz para importar src/
sys.path.insert(0, str(RAIZ))
from src.formato import numero  # noqa: E402 (tiene que ir después del sys.path)

CARPETA_OUTPUT = RAIZ / "output"

# CSV que genera el ETL y sus columnas de fecha (lista vacía = ninguna).
# anio_mes se queda como texto: es la clave del grano de catalogo_productos.
COLUMNAS_FECHA = {
    "clientes_actividad": ["fecha_compra"],
    "entregas_retrasos": ["fecha_compra", "fecha_entrega", "fecha_estimada"],
    "catalogo_productos": [],
    "vendedores": [],
}

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


# Mínimo de pedidos en un mes para calcular su variación o sus métricas mensuales. Por debajo,
# un solo pedido mueve demasiado el resultado (5 pedidos -> 0 = -100 %; 3 frente a 4 = -25 %).
MINIMO_PEDIDOS_MES = 30

st.set_page_config(page_title="Olist", layout="wide")


# ---------- Carga de datos (#12) ----------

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


# ---------- KPIs (#13) ----------

def calcular_kpis(clientes, entregas):
    """Los 4 KPIs de un conjunto de pedidos. None si no hay datos para calcularlo."""
    facturacion = clientes["total_pagado"].sum()
    pedidos = len(clientes)  # grano: una fila = un pedido
    return {
        "facturacion": facturacion,
        "pedidos": pedidos,
        "ticket": facturacion / pedidos if pedidos else None,
        "retraso": entregas["retraso"].mean() * 100 if len(entregas) else None,
    }


def ultimo_mes_completo(clientes_completo, anio=None):
    """Último mes con todos sus datos, mirando el dataset COMPLETO (no el filtrado).
    Con filtro de año, como mucho diciembre de ese año."""
    fecha_max = clientes_completo["fecha_compra"].max()
    mes = (fecha_max + pd.Timedelta(days=1)).to_period("M") - 1
    if anio is not None:
        mes = min(mes, pd.Period(f"{anio}-12", freq="M"))
    return mes


def del_mes(df, mes):
    """Filas cuya compra cae en ese mes."""
    return df[df["fecha_compra"].dt.to_period("M") == mes]


def compacto(valor):
    """Número redondeado para leer de un vistazo: 15739137 -> '15,7 M', 98207 -> '98 mil', 160.26 -> '160'."""
    if round(valor / 1_000) >= 1_000:  # se decide con el valor ya redondeado (999.950 -> '1,0 M')
        return f"{numero(valor / 1_000_000, 1)} M"
    if round(valor) >= 1_000:
        return f"{numero(valor / 1_000)} mil"
    return numero(valor)


def con_signo(texto, valor):
    """Añade '+' a las variaciones positivas (las negativas ya llevan '-')."""
    return f"+{texto}" if valor > 0 else texto


def variacion_pct(actual, anterior):
    """Variación relativa en %, o None si no hay con qué comparar."""
    if actual is None or not anterior:  # anterior None o 0: no se puede dividir
        return None
    cambio = (actual / anterior - 1) * 100
    return con_signo(f"{numero(cambio, 1)} %", cambio)


def variacion_pp(actual, anterior):
    """Diferencia en puntos porcentuales entre dos porcentajes, o None si falta alguno."""
    if actual is None or anterior is None:
        return None
    cambio = actual - anterior
    return con_signo(f"{numero(cambio, 1)} pp", cambio)


# ---------- Página ----------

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

# Datos sobre los que se calculan los KPIs. Cuando estén los filtros (#18), aquí irán los filtrados.
clientes = datos["clientes_actividad"]
entregas = datos["entregas_retrasos"]
anio_filtro = None

if clientes.empty:
    st.info("No hay pedidos para este filtro.")
    st.stop()

total = calcular_kpis(clientes, entregas)
mes = ultimo_mes_completo(datos["clientes_actividad"], anio_filtro)
actual = calcular_kpis(del_mes(clientes, mes), del_mes(entregas, mes))
anterior = calcular_kpis(del_mes(clientes, mes - 1),
                         del_mes(entregas, mes - 1))

# Flechas solo si los dos meses tienen pedidos suficientes para que el % signifique algo
comparable = (actual["pedidos"] >= MINIMO_PEDIDOS_MES
              and anterior["pedidos"] >= MINIMO_PEDIDOS_MES)

# Qué significan los números, ANTES de leerlos (revisión de Esra en la #41):
# el valor es el total del periodo; la flecha, solo el último mes completo frente al anterior
primer_anio, ultimo_anio = clientes["anio"].min(), clientes["anio"].max()
if primer_anio == ultimo_anio:
    periodo = str(primer_anio)
else:
    periodo = f"{primer_anio} a {ultimo_anio}"
explicacion = f"Totales de {periodo}"
mes_texto = f"{MESES[mes.month - 1]} {mes.year}"
anterior_texto = f"{MESES[(mes - 1).month - 1]} {(mes - 1).year}"
if comparable:
    explicacion += f" · flechas: {mes_texto} frente a {anterior_texto}"
else:
    explicacion += (f" · sin flechas: {mes_texto} o {anterior_texto} "
                    f"tiene menos de {MINIMO_PEDIDOS_MES} pedidos")
st.markdown(explicacion + ".")

# Fila de KPIs: un número primero (norma 1), comparado con el mes anterior (norma 2)
col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Facturación", f"R$ {compacto(total['facturacion'])}",
    delta=variacion_pct(actual["facturacion"],
                        anterior["facturacion"]) if comparable else None,
    help=f"R$ {numero(total['facturacion'], 2)} (sin pedidos cancelados ni indisponibles)",
)
col2.metric(
    "Pedidos", compacto(total["pedidos"]),
    delta=variacion_pct(actual["pedidos"], anterior["pedidos"]) if comparable else None,
    help=f"{numero(total['pedidos'])} pedidos",
)
col3.metric(
    "Ticket medio", f"R$ {compacto(total['ticket'])}",
    delta=variacion_pct(actual["ticket"], anterior["ticket"]) if comparable else None,
    help=f"R$ {numero(total['ticket'], 2)} = facturación / pedidos",
)
col4.metric(
    "Entregas con retraso",
    f"{numero(total['retraso'], 1)} %" if total["retraso"] is not None else "n/d",
    delta=variacion_pp(actual["retraso"], anterior["retraso"]) if comparable else None,
    delta_color="inverse",  # subir es malo: en rojo
    help=(f"{numero(total['retraso'], 2)} % de {numero(len(entregas))} pedidos entregados"
          if total["retraso"] is not None else "No hay pedidos entregados con este filtro"),
)
