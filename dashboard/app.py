"""Dashboard de Olist: streamlit run dashboard/app.py"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Raíz del proyecto, construida desde este archivo
RAIZ = Path(__file__).resolve().parent.parent
# streamlit run dashboard/app.py solo ve la carpeta dashboard/: añadimos la raíz para importar src/
sys.path.insert(0, str(RAIZ))
from src.formato import numero  # noqa: E402 (tiene que ir después del sys.path)
from dashboard.etl import mostrar_boton_etl  # noqa: E402
from dashboard.filtros import aplicar_filtros, mostrar_filtros  # noqa: E402
from dashboard.graficos import (  # noqa: E402
    NOMBRES_ESTADOS, grafico_categorias_treemap, grafico_clientes_recurrentes, grafico_ingresos_ciudad,
    grafico_ingresos_estado, grafico_mapa_estados, grafico_pedidos_dia_hora, tabla_vendedores_html,
)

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
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def marcas_meses(meses):
    """Marcas del eje X en español, una por trimestre: 'ene 2017', 'abr 2017'...
    (Plotly escribe las fechas en inglés: 'Jan 2017'). Con menos de 6 meses (p. ej. 2016,
    sep-dic), una por mes: por trimestre solo saldría 'oct 2016' (revisión #47)."""
    marcas = list(meses) if len(meses) < 6 else [m for m in meses if m.month in (1, 4, 7, 10)]
    return ([m.to_timestamp() for m in marcas],
            [f"{MESES_CORTOS[m.month - 1]} {m.year}" for m in marcas])

# Mínimo de pedidos en un mes para calcular su variación o sus métricas mensuales. Por debajo,
# un solo pedido mueve demasiado el resultado (5 pedidos -> 0 = -100 %; 1 retraso de 1 = 100 %).
# Se usa en tres sitios: flechas de los KPIs, variación del título de los gráficos y meses de
# entregas (por debajo del mínimo quedan como hueco).
MINIMO_PEDIDOS_MES = 30

COLOR_LINEA = "#012169"  # mismo azul que COLOR_PRINCIPAL de graficos.py (Esra)
COLOR_REFERENCIA = "#8a909b"  # gris: líneas de referencia (media), que no compitan con los datos

st.set_page_config(page_title="Olist", layout="wide")

# Estilo de la página: KPIs en tarjetas y pestañas con aspecto de botón (la elegida en azul oscuro).
# Mismos colores que los gráficos: azul oscuro #012169 (COLOR_PRINCIPAL de graficos.py).
ESTILO_PAGINA = """
<style>
[data-testid="stMetric"] {
    background-color: #eaf0f8; border: 1px solid #c9d6ea;
    border-radius: 10px; padding: 14px 18px;
}
[data-testid="stMetricLabel"] p { font-size: 1.05rem; font-weight: 700; color: #012169; }
/* Etiquetas largas ("Entregas con retraso") en dos líneas en vez de cortarse con "..." */
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}
[data-testid="stTab"] {
    background-color: #eaf0f8; border-radius: 8px;
    padding: 8px 14px; margin-right: 0;  /* 5 pestañas en un portátil sin flecha de desplazamiento */
}
[data-testid="stTab"] p { font-size: 1.1rem; font-weight: 700; color: #012169; }
[data-testid="stTab"][aria-selected="true"] { background-color: #012169; }
[data-testid="stTab"][aria-selected="true"] p { color: white; }
/* Aire entre gráficos: cada uno se lee como un bloque separado */
[data-testid="stPlotlyChart"] { margin-bottom: 3rem; }
</style>
"""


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


# ---------- Gráfico de tiempo (#16) ----------


def serie_ventas(clientes):
    """Pedidos y facturación por mes. Grano: un mes. Meses sin ventas = 0."""
    mes_compra = clientes["fecha_compra"].dt.to_period("M")
    serie = clientes.groupby(mes_compra).agg(
        pedidos=("order_id", "size"),
        facturacion=("total_pagado", "sum"),
    )
    # groupby solo crea los meses con pedidos: completamos el calendario
    todos = pd.period_range(serie.index.min(), serie.index.max(), freq="M")
    return serie.reindex(todos, fill_value=0).rename_axis("mes")


def serie_entregas(entregas):
    """Días medios de entrega y % de retraso por mes de compra. Grano: un mes.
    Meses sin entregas o con menos de MINIMO_PEDIDOS_MES: métricas en NaN (hueco en el gráfico)."""
    mes_compra = entregas["fecha_compra"].dt.to_period("M")
    serie = entregas.groupby(mes_compra).agg(
        pedidos=("order_id", "size"),
        dias_entrega=("dias_entrega", "mean"),
        retraso=("retraso", "mean"),
    )
    # proporción 0-1 -> %, como en calcular_kpis()
    serie["retraso"] = serie["retraso"] * 100
    # Pocos pedidos: el mes existe, pero sus métricas no son fiables
    serie.loc[serie["pedidos"] < MINIMO_PEDIDOS_MES,
              ["dias_entrega", "retraso"]] = float("nan")
    # Sin fill_value: un mes sin entregas queda NaN (0 días sería falso) y Plotly deja el hueco
    todos = pd.period_range(serie.index.min(), serie.index.max(), freq="M")
    serie = serie.reindex(todos).rename_axis("mes")
    # Los pedidos sí son 0 de verdad en un mes sin entregas
    serie["pedidos"] = serie["pedidos"].fillna(0).astype(int)
    return serie


def grafico_ventas(serie, mes):
    """Pedidos y facturación por mes en dos paneles con el eje X compartido.
    El título compara el último mes completo con el anterior, igual que las flechas de los KPIs."""
    serie = serie[serie.index <= mes]  # fuera el mes incompleto (sep 2018)

    # Título (norma 3): último mes completo frente al anterior, la misma comparación que los KPIs
    base = mes - 1
    crecimiento = None
    if (mes in serie.index and base in serie.index
            and serie.loc[mes, "pedidos"] >= MINIMO_PEDIDOS_MES
            and serie.loc[base, "pedidos"] >= MINIMO_PEDIDOS_MES):
        crecimiento = variacion_pct(
            serie.loc[mes, "pedidos"], serie.loc[base, "pedidos"])
    if crecimiento:
        titulo = (f"Pedidos en {MESES[mes.month - 1]} {mes.year}: {crecimiento} "
                  f"frente a {MESES[base.month - 1]} {base.year}")
    else:
        titulo = "Pedidos y facturación por mes"

    x = serie.index.to_timestamp()  # Plotly no entiende los Period
    etiquetas = [f"{MESES[p.month - 1]} {p.year}" for p in serie.index]

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1,
                        subplot_titles=("Pedidos", "Facturación (R$)"))
    fig.add_trace(go.Scatter(
        x=x, y=serie["pedidos"], mode="lines", line=dict(color=COLOR_LINEA, width=2.5),
        customdata=list(zip(etiquetas, [numero(v) for v in serie["pedidos"]])),
        hovertemplate="%{customdata[0]}: %{customdata[1]} pedidos<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=x, y=serie["facturacion"], mode="lines", line=dict(color=COLOR_LINEA, width=2.5),
        customdata=list(zip(etiquetas, [numero(v)
                        for v in serie["facturacion"]])),
        hovertemplate="%{customdata[0]}: R$ %{customdata[1]}<extra></extra>",
    ), row=2, col=1)

    # desde 0: no exagera el crecimiento
    fig.update_yaxes(rangemode="tozero", tickformat=",d")
    fig.update_yaxes(tickprefix="R$ ", row=2, col=1)
    fig.update_layout(title=titulo, showlegend=False, height=550,
                      # separators: formato español
                      separators=",.", margin=dict(t=90),
                      font=dict(color="#1a1a1a", size=13))  # ejes y títulos de panel en oscuro (no grises)
    # El tema de Streamlit pone los ejes en gris: el color se fija en los propios ejes
    fig.update_xaxes(tickfont=dict(color="#1a1a1a", size=13))
    valores, textos = marcas_meses(serie.index)
    fig.update_xaxes(tickvals=valores, ticktext=textos)
    fig.update_yaxes(tickfont=dict(color="#1a1a1a", size=13))
    # Títulos como en los demás gráficos: centrados y grandes; los de cada panel, un poco más grandes
    fig.update_layout(title_x=0.5, title_xanchor="center", title_font_size=22)
    for anotacion in fig.layout.annotations:  # títulos de panel; la etiqueta "media" se queda igual
        if not anotacion.text.startswith("media"):
            anotacion.font.size = 16
    return fig


