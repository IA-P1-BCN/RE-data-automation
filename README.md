# Olist Automation: MySQL → Python → Dashboard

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

### KPIs

| KPI | Fórmula | Fuente | Valor |
|---|---|---|---|
| Facturación total | `SUM(total_pagado)` | `clientes_actividad` | R$ 15.739.137 |
| Nº de pedidos | `COUNT(order_id)` | `clientes_actividad` | 98.207 |
| Ticket medio | facturación / nº de pedidos | `clientes_actividad` | R$ 160,26 |
| % entregas con retraso | pedidos con retraso / pedidos entregados | `entregas_retrasos` | 8,11 % |

Valores con el dataset completo, sin filtros del dashboard.

### Decisiones

- **Pedidos excluidos:** quitamos los pedidos `canceled` y `unavailable` (R$ 269.735, el 1,7 % de los pagos) porque no son ventas reales: casi ninguno llegó al cliente y el dinero se devolvió. Se aplica el mismo filtro `order_status NOT IN ('canceled', 'unavailable')` en las cuatro consultas y en la validación. Los pedidos `shipped`, `invoiced`, `processing`, `created` y `approved` se mantienen como ventas en curso.
- **Pedidos sin pago:** hay 1 pedido sin registro en `order_payments`. No lo borramos: usamos `LEFT JOIN` con los pagos agregados y `COALESCE(total_pagado, 0)`.
- **Retraso:** un pedido llega con retraso si `order_delivered_customer_date > order_estimated_delivery_date`. Solo se calcula en pedidos `delivered` con fecha de entrega (7.826 de 96.470). Hay 8 pedidos `delivered` sin fecha de entrega: quedan fuera del KPI y el ETL los muestra como aviso de calidad de datos.
- **Categorías:** 610 productos no tienen categoría y 2 categorías (`pc_gamer` y `portateis_cozinha_e_preparadores_de_alimentos`) no tienen traducción. Usamos `COALESCE(nombre_en_inglés, nombre_original, 'sin_categoria')` con `LEFT JOIN` a `categoria_traduccion`, para no perder ningún artículo.
- **Facturación en `catalogo_productos` y `vendedores`:** se calcula con `SUM(price)` (sin flete ni intereses), por eso su total no coincide con la facturación de pagos. Es intencionado.
- **Filtro de estado en el dashboard:** solo afecta a `clientes_actividad` y `entregas_retrasos`, que tienen el estado del cliente. `catalogo_productos` y `vendedores` no lo tienen; el dashboard lo indica con una nota bajo el filtro.

### Validación del grano (en cada ejecución del ETL)

1. **Sin duplicados en la clave del grano** de cada dataset (`order_id`, `(categoria, anio_mes)`, `(seller_id, anio)`).
2. **Facturación = pagos:** `SUM(total_pagado)` de `clientes_actividad` es igual al total de `order_payments` con el mismo filtro de estados (R$ 15.739.137,01).
3. **No se pierden artículos:** `SUM(n_articulos)` en `catalogo_productos` y en `vendedores` es igual al número de filas de `order_items` con el mismo filtro (112.101).
4. **Aviso:** número de pedidos `delivered` sin fecha de entrega (hoy 8).