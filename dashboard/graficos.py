import html
import json
import unicodedata
from functools import lru_cache
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

COLOR_PRINCIPAL = "#012169"  # azul de la bandera de Brasil (estados)
COLOR_SECUNDARIO = "#1b7f79" # verde azulado (ciudades)
COLOR_SUAVE_AZUL = "#b3c7e6"  # azul claro (estados que no se destacan)
COLOR_SUAVE_VERDE = "#a9d6c9" # verde suave (ciudades que no se destacan)
COLOR_AMARILLO_SUAVE = "#f5d76e"  # amarillo de la bandera de Brasil, suavizado (tabla)
COLOR_OTROS = "#b8bec9"      # gris: "Otros" no forma parte del ranking
COLOR_TEXTO = "#1a1a1a"      # casi negro, para que textos y números se lean bien

# Sigla → nombre de los 27 estados de Brasil (también sirve para el mapa, #20)
NOMBRES_ESTADOS = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas",
    "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo",
    "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul",
    "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná",
    "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
    "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina",
    "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
}


def _sin_acentos(texto):
    """'São Paulo' -> 'sao paulo'."""
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)).lower()


_ESTADOS_SIN_ACENTOS = {_sin_acentos(nombre): nombre for nombre in NOMBRES_ESTADOS.values()}


def _nombre_ciudad(ciudad):
    """'rio de janeiro' -> 'Rio de Janeiro' (las partículas de/do/da/del/d... en minúscula)."""
    # Los datos de ciudad no tienen acentos: si la ciudad se llama como un estado
    # ("sao paulo"), se usa el nombre del estado ("São Paulo"), igual que en el otro gráfico.
    if ciudad in _ESTADOS_SIN_ACENTOS:
        return _ESTADOS_SIN_ACENTOS[ciudad]
    minusculas = {"de", "do", "da", "dos", "das", "del", "d", "e"}
    palabras = ciudad.split()
    return " ".join(p if (i > 0 and p in minusculas) else p.capitalize() for i, p in enumerate(palabras))


def _grafico_vacio(titulo):
    """Figura sin datos con un aviso, para filtros que no devuelven ningún pedido."""
    fig = px.bar(title=titulo)
    fig.add_annotation(text="No hay datos para este filtro", showarrow=False,
                       font=dict(size=18, color=COLOR_TEXTO))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(width=700, height=300, font=dict(color=COLOR_TEXTO, size=14),
                      title_x=0.5, title_xanchor="center", title_font_size=22)
    return fig


def _formato_reales(valor):
    """Importe redondeado y legible: 15739137 -> 'R$ 15,7 M', 52300 -> 'R$ 52 mil'."""
    # La unidad se elige con el valor ya redondeado: 999.950 sería "1000 mil" -> "1,0 M"
    if round(valor / 1_000) >= 1_000:
        return f"R$ {valor / 1_000_000:.1f} M".replace(".", ",")
    if round(valor) >= 1_000:
        return f"R$ {valor / 1_000:.0f} mil"
    return f"R$ {valor:.0f}"


def _porcentaje(valores, total):
    """Convierte importes en texto de porcentaje con coma decimal: "37,4 %"."""
    return (valores / total * 100).round(1).astype(str).str.replace(".", ",") + " %"


def _estilo_barras(fig, orden, max_x, height=600):
    """Estilo común de las barras horizontales (mismo aspecto en todos los gráficos)."""
    fig.update_traces(
        textposition="outside",
        texttemplate="<b>%{text}</b>",  # % en negrita
        hovertemplate="%{y}: R$ %{x:,.0f}<extra></extra>",
        cliponaxis=False,  # el % de la barra más larga puede salir del área del gráfico sin cortarse
    )
    # El mayor arriba (Plotly dibuja la primera categoría abajo, por eso se invierte)
    fig.update_yaxes(categoryorder="array", categoryarray=list(orden)[::-1])
    # Un poco de espacio a la derecha para que quepa el % de la barra más larga
    fig.update_xaxes(range=[0, max_x * 1.22])
    # Gráfico estrecho, barras gruesas y sin leyenda
    fig.update_layout(width=900, height=height, bargap=0.15, showlegend=False)
    # Título centrado
    fig.update_layout(title_x=0.5, title_xanchor="center", title_font_size=22)
    # Textos oscuros y un poco más grandes (títulos, ejes y etiquetas)
    fig.update_layout(font=dict(color=COLOR_TEXTO, size=15))
    # Formato español en tooltips y ejes: coma decimal y punto de miles (R$ 1.234.567,89)
    fig.update_layout(separators=",.")
    fig.update_xaxes(tickfont=dict(color=COLOR_TEXTO))
    # Nombres de estados/ciudades un poco más grandes
    fig.update_yaxes(tickfont=dict(color=COLOR_TEXTO, size=17))
    # Sin títulos de ejes: el título del gráfico ya dice qué se muestra
    fig.update_xaxes(title=None)
    fig.update_yaxes(title=None)
    return fig


def grafico_ingresos_estado(df, top=10):
    """Barras horizontales: facturación de los `top` estados principales + 'Otros' en gris."""
    if df.empty:
        return _grafico_vacio("Facturación por estado")
    por_estado = (
        df.groupby("estado", as_index=False)["total_pagado"].sum()
        .sort_values("total_pagado", ascending=False)
    )

    # Los `top` estados por separado y el resto sumado en una sola barra "Otros"
    principales = por_estado.head(top).copy()
    principales["grupo"] = "ranking"
    # Etiqueta legible: "Minas Gerais (MG)"
    principales["estado"] = principales["estado"].map(
        lambda sigla: f"{NOMBRES_ESTADOS.get(sigla, sigla)} ({sigla})"
    )
    resto = por_estado.iloc[top:]
    if len(resto) > 0:
        otros = pd.DataFrame({
            "estado": [f"Otros ({len(resto)} estados)"],
            "total_pagado": [resto["total_pagado"].sum()],
            "grupo": ["otros"],
        })
        principales = pd.concat([principales, otros], ignore_index=True)

    total = por_estado["total_pagado"].sum()
    principales["porcentaje"] = _porcentaje(principales["total_pagado"], total)

    # Título con la conclusión (se recalcula con los filtros)
    sigla_top = por_estado["estado"].iloc[0]
    pct_top = por_estado["total_pagado"].iloc[0] / total * 100
    nombre_top = NOMBRES_ESTADOS.get(sigla_top, sigla_top)
    if len(por_estado) == 1:
        # Con el filtro de un solo estado, "genera el 100 %" no aporta nada
        titulo = f"{nombre_top} ({sigla_top}): {_formato_reales(total)} de facturación"
    else:
        # Con la sigla, como en el gráfico de ciudades: "São Paulo (SP)"
        titulo = f"{nombre_top} ({sigla_top}) genera el {pct_top:.0f} % de la facturación"
    # Subtítulo: deja claro que es POR ESTADO (al lado del de ciudades los títulos se parecen)
    titulo += "<br><sup><b>Por estado</b> del cliente</sup>"

    fig = px.bar(
        principales,
        x="total_pagado",
        y="estado",
        orientation="h",
        text="porcentaje",
        title=titulo,
    )
    # Color solo para destacar: el primero azul oscuro, el resto azul claro y "Otros" gris
    colores = [
        COLOR_OTROS if grupo == "otros" else (COLOR_PRINCIPAL if i == 0 else COLOR_SUAVE_AZUL)
        for i, grupo in enumerate(principales["grupo"])
    ]
    fig.update_traces(marker_color=colores)
    return _estilo_barras(fig, principales["estado"], principales["total_pagado"].max())


