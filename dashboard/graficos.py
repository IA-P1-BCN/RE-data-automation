import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

COLOR_PRINCIPAL = "#012169"  # azul de la bandera de Brasil (estados)
COLOR_SECUNDARIO = "#1b7f79" # verde azulado (ciudades)
COLOR_SUAVE_AZUL = "#b3c7e6"  # azul claro (estados que no se destacan)
COLOR_SUAVE_VERDE = "#a9d6c9" # verde suave (ciudades que no se destacan)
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


def _nombre_ciudad(ciudad):
    """'rio de janeiro' -> 'Rio de Janeiro' (las partículas de/do/da/del/d... en minúscula)."""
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
    if valor >= 1_000_000:
        return f"R$ {valor / 1_000_000:.1f} M".replace(".", ",")
    if valor >= 1_000:
        return f"R$ {valor / 1_000:.0f} mil"
    return f"R$ {valor:.0f}"


def _porcentaje(valores, total):
    """Convierte importes en texto de porcentaje con coma decimal: "37,4 %"."""
    return (valores / total * 100).round(1).astype(str).str.replace(".", ",") + " %"


def _estilo_barras(fig, orden, max_x, height=500):
    """Estilo común de las barras horizontales (mismo aspecto en todos los gráficos)."""
    fig.update_traces(
        textposition="outside",
        texttemplate="<b>%{text}</b>",  # % en negrita
        hovertemplate="%{y}: R$ %{x:,.0f}<extra></extra>",
    )
    # El mayor arriba (Plotly dibuja la primera categoría abajo, por eso se invierte)
    fig.update_yaxes(categoryorder="array", categoryarray=list(orden)[::-1])
    # Un poco de espacio a la derecha para que quepa el % de la barra más larga
    fig.update_xaxes(range=[0, max_x * 1.15])
    # Gráfico estrecho, barras gruesas y sin leyenda
    fig.update_layout(width=700, height=height, bargap=0.15, showlegend=False)
    # Título centrado
    fig.update_layout(title_x=0.5, title_xanchor="center", title_font_size=22)
    # Textos oscuros y un poco más grandes (títulos, ejes y etiquetas)
    fig.update_layout(font=dict(color=COLOR_TEXTO, size=14))
    # Formato español en tooltips y ejes: coma decimal y punto de miles (R$ 1.234.567,89)
    fig.update_layout(separators=",.")
    fig.update_xaxes(tickfont=dict(color=COLOR_TEXTO))
    # Nombres de estados/ciudades un poco más grandes
    fig.update_yaxes(tickfont=dict(color=COLOR_TEXTO, size=16))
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
        titulo = f"{nombre_top}: {_formato_reales(total)} de facturación"
    else:
        titulo = f"{nombre_top} genera el {pct_top:.0f} % de la facturación"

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

    # Escala de un solo tono: más facturación = azul más oscuro; "Otros" en gris
    escala = px.colors.sample_colorscale(
        [[0, "#c6dbef"], [1, "#08306b"]], list(np.linspace(1, 0, top))
    )
    colores, colores_texto = [], []
    for i, etiqueta in enumerate(principales["etiqueta"]):
        if etiqueta.startswith("Otros"):
            colores.append(COLOR_OTROS)
            colores_texto.append(COLOR_TEXTO)
        else:
            colores.append(escala[i])
            # Texto blanco sobre cajas oscuras y oscuro sobre las claras
            colores_texto.append("white" if i < top * 0.6 else COLOR_TEXTO)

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


def mostrar_tabla_vendedores(df, top=10):
    """Muestra en Streamlit la tabla de los `top` vendedores, con el título-conclusión
    (concentración de la facturación) y la nota de que es sin flete."""
    if df.empty:
        st.info("No hay datos para este filtro")
        return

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

    st.markdown(f"#### El 10 % de los vendedores genera el {pct_10:.0f} % de la facturación")
    st.dataframe(
        tabla,
        hide_index=True,
        width=700,
        column_config={
            "Facturación (R$)": st.column_config.NumberColumn(format="R$ %d"),
            "% del total": st.column_config.ProgressColumn(
                format="%.1f %%", min_value=0, max_value=float(tabla["% del total"].max())
            ),
        },
    )
    st.caption(f"Top {top} de {n_vendedores} vendedores · precio de los artículos, sin flete ni intereses")
