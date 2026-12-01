import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

# Leer credenciales del archivo .env
load_dotenv()
url = (
    f"mysql+mysqlconnector://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
)
engine = create_engine(url)

tablas = {
    "olist_customers_dataset.csv": "customers",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "olist_geolocation_dataset.csv": "geolocation",
    "product_category_name_translation.csv": "categoria_traduccion",
}

for archivo, tabla in tablas.items():
    df = pd.read_csv(f"kaggle/{archivo}")
    for c in df.columns:
        if c.endswith(("_date", "_timestamp", "_at")):
            df[c] = pd.to_datetime(df[c])  # las fechas llegan como texto
    df.to_sql(tabla, engine, if_exists="replace", index=False, chunksize=10000)
    print(tabla, len(df))