def grafico_ingresos_ciudad(df, top=10):
    """Barras horizontales: las `top` ciudades con más facturación."""
    if df.empty:
        return _grafico_vacio(f"Top {top} ciudades por facturación")
    # Agrupar por ciudad Y estado: hay ciudades con el mismo nombre en estados distintos
    por_ciudad = (
        df.groupby(["ciudad", "estado"], as_index=False)["total_pagado"].sum()
        .sort_values("total_pagado", ascending=False)
    )
    principales = por_ciudad.head(top).copy()
    # Etiqueta legible: "Sao Paulo (SP)"
    principales["etiqueta"] = principales["ciudad"].map(_nombre_ciudad) + " (" + principales["estado"] + ")"
    # % sobre la facturación total de los datos recibidos (con filtro de estado, sobre ese estado)
    principales["porcentaje"] = _porcentaje(principales["total_pagado"], df["total_pagado"].sum())

    # Título con la conclusión (se recalcula con los filtros)
    pct_top = principales["total_pagado"].iloc[0] / df["total_pagado"].sum() * 100
    titulo = f"{principales['etiqueta'].iloc[0]} concentra el {pct_top:.0f} % de la facturación"
    titulo += "<br><sup><b>Por ciudad</b> del cliente</sup>"

    fig = px.bar(
        principales,
        x="total_pagado",
        y="etiqueta",
        orientation="h",
        text="porcentaje",
        title=titulo,
    )
    # Color solo para destacar: la primera verde oscuro, el resto verde suave
    colores = [COLOR_SECUNDARIO if i == 0 else COLOR_SUAVE_VERDE for i in range(len(principales))]
    fig.update_traces(marker_color=colores)
    return _estilo_barras(fig, principales["etiqueta"], principales["total_pagado"].max())


def _top_vendedores(df, top=10):
    """Tabla con los `top` vendedores: etiqueta "V1 · Guariba (SP)", facturación, artículos y %."""
    por_vendedor = (
        df.groupby(["seller_id", "estado", "ciudad"], as_index=False)[["facturacion", "n_articulos"]].sum()
        .sort_values("facturacion", ascending=False)
    )
    principales = por_vendedor.head(top).copy()
    principales["etiqueta"] = [
        f"V{i} · {_nombre_ciudad(c)} ({e})"
        for i, (c, e) in enumerate(zip(principales["ciudad"], principales["estado"]), start=1)
    ]
    principales["pct"] = principales["facturacion"] / por_vendedor["facturacion"].sum() * 100
    return principales


def _nombre_categoria(categoria):
    """'health_beauty' -> 'Health beauty' (los nombres vienen en inglés con guiones bajos)."""
    return categoria.replace("_", " ").capitalize()


def grafico_categorias_treemap(df, top=25):
    """Treemap: el área de cada caja es proporcional a la facturación de la categoría.
    Las `top` categorías por separado y el resto agrupado en 'Otros' (gris)."""
    if df.empty:
        return _grafico_vacio("Categorías por facturación")

    por_categoria = (
        df.groupby("categoria", as_index=False)[["facturacion", "n_articulos"]].sum()
        .sort_values("facturacion", ascending=False)
    )
    principales = por_categoria.head(top).copy()
    principales["etiqueta"] = principales["categoria"].map(_nombre_categoria)

    # Título con la conclusión (se recalcula con los filtros)
    pct_top = principales["facturacion"].iloc[0] / por_categoria["facturacion"].sum() * 100
    titulo = f"{principales['etiqueta'].iloc[0]} es la categoría que más factura ({pct_top:.0f} %)"
    resto = por_categoria.iloc[top:]
    if len(resto) > 0:
        otros = pd.DataFrame({
            "etiqueta": [f"Otros ({len(resto)} categorías)"],
            "facturacion": [resto["facturacion"].sum()],
            "n_articulos": [resto["n_articulos"].sum()],
        })
        principales = pd.concat([principales, otros], ignore_index=True)

    # Color solo para destacar (como en las barras): la categoría del título en azul oscuro,
    # las demás en azul suave y "Otros" en gris. El tamaño de la caja ya indica la facturación.
    colores, colores_texto = [], []
    for i, etiqueta in enumerate(principales["etiqueta"]):
        if etiqueta.startswith("Otros"):
            colores.append(COLOR_OTROS)
            colores_texto.append(COLOR_TEXTO)
        elif i == 0:
            colores.append(COLOR_PRINCIPAL)
            colores_texto.append("#eef3f9")  # blanco roto: se lee sobre el azul oscuro sin deslumbrar
        else:
            colores.append(COLOR_SUAVE_AZUL)
            colores_texto.append(COLOR_TEXTO)

    fig = go.Figure(go.Treemap(
        labels=principales["etiqueta"],
        parents=[""] * len(principales),
        values=principales["facturacion"],
        customdata=principales[["n_articulos"]],
        marker=dict(colors=colores, line=dict(color="white", width=2)),
        texttemplate="<b>%{label}</b><br>%{percentRoot:.1%}",
        textfont=dict(color=colores_texto, size=15),
        hovertemplate="<b>%{label}</b><br>R$ %{value:,.0f}<br>%{customdata[0]:,} artículos"
                      "<br>%{percentRoot:.1%} de la facturación<extra></extra>",
        sort=False,  # mantener nuestro orden: de mayor a menor y "Otros" al final
    ))
    fig.update_layout(
        title=titulo + "<br><sup>Tamaño = facturación · precio de los artículos, sin flete ni intereses</sup>",
        width=1000, height=650, margin=dict(t=80, l=10, r=10, b=10),
        title_x=0.5, title_xanchor="center", title_font_size=22,
        font=dict(color=COLOR_TEXTO, size=14), separators=",.",
    )
    return fig


