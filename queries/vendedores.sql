/*
   vendedores
   Grano: un vendedor en un año (seller_id, anio)
   Año según order_purchase_timestamp. Excluye pedidos canceled y unavailable.
   Validación: 4.254 filas, (seller_id, anio) único, SUM(n_articulos) = 112.101
   OJO: n_pedidos NO se puede sumar entre vendedores (un pedido puede tener
   varios vendedores). El nº total de pedidos sale de clientes_actividad.
*/
SELECT oi.seller_id,
       s.seller_state AS estado,
       s.seller_city AS ciudad,
       YEAR(o.order_purchase_timestamp) AS anio,
       ROUND(SUM(oi.price), 2) AS facturacion,
       COUNT(*) AS n_articulos,
       COUNT(DISTINCT oi.order_id) AS n_pedidos
FROM order_items oi
-- Cada artículo tiene un solo pedido (N:1), no duplica
JOIN orders o ON oi.order_id = o.order_id
-- Cada artículo tiene un solo vendedor (N:1), no duplica
JOIN sellers s ON oi.seller_id = s.seller_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
-- estado y ciudad van en el GROUP BY, pero no cambian el grano (1 por vendedor)
GROUP BY oi.seller_id, s.seller_state, s.seller_city, YEAR(o.order_purchase_timestamp);