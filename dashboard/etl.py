"""Botón para volver a ejecutar el ETL desde el dashboard (#21).

Uso en app.py (antes de cargar los datos):
    mostrar_boton_etl(cargar_datos)
"""
import subprocess
import sys
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
RUTA_MAIN = RAIZ / "main.py"
TIEMPO_MAXIMO = 600  # segundos: si MySQL se queda colgado, no esperar para siempre


def ejecutar_etl():
    """Lanza `python main.py` en un proceso aparte y devuelve (ok, mensaje).

    sys.executable: el mismo Python que ejecuta el dashboard (el del .venv, con pandas y sqlalchemy).
    capture_output: recoge lo que main.py escribe con print, en vez de sacarlo por la terminal.
    """
    try:
        proceso = subprocess.run(
            [sys.executable, str(RUTA_MAIN)], cwd=RAIZ,
            capture_output=True, text=True, encoding="utf-8", timeout=TIEMPO_MAXIMO,
        )
    except subprocess.TimeoutExpired:
        return False, f"El ETL ha tardado más de {TIEMPO_MAXIMO // 60} minutos y se ha detenido."

    lineas = [linea.strip()
              for linea in proceso.stdout.splitlines() if linea.strip()]
    if proceso.returncode == 0:
        # "Listo: 4 CSV en output/ ..."
        return True, lineas[-1] if lineas else "ETL terminado."

    # main.py explica el error en dos líneas: "ERROR: ..." y "Detalle: ...".
    # Si no están (un fallo que main.py no controla), la última línea de stderr.
    explicacion = [linea for linea in lineas if linea.startswith(
        ("ERROR:", "Detalle:"))]
    if explicacion:
        return False, "\n\n".join(explicacion)
    errores = proceso.stderr.strip().splitlines()
    return False, errores[-1] if errores else "El ETL ha fallado sin dar ningún mensaje."


def _empezar():
    """Callback del botón: se ejecuta ANTES del rerun, así el botón ya sale desactivado."""
    st.session_state["etl_en_marcha"] = True


def mostrar_boton_etl(cargar_datos):
    """Botón 'Actualizar datos' en la barra lateral.

    Al pulsarlo: botón desactivado, spinner mientras corre el ETL, caché limpia y la página se
    vuelve a dibujar con los CSV nuevos. El resultado (éxito o error) se muestra debajo del botón.
    """
    en_marcha = st.session_state.get("etl_en_marcha", False)
    st.sidebar.button("Actualizar datos", icon=":material/refresh:", on_click=_empezar,
                      disabled=en_marcha, width="stretch",
                      help="Vuelve a ejecutar el ETL (MySQL -> output/) y recarga el dashboard")

    if en_marcha:
        with st.sidebar, st.spinner("Ejecutando el ETL..."):
            ok, mensaje = ejecutar_etl()
        if ok:
            cargar_datos.clear()  # la próxima llamada vuelve a leer los CSV
        st.session_state["etl_en_marcha"] = False
        st.session_state["etl_resultado"] = (ok, mensaje)
        st.rerun()  # redibuja todo con el botón activo y los datos nuevos

    # Resultado de la última ejecución: se enseña una vez (pop) y desaparece en la siguiente interacción
    resultado = st.session_state.pop("etl_resultado", None)
    if resultado:
        ok, mensaje = resultado
        (st.sidebar.success if ok else st.sidebar.error)(mensaje)