def _miles(numero):
    """1234567 -> '1.234.567' (punto de miles, formato español)."""
    return f"{numero:,.0f}".replace(",", ".")


def _tabla_vendedores_html(tabla, titulo, nota):
    """Tabla en HTML: st.dataframe no permite cambiar tamaño de letra, negrita ni bordes."""
    max_pct = tabla["% del total"].max()
    filas = ""
    for _, f in tabla.iterrows():
        ancho = f["% del total"] / max_pct * 100
        pct = f"{f['% del total']:.1f}".replace(".", ",")
        filas += f"""
        <tr>
          <td class="vend">{html.escape(f['Vendedor'])}</td>
          <td>{html.escape(f['Ciudad'])}</td>
          <td class="num">R$ {_miles(f['Facturación (R$)'])}</td>
          <td class="num">{_miles(f['Artículos'])}</td>
          <td><div class="pct"><div class="barra"><div style="width:{ancho:.0f}%"></div></div>{pct} %</div></td>
        </tr>"""
    return f"""
    <style>
      .tabla-vend {{ width: 900px; font-family: sans-serif; color: {COLOR_TEXTO}; }}
      .tabla-vend .titulo {{ text-align: center !important; font-size: 22px; margin: 0 0 14px; }}
      .tabla-vend table {{ width: 100%; border-collapse: collapse; border: 3px solid {COLOR_PRINCIPAL}; font-size: 17px; }}
      .tabla-vend th {{ background: {COLOR_PRINCIPAL}; color: white; text-align: left; padding: 10px 14px; font-size: 17px; }}
      .tabla-vend th.num, .tabla-vend td.num {{ text-align: right; }}
      .tabla-vend td {{ padding: 9px 14px; border-bottom: 1px solid #d5dbe8; }}
      .tabla-vend td.vend {{ font-weight: 700; font-size: 19px; color: {COLOR_PRINCIPAL}; }}
      .tabla-vend .pct {{ display: flex; align-items: center; gap: 10px; }}
      .tabla-vend .barra {{ flex: 1; height: 14px; background: #f1f1f1; border-radius: 4px; }}
      .tabla-vend .barra div {{ height: 100%; background: {COLOR_AMARILLO_SUAVE}; border-radius: 4px; }}
      .tabla-vend p {{ font-size: 14px; color: #555; margin: 8px 0 0; }}
    </style>
    <div class="tabla-vend">
      <div class="titulo">{titulo}</div>
      <table>
        <tr><th>Vendedor</th><th>Ciudad</th><th class="num">Facturación</th><th class="num">Artículos</th><th>% del total</th></tr>{filas}
      </table>
      <p>{nota}</p>
    </div>"""


