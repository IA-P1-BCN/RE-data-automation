# Guía del dashboard de Olist

Dashboard de Streamlit con los KPIs y los gráficos del proyecto. Lee los 4 CSV que genera el ETL en `output/`; no se conecta a MySQL salvo para actualizar los datos con el botón de la barra lateral.

La instalación, el `.env` y la carga inicial de los datos están en el [README principal](../README.md#instalación). Las fórmulas de los KPIs y el grano de cada dataset, en [Grano y KPIs](../README.md#grano-y-kpis).

## Cómo lanzarlo

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python main.py                    # genera los CSV en output/ (solo si no existen o quieres datos nuevos)
streamlit run dashboard/app.py    # abre el dashboard en http://localhost:8501
```

Lánzalo **desde la raíz**: Streamlit lee los colores del dashboard de `.streamlit/config.toml` en la carpeta desde la que se ejecuta. Desde otra carpeta funciona igual, pero con los colores por defecto.

**Si faltan los CSV**, el dashboard muestra un aviso con los archivos que faltan y no dibuja nada más. Hay dos formas de generarlos:

- Ejecutar `python main.py` en la terminal y recargar la página.
- Pulsar **Actualizar datos** en la barra lateral. Ejecuta el mismo ETL (unos 8 segundos), y al terminar el dashboard se actualiza solo.

El botón también sirve para refrescar los datos cuando cambia la base de datos. Si algo falla (por ejemplo, MySQL apagado o una contraseña incorrecta), debajo del botón aparece el mismo mensaje que daría `python main.py`, con lo que hay que revisar. Los datos anteriores se siguen mostrando.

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

Los títulos de los gráficos de la pestaña Evolución usan la misma comparación que las flechas, así que las cifras coinciden: si la tarjeta de Pedidos dice +3,0 %, el título del gráfico también.
