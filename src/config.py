import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from urllib.parse import quote_plus

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

def get_engine():
    # Comprobar que el .env tiene todas las variables
    variables = {
        "DB_USER": DB_USER,
        "DB_PASSWORD": DB_PASSWORD,
        "DB_HOST": DB_HOST,
        "DB_PORT": DB_PORT,
        "DB_NAME": DB_NAME,
    }
    faltan = [nombre for nombre, valor in variables.items() if not valor]
    if faltan:
        raise ValueError(f"Faltan variables en el .env: {', '.join(faltan)}")
    
    url = (
       f"mysql+mysqlconnector://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
       f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)
    engine = create_engine(url)
    return engine
  