def tabla_vendedores_html(df, top=10):
    """Devuelve el HTML de la tabla de los `top` vendedores, con el título-conclusión y la nota.
    Igual que las demás funciones (que devuelven una figura), no pinta nada: en app.py
    se muestra con st.html(tabla_vendedores_html(df))."""
    if df.empty:
        return '<p style="text-align:center; font-size:18px;">No hay datos para este filtro</p>'

    principales = _top_vendedores(df, top)
    total = df.groupby("seller_id")["facturacion"].sum().sort_values(ascending=False)
    n_10 = max(1, round(len(total) * 0.10))
    pct_10 = total.head(n_10).sum() / total.sum() * 100
    n_vendedores = f"{len(total):,}".replace(",", ".")

    tabla = pd.DataFrame({
        "Vendedor": [e.split(" · ")[0] for e in principales["etiqueta"]],
        "Ciudad": [e.split(" · ")[1] for e in principales["etiqueta"]],
        "Facturación (R$)": principales["facturacion"].round(0).astype(int).values,
        "Artículos": principales["n_articulos"].values,
        "% del total": principales["pct"].round(1).values,
    })

    pct_top = principales["facturacion"].sum() / total.sum() * 100
    titulo = f"Los {len(principales)} mayores vendedores generan el {pct_top:.0f} % de la facturación"
    nota = (
        f"Top {len(principales)} de {n_vendedores} vendedores · el 10 % de los vendedores genera el "
        f"{pct_10:.0f} % · precio de los artículos, sin flete ni intereses"
    )
    return _tabla_vendedores_html(tabla, titulo, nota)


DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


# Por debajo de este número de pedidos el patrón es ruido (p. ej. Acre, 81 pedidos): sin conclusión
MINIMO_PEDIDOS_PATRON = 500


def _titulo_dia_hora(tabla):
    """Título con la conclusión del mapa de calor, calculado con los datos (cambia con los filtros).

    - Días: se compara la media de pedidos POR DÍA laborable con la de un día de fin de semana
      (no el % de pedidos entre semana: 5 de 7 días ya darían un 71 % sin ninguna preferencia).
    - Horas: horas punta = las que tienen más pedidos que la media por hora.
    """
    total = tabla.to_numpy().sum()
    if total < MINIMO_PEDIDOS_PATRON:
        return (
            "Pedidos por día y hora"
            f"<br><sup>{_miles(total)} pedidos: pocos datos para sacar un patrón · más oscuro = más pedidos</sup>"
        )

    por_laborable = tabla.loc[0:4].to_numpy().sum() / 5
    por_fin_de_semana = tabla.loc[5:6].to_numpy().sum() / 2
    diferencia = (por_laborable / por_fin_de_semana - 1) * 100 if por_fin_de_semana else 0
    if diferencia >= 10:
        dias = "entre semana"
        detalle_dias = f"un día laborable recibe un {diferencia:.0f} % más de pedidos que uno de fin de semana"
    elif diferencia <= -10:
        dias = "el fin de semana"
        detalle_dias = f"un día de fin de semana recibe un {-diferencia:.0f} % más de pedidos que uno laborable"
    else:
        dias = "cualquier día"
        detalle_dias = "días laborables y fin de semana reciben casi los mismos pedidos"

    por_hora = tabla.sum()
    punta = por_hora[por_hora >= por_hora.mean()].index
    desde, hasta = int(punta.min()), int(punta.max()) + 1
    # "de 9 a 24 h" suena raro: si las horas punta llegan al final del día, "hasta medianoche"
    horas = f"de {desde} a {hasta} h" if hasta < 24 else f"de {desde} h a medianoche"
    pct_horas = tabla.loc[:, desde:hasta - 1].to_numpy().sum() / total * 100

    return (
        f"Se compra más {dias} y {horas}"
        f"<br><sup>{detalle_dias.capitalize()} · el {pct_horas:.0f} % de los pedidos, {horas}</sup>"
    )


def grafico_pedidos_dia_hora(df):
    """Mapa de calor: número de pedidos por día de la semana (filas) y hora de compra
    (columnas). Grano: una fila del dataset = un pedido."""
    titulo_vacio = "Pedidos por día y hora"
    if df.empty:
        return _grafico_vacio(titulo_vacio)

    fechas = pd.to_datetime(df["fecha_compra"])
    tabla = (
        pd.crosstab(fechas.dt.day_of_week, fechas.dt.hour)
        .reindex(index=range(7), columns=range(24), fill_value=0)
    )

    titulo = _titulo_dia_hora(tabla)

    fig = go.Figure(go.Heatmap(
        z=tabla.values,
        x=[f"{h} h" for h in range(24)],
        y=DIAS_SEMANA,
        colorscale=["#e5f5f0", COLOR_SUAVE_VERDE, "#41a89a", COLOR_SECUNDARIO, "#0b4d49"],
        xgap=2, ygap=2,
        showscale=False,
        hovertemplate="%{y} · %{x}<br><b>%{z:,} pedidos</b><extra></extra>",
    ))
    fig.update_yaxes(autorange="reversed", tickfont=dict(size=16, color=COLOR_TEXTO, weight="bold"))  # lunes arriba
    fig.update_xaxes(tickfont=dict(size=14, color=COLOR_TEXTO, weight="bold"), side="bottom", showgrid=False)
    fig.update_layout(
        title=titulo, width=1200, height=560, plot_bgcolor="white",
        margin=dict(t=90, l=10, r=10, b=40),
        title_x=0.5, title_xanchor="center", title_font_size=22,
        font=dict(color=COLOR_TEXTO, size=14), separators=",.",
    )
    return fig


