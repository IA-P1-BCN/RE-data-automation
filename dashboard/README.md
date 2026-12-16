# Guía del dashboard de Olist

Dashboard de Streamlit con los KPIs y los gráficos del proyecto. Lee los 4 CSV que genera el ETL en `output/`; no se conecta a MySQL salvo para actualizar los datos con el botón de la barra lateral.

La instalación, el `.env` y la carga inicial de los datos están en el [README principal](../README.md#instalación). Las fórmulas de los KPIs y el grano de cada dataset, en [Grano y KPIs](../README.md#grano-y-kpis).

## Cómo lanzarlo

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python main.py                    # genera los CSV en output/ (solo si no existen o quieres datos nuevos)
streamlit run dashboard/app.py    # abre el dashboard en http://localhost:8501
```

Lánzalo **desde la raíz**: Streamlit lee `.streamlit/config.toml` en la carpeta desde la que se ejecuta. Ahí están los colores y `address = "localhost"`, que hace que el dashboard solo se abra desde tu ordenador. Desde otra carpeta salen los colores por defecto y **cualquiera en la misma wifi puede abrirlo**.

**Si faltan los CSV**, el dashboard muestra un aviso con los archivos que faltan y no dibuja nada más. Hay dos formas de generarlos:

- Ejecutar `python main.py` en la terminal y recargar la página.
- Pulsar **Actualizar datos** en la barra lateral, si está activado. Ejecuta el mismo ETL (unos 8 segundos), y al terminar el dashboard se actualiza solo.

**El botón está oculto por defecto.** No tiene login, así que cualquiera que abra el dashboard podría lanzar el ETL. Para usarlo en tu ordenador, pon `ETL_DESDE_DASHBOARD=1` en el `.env` y recarga la página.

El botón también sirve para refrescar los datos cuando cambia la base de datos. Si algo falla (por ejemplo, MySQL apagado o una contraseña incorrecta), debajo del botón aparece el mismo mensaje que daría `python main.py`, con lo que hay que revisar. El detalle técnico se guarda en `logs/etl.log`. Los datos anteriores se siguen mostrando.

## Filtros

En la barra lateral hay dos filtros. Los KPIs y todas las pestañas usan los datos filtrados, salvo las excepciones de abajo.

**Año** (2016, 2017, 2018 o Todos). Se aplica a los cuatro datasets. El año es el de la **fecha de compra**: un pedido comprado en diciembre de 2017 y entregado en enero de 2018 cuenta en 2017.

**Estado del cliente** (los 27 estados o Todos). Se aplica a todo lo que depende del cliente: los KPIs y las pestañas Evolución, Clientes, Geografía y Resumen. **No** se aplica a la pestaña **Vendedores y categorías**:

- en `vendedores`, el estado es el del vendedor, no el del cliente, así que filtrarlo mezclaría dos cosas distintas;
- `catalogo_productos` no tiene estado.

El dashboard lo avisa con una nota bajo el filtro y otra dentro de esa pestaña.

**Combinaciones con pocos datos.** Algunos filtros dejan muy pocos pedidos (por ejemplo, estados pequeños como Roraima o Acre, o el año 2016, cuando Olist empezaba):

- Si el último mes completo o el anterior tienen menos de 30 pedidos, los KPIs se muestran **sin flechas**, y el texto de encima explica por qué. Con 5 pedidos, uno solo mueve el porcentaje 20 puntos.
- En la pestaña Evolución, los meses con menos de 30 pedidos entregados quedan como **hueco** en el gráfico de entregas. Si no queda ninguno, se muestra un aviso en lugar del gráfico.
- Si el filtro no deja **ningún pedido** (por ejemplo, 2016 + Amapá), los KPIs y las pestañas Evolución, Clientes, Geografía y Resumen muestran un aviso. La pestaña Vendedores y categorías sigue disponible, porque no depende del estado.

## Cómo leer los KPIs

Arriba de las pestañas hay cuatro tarjetas: **Facturación**, **Pedidos**, **Ticket medio** y **Entregas con retraso**. Las fórmulas están en el [README principal](../README.md#kpis); aquí se explica cómo leerlas en pantalla.

Cada tarjeta tiene dos números que hablan de periodos distintos:

- **El valor grande** es el **total del periodo filtrado**, redondeado para leerlo de un vistazo (R$ 15,7 M). El valor exacto aparece al pasar el ratón por el icono **?** de la tarjeta.
- **La flecha** compara solo el **último mes completo con el mes anterior**. No dice que el total haya subido o bajado.

El texto de encima de las tarjetas indica las dos cosas, por ejemplo: *"Totales de 2016 a 2018 · flechas: agosto 2018 frente a julio 2018."*

Sin filtros:

| Tarjeta | Valor (2016-2018) | Flecha (agosto frente a julio 2018) |
| --- | --- | --- |
| Facturación | R$ 15,7 M | -4,1 % |
| Pedidos | 98 mil | +3,0 % |
| Ticket medio | R$ 160 | -6,9 % |
| Entregas con retraso | 8,1 % | +5,9 pp |

**Por qué "último mes completo".** Los datos terminan a principios de septiembre de 2018: ese mes tiene 1 pedido. Compararlo con agosto daría una caída falsa de casi el 100 %. Por eso las flechas usan agosto, el último mes con todos sus datos. Con el filtro de año, el último mes es diciembre de ese año (agosto en 2018, porque los datos terminan ahí). En 2017 eso significa comparar diciembre con noviembre, el mes del Black Friday, y las flechas bajan por estacionalidad, no por un problema del negocio.

**El retraso va en puntos porcentuales (pp).** Pasar de un 4,5 % de entregas con retraso en julio a un 10,4 % en agosto es **+5,9 pp**: la diferencia entre los dos porcentajes. En % relativo sería +132 %, una cifra que exagera el cambio y se lee peor.

**Colores.** Verde es mejor y rojo es peor. En el retraso, que suba es malo, así que una flecha hacia arriba sale en **rojo**.

Los títulos de los gráficos de la pestaña Evolución usan la misma comparación que las flechas, así que las cifras coinciden.

## Qué muestra cada pestaña

Todos los títulos de los gráficos dicen la conclusión, no solo lo que muestran, y se calculan con los datos filtrados: al cambiar un filtro, el título cambia con ellos.

### Evolución

Cómo cambian las ventas y las entregas mes a mes.

- **Ventas:** pedidos y facturación por mes, en dos paneles con el mismo eje de tiempo.
- **Entregas:** días medios de entrega y % de pedidos con retraso, con una línea gris que marca la media del periodo.

Los gráficos llegan hasta el último mes completo. En entregas, los meses con menos de 30 pedidos entregados quedan como hueco en la línea: con tan pocos pedidos, el porcentaje no es fiable.

![Pestaña Evolución con los KPIs y el gráfico de ventas](img/evolucion.png)

El título del gráfico compara agosto 2018 con julio 2018, igual que las flechas de los KPIs: el +3,0 % del título es el mismo que el de la flecha de Pedidos.

### Clientes

Cuándo compran los clientes y cuántos vuelven.

- **Pedidos por día y hora:** mapa de calor con el día de la semana en las filas y la hora de compra en las columnas.
- **Clientes recurrentes:** qué parte de los clientes compra una sola vez y qué parte repite, en número de clientes y en facturación. Se cuenta por `customer_unique_id`, la persona real. Con todos los datos, el 3 % de los clientes que repite genera el 6 % de la facturación.

### Geografía

Dónde se concentra la facturación.

- **Estados:** los 10 estados que más facturan, con el resto agrupado en "Otros". Con un solo estado elegido en el filtro, este gráfico se oculta porque repetiría lo que dice el mapa.
- **Ciudades:** las 10 ciudades que más facturan.
- **Mapa:** todos los estados de Brasil coloreados según su facturación.

![Mapa de Brasil con la facturación por estado](img/geografia.png)

Cuanto más oscuro el estado, más facturación. El título se calcula con los datos filtrados: con un año, el porcentaje del Sudeste cambia; con un solo estado, muestra su facturación.

### Vendedores y categorías

Quién vende y qué se vende.

- **Vendedores:** tabla con los 10 vendedores que más facturan.
- **Categorías:** treemap con las 25 categorías principales y el resto agrupado en "Otros". El área de cada caja es proporcional a su facturación; la categoría que más factura va en azul oscuro y "Otros" en gris.

Esta pestaña no usa el filtro de estado (ver [Filtros](#filtros)).

### Resumen

Una tabla con una fila por estado: pedidos, clientes, facturación y % de entregas con retraso.

- Al hacer clic en una columna, la tabla se ordena por ella. Los números se ordenan como números, no como texto.
- **Descargar CSV** guarda la misma tabla, con los mismos filtros, separada por `;` y con coma decimal, para abrirla directamente en Excel en español.
- La columna Clientes no se puede sumar: un cliente que compró desde dos estados cuenta en los dos.

## Mantenimiento: cómo añadir un gráfico

El dashboard separa tres cosas: los filtros (`filtros.py`), los gráficos (`graficos.py`) y la página (`app.py`). Las funciones de los gráficos no saben que existen los filtros: reciben un DataFrame ya filtrado y devuelven una figura. Así una misma función sirve con todos los datos, con un año o con un estado, y se puede probar sin abrir Streamlit.

### Caso 1: las columnas ya están en los CSV

1. **`dashboard/graficos.py`:** escribe una función que reciba un DataFrame y devuelva una figura de Plotly. Si el filtro deja el DataFrame sin filas, devuelve un aviso en lugar de un gráfico roto:

   ```python
   def grafico_nuevo(df):
       if df.empty:
           return _grafico_vacio("Título descriptivo")
       ...
       return fig
   ```

2. **`dashboard/app.py`:** impórtala y llámala dentro de su pestaña con el DataFrame que ya sale de `aplicar_filtros()`:

   ```python
   with tab_clientes:
       ...
       st.plotly_chart(grafico_nuevo(clientes), width="stretch")
   ```

Para que encaje con el resto del dashboard:

- El título dice la conclusión y se calcula con los datos (un f-string), para que siga siendo cierto al filtrar.
- Los números van en formato español (`1.234,5`, `R$ 15,7 M`, `37,4 %`), también en el texto que sale al pasar el ratón (`hovertemplate`). En `graficos.py` hay funciones para eso (`_formato_reales()`, `_porcentaje()`, `_miles()`); en `app.py` se usa `numero()` de `src/formato.py`.
- El color destaca solo lo que dice el título; el resto, en gris o en un tono claro.

Antes de darlo por bueno, pruébalo con los filtros en sus extremos: sin filtros, con un año pequeño (2016) y con un estado pequeño (por ejemplo, RR).

### Caso 2: hace falta una columna nueva

El dashboard solo lee lo que el ETL deja en `output/`, así que el cambio empieza en MySQL:

1. **`queries/<dataset>.sql`:** añade la columna al `SELECT`. El grano no puede cambiar: cada fila tiene que seguir siendo un pedido, una categoría en un mes, etc. Si la columna viene de una tabla con varias filas por pedido (`order_items`, `order_payments`, `order_reviews`), agrégala por `order_id` antes del JOIN; si no, los pedidos se duplican y la facturación se infla.
2. **`python main.py`:** el ETL vuelve a pasar las validaciones de `src/validacion.py` (sin duplicados en la clave del grano, facturación igual a los pagos, ningún artículo perdido). Si la columna nueva rompe el grano, la validación falla y no se guarda ningún CSV: es la señal de que el JOIN está mal.
3. **Solo si es un dataset nuevo:** además de su `.sql`, añade su clave de grano a `CLAVES_GRANO` en `src/validacion.py`. Sin clave, el ETL se detiene.
4. Con la columna ya en el CSV, sigue los pasos del caso 1.

Después de cambiar el ETL, el botón **Actualizar datos** de la barra lateral (si está activado) vuelve a generar los CSV sin salir del dashboard.
