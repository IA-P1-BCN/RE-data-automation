from pathlib import Path

import pandas as pd
from sqlalchemy import text

from src.config import get_engine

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
    """Ejecuta todas las consultas de queries/ y guarda un CSV por cada una.

    Devuelve un diccionario {nombre_dataset: DataFrame}.
    """
    queries = listar_queries()
    if not queries:
        raise FileNotFoundError(f"No hay archivos .sql en {CARPETA_QUERIES}")

    engine = get_engine()
    resultados = {}

    for ruta_sql in queries:
        nombre = ruta_sql.stem
        df = extraer(engine, ruta_sql)

        # TODO (#9): validar el grano aquí, ANTES de guardar el CSV

        ruta_csv = guardar_csv(df, nombre)
        print(f"  OK {nombre}: {len(df):,} filas -> {ruta_csv.relative_to(RAIZ)}")
        resultados[nombre] = df

    return resultados
