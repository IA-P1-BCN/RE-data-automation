import pandas as pd
import plotly.express as px

COLOR_PRINCIPAL = "#012169"  # azul de la bandera de Brasil (estados)
COLOR_SECUNDARIO = "#1b7f79" # verde azulado (ciudades)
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
    fig.update_layout(width=700, height=300, font=dict(color=COLOR_TEXTO, size=14))
    return fig


def _porcentaje(valores, total):
    """Convierte importes en texto de porcentaje con coma decimal: "37,4 %"."""
    return (valores / total * 100).round(1).astype(str).str.replace(".", ",") + " %"


def _estilo_barras(fig, orden, max_x, height=500):
    """Estilo común de las barras horizontales (mismo aspecto en todos los gráficos)."""
    fig.update_traces(
        textposition="outside",
        texttemplate="<b>%{text}</b>",  # % en negrita
        hovertemplate="%{y}: R$ %{x:,.2f}<extra></extra>",
    )
    # El mayor arriba (Plotly dibuja la primera categoría abajo, por eso se invierte)
    fig.update_yaxes(categoryorder="array", categoryarray=list(orden)[::-1])
    # Un poco de espacio a la derecha para que quepa el % de la barra más larga
    fig.update_xaxes(range=[0, max_x * 1.15])
    # Gráfico estrecho, barras gruesas y sin leyenda
    fig.update_layout(width=700, height=height, bargap=0.15, showlegend=False)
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

    principales["porcentaje"] = _porcentaje(principales["total_pagado"], por_estado["total_pagado"].sum())

    fig = px.bar(
        principales,
        x="total_pagado",
        y="estado",
        orientation="h",
        text="porcentaje",
        color="grupo",
        color_discrete_map={"ranking": COLOR_PRINCIPAL, "otros": COLOR_OTROS},
        title="Facturación por estado",
        labels={"total_pagado": "Facturación (R$)", "estado": "Estado"},
    )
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

    fig = px.bar(
        principales,
        x="total_pagado",
        y="etiqueta",
        orientation="h",
        text="porcentaje",
        title=f"Top {top} ciudades por facturación",
        labels={"total_pagado": "Facturación (R$)", "etiqueta": "Ciudad"},
    )
    fig.update_traces(marker_color=COLOR_SECUNDARIO)
    return _estilo_barras(fig, principales["etiqueta"], principales["total_pagado"].max())
