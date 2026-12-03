import sys
from pathlib import Path

import pandas as pd

# Añadir la raíz del proyecto al path para poder importar src/
sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.config import get_engine

engine = get_engine()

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