from pathlib import Path

import pandas as pd
from sqlalchemy import text

from src.config import get_engine
from src.validacion import validar_datos
from src.formato import numero

# Rutas del proyecto (fijas, funcionan desde cualquier carpeta)
RAIZ = Path(__file__).resolve().parent.parent
CARPETA_QUERIES = RAIZ / "queries"
CARPETA_OUTPUT = RAIZ / "output"


def listar_queries():
    """Devuelve la lista de archivos .sql de la carpeta queries/, ordenada por nombre."""
    return sorted(CARPETA_QUERIES.glob("*.sql"))


def extraer(engine, ruta_sql):
    """Lee una consulta .sql, la ejecuta en MySQL y devuelve un DataFrame."""
    sql = ruta_sql.read_text(encoding="utf-8")
    return pd.read_sql(text(sql), engine)


def guardar_csv(df, nombre):
    """Guarda el DataFrame en output/<nombre>.csv y devuelve la ruta."""
    CARPETA_OUTPUT.mkdir(exist_ok=True)
    ruta = CARPETA_OUTPUT / f"{nombre}.csv"
    df.to_csv(ruta, index=False, encoding="utf-8")
    return ruta


def ejecutar_etl():
    """Ejecuta todas las consultas de queries/, valida los datos y guarda un CSV por cada una.

    Si alguna validación falla, lanza ValueError y no se guarda ningún CSV.
    Devuelve un diccionario {nombre_dataset: DataFrame}.
    """
    queries = listar_queries()
    if not queries:
        raise FileNotFoundError(f"No hay archivos .sql en {CARPETA_QUERIES}")

    engine = get_engine()

    # 1. Extraer todos los datasets
    resultados = {}
    for ruta_sql in queries:
        print(f"  Extrayendo {ruta_sql.stem}...")
        resultados[ruta_sql.stem] = extraer(engine, ruta_sql)

    # 2. Validar todo ANTES de guardar: si algo falla, output/ conserva los últimos datos buenos
    validar_datos(resultados, engine)
    print("  OK validaciones (grano, facturación y artículos)")

    # 3. Guardar los CSV
    for nombre, df in resultados.items():
        ruta_csv = guardar_csv(df, nombre)
        print(
            f"  OK {nombre}: {numero(len(df))} filas -> {ruta_csv.relative_to(RAIZ)}")

    return resultados
