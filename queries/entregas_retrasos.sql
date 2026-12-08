/*
   entregas_retrasos
   Grano: un pedido entregado (order_id)
   Solo pedidos delivered con fecha de entrega (los 8 sin fecha quedan fuera y los avisa el ETL)
   Retraso: fecha de entrega > fecha estimada (comparando fecha y hora)
   dias_retraso: días entre la fecha estimada y la entrega. Negativo = llegó antes de lo previsto.
     Puede ser 0 con retraso = 1 si llegó el mismo día de la estimada pero después de las 00:00.
   nota_media: NULL si el pedido no tiene reseña
   Validación: 96.470 filas, order_id único, SUM(retraso) = 7.826 (8,11 %)
*/
SELECT o.order_id,
       c.customer_state AS estado,
       YEAR(o.order_purchase_timestamp) AS anio,
       o.order_purchase_timestamp AS fecha_compra,
       o.order_delivered_customer_date AS fecha_entrega,
       o.order_estimated_delivery_date AS fecha_estimada,
       DATEDIFF(o.order_delivered_customer_date, o.order_purchase_timestamp) AS dias_entrega,
       DATEDIFF(o.order_delivered_customer_date, o.order_estimated_delivery_date) AS dias_retraso,
       CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date
            THEN 1 ELSE 0 END AS retraso,
       r.nota_media
FROM orders o
-- Estado del cliente para el filtro del dashboard (1 cliente por pedido, no duplica)
JOIN customers c ON o.customer_id = c.customer_id
-- Reseñas agregadas por pedido ANTES del JOIN: algunos pedidos tienen varias reseñas
-- LEFT JOIN: hay pedidos sin reseña y no queremos perderlos
LEFT JOIN (
    SELECT order_id, ROUND(AVG(review_score), 2) AS nota_media
    FROM order_reviews
    GROUP BY order_id
) r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL;
