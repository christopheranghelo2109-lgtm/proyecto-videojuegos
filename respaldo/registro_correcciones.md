# Registro de correcciones

## Asesor y restricciones

- Antes. La búsqueda podía perder filtros o recomendar ante una condición no verificable. El evaluador local reprodujo 11 fallos en 23 casos.
- Causa. La selección anterior dependía de interpretar y ordenar candidatos sin validar todas las restricciones solicitadas.
- Cambio. Se añadieron src/asesor_validado.py y la conexión en app.py. Se valida plataforma, precio, edad, género y multijugador antes de seleccionar IDs. Las fichas y las explicaciones se obtienen del catálogo.
- Objetivo y vecinos. Se probaron consultas con restricciones combinadas, exclusiones, títulos, plataformas y edades desconocidas. Se reprodujo una negación compuesta ambigua y se añadió una solicitud de aclaración. La variante con «y con» conserva su interpretación.
- Regresión. 23 casos del asesor y 900 combinaciones sin discrepancias. El conjunto se usó para desarrollo, por lo que no constituye una estimación independiente de generalización.
- Riesgo. El intérprete admite un vocabulario limitado. Las condiciones desconocidas requieren aclaración.

## Panel

- Antes. Un CSV corrupto o con columnas faltantes podía romper el cálculo o mostrar datos incompletos.
- Causa. La lectura y la agregación ocurrían sin validar previamente el conjunto completo.
- Cambio. src/validacion_panel.py valida estructura, identificadores y valores antes de agregar. app.py muestra un aviso cuando la lectura falla.
- Objetivo y vecinos. Se probaron archivos vacíos, duplicados, filas truncadas, Unicode y datos válidos.
- Regresión. El panel conserva 320 reseñas y 40 juegos. Doce lecturas concurrentes devolvieron el mismo resumen.

## Selección de Gemini

- Antes. Una respuesta inválida podía afectar la selección o introducir datos no verificables.
- Cambio. Se aceptan únicamente IDs de candidatos filtrados. Ante errores se utiliza una selección local. Una caché acotada en memoria evita llamadas simultáneas idénticas.
- Pruebas. Se simularon JSON inválido, IDs inventados y 20 solicitudes repetidas. Se observó una llamada simulada. No se midió la variabilidad de Gemini en vivo.

## Hallazgos pendientes

En src/analista.py se reprodujeron un error al leer caché corrupta y una conversión incorrecta de texto booleano. El archivo pertenece a A y se conservó sin cambios. Tampoco se cambiaron etiquetas, modelos entrenados ni datos de B.
