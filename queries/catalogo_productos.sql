/*
   catalogo_productos
   Grano: una categoría en un mes (categoria, anio_mes)
   Excluye pedidos canceled y unavailable (no son ventas reales)
   Facturación = SUM(price): sin flete ni intereses, no coincide con los pagos (intencionado)
   Categoría: inglés > portugués (2 sin traducción) > 'sin_categoria' (610 productos sin categoría)
   Mes: según la fecha de compra del pedido, igual que el anio de clientes_actividad
   Validación: 1.282 filas, (categoria, anio_mes) único, SUM(n_articulos) = 112.101,
               SUM(facturacion) = 13.494.400,74 (mismo total que vendedores)
*/

SELECT 
COALESCE(t.product_category_name_english, p.product_category_name, 'sin_categoria') AS categoria,
DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS anio_mes,
COUNT(*) AS n_articulos,
ROUND(SUM(i.price), 2) AS facturacion
FROM order_items AS i
JOIN products AS p 
	ON i.product_id = p.product_id
LEFT JOIN categoria_traduccion AS t 
	ON p.product_category_name = t.product_category_name
JOIN orders AS o 
	ON i.order_id = o.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY categoria, anio_mes
ORDER BY anio_mes, categoria;