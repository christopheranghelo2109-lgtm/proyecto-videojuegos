# Guion de diapositivas de B

## Datos y EDA

Trabajamos con 12 000 reseñas de 40 juegos, con 8 482 positivas y 3 518 negativas. El muestreo aumenta la presencia de reseñas negativas por juego, así que las proporciones del conjunto preparado no deben presentarse como las de Steam.

## Tabla de los cuatro modelos

En la muestra de ocho reseñas por juego, TF-IDF alcanzó 91,25 %, MLP 95,00 % y transformer 81,56 %. El LLM alcanzó 89,15 % sobre 295 de las 320 reseñas; la intersección disponible con el test oficial tiene 70 reseñas. Para comparar directamente los cuatro modelos hay que usar esas mismas reseñas y completar las 25 predicciones faltantes para la muestra completa.

## Retorno de inversión

Con 60 segundos de trabajo humano por reseña y Bs 20 por hora como supuestos de ejemplo, el análisis por lotes ahorraría Bs 497,48 al mes con 1 500 reseñas y Bs 3 979,81 con 12 000. Suponiendo una inversión inicial de Bs 720 (3 personas × 12 horas × Bs 20/h y herramientas a Bs 0), se recuperaría en unos 44 y 5 días, respectivamente; el ROI del primer año en el primer escenario sería 729 %. Son supuestos de ejemplo: una empresa real también sumaría el costo de mantener la aplicación en un servidor.
