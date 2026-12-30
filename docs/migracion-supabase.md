# Migración de la memoria: de Airtable a Supabase

El 30 de diciembre de 2026 la memoria de Borja dejó de vivir en una tabla de Airtable y pasó a una base de datos PostgreSQL en Supabase. Cambiaron 12 escenarios y se conservaron los 471 recuerdos que había. El agente funciona igual que antes; cambia dónde guarda los recuerdos y quién hace los cálculos. De paso se corrigieron dos averías, una en Reflexionar y otra en Olvidar, que se explican en [Tropiezos](#tropiezos).

Este documento cuenta por qué se hizo, qué cambió y qué se fue encontrando por el camino. El diseño de la base de datos está en [base-de-datos.md](base-de-datos.md).

## 1. Por qué

La revisión empezó por el coste de la infraestructura. Al estudiarla aparecieron otros dos motivos, la escala y la forma de tratar los vectores, que pesan más a largo plazo.

**Coste.** El plan gratuito de Airtable admite [1.000 registros por base y 1.000 llamadas a la API al mes](https://support.airtable.com/docs/en/airtable-plans). El siguiente cuesta 20 dólares al mes por colaborador, con pago anual. El plan gratuito de Supabase da [500 MB y no limita las llamadas](https://supabase.com/pricing). Además, cada recuerdo que Airtable leía, marcaba o borraba por separado gastaba operaciones de Make.

**Escala.** En cinco semanas de uso había 471 recuerdos, casi la mitad del tope de registros. El tope de llamadas era más estrecho: Airtable entrega 100 registros por llamada, así que cada mensaje a Borja gastaba unas ocho, según el flujo de los escenarios, y las 1.000 del mes daban para unos 125 mensajes. Los 500 MB de Supabase dan para unos 95.000 recuerdos.

**Vectores.** Cada recuerdo lleva un vector de 768 números que representa su significado. Airtable no tiene un tipo de dato para eso y lo guardaba como un texto de unos 10.300 caracteres. Para buscar, Make tenía que descargar todos los recuerdos candidatos con su vector, 3,9 MB en el chat principal, y comparar uno a uno con código. Supabase guarda el vector como vector, en 3 KB, y lo compara dentro de la base de datos. Por Make solo pasan la consulta y los recuerdos elegidos.

El modelo de lenguaje también se revisó y no se tocó. El bot usa Gemini 3.8 Flash y, según la estimación que hicimos, supone entre el 10 y el 15 % del coste de cada mensaje. El resto son, sobre todo, créditos de Make.

## 2. Qué cambió

### Los datos

Cada campo de la tabla Memory Stream pasó a una columna de `memory_stream`:

| Airtable | Supabase | Cambio |
|---|---|---|
| Identificador del registro | `id` | Se conserva. Los nuevos usan el mismo formato, `rec` y 14 caracteres |
| Agente, Chat_ID, Memoria, Reflejada | `agente`, `chat_id`, `memoria`, `reflejada` | Ninguno |
| Tipo, Autor (listas de opciones) | `tipo`, `autor` | Pasan a texto |
| Importancia | `importancia` | Entero de 1 a 10, comprobado por la base de datos |
| Creado, Ultimo_acceso | `creado`, `ultimo_acceso` | Fechas con zona horaria |
| Embedding (texto) | `embedding` | Vector de 768 dimensiones |
| Evidencias (vínculo) | `evidencias` | Lista de identificadores |
| Citada_por (vínculo inverso) | No existe | Se calcula a partir de `evidencias` |
| Plan_ubicacion, Plan_inicio, Plan_duracion_min | `plan_ubicacion`, `plan_inicio`, `plan_duracion_min` | Ninguno |

Los compromisos y la caché no entraron en la migración. Siguen en los almacenes de datos de Make.

### Los escenarios

Se sustituyeron 23 módulos de Airtable en 12 escenarios. Los números son los de cada módulo en Make.

| Escenario | Antes | Ahora |
|---|---|---|
| Recuperar | Dos lecturas (3 y 15), dos agregadores (4 y 16), cálculo en código (5) y marcado del acceso por lotes (11 y 7) | Una llamada a la función `recuperar` (917). El código (5) solo prepara la ventana de mensajes y la respuesta |
| Reflexionar | Lectura y agregador (12 y 21), evidencias (14) y marcado uno a uno (40 y 13, 41 y 42) | Lectura (972), evidencias (973) y una llamada a `marcar_reflejadas` (974 o 975) |
| Olvidar | Búsqueda (2), borrado uno a uno (3), agregador (4) y registro (5) | Una llamada a la función `olvidar` (1007) |
| Escribir | Crear registro (4) | Crear fila (912) |
| Telegram | Búsqueda y suma de los mensajes recientes (6 y 7) | Una lectura (981); el filtro cuenta los resultados |
| Despertador | Búsqueda y agregador (7 y 8), dos registros de error (1101 y 1117) | Una lectura (1120), dos registros de error (1118 y 1119) |
| Interpelar | Dos recuentos (3 y 4) | Dos recuentos (908 y 909) |
| Noticias | Dos registros de error (1112 y 1111) | Dos registros de error (1113 y 1114) |
| Cumplir, Actuar, Observar y Refinar | Un registro de error en cada uno (1120 en Cumplir, 1002 en los demás) | Un registro de error en cada uno (1205, 1141, 1017 y 1015) |

Los manejadores de error siguen siendo los mismos. Solo cambió el nombre del servicio en sus mensajes, de «(Airtable)» a «(Supabase)».

### Las operaciones de Make

En la parte que toca la memoria, contando una operación por cada ejecución de un módulo:

| Tarea | Antes | Ahora |
|---|---|---|
| Buscar recuerdos y marcar su acceso (hasta 10 elegidos) | 6 | 1 |
| Leer y marcar *N* observaciones al reflexionar | *N* + 3 | 2 |
| Olvidar *N* recuerdos | *N* + 3 | 1 |
| Contar los mensajes recientes en Telegram | 2 | 1 |

Las cifras de antes están calculadas a partir del flujo, porque Make ya no conservaba ejecuciones de esa versión. Una búsqueda completa de Recuperar en una conversación pasa así de 14 operaciones a 9, y esas 9 sí están medidas.

## 3. El camino

1. **Base de datos.** Se creó el proyecto de Supabase en Europa, con la tabla, sus permisos y un índice.
2. **Copia.** Se exportó Airtable y se cargaron los 471 recuerdos. Las huellas de todos los campos y de todos los vectores coincidieron en los dos lados.
3. **Búsqueda.** Se escribió en SQL la fórmula de Park *et al.* (2023) que usaba Recuperar, y se comparó con el código de Make antes de tocar ningún escenario.
4. **Conexión.** Make se conectó a Supabase con la clave secreta del proyecto, que solo está guardada en Make.
5. **Funciones de apoyo.** Se añadieron `marcar_reflejadas` y `olvidar`, y se compararon con las fórmulas de Airtable.
6. **Prueba en Make.** Un escenario aparte leyó y escribió filas reales, también con resultados vacíos.
7. **Cambio.** Se modificaron los 12 escenarios, comparando su estructura antes y después.
8. **Pruebas.** Se llamó a los escenarios con un agente de prueba y se provocaron dos errores.
9. **Limpieza.** Se borraron los datos de prueba y se comprobó que la tabla volvía a ser idéntica a la original.

### Tropiezos

| Qué pasó | Causa | Solución |
|---|---|---|
| No se podían enviar los datos directamente a Supabase | El entorno de trabajo no tenía salida a ese dominio | Se cargaron en 28 partes con una función temporal, ya desactivada |
| Supabase rechazó el primer vector con «invalid input syntax for type vector» | Al convertir una lista en texto, Make separa los números con un espacio de no separación, que PostgreSQL no admite. Airtable lo guardaba sin comprobarlo | Unir los números de forma explícita: `join(embedding.values; ",")` |
| Reflexionar falló con «'{empty}' is not a valid key» | Varias fórmulas usaban nombres de campo sin comillas, como `map(24.array; json)`, y Make los leía como vacíos. El fallo era anterior a la migración | Escribirlos entre comillas: `map(24.array; "json")` |
| Olvidar gastaba unos 2.880 créditos al mes sin hacer nada | Estaba programado cada 15 minutos, aunque funciona por webhook | Ahora se ejecuta solo cuando lo llaman |
| La función `olvidar` dejaba un registro aunque no borrara nada | No seguía lo que decía la nota del escenario | Si no borra nada, no escribe nada |

## 4. Comprobaciones

| Qué se comprobó | Resultado |
|---|---|
| Copia de los datos | 471 recuerdos, 466 con vector (los otros 5 tampoco lo tenían en Airtable), idénticos |
| Búsqueda en SQL frente al código de Make | 2.796 búsquedas con los 15 primeros resultados de cada una: mismo contenido y mismo orden. Diferencia máxima en la puntuación: 0,0001 |
| Código nuevo de Recuperar frente al anterior | 336 combinaciones de entrada, sin diferencias |
| Selección de `olvidar` frente a la fórmula de Airtable | Los mismos recuerdos en dos fechas: 10 y 29 |
| Escribir, Recuperar, Reflexionar y Olvidar, llamados por su webhook | Correctos, también con varias consultas, sin observaciones y por debajo del umbral |
| Conversación completa por el Loop | Respondió, y guardó el mensaje y la respuesta |
| Telegram, Despertador e Interpelar | Probado solo el módulo nuevo, con datos simulados. Correcto |
| Registros de error | Probados dos de los ocho. Los demás tienen la misma configuración |
| Fallos provocados en Recuperar y Escribir | Responden 500 con el paso y el servicio que falló |

La comparación de la búsqueda se hizo ejecutando el código de Make fuera de Make, con los datos exportados. Queda por hacer la prueba desde Telegram con un mensaje real.

## 5. Qué conviene saber

- **El borrado es definitivo.** Lo que borra Olvidar no pasa por ninguna papelera.
- **El plan gratuito no hace copias de seguridad automáticas** y [pausa el proyecto tras una semana de poca actividad](https://supabase.com/kb/faqs/platform/database-only-cost). Con el proyecto en pausa, Borja no puede leer ni guardar recuerdos.
- **La clave secreta da acceso completo a la base de datos.** Solo debe estar en la conexión de Make.

### Cómo volver atrás

La tabla de Airtable no se modificó y sirve como copia hasta el 26 de noviembre de 2026, fecha del último recuerdo que guardó. Para volver, hay que restaurar en Make la versión anterior de los 12 escenarios desde su historial de versiones, mientras Make la conserve. Los recuerdos posteriores a la migración solo están en Supabase y habría que llevarlos aparte.

## 6. Pendiente

- Actualizar los blueprints de este repositorio y las imágenes que se dibujan a partir de ellos, que son todavía los de la versión con Airtable. La documentación ya describe la versión con Supabase.
- Decidir si los compromisos pasan también a Supabase.
