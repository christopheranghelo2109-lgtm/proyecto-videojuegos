# Verificación de la entrega

## Pruebas realizadas en esta revisión

| Prueba | Resultado |
|---|---|
| `tests/qa_ab.py` | 6 pruebas aprobadas |
| `tests/qa_integridad.py` | 9 pruebas aprobadas |
| `tests/qa_generalizacion.py` | 900 combinaciones, 0 discrepancias |
| `tests/qa_avanzado.py` | 23 casos, 0 fallidos |
| Cinco pedidos originales | El intérprete solicitó aclaraciones en los cinco |
| Consultas complementarias | Dos con candidatos que cumplen filtros verificables y tres abstenciones por plataforma |
| Laboratorio local | Tres reseñas procesadas por TF-IDF y MLP |
| Panel local | 320 reseñas, 26,2 % negativas y 15 urgentes |
| Servidor HTTP de respaldo | Asesor, Laboratorio y Panel respondieron HTTP 200 |

Las consultas complementarias explicitan plataforma y presupuesto, además de edad o multijugador cuando corresponden. No verifican por sí solas preferencias como narrativa o relajación. Véase `qa_resultados.csv`. El script reproducible es `tests/qa_casos_entrega.py`.

## Límites

El entorno de revisión no disponía de Gradio, el SDK de Gemini ni el transformer. Se usó la interfaz HTTP local de respaldo y selección sin Gemini. El transformer y LLM se mostraron como no disponibles. No se llenó la caché de Gemini. Es necesario ejecutar las tres pestañas de Gradio con conexión y una clave válida antes de presentar.

Los modelos serializados indican scikit-learn 1.10.0. Esta revisión se ejecutó con 1.8.0 y emitió advertencias de compatibilidad. `requirements_pc.txt` fija la versión de origen para la instalación recomendada. La instalación completa de esa versión requiere verificación en la PC de destino.

## Entregables

La tabla de comparación incorpora la fila LLM, el test común de 77 y las trampas. El set de oro tiene 30 etiquetas B y carece de consenso A/C. Las diapositivas no lo presentan como una evaluación humana validada. La presentación tiene 12 diapositivas y notas del expositor.
