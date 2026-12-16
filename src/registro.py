"""Registro de errores en logs/etl.log: el detalle técnico se guarda ahí y no se muestra en pantalla."""
import logging
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUTA_LOG = RAIZ / "logs" / "etl.log"
VER_LOG = f"guardado en {RUTA_LOG.relative_to(RAIZ).as_posix()}"


def registrar_error(detalle):
    """Añade el detalle de un error, con fecha y hora, a logs/etl.log (ignorado por Git)."""
    logger = logging.getLogger("olist_etl")
    if not logger.handlers:  # Streamlit reutiliza el proceso: sin esto, cada error se escribiría varias veces
        RUTA_LOG.parent.mkdir(exist_ok=True)
        salida = logging.FileHandler(RUTA_LOG, encoding="utf-8")
        salida.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(salida)
        logger.propagate = False  # solo al archivo, no también a la terminal
    logger.error(detalle)
