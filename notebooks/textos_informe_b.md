# Textos de B para `informe.md`

## Datos y EDA

Se prepararon 12 000 reseñas de 40 juegos: 8 482 positivas y 3 518 negativas. La muestra equilibra parcialmente las clases por juego y, por tanto, no representa la proporción original de reseñas de Steam. La exploración y la procedencia están documentadas en `01_datos_eda.ipynb` y `00_procedencia_datos.md`.

## Validación del LLM

La ejecución guardada de Gemini analizó 295 de las 320 reseñas de la muestra de ocho por juego. Coincidió con la etiqueta original en 263 casos (89,2 %); 25 predicciones fueron neutras. Entre las 270 predicciones no neutras, la coincidencia fue 97,41 %. Estos resultados son provisionales hasta completar las 25 reseñas restantes.

## Tabla de los cuatro modelos

En la muestra de 320 reseñas, TF-IDF obtuvo 91,25 %, MLP 95,00 % y transformer 81,56 % de coincidencia con las etiquetas originales. Gemini obtuvo 89,15 % sobre 295 reseñas, por lo que todavía no es una comparación sobre idénticos ejemplos. El cruce de sus predicciones disponibles con el test oficial contiene 70 reseñas; el archivo de trampas contiene 10 casos. La comparación contra el consenso del set de oro requiere las etiquetas humanas.

## Retorno de inversión

Con los supuestos de ejemplo de 60 segundos de revisión humana por reseña y Bs 20 por hora, procesar 1 500 reseñas por lotes de 25 ahorraría 25 horas al mes y Bs 497,48 netos después del costo estimado del LLM. Para 12 000 reseñas, serían 200 horas y Bs 3 979,81 netos. Estas cifras son una simulación; deben sustituirse los supuestos y añadirse los días de recuperación cuando se conozca la inversión inicial.

## Set de oro

El set de oro contiene 30 reseñas separadas para revisión humana. Las columnas `etiqueta_A`, `etiqueta_B`, `etiqueta_C` y `etiqueta_final` siguen vacías en la copia local. La comparación contra el consenso del equipo queda pendiente hasta completar y reunir las tres etiquetas independientes.
