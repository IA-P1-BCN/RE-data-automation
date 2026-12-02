/*
   clientes_actividad
   Grano: un pedido (order_id)
   Excluye pedidos canceled y unavailable (no son ventas reales)
   Validación: 98.207 filas, order_id único, SUM(total_pagado) = 15.739.137,01
*/
SELECT o.order_id,
       c.customer_unique_id,
       c.customer_state AS estado,
       c.customer_city AS ciudad,
       o.order_purchase_timestamp AS fecha_compra,
       YEAR(o.order_purchase_timestamp) AS anio,
       COALESCE(i.n_articulos, 0) AS n_articulos,
       COALESCE(p.total_pagado, 0) AS total_pagado
FROM orders o
-- Datos del cliente (1 fila por customer_id, no duplica)
JOIN customers c ON o.customer_id = c.customer_id
-- Artículos agregados por pedido ANTES del JOIN (evita inflar filas)
-- LEFT JOIN: 8 pedidos no tienen artículos y no queremos perderlos
LEFT JOIN (
    SELECT order_id, COUNT(*) AS n_articulos
    FROM order_items
    GROUP BY order_id
) i ON o.order_id = i.order_id
-- Pagos agregados por pedido ANTES del JOIN (un pedido puede tener varios pagos)
-- LEFT JOIN: 1 pedido no tiene pago
LEFT JOIN (
    SELECT order_id, ROUND(SUM(payment_value), 2) AS total_pagado
    FROM order_payments
    GROUP BY order_id
) p ON o.order_id = p.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable');