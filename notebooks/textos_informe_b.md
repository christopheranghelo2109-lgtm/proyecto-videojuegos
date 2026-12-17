# Textos de B para `informe.md`

## Datos y EDA

Se prepararon 12 000 reseñas de 40 juegos: 8 482 positivas y 3 518 negativas. La muestra equilibra parcialmente las clases por juego y, por tanto, no representa la proporción original de reseñas de Steam. La exploración y la procedencia están documentadas en `01_datos_eda.ipynb` y `00_procedencia_datos.md`.

## Validación del LLM

La ejecución guardada de Gemini analizó 295 de las 320 reseñas de la muestra de ocho por juego. Coincidió con la etiqueta original en 263 casos (89,2 %); 25 predicciones fueron neutras. Entre las 270 predicciones no neutras, la coincidencia fue 97,41 %. Estos resultados son provisionales hasta completar las 25 reseñas restantes.

## Tabla de los cuatro modelos

En la muestra de 320 reseñas, TF-IDF obtuvo 91,25 %, MLP 95,00 % y transformer 81,56 % de coincidencia con las etiquetas originales. Gemini obtuvo 89,15 % sobre 295 reseñas, por lo que todavía no es una comparación sobre idénticos ejemplos. El cruce de sus predicciones disponibles con el test oficial contiene 70 reseñas; el archivo de trampas contiene 10 casos. La comparación contra el consenso del set de oro requiere las etiquetas humanas.

## Retorno de inversión

Con los supuestos editables de 60 segundos por reseña y Bs 20 por hora, procesar por lotes ahorraría Bs 497,48 netos al mes para 1 500 reseñas y Bs 3 979,81 para 12 000. La inversión inicial de ejemplo es Bs 720 (3 personas × 12 horas × Bs 20/h, herramientas a Bs 0); se recuperaría en aproximadamente 43,4 días (unos 44) o 5,4 días (unos 5), respectivamente. El ROI del primer año para 1 500 reseñas sería 729 %. Una empresa real también añadiría el costo de mantener la aplicación en un servidor.

## Set de oro

El set de oro contiene 30 reseñas separadas para revisión humana. `etiqueta_B` está completa; `etiqueta_A` y `etiqueta_C` siguen vacías en la copia local. `etiqueta_final` se calculará por mayoría cuando estén las tres etiquetas independientes.
