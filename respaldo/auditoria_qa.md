# Auditoría QA avanzada

## Alcance

Se evaluó una copia de main, con datos del repositorio y servicios externos simulados. No se realizaron llamadas a Gemini durante esta auditoría. Se probaron funciones Python y flujos de la aplicación, sin una sesión completa de Gradio en esta ejecución.

## Hallazgos y cambios

| Gravedad | Hallazgo | Estado |
|---|---|---|
| Alta | El asesor podía ignorar restricciones o interpretar negaciones ambiguas. | Se incorporó un filtro verificable sobre el catálogo y se solicita aclaración ante condiciones no verificables. |
| Alta | Un CSV del panel incompleto o inválido podía producir indicadores incorrectos o errores. | Se valida el archivo completo antes de calcular indicadores. |
| Alta | El analista original falla ante caché JSON corrupta y convierte el texto «false» a verdadero con bool. | Reproducido con pruebas simuladas. Se dejó intacto el módulo de A y queda pendiente corregirlo con su responsable. |
| Media | El clasificador puede equivocarse con seguridad alta. | Se registraron matrices y errores de confianza en metricas_qa.json. No se ajustaron umbrales. |
| Media | El vocabulario del asesor es limitado. | Las consultas no verificables solicitan aclaración. Es posible que rechace consultas válidas poco habituales. |

## Evidencia

El asesor original falló 11 de 23 casos bajo el evaluador local. La versión candidata pasó los 23. Se comprobaron además 900 combinaciones de filtros, con orden invertido y un criterio independiente del intérprete, sin discrepancias. Esto no garantiza el entendimiento de cualquier consulta nueva.

Nueve pruebas de integridad pasaron, incluyendo archivos defectuosos, Unicode, concurrencia y respuestas simuladas del modelo. Se realizaron 20 solicitudes simuladas iguales con una llamada al modelo. La prueba de 5.000 fichas y 100 filtrados tardó unos 10 segundos con medición de memoria activa. Los tiempos dependen del equipo.

## Clasificadores

Se verificaron los 3.000 identificadores de prueba contra la división estratificada con semilla 42. La referencia es la recomendación de Steam, un indicador indirecto de sentimiento. No es una etiqueta humana de trampas. Para la clase negativa, TF-IDF obtuvo accuracy 85,87%, precision 71,59%, recall 85,91%, F1 78,10%, FP 300 y FN 124. MLP obtuvo accuracy 88,37%, precision 83,31%, recall 75,45%, F1 79,19%, FP 133 y FN 216.

Las matrices completas, tiempos y grupos descriptivos están en metricas_qa.json. Los modelos se cargaron con una versión de scikit-learn distinta de la de entrenamiento, por lo que las cifras son provisionales hasta repetir en el entorno original. No se compararon poblaciones personales. Los grupos pequeños no sustentan conclusiones de sesgo.

El laboratorio analiza sentimiento, no determina si alguien hace trampas. Las sondas lingüísticas sin referencia verificada quedan como no concluyentes. No se evaluó el transformer ni Gemini en vivo, ni sus variaciones, cuotas o tiempos de red. Tampoco se verificó que una referencia humana confiable permita medir trampas reales.

## Riesgos y reproducción

La selección de Gemini se limita a IDs validados. La selección local permite continuar ante fallos del servicio. El bloqueo de solicitudes idénticas evita duplicados, aunque puede generar espera con consultas distintas. Quedan pendientes las pruebas de interfaz en un entorno desplegado, la versión compatible de modelos y las pruebas reales de Gemini con cuota controlada.

Desde la raíz, ejecutar `python tests/qa_integridad.py`, `python tests/qa_generalizacion.py` y `python tests/qa_avanzado.py`. Para métricas completas usar `python tests/qa_modelos.py --help` y disponer del CSV original de reseñas. Las sondas y mediciones se reproducen con `tests/qa_laboratorio.py` y `tests/qa_rendimiento.py`. Los informes son una captura de esta ejecución.
