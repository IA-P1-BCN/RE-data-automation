"""Punto de entrada del pipeline: python main.py

Ejecuta el ETL (MySQL -> validaciones -> output/*.csv) y explica los errores esperados.
Termina con código 0 si todo va bien y 1 si algo falla.
"""
import sys
import time

from sqlalchemy.exc import DBAPIError
from pandas.errors import DatabaseError as PandasDatabaseError

from src.olist_ETL import ejecutar_etl
from src.validacion import ValidacionError
from src.formato import numero
from src.registro import VER_LOG, registrar_error

# Errores de MySQL con una causa clara y una acción concreta (código de MySQL -> mensaje)
ERRORES_MYSQL = {
    1045: "Usuario o contraseña incorrectos. Revisa DB_USER y DB_PASSWORD en el .env.",
    1044: "El usuario no tiene acceso a la base de datos. Revisa DB_NAME y los permisos (GRANT) del README.",
    1049: "La base de datos no existe. Revisa DB_NAME en el .env o carga los datos con scripts/cargar_datos.py.",
    1142: "El usuario no puede leer una tabla. Revisa los permisos (GRANT) del README y que los datos estén cargados.",
    2003: "MySQL no responde. Comprueba que el servidor está arrancado y que DB_HOST y DB_PORT del .env son correctos.",
    2005: "No se encuentra el servidor de MySQL. Revisa DB_HOST en el .env.",
}


def duracion(segundos):
    """8.3 -> '8,3 s'; 62.4 -> '1 min 2 s'; 125.9 -> '2 min 6 s'."""
    if round(segundos, 1) < 60:  # se decide con el valor ya redondeado (59.96 -> '1 min 0 s', no '60,0 s')
        return f"{numero(segundos, 1)} s"
    total = round(segundos)  # segundos enteros, redondeados (no truncados)
    return f"{total // 60} min {total % 60} s"


def fallar(mensaje, detalle):
    """Muestra el error en dos líneas (qué hacer y el detalle técnico) y devuelve el código de salida 1."""
    print(f"\nERROR: {mensaje}")
    print(f"  Detalle: {detalle}")
    return 1


def error_original(e):
    """Recorre la cadena de excepciones (pandas -> SQLAlchemy -> MySQL) hasta el error de MySQL, que trae el código."""
    while e is not None and getattr(e, "errno", None) is None:
        e = e.__cause__
    return e


def main():
    print("Pipeline Olist: MySQL -> validaciones -> output/\n")
    inicio = time.perf_counter()

    try:
        resultados = ejecutar_etl()

    # De lo más específico a lo más general: ValidacionError es un ValueError
    except ValidacionError as e:
        return fallar(
            "Los datos no superan una validación. No se ha guardado ningún CSV: "
            "output/ conserva los de la última ejecución correcta.",
            e,
        )
    except ValueError as e:
        return fallar("Falta configuración. Copia .env.example a .env y completa los valores.", e)
    except FileNotFoundError as e:
        return fallar("No se encuentran las queries. Comprueba que queries/ tiene los archivos .sql.", e)
    except (DBAPIError, PandasDatabaseError) as e:
        original = error_original(e) or e
        mensaje = ERRORES_MYSQL.get(
            getattr(original, "errno", 0),  # 0: sin código de MySQL -> mensaje genérico
            "MySQL ha rechazado una query. Revisa el .sql del último 'Extrayendo...'.",
        )
        # El texto de MySQL incluye el usuario y el servidor: va al log, no a la pantalla
        registrar_error(original)
        return fallar(mensaje, VER_LOG)

    filas = sum(len(df) for df in resultados.values())
    print(
        f"\nListo: {len(resultados)} CSV en output/ ({numero(filas)} filas) en {duracion(time.perf_counter() - inicio)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
