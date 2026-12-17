# Correcciones de A y B

## A — análisis y recomendación

- Una caché JSON corrupta impedía importar el analista. Ahora se recupera la aplicación y se conserva una copia del archivo ilegible antes de escribir. La escritura usa sustitución atómica y bloqueo entre hilos.
- El texto "false" se convertía en verdadero al usar bool. Se valida el tipo booleano y la estructura de las categorías. Una salida inválida queda pendiente.
- Los lotes podían superar 25 entradas y los iteradores podían consumirse dos veces. Se procesan bloques de hasta 25 y se conserva el orden.
- Un precio desconocido se transformaba en cero y una edad sin clasificación podía pasar el filtro infantil del asesor anterior. Se conserva el precio desconocido y se excluyen edades sin clasificación cuando se solicita una edad.
- La caché de disco no coordina procesos independientes. Se recomienda un único proceso escritor.

## B — modelos y datos

- Se separó la carga del transformer del bloqueo de modelos clásicos. La inicialización del transformer queda protegida frente a cargas simultáneas.
- El entrenamiento valida IDs, columnas y etiquetas. Ahora advierte si hay textos normalizados compartidos entre entrenamiento y prueba. Una parada antes del máximo se registra sin afirmar convergencia matemática.
- Se aclararon las notas de la tabla comparativa y del párrafo del informe. No se cambiaron etiquetas ni resultados históricos.
- La división 75/25 por ID contiene 19 textos de prueba presentes en entrenamiento. De las 320 reseñas de la muestra por juego, 243 IDs pertenecen a entrenamiento. El test justo tiene 77 IDs y uno comparte texto normalizado con entrenamiento.
- El set de oro tiene 30 IDs, 29 de entrenamiento y uno de prueba. Solo la columna B tiene etiquetas completas. El consenso humano sigue pendiente.

## Verificación

`python src/auditar_datos.py` reproduce los conteos con los CSV originales. `python tests/qa_ab.py` prueba las correcciones sin API. También se ejecutaron las pruebas de integridad, las 900 combinaciones del asesor y los 23 casos de regresión.

Los modelos históricos no se reentrenaron. Para una comparación independiente se necesita una nueva partición por grupos de textos y volver a entrenar y evaluar todos los modelos sobre ella. La referencia Steam sigue siendo una recomendación binaria.