def grafico_clientes_recurrentes(df):
    """Barras 100 % apiladas: clientes que compran una sola vez frente a los que repiten,
    en número de clientes y en facturación. Personas contadas con `customer_unique_id`
    (`customer_id` cambia en cada pedido)."""
    titulo_vacio = "Clientes que repiten compra"
    if df.empty:
        return _grafico_vacio(titulo_vacio)

    por_cliente = df.groupby("customer_unique_id").agg(
        pedidos=("order_id", "nunique"), gasto=("total_pagado", "sum")
    )
    repite = por_cliente["pedidos"] > 1
    pct_clientes = repite.mean() * 100
    pct_facturacion = por_cliente.loc[repite, "gasto"].sum() / por_cliente["gasto"].sum() * 100
    n_clientes = _miles(len(por_cliente))
    # Con el filtro de año, "repetir" es repetir DENTRO de ese año: se dice en el título
    anios = df["anio"].unique()
    periodo = f" en {anios[0]}" if len(anios) == 1 else ""

    filas = ["Clientes", "Facturación"]
    repiten = [pct_clientes, pct_facturacion]
    una_vez = [100 - p for p in repiten]

    def _texto(valores):
        return [f"{v:.0f} %" for v in valores]

    fig = go.Figure()
    fig.add_bar(
        y=filas, x=una_vez, orientation="h", name="Compran una vez",
        marker_color=COLOR_OTROS, text=_texto(una_vez), textposition="inside",
        insidetextanchor="start", textfont=dict(size=17, color=COLOR_TEXTO),
        hovertemplate="Compran una vez · %{y}: %{x:.1f} %<extra></extra>",
    )
    fig.add_bar(
        y=filas, x=repiten, orientation="h", name="Repiten",
        marker_color=COLOR_PRINCIPAL, text=_texto(repiten), textposition="outside",
        textfont=dict(size=17, color=COLOR_PRINCIPAL, weight="bold"),
        hovertemplate="Repiten · %{y}: %{x:.1f} %<extra></extra>",
        cliponaxis=False,
    )
    # Etiquetas de los grupos encima de la primera barra (en lugar de leyenda)
    fig.add_annotation(x=0, y=1.04, xref="x", yref="paper", text="<b>Compran una vez</b>",
                       showarrow=False, xanchor="left", yanchor="bottom",
                       font=dict(size=14, color=COLOR_TEXTO))
    fig.add_annotation(x=100, y=1.04, xref="x", yref="paper", text="<b>Repiten</b>",
                       showarrow=False, xanchor="right", yanchor="bottom",
                       font=dict(size=14, color=COLOR_PRINCIPAL))

    fig.update_yaxes(autorange="reversed", tickfont=dict(size=17, color=COLOR_TEXTO, weight="bold"),
                     title=None)
    fig.update_xaxes(range=[0, 100], visible=False)
    fig.update_layout(
        barmode="stack", bargap=0.35, showlegend=False, plot_bgcolor="white",
        title=(
            f"Solo el {pct_clientes:.0f} % de los clientes vuelve a comprar{periodo}"
            f"<br><sup>{n_clientes} clientes únicos · los que repiten generan el "
            f"{pct_facturacion:.0f} % de la facturación</sup>"
        ),
        width=900, height=380, margin=dict(t=140, l=10, r=60, b=10),
        title_y=0.88, title_yanchor="top",  # aire arriba (separa del gráfico anterior)
        title_x=0.5, title_xanchor="center", title_font_size=22,
        font=dict(color=COLOR_TEXTO, size=15), separators=",.",
    )
    return fig


