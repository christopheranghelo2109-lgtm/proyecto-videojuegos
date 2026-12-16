# QA y respaldo de la demo

## Matriz de QA

Usa `qa_resultados.csv` después de ejecutar cada caso de `datos/casos_prueba.csv`.

Para cada cliente:

1. Escribe el pedido en la pestaña **Asesor**.
2. Registra los tres juegos recibidos sin modificar los títulos ni los IDs.
3. Confirma plataforma, precio y edad mínima contra `datos/juegos.csv`.
4. Revisa que la razón cite información compatible con descripción, perfil o reseñas analizadas.
5. Marca `resultado` como `aprobado`, `observado` o `rechazado` y explica cualquier problema.

No marques una fila como aprobada si no existe el catálogo integrado o si el asesor responde con un mensaje de indisponibilidad.

## Guion del video de respaldo

Duración sugerida: 90 a 120 segundos.

1. **Inicio, 0 a 10 segundos.** Presentar la aplicación y aclarar que es una demostración académica.
2. **Asesor, 10 a 40 segundos.** Ejecutar un caso de prueba y mostrar las tres recomendaciones, sus razones y fichas.
3. **Laboratorio, 40 a 70 segundos.** Escribir «Genial, otro parche que rompe todo» y mostrar las cuatro predicciones. Señalar cualquier desacuerdo sin ocultarlo.
4. **Panel de gerencia, 70 a 100 segundos.** Mostrar indicadores, quejas frecuentes y reseñas urgentes si `reseñas_analizadas.csv` ya está integrado.
5. **Cierre, 100 a 120 segundos.** Mencionar que el resultado final depende de datos, modelos y APIs integrados, y que no contiene claves ni datos personales reales.

## Checklist antes de grabar

- [ ] Las claves permanecen fuera de pantalla y fuera de GitHub.
- [ ] Las tres pestañas cargan sin mostrar trazas internas.
- [ ] La grabación muestra el resultado real de cada modelo.
- [ ] El CSV de QA contiene las cinco filas completadas.
- [ ] El video no muestra datos personales reales.
- [ ] Se conserva una copia del video y del CSV fuera del navegador.
