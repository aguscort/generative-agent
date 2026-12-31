# 03 · Escribir

**Escenario:** `[Human_proxy]:[02-Memoria] (03/20) | Escribir`
**Blueprint:** [`03-escribir.blueprint.json`](03-escribir.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_ESCRIBIR__`).
**Lo llaman:** el Loop, Comprometer, Cumplir y Reflexionar. También el Despertador, Noticias, Actuar, Observar y Refinar, cuando tienen que apuntar un error.

## Función

Es la única puerta de escritura en la memoria (*memory stream*, en la terminología de Park et al., 2023). Antes de guardar un recuerdo hace dos cosas:

1. le pone nota de importancia, de 1 a 10;
2. calcula su vector semántico (*embedding*).

Con esos dos datos lo guarda como una fila nueva de la tabla `memory_stream`. Recuperar usa después la importancia y el vector para puntuar los recuerdos.

## Entrada

Cuerpo JSON del webhook:

| Campo | Obligatorio | Contenido |
|---|---|---|
| `memoria` | sí | Texto del recuerdo. |
| `tipo` | sí | `observacion` (lo que pasa en un chat, y los errores), `compromiso` (una petición con lo que se decidió, o cómo acabó) o `reflexion` (una conclusión). Es texto libre: Escribir no comprueba el valor. |
| `agente` | sí | Nombre del agente. |
| `chat_id` | sí | Chat al que pertenece el recuerdo, o `GLOBAL`. |
| `autor` | sí | `usuario`, `agente` o `sistema`. |
| `evidencias` | no | Lista de identificadores (`rec…`) de los recuerdos en los que se apoya el recuerdo. Lo usan las reflexiones. |
| `plan_ubicacion`, `plan_inicio`, `plan_duracion_min` | no | Datos de un plan. Están en la estructura del webhook, pero el escenario no los guarda. |

## Respuesta

| Caso | Código | Cuerpo |
|---|---|---|
| Correcto | 200 | `{"id": "<rec…>", "importancia": "<n>", "tipo": "<tipo>"}` |
| Fallo | 500 | `{"error": "Escribir › <paso> (<servicio>)"}` |

`id` es el identificador del recuerdo creado. Reflexionar lo usa para añadir después las evidencias. `importancia` se devuelve como texto.

## Flujo

```
1 Webhook
2 Gemini: importancia
3 Gemini: embedding
912 Supabase: alta del recuerdo
5 Respuesta 200
```

## Módulos

### 1. Webhook

Recibe el recuerdo.

### 2. Importancia (Gemini 3.8 Flash)

Puntúa la importancia económica del recuerdo. El modelo responde en JSON, según el esquema `{"importancia": <entero>}`.

```
<context>
Recuerdo (autor: {{autor}}): {{memoria}}
</context>

<instructions>
En una escala del 1 al 10, donde:
- 1 es económicamente irrelevante (p. ej., un saludo o una charla trivial).
- 10 es de máxima trascendencia económica (p. ej., una operación de gran volumen, una pérdida o ganancia importante, un movimiento brusco del mercado).

Puntúa con un número entero la importancia económica del recuerdo anterior para {{agente}} o para su interlocutor.
</instructions>
```

En Park et al., la importancia mide lo conmovedor (*poignancy*) del recuerdo. Aquí el criterio se ha cambiado por la trascendencia económica, porque el agente es un asesor financiero.

### 3. Embedding (Gemini Embedding 2)

Calcula el vector del texto del recuerdo, con 768 dimensiones.

### 912. Alta del recuerdo (Supabase, *Create a Row*)

Crea una fila en la tabla `memory_stream`:

| Columna | Valor |
|---|---|
| `memoria`, `tipo`, `agente`, `chat_id`, `autor` | Los campos del mismo nombre que llegan al webhook. |
| `importancia` | La nota del módulo 2. |
| `embedding` | El vector del módulo 3: `[{{join(3.embedding.values; ",")}}]`. |
| `evidencias` | La lista que llega, con la sintaxis de PostgreSQL: `{ {{join(1.evidencias; ",")}} }`. Si no llega, queda vacía. |
| `ultimo_acceso` | Fecha y hora del alta. |

La base de datos pone el resto: el identificador, la fecha de creación y `reflejada`, que empieza en `false`.

Los números del vector se unen con `join`. Si se mapea la lista directamente, Make los separa con un espacio de no separación y la base de datos rechaza el vector.

### 5. Respuesta

Responde 200 con el identificador, la importancia y el tipo del recuerdo creado.

## Gestión de errores

Escribir es un escenario llamado. Cada módulo que puede fallar responde 500 con el origen del fallo y hace Commit. Commit detiene la ejecución sin marcarla como fallida, de modo que el escenario no se desactiva.

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 2 | 901 → 902 | `{"error": "Escribir › puntuación de importancia (Gemini)"}` |
| 3 | 903 → 904 | `{"error": "Escribir › embedding del recuerdo (Gemini)"}` |
| 912 | 905 → 906 | `{"error": "Escribir › guardado del recuerdo (Supabase)"}` |
| 5 | 909 | Solo Commit. |

## La tabla `memory_stream`

Escribir es el escenario que guarda los recuerdos. No pasan por él la nota de Olvidar, algunos registros de error y los recuerdos que Comprometer y Cumplir guardan por su cuenta cuando Escribir falla. Se guardan directamente, sin importancia ni vector.

| Columna | La rellena |
|---|---|
| `memoria`, `tipo`, `agente`, `chat_id`, `autor`, `importancia`, `embedding` | Escribir |
| `id`, `creado` | La base de datos |
| `ultimo_acceso` | Escribir y Recuperar |
| `evidencias` | Escribir y Reflexionar |
| `reflejada` | Reflexionar |
| `plan_ubicacion`, `plan_inicio`, `plan_duracion_min` | Nadie, por ahora |

Los tipos de cada columna, las decisiones de diseño y el SQL para crearla están en [base-de-datos.md](../../docs/base-de-datos.md).

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_ESCRIBIR__` | Un webhook nuevo. Su URL es `__WEBHOOK_ESCRIBIR__` en los escenarios que lo llaman. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulos 2 y 3). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulo 912). |

Después de importar hay que fijar la programación en *Immediately*.