# GeoJSON de los 27 estados (fuente: click_that_hood, Code for Germany, licencia MIT),
# simplificado a 1 decimal (~11 km, no se nota a este tamaño) para que pese menos: 3,4 MB -> 0,14 MB.
# Importa porque el mapa se envía al navegador en cada cambio de filtro (revisión #43)
RUTA_GEOJSON = Path(__file__).resolve().parent / "data" / "brasil_estados.geojson"
SUDESTE = ["SP", "RJ", "MG", "ES"]


@lru_cache(maxsize=1)
def _geojson_estados():
    """Lee el GeoJSON una sola vez (cada feature tiene id = sigla del estado: 'SP', 'RJ'...)."""
    with open(RUTA_GEOJSON, encoding="utf-8") as f:
        return json.load(f)


def grafico_mapa_estados(df):
    """Mapa coroplético de Brasil: cada estado coloreado según su facturación
    (SUM(total_pagado) de clientes_actividad). Los estados sin pedidos salen con 0."""
    titulo_vacio = "Facturación por estado"
    if df.empty:
        return _grafico_vacio(titulo_vacio)

    por_estado = (
        df.groupby("estado")["total_pagado"].sum()
        .reindex(list(NOMBRES_ESTADOS), fill_value=0)  # los 27 estados, aunque el filtro deje alguno sin pedidos
        .reset_index()
    )
    total = por_estado["total_pagado"].sum()
    por_estado["nombre"] = por_estado["estado"].map(NOMBRES_ESTADOS)
    por_estado["pct"] = _porcentaje(por_estado["total_pagado"], total)
    por_estado["importe"] = por_estado["total_pagado"].map(_formato_reales)

    # Título con la conclusión: peso del Sudeste (o el estado, si el filtro deja solo uno)
    con_pedidos = por_estado[por_estado["total_pagado"] > 0]
    if len(con_pedidos) == 1:
        fila = con_pedidos.iloc[0]
        titulo = f"{fila['nombre']} ({fila['estado']}): {_formato_reales(fila['total_pagado'])} de facturación"
    else:
        pct_sudeste = por_estado.loc[por_estado["estado"].isin(SUDESTE), "total_pagado"].sum() / total * 100
        titulo = (
            f"El Sudeste genera el {pct_sudeste:.0f} % de la facturación"
            "<br><sup>São Paulo, Rio de Janeiro, Minas Gerais y Espírito Santo"
            " · más oscuro = más facturación</sup>"
        )

    # En un mapa el tamaño de cada estado es geográfico, no la facturación: el color es lo único
    # que la muestra (a diferencia del treemap), por eso aquí sí se usa una escala continua.
    maximo = por_estado["total_pagado"].max()
    marcas = [0, maximo / 2, maximo]
    fig = go.Figure(go.Choropleth(
        geojson=_geojson_estados(),
        locations=por_estado["estado"],
        z=por_estado["total_pagado"],
        customdata=por_estado[["nombre", "importe", "pct"]],
        colorscale=[[0, "#e8eef7"], [1, COLOR_PRINCIPAL]],
        zmin=0, zmax=maximo,
        marker_line_color="white", marker_line_width=1,
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]} · %{customdata[2]}<extra></extra>",
        colorbar=dict(
            title=dict(text="Facturación", font=dict(size=14)), thickness=16, len=0.5, x=0.95, y=0.75,
            tickvals=marcas, ticktext=[_formato_reales(m) for m in marcas], outlinewidth=0,
        ),
    ))
    fig.update_geos(fitbounds="locations", visible=False, projection_type="mercator")
    # El mapa ocupa todo el ancho y alto disponibles (la barra de color va encima, a la derecha)
    fig.update_geos(domain=dict(x=[0, 1], y=[0, 1]))
    fig.update_layout(
        title=titulo, width=1100, height=600, margin=dict(t=90, l=0, r=0, b=0),  # 600: cabe en un portátil
        title_x=0.5, title_xanchor="center", title_font_size=22,
        font=dict(color=COLOR_TEXTO, size=14), separators=",.",
    )
    return fig
