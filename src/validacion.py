"""Validaciones del ETL: comprueban que los datos son correctos antes de guardar los CSV."""
from sqlalchemy import text
from src.formato import numero

class ValidacionError(ValueError):
    """Los datos generados por el ETL no superan una validación (grano, facturación o artículos)."""

# Clave del grano de cada dataset (nombre del archivo .sql sin extensión).
# Siempre una lista, aunque sea de una sola columna, para tratarlas todas igual.
CLAVES_GRANO = {
    "clientes_actividad": ["order_id"],
    "catalogo_productos": ["categoria", "anio_mes"],
    "vendedores": ["seller_id", "anio"],
    "entregas_retrasos": ["order_id"],
}

# Mismo filtro de estados que las queries del ETL, para comparar lo mismo en los dos lados
FILTRO_ESTADOS = "o.order_status NOT IN ('canceled', 'unavailable')"

# Validación 2: total de pagos directamente de order_payments (camino simple, sin agregados intermedios)
SQL_TOTAL_PAGOS = f"""
    SELECT ROUND(SUM(p.payment_value), 2) AS total_pagos
    FROM order_payments AS p
    JOIN orders AS o
        ON p.order_id = o.order_id
    WHERE {FILTRO_ESTADOS}
"""
# Validación 3: nº de artículos directamente de order_items (una fila = un artículo)
SQL_TOTAL_ARTICULOS = f"""
    SELECT COUNT(*) AS total_articulos
    FROM order_items AS i
    JOIN orders AS o
        ON i.order_id = o.order_id
    WHERE {FILTRO_ESTADOS}
"""

# Datasets cuya suma de n_articulos debe coincidir con order_items
DATASETS_ARTICULOS = ["catalogo_productos", "vendedores"]

# Validación 4 (aviso): pedidos entregados sin fecha de entrega (quedan fuera de entregas_retrasos)
SQL_ENTREGADOS_SIN_FECHA = """
    SELECT COUNT(*) AS n_sin_fecha
    FROM orders
    WHERE order_status = 'delivered'
      AND order_delivered_customer_date IS NULL
"""

# Tolerancia al comparar importes: un céntimo (las sumas de float no son exactas)
TOLERANCIA = 0.01

def validar_grano(nombre, df):
    """Validación 1: no hay filas duplicadas en la clave del grano."""
    if nombre not in CLAVES_GRANO:
        raise ValidacionError(
            f"Validación 1 (grano): el dataset '{nombre}' no tiene clave definida en CLAVES_GRANO. "
            f"Añádela antes de ejecutar el ETL."
        )

    clave = CLAVES_GRANO[nombre]
    n_duplicados = df.duplicated(subset=clave).sum()

    if n_duplicados > 0:
        raise ValidacionError(
            f"Validación 1 (grano): {nombre} tiene {numero(n_duplicados)} filas duplicadas "
            f"en la clave {clave} (de {numero(len(df))} filas)."
        )

def validar_facturacion(df_clientes, engine):
    """Validación 2: SUM(total_pagado) de clientes_actividad = total de order_payments."""
    with engine.connect() as conexion:
        esperado = float(conexion.execute(text(SQL_TOTAL_PAGOS)).scalar())

    obtenido = float(df_clientes["total_pagado"].sum())
    diferencia = obtenido - esperado

    if abs(diferencia) >= TOLERANCIA:
        raise ValidacionError(
            f"Validación 2 (facturación = pagos): esperado R$ {numero(esperado, 2)}, "
            f"obtenido R$ {numero(obtenido, 2)}, diferencia R$ {numero(diferencia, 2)}."
        )

def total_articulos_bd(engine):
    """Nº de artículos en order_items con el filtro de estados (referencia de la validación 3)."""
    with engine.connect() as conexion:
        return int(conexion.execute(text(SQL_TOTAL_ARTICULOS)).scalar())


def validar_articulos(nombre, df, esperado):
    """Validación 3: SUM(n_articulos) del dataset = nº de artículos en order_items."""
    obtenido = int(df["n_articulos"].sum())

    if obtenido != esperado:
        raise ValidacionError(
            f"Validación 3 (no se pierden artículos): {nombre} suma {numero(obtenido)} artículos, "
            f"esperado {numero(esperado)}, diferencia {numero(obtenido - esperado)}."
        )


def avisar_entregados_sin_fecha(engine):
    """Validación 4 (aviso, no detiene el ETL): pedidos delivered sin fecha de entrega."""
    with engine.connect() as conexion:
        n_sin_fecha = int(conexion.execute(
            text(SQL_ENTREGADOS_SIN_FECHA)).scalar())

    if n_sin_fecha > 0:
        print(
            f"  AVISO: {n_sin_fecha} pedidos 'delivered' no tienen fecha de entrega. "
            f"Quedan fuera de entregas_retrasos y del % de retrasos."
        )
    return n_sin_fecha


def validar_datos(resultados, engine):
    """Ejecuta todas las validaciones sobre {nombre: DataFrame}.

    Lanza ValueError en la primera que falle (validaciones 1 a 3).
    La validación 4 solo avisa.
    """
    # 1. Grano: sin duplicados en la clave de cada dataset
    for nombre, df in resultados.items():
        validar_grano(nombre, df)

    # 2. Facturación = pagos
    validar_facturacion(resultados["clientes_actividad"], engine)

    # 3. No se pierden artículos (la referencia se consulta una sola vez)
    esperado = total_articulos_bd(engine)
    for nombre in DATASETS_ARTICULOS:
        validar_articulos(nombre, resultados[nombre], esperado)

    # 4. Aviso: pedidos entregados sin fecha de entrega
    avisar_entregados_sin_fecha(engine)