def grafico_entregas(serie, mes, retraso_medio):
    """Días medios de entrega y % de retraso por mes, en dos paneles con el eje X compartido.
    El título compara el % de retraso del último mes completo con el anterior, igual que el KPI."""
    serie = serie[serie.index <= mes]  # fuera el mes incompleto

    # Título: mismo criterio que ventas, en puntos porcentuales. NaN = mes sin datos fiables.
    base = mes - 1
    variacion = None
    if (mes in serie.index and base in serie.index
            and pd.notna(serie.loc[mes, "retraso"]) and pd.notna(serie.loc[base, "retraso"])):
        variacion = variacion_pp(
            serie.loc[mes, "retraso"], serie.loc[base, "retraso"])
    if variacion:
        titulo = (f"Retraso en {MESES[mes.month - 1]} {mes.year}: "
                  f"{numero(serie.loc[mes, 'retraso'], 1)} % de los pedidos "
                  f"({variacion} frente a {MESES[base.month - 1]} {base.year})")
    else:
        titulo = "Tiempos de entrega por mes"

    x = serie.index.to_timestamp()  # Plotly no entiende los Period
    etiquetas = [f"{MESES[p.month - 1]} {p.year}" for p in serie.index]

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1,
                        subplot_titles=("Días medios de entrega", "% de pedidos con retraso"))
    fig.add_trace(go.Scatter(
        x=x, y=serie["dias_entrega"], mode="lines", line=dict(color=COLOR_LINEA, width=2.5),
        customdata=list(zip(etiquetas, [numero(v, 1)
                        for v in serie["dias_entrega"]])),
        hovertemplate="%{customdata[0]}: %{customdata[1]} días<extra></extra>",
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=x, y=serie["retraso"], mode="lines", line=dict(color=COLOR_LINEA, width=2.5),
        customdata=list(zip(etiquetas, [numero(v, 1) for v in serie["retraso"]],
                            [numero(v) for v in serie["pedidos"]])),
        hovertemplate="%{customdata[0]}: %{customdata[1]} % de %{customdata[2]} pedidos<extra></extra>",
    ), row=2, col=1)

    # Referencia: el % global del filtro, el mismo número que el KPI
    if retraso_medio is not None:
        fig.add_hline(y=retraso_medio, line=dict(color=COLOR_REFERENCIA, dash="dash", width=1),
                      annotation_text=f"media {numero(retraso_medio, 1)} %",
                      annotation_position="top left", annotation_font_color=COLOR_REFERENCIA,
                      row=2, col=1)

    fig.update_yaxes(rangemode="tozero")
    fig.update_yaxes(ticksuffix=" %", row=2, col=1)
    fig.update_layout(title=titulo, showlegend=False, height=550,
                      separators=",.", margin=dict(t=90),
                      font=dict(color="#1a1a1a", size=13))  # ejes y títulos de panel en oscuro (no grises)
    # El tema de Streamlit pone los ejes en gris: el color se fija en los propios ejes
    fig.update_xaxes(tickfont=dict(color="#1a1a1a", size=13))
    valores, textos = marcas_meses(serie.index)
    fig.update_xaxes(tickvals=valores, ticktext=textos)
    fig.update_yaxes(tickfont=dict(color="#1a1a1a", size=13))
    # Títulos como en los demás gráficos: centrados y grandes; los de cada panel, un poco más grandes
    fig.update_layout(title_x=0.5, title_xanchor="center", title_font_size=22)
    for anotacion in fig.layout.annotations:  # títulos de panel; la etiqueta "media" se queda igual
        if not anotacion.text.startswith("media"):
            anotacion.font.size = 16
    return fig


