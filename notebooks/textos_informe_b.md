# Textos de B para `informe.md`

## Datos y EDA

Se prepararon 12 000 reseñas de 40 juegos: 8 482 positivas y 3 518 negativas. La muestra equilibra parcialmente las clases por juego y, por tanto, no representa la proporción original de reseñas de Steam. La exploración y la procedencia están documentadas en `01_datos_eda.ipynb` y `00_procedencia_datos.md`.

## Validación del LLM

Gemini analizó las 320 reseñas de la muestra. Coincidió con la etiqueta original en 286 casos (89,38 %); 27 predicciones fueron neutras. Entre las 293 predicciones no neutras, la coincidencia fue 97,61 %.

## Tabla de los cuatro modelos

En la muestra de 320 reseñas, TF-IDF obtuvo 91,25 %, MLP 95,00 %, transformer 81,56 % y Gemini 89,38 %. En el test justo de 77 reseñas, las coincidencias fueron 88,31 %, 90,91 %, 84,42 % y 88,31 %, respectivamente. En las 10 trampas obtuvieron 6, 6, 4 y 8 aciertos. La evaluación contra el consenso del set de oro requiere las etiquetas humanas.

## Retorno de inversión

Con los supuestos editables de 60 segundos por reseña y Bs 20 por hora, procesar por lotes ahorraría Bs 497,48 netos al mes para 1 500 reseñas y Bs 3 979,81 para 12 000. La inversión inicial de ejemplo es Bs 720 (3 personas × 12 horas × Bs 20/h, herramientas a Bs 0); se recuperaría en aproximadamente 43,4 días (unos 44) o 5,4 días (unos 5), respectivamente. El ROI del primer año para 1 500 reseñas sería 729 %. Una empresa real también añadiría el costo de mantener la aplicación en un servidor.

## Set de oro

El set de oro contiene 30 reseñas separadas para revisión humana. `etiqueta_B` está completa; `etiqueta_A` y `etiqueta_C` siguen vacías en la copia local. `etiqueta_final` se calculará por mayoría cuando estén las tres etiquetas independientes.
