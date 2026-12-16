# Olist Automation: MySQL → Python → Dashboard

Pipeline automatizado sobre el [dataset público de e-commerce de Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Brasil, 2016-2018): extrae los datos de MySQL con SQL, los valida, los guarda como CSV y los muestra en un dashboard de Streamlit con KPIs, gráficos y filtros.

```
MySQL (tablas de Olist)
   │  queries/*.sql            una consulta por dataset, con el grano definido
   ▼
src/olist_ETL.py               extraer → validar el grano → guardar
   │  src/validacion.py        si una validación falla, no se guarda ningún CSV
   ▼
output/*.csv                   4 datasets listos para el dashboard
   │
   ▼
dashboard/app.py               KPIs, gráficos (Plotly) y filtros de año y estado
```

## Requisitos

- Python 3.12
- MySQL 8 (local o remoto) con un usuario administrador para la carga inicial; el ETL usa [otro de solo lectura](#usuario-de-mysql-para-el-etl)
- Los CSV de Olist descargados de [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

## Instalación

```bash
git clone https://github.com/IA-P1-BCN/RE-data-automation.git
cd RE-data-automation
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Configuración

1. Copia el archivo de ejemplo y completa tus datos de conexión:

   ```bash
   cp .env.example .env
   ```

   | Variable | Qué es |
   |---|---|
   | `DB_USER`, `DB_PASSWORD` | usuario y contraseña de MySQL |
   | `DB_HOST`, `DB_PORT` | servidor y puerto (normalmente `localhost` y `3306`) |
   | `DB_NAME` | nombre de la base de datos, por ejemplo `olist` |
   | `ETL_DESDE_DASHBOARD` | `1` muestra el botón **Actualizar datos** del dashboard; con otro valor o sin ella, está oculto |

   El `.env` está en `.gitignore`: las credenciales no se suben al repositorio. Para la carga inicial, `DB_USER` tiene que ser un usuario que pueda crear tablas; después se cambia por el de solo lectura.

2. Crea la base de datos vacía en MySQL (con el nombre de `DB_NAME`), desde MySQL Workbench o desde la terminal con `mysql -u root -p` (pide la contraseña de MySQL):

   ```sql
   CREATE DATABASE olist;
   ```

## Carga de los datos de Olist (solo la primera vez)

> **Atención:** `cargar_datos.py` **borra y reemplaza** las tablas que ya existan con los mismos nombres (`if_exists="replace"`), sin pedir confirmación. Si en la base de datos de `DB_NAME` tienes otra tabla llamada, por ejemplo, `customers` u `orders`, la perderás. Usa una base de datos solo para este proyecto.

1. Descarga el dataset de Kaggle, crea una carpeta `kaggle/` en la raíz del proyecto (al lado de `main.py`) y descomprime ahí los 9 CSV. La carpeta está en `.gitignore` por su tamaño.
2. Carga las 9 tablas en MySQL desde la raíz del proyecto:

   ```bash
   python scripts/cargar_datos.py
   ```

   Crea las tablas `customers`, `orders`, `order_items`, `order_payments`, `order_reviews`, `products`, `sellers`, `geolocation` y `categoria_traduccion`, con las fechas convertidas a tipo fecha.

   Este script necesita más permisos que el ETL: `SELECT`, `INSERT`, `CREATE` y `DROP` sobre la base de datos.

## Usuario de MySQL para el ETL

El ETL solo lee, así que usa un usuario que solo puede leer las 8 tablas que necesita: si alguien consigue sus credenciales, no puede modificar ni borrar nada. Créalo **después de cargar los datos** (las tablas tienen que existir), con un usuario administrador:

```sql
CREATE USER 'olist_etl'@'localhost' IDENTIFIED BY 'elige_una_contraseña';

GRANT SELECT ON olist.customers            TO 'olist_etl'@'localhost';
GRANT SELECT ON olist.orders               TO 'olist_etl'@'localhost';
GRANT SELECT ON olist.order_items          TO 'olist_etl'@'localhost';
GRANT SELECT ON olist.order_payments       TO 'olist_etl'@'localhost';
GRANT SELECT ON olist.order_reviews        TO 'olist_etl'@'localhost';
GRANT SELECT ON olist.products             TO 'olist_etl'@'localhost';
GRANT SELECT ON olist.sellers              TO 'olist_etl'@'localhost';
GRANT SELECT ON olist.categoria_traduccion TO 'olist_etl'@'localhost';

SHOW GRANTS FOR 'olist_etl'@'localhost';   -- comprobar
```

Después, pon ese usuario y su contraseña en `DB_USER` y `DB_PASSWORD` del `.env`. Si MySQL está en otro servidor, cambia `'localhost'` por el equipo desde el que te conectas. Si una consulta nueva usa `geolocation`, añade su `GRANT`.

## Uso

Los dos comandos se ejecutan desde la raíz del proyecto (`RE-data-automation/`): Streamlit solo lee `.streamlit/config.toml` (los colores y el acceso solo desde este ordenador) en la carpeta donde se lanza. Desde otra carpeta, el dashboard queda abierto a toda la red local.

```bash
# 1. Ejecutar el pipeline: MySQL → validaciones → output/*.csv
python main.py

# 2. Abrir el dashboard
streamlit run dashboard/app.py
```

El dashboard tiene dos filtros en la barra lateral (año y estado del cliente), 4 KPIs comparados con el mes anterior y cinco pestañas: **Evolución**, **Clientes**, **Geografía**, **Vendedores y categorías** y **Resumen** (tabla por estado descargable en CSV). La guía completa está en [`dashboard/README.md`](dashboard/README.md).

Salida de `python main.py` cuando todo va bien:

```
Pipeline Olist: MySQL -> validaciones -> output/

  Extrayendo catalogo_productos...
  Extrayendo clientes_actividad...
  Extrayendo entregas_retrasos...
  Extrayendo vendedores...
  AVISO: 8 pedidos 'delivered' no tienen fecha de entrega. Quedan fuera de entregas_retrasos y del % de retrasos.
  OK validaciones (grano, facturación y artículos)
  OK catalogo_productos: 1.282 filas -> output/catalogo_productos.csv
  OK clientes_actividad: 98.207 filas -> output/clientes_actividad.csv
  OK entregas_retrasos: 96.470 filas -> output/entregas_retrasos.csv
  OK vendedores: 4.254 filas -> output/vendedores.csv

Listo: 4 CSV en output/ (200.213 filas) en 7,1 s.
```

## La automatización

Un solo comando, `python main.py`, rehace todos los datos del dashboard. También se puede lanzar desde el propio dashboard con el botón **Actualizar datos**, si se activa con `ETL_DESDE_DASHBOARD=1` en el `.env` (está oculto por defecto porque no tiene login). Se puede ejecutar tantas veces como haga falta: cada ejecución sobrescribe los CSV, sin duplicar nada.

| Pieza | Qué hace |
|---|---|
| `queries/*.sql` | Una consulta por dataset. El ETL ejecuta todos los `.sql` de la carpeta: para añadir un dataset basta con añadir su consulta (y su clave en `CLAVES_GRANO`). |
| `src/config.py` | Lee el `.env`, comprueba que no falte ninguna variable y crea la conexión a MySQL. |
| `src/olist_ETL.py` | Trabaja en tres fases: **extrae** todos los datasets, los **valida** y solo entonces los **guarda** en `output/`. |
| `src/validacion.py` | Las validaciones del grano (ver más abajo). Si una falla, se detiene el ETL y no se escribe ningún CSV: `output/` conserva los datos de la última ejecución correcta. |
| `main.py` | Punto de entrada: muestra el progreso y el tiempo, y traduce los errores esperados en un mensaje con la acción a seguir. Termina con código 0 si todo va bien y 1 si falla, para poder automatizarlo. |
| `dashboard/app.py` | Lee los CSV una sola vez (caché) y pinta KPIs, gráficos y filtros. Si faltan los CSV, avisa de que hay que ejecutar `python main.py`. |
| `src/registro.py` | Guarda el detalle técnico de los errores en `logs/etl.log`, que no se sube a Git: puede incluir el usuario y el servidor de MySQL. |
| `dashboard/etl.py` | Botón **Actualizar datos** de la barra lateral (oculto por defecto): lanza el mismo `main.py`, limpia la caché y muestra el resultado (o el error) debajo del botón. |

Errores que explica `main.py` (en los de MySQL, el detalle técnico queda en `logs/etl.log`):

| Problema | Mensaje |
|---|---|
| Falta una variable en el `.env` | Copia `.env.example` a `.env` y completa los valores |
| Contraseña incorrecta (MySQL 1045) | Revisa `DB_USER` y `DB_PASSWORD` |
| MySQL no responde (2003) | Comprueba que el servidor está arrancado, `DB_HOST` y `DB_PORT` |
| No se encuentra el servidor (2005) | Revisa `DB_HOST` |
| Faltan permisos (1044, 1142) | Revisa los `GRANT` del usuario |
| La base de datos no existe (1049) | Revisa `DB_NAME` o carga los datos |
| Faltan los `.sql` | Comprueba que `queries/` tiene los archivos |
| Falla una validación | No se ha guardado ningún CSV |

## Estructura del proyecto

```
RE-data-automation/
├── main.py                  punto de entrada del pipeline
├── requirements.txt
├── .env.example             plantilla de la conexión a MySQL
├── queries/                 una consulta SQL por dataset
├── src/
│   ├── config.py            conexión a MySQL a partir del .env
│   ├── olist_ETL.py         extracción, validación y exportación
│   ├── validacion.py        validaciones del grano
│   ├── registro.py          detalle de los errores en logs/etl.log
│   └── formato.py           números en formato español (1.234,56)
├── scripts/
│   └── cargar_datos.py      carga inicial de los CSV de Kaggle en MySQL
├── output/                  CSV generados por el ETL (no se suben a git)
├── logs/                    detalle de los errores (se crea solo, no se sube a git)
├── dashboard/
│   ├── app.py               dashboard de Streamlit
│   ├── graficos.py          funciones de los gráficos (DataFrame → figura)
│   ├── filtros.py           filtros de año y estado de la barra lateral
│   ├── etl.py               botón "Actualizar datos" (vuelve a ejecutar main.py)
│   ├── data/
│   │   └── brasil_estados.geojson   contorno de los 27 estados para el mapa
│   ├── img/                 capturas de la guía del dashboard
│   └── README.md            guía del dashboard
├── docs/
│   └── presentacion.pdf     presentación del proyecto (9 de diciembre)
└── .streamlit/config.toml   colores del dashboard y acceso solo local
```

## Grano y KPIs

### Grano de cada dataset

| Dataset | Cada fila es… | Clave del grano | Tablas |
|---|---|---|---|
| `clientes_actividad` | un pedido | `order_id` | orders, customers, order_items (agregado), order_payments (agregado) |
| `catalogo_productos` | una categoría en un mes | `(categoria, anio_mes)` | order_items, products, categoria_traduccion, orders |
| `vendedores` | un vendedor en un año | `(seller_id, anio)` | order_items, sellers, orders |
| `entregas_retrasos` | un pedido entregado | `order_id` | orders, customers, order_reviews (agregado) |

**Regla:** antes de hacer JOIN, agregamos `order_items`, `order_payments` y `order_reviews` con `GROUP BY order_id`. Si no, un pedido con varios artículos y varios pagos se repite (por ejemplo, 2 artículos × 2 pagos = 4 filas) y la facturación se infla.

`clientes_actividad` tiene grano "un pedido" y no "un cliente" para que funcione el filtro por año. Incluye `customer_unique_id`, que identifica a la persona real (`customer_id` cambia en cada pedido), así el análisis de clientes se hace en el dashboard agrupando por esa columna.

Las columnas `anio` y `anio_mes` de todos los datasets salen de la fecha de compra (`order_purchase_timestamp`), también en `entregas_retrasos`: un pedido comprado en diciembre de 2017 y entregado en enero de 2018 cuenta en 2017.

### KPIs

| KPI | Fórmula | Fuente | Valor |
|---|---|---|---|
| Facturación total | `SUM(total_pagado)` | `clientes_actividad` | R$ 15.739.137 |
| Nº de pedidos | `COUNT(order_id)` | `clientes_actividad` | 98.207 |
| Ticket medio | facturación / nº de pedidos | `clientes_actividad` | R$ 160,26 |
| % entregas con retraso | pedidos con retraso / pedidos entregados | `entregas_retrasos` | 8,11 % |

Valores con el dataset completo, sin filtros del dashboard.

### Decisiones

- **Pedidos excluidos:** quitamos los pedidos `canceled` y `unavailable` (R$ 269.735, el 1,7 % de los pagos) porque no son ventas reales: son pedidos que no se completaron. Se aplica el mismo filtro `order_status NOT IN ('canceled', 'unavailable')` en las cuatro consultas y en la validación. Los pedidos `shipped`, `invoiced`, `processing`, `created` y `approved` se mantienen como ventas en curso.
- **Pedidos sin pago:** hay 1 pedido sin registro en `order_payments`. No lo borramos: usamos `LEFT JOIN` con los pagos agregados y `COALESCE(total_pagado, 0)`.
- **Retraso:** un pedido llega con retraso si `order_delivered_customer_date > order_estimated_delivery_date`. Solo se calcula en pedidos `delivered` con fecha de entrega (7.826 con retraso de 96.470 entregados). Hay 8 pedidos `delivered` sin fecha de entrega: quedan fuera del KPI y el ETL los muestra como aviso de calidad de datos.
- **Categorías:** 610 productos no tienen categoría y 2 categorías (`pc_gamer` y `portateis_cozinha_e_preparadores_de_alimentos`) no tienen traducción. Usamos `COALESCE(nombre_en_inglés, nombre_original, 'sin_categoria')` con `LEFT JOIN` a `categoria_traduccion`, para no perder ningún artículo.
- **Facturación en `catalogo_productos` y `vendedores`:** se calcula con `SUM(price)` (sin flete ni intereses), por eso su total no coincide con la facturación de pagos. Es intencionado.
- **Filtro de estado en el dashboard:** solo afecta a `clientes_actividad` y `entregas_retrasos`, que tienen el estado del cliente. `catalogo_productos` y `vendedores` no lo tienen; el dashboard lo indica con una nota bajo el filtro.

### Validación del grano (en cada ejecución del ETL)

1. **Sin duplicados en la clave del grano** de cada dataset (`order_id`, `(categoria, anio_mes)`, `(seller_id, anio)`).
2. **Facturación = pagos:** `SUM(total_pagado)` de `clientes_actividad` es igual al total de `order_payments` con el mismo filtro de estados (R$ 15.739.137,01).
3. **No se pierden artículos:** `SUM(n_articulos)` en `catalogo_productos` y en `vendedores` es igual al número de filas de `order_items` con el mismo filtro (112.101).
4. **Aviso:** número de pedidos `delivered` sin fecha de entrega (hoy 8).


## Fuentes

- Datos: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle, licencia CC BY-NC-SA 4.0).
- Mapa de los estados de Brasil (`dashboard/data/brasil_estados.geojson`): [click_that_hood](https://github.com/codeforgermany/click_that_hood) de Code for Germany (licencia MIT), simplificado a 1 decimal (de 3,4 MB a 0,14 MB) para que el mapa cargue rápido.

## Equipo

Proyecto en pareja del bootcamp de IA de F5 (Barcelona):

- Esra Kesken ([esrakesken](https://github.com/esrakesken))
- Rita Pereira ([arita-pereira](https://github.com/arita-pereira))

El trabajo se organizó con issues y un tablero Kanban en GitHub; cada cambio entró en `dev` mediante una pull request revisada por la otra persona. La presentación del proyecto está en [`docs/presentacion.pdf`](docs/presentacion.pdf).