# ---------- Tabla resumen (#19) ----------

# Nombres para mostrar (y para el CSV descargado)
COLUMNAS_TABLA = {"nombre": "Estado", "estado": "Sigla", "pedidos": "Pedidos", "clientes": "Clientes",
                  "facturacion": "Facturación (R$)", "retraso": "% con retraso"}


def tabla_estados(clientes, entregas):
    """Resumen por estado. Grano: un estado. Los números se quedan numéricos para que la tabla
    ordene bien; el formato español se aplica solo al mostrarla (con_formato)."""
    ventas = clientes.groupby("estado").agg(
        pedidos=("order_id", "size"),
        # customer_id cambia en cada pedido (decisión #3)
        clientes=("customer_unique_id", "nunique"),
        facturacion=("total_pagado", "sum"),
    ).reset_index()
    # Retraso agregado por estado ANTES del merge: las dos tablas tienen una fila por estado
    retraso = (entregas.groupby("estado")[
               "retraso"].mean() * 100).rename("retraso").reset_index()
    # left: un estado con pedidos pero sin entregas se queda, con el retraso en NaN
    tabla = ventas.merge(retraso, on="estado", how="left")
    tabla.insert(0, "nombre", tabla["estado"].map(NOMBRES_ESTADOS))
    tabla["facturacion"] = tabla["facturacion"].round(2)
    tabla["retraso"] = tabla["retraso"].round(1)
    # norma 7: el ranking ya ordenado
    tabla = tabla.sort_values("facturacion", ascending=False)
    return tabla.rename(columns=COLUMNAS_TABLA)


def con_formato(tabla):
    """Formato español solo para mostrar: los valores de debajo siguen siendo números."""
    return tabla.style.format({
        "Pedidos": numero,
        "Clientes": numero,
        "Facturación (R$)": lambda v: numero(v, 2),
        "% con retraso": lambda v: numero(v, 1),
    }, na_rep="—")


# ---------- Página ----------

mostrar_boton_etl(cargar_datos)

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

st.title("Olist · Comercio electrónico en Brasil (2016-2018)")
st.html(ESTILO_PAGINA)

# Filtros de la barra lateral (#18): todo lo que sigue usa los datos filtrados.
# ultimo_mes_completo() sigue recibiendo datos["clientes_actividad"] SIN filtrar.
anio_filtro, estado_filtro = mostrar_filtros(datos)
filtrados = aplicar_filtros(datos, anio_filtro, estado_filtro)
clientes = filtrados["clientes_actividad"]
entregas = filtrados["entregas_retrasos"]

# Sin pedidos con este filtro (p. ej. 2016 + Amapá): aviso en lo que usa clientes, pero la página
# NO se para (revisión #44): vendedores y catálogo no dependen del filtro de estado y se siguen viendo.
hay_pedidos = not clientes.empty
AVISO_SIN_PEDIDOS = "No hay pedidos de clientes para este filtro."
if not hay_pedidos:
    st.info(AVISO_SIN_PEDIDOS + " La pestaña de vendedores y categorías sigue disponible.")
else:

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

# Gráficos en pestañas, una por tema: la página no se hace eterna y en la presentación
# se puede ir pestaña a pestaña. width="stretch": cada gráfico se adapta al ancho de la pantalla.
st.write("")  # aire entre las tarjetas de KPIs y las pestañas
tab_tiempo, tab_clientes, tab_geo, tab_vendedores, tab_resumen = st.tabs(
    [":material/trending_up: Evolución", ":material/group: Clientes",
     ":material/map: Geografía", ":material/storefront: Vendedores y categorías",
     ":material/table_chart: Resumen"])

with tab_tiempo:
    if not hay_pedidos:
        st.info(AVISO_SIN_PEDIDOS)
    else:
        st.plotly_chart(grafico_ventas(serie_ventas(clientes), mes), width="stretch")

        # Entregas: aviso en lugar de gráfico vacío, sin st.stop() para no cortar el resto de la página
        serie_ent = serie_entregas(entregas) if not entregas.empty else None
        if serie_ent is None or serie_ent["retraso"].isna().all():
            st.info(f"Sin gráfico de entregas: ningún mes llega a {MINIMO_PEDIDOS_MES} "
                    "pedidos entregados con este filtro.")
        else:
            st.plotly_chart(grafico_entregas(serie_ent, mes, total["retraso"]), width="stretch")

        st.caption(
            f"Los gráficos llegan hasta {MESES[mes.month - 1]} {mes.year}, el último mes completo: "
            "los meses con datos incompletos no se muestran. "
            f"En entregas, los meses con menos de {MINIMO_PEDIDOS_MES} pedidos entregados quedan como hueco."
        )

with tab_clientes:
    if not hay_pedidos:
        st.info(AVISO_SIN_PEDIDOS)
    else:
        st.plotly_chart(grafico_pedidos_dia_hora(clientes), width="stretch")
        st.plotly_chart(grafico_clientes_recurrentes(clientes), width="stretch")

with tab_geo:
    if not hay_pedidos:
        st.info(AVISO_SIN_PEDIDOS)
    else:
        # Uno debajo de otro: en dos columnas los títulos no caben en un portátil o un proyector.
        # Con un solo estado elegido, el gráfico de estados repite lo que dice el mapa: se oculta.
        if estado_filtro is None:
            st.plotly_chart(grafico_ingresos_estado(clientes), width="stretch")
        st.plotly_chart(grafico_ingresos_ciudad(clientes), width="stretch")
        st.plotly_chart(grafico_mapa_estados(clientes), width="stretch")

with tab_vendedores:
    vendedores = filtrados["vendedores"]
    catalogo = filtrados["catalogo_productos"]
    if estado_filtro is not None:
        st.caption("El filtro de estado no se aplica aquí: vendedores y catálogo muestran todos los estados.")
    st.html(tabla_vendedores_html(vendedores))
    st.write("")  # aire entre la tabla y el treemap
    st.write("")
    st.plotly_chart(grafico_categorias_treemap(catalogo), width="stretch")

with tab_resumen:
    if not hay_pedidos:
        st.info(AVISO_SIN_PEDIDOS)
    else:
        # Tabla de la #19: un estado por fila, ordenable (los valores siguen siendo números)
        tabla = tabla_estados(clientes, entregas)
        st.dataframe(con_formato(tabla), hide_index=True)
        st.caption(
            "Un cliente que compró desde dos estados cuenta en los dos: "
            "la columna Clientes no se puede sumar para obtener el total."
        )
        # Mismo DataFrame que la tabla: mismas filas y mismos filtros. ; y coma decimal para abrirlo en Excel en español
        st.download_button(
            "Descargar CSV", file_name="resumen_estados.csv", mime="text/csv",
            data=tabla.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        )
