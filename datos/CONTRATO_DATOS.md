# Contrato de datos

Propuesta inicial de Producto y QA. Pendiente de cotejar con el contexto común de A y B.

## Formato

Los archivos de `datos/` usan UTF-8, coma como separador y encabezados en la primera fila. Dentro de una celda, separar los elementos de una lista con `;`. Por ejemplo, `lag;caídas del servidor` representa dos quejas. Si el texto contiene una coma, encerrar la celda entre comillas dobles.

## Archivos y columnas

| Archivo | Encabezado CSV |
| --- | --- |
| `juegos.csv` | `juego_id,titulo,genero,plataforma,precio,edad_minima,multijugador,descripcion` |
| `usuarios.csv` | `usuario_id,plataforma_principal` |
| `reseñas.csv` | `reseña_id,usuario_id,juego_id,texto,sentimiento,estrellas` |
| `trampas.csv` | `reseña_id,texto,sentimiento_real,por_que_es_trampa` |
| `casos_prueba.csv` | `cliente_id,pedido,plataforma,presupuesto_max,que_esperamos` |
| `set_oro.csv` | `reseña_id,texto,etiqueta_A,etiqueta_B,etiqueta_C,etiqueta_final` |
| `reseñas_analizadas.csv` | `reseña_id,usuario_id,juego_id,sentimiento,aspectos,quejas,tipo_jugador,urgente,resumen` |

## Reglas

- `sentimiento` admite `positiva`, `negativa` y `neutra`. Usar `neutra` solo si aparece en los datos.
- `estrellas` admite enteros del 1 al 5 o una celda vacía.
- `urgente` admite `true` o `false`.
- Ejemplos de identificadores sugeridos para juegos, usuarios y reseñas son `j_001`, `u_0001` y `r_0001`. Mantener el mismo identificador al cruzar archivos.
- Excluir datos personales reales. Guardar los datos originales en `datos/crudo/`, fuera del control de versiones.
- Avisar a los tres integrantes antes de renombrar una columna.
