# 03 · Memorizar

**Escenario:** `[Human_proxy]:[02-Memoria] (03/20) | Memorizar`
**Blueprint:** [`03-memorizar.blueprint.json`](03-memorizar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_MEMORIZAR__`).
**Lo llaman:** el Loop, Comprometer, Cumplir y Reflexionar. También el Despertador, Noticias, Actuar, Observar y Refinar, cuando tienen que avisar de un fallo.

## Función

Es la única puerta de escritura en la memoria (*memory stream*, en la terminología de Park et al., 2023). Antes de guardar un recuerdo hace dos cosas:

1. le pone nota de importancia, de 1 a 10;
2. calcula su vector semántico (*embedding*).

Con esos dos datos lo guarda como una fila nueva de la tabla `memory_stream`. Recuperar usa después la importancia y el vector para puntuar los recuerdos.

Recibe también los avisos de fallo de los demás escenarios, con tipo `error`. Esos no son recuerdos del agente: van a la tabla `errores`, sin pasar por Gemini.

Si Gemini falla, el recuerdo no se pierde: se guarda con lo que haya, y el fallo se apunta en `errores`.

## Entrada

Cuerpo JSON del webhook:

| Campo | Obligatorio | Contenido |
|---|---|---|
| `memoria` | sí | Texto del recuerdo o del aviso de fallo. |
| `tipo` | sí | `observacion` (lo que pasa en un chat), `compromiso` (una petición con lo que se decidió, o cómo acabó), `reflexion` (una conclusión) o `error` (un aviso de fallo). Es texto libre: Memorizar solo mira si es `error`. |
| `agente` | sí | Nombre del agente. |
| `chat_id` | sí | Chat al que pertenece el recuerdo, o `GLOBAL`. |
| `autor` | sí | `usuario`, `agente` o `sistema`. |
| `evidencias` | no | Lista de identificadores (`rec…`) de los recuerdos en los que se apoya. La usan las reflexiones. Tiene que llegar como lista: un texto con los identificadores separados por comas se guarda vacío. |
| `plan_ubicacion`, `plan_inicio`, `plan_duracion_min` | no | Datos de un plan. Están en la estructura del webhook, pero el escenario no los guarda. |

## Respuesta

| Caso | Código | Cuerpo |
|---|---|---|
| Recuerdo guardado | 200 | `{"id": "<rec…>", "agente": "<agente>", "chat_id": "<chat>", "importancia": "<n>", "tipo": "<tipo>"}` |
| Error apuntado | 200 | `{"id": "<n>", "agente": "<agente>", "chat_id": "<chat>", "tipo": "error"}` |
| Fallo | 500 | `{"error": "Memorizar › <paso> (<servicio>)"}` |

`id` es el identificador de la fila creada. `importancia` se devuelve como texto, y vacía si Gemini no ha podido puntuar el recuerdo.

## Flujo

```
1 Webhook
913 Router
├─ Ruta 1  [Es un error]
│  920 Supabase: alta en errores
│  921 Respuesta 200
└─ Ruta 2  [Es un recuerdo]
   2 Gemini: importancia
   3 Gemini: embedding
   912 Supabase: alta del recuerdo
   5 Respuesta 200
```

## Módulos

### 1. Webhook

Recibe el recuerdo o el aviso de fallo.

### 913. Router

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | Es un error | `tipo` es `error`. |
| 2 | Es un recuerdo | `tipo` no es `error`. |

### 920. Alta del error (Supabase, *Create a Row*)

Crea una fila en la tabla `errores` con el `agente`, el `chat_id` y el texto, que va en la columna `error`. La base de datos pone el número y la fecha.

No usa Gemini, así que un fallo de Gemini también se puede apuntar.

### 921. Respuesta al aviso

Responde 200 con el número de la fila, el agente, el chat y el tipo.

### 2. Importancia (Gemini 3.8 Flash)

Puntúa la importancia del recuerdo para la economía o para la relación entre el agente y su interlocutor. El modelo responde en JSON, según el esquema `{"importancia": <entero>}`.

```
Recuerdo (autor: {{autor}}): {{memoria}}

Puntúa del 1 al 10 la importancia de este recuerdo para la economía de {{agente}} o de su interlocutor, o para la relación entre los dos.

1: no cambia nada (un saludo, una charla trivial).
10: cambia mucho la economía o la relación (una pérdida importante, una queja seria por el trato).
```

En Park et al., la importancia mide cuánto marca el recuerdo (*poignancy*), sin limitarlo a un tema. Aquí se mira la economía, porque el agente es un asesor financiero, y la relación, para que una queja por el trato no valga lo mismo que un saludo.

### 3. Embedding (Gemini Embedding 2)

Calcula el vector del texto del recuerdo, con 768 dimensiones. Recuperar usa el mismo modelo y el mismo tamaño para las consultas: si se cambia uno, hay que cambiar el otro.

### 912. Alta del recuerdo (Supabase, *Create a Row*)

Crea una fila en la tabla `memory_stream`:

| Columna | Valor |
|---|---|
| `memoria`, `tipo`, `agente`, `chat_id`, `autor` | Los campos del mismo nombre que llegan al webhook. |
| `importancia` | La nota del módulo 2. Vacía si ha fallado. |
| `embedding` | El vector del módulo 3: `{{if(3.embedding.values; replace("[x]"; "x"; join(3.embedding.values; ",")); null)}}`. Vacío si ha fallado. |
| `evidencias` | La lista que llega, con la sintaxis de PostgreSQL: `{ {{join(1.evidencias; ",")}} }`. Si no llega, queda vacía. |
| `ultimo_acceso` | Fecha y hora del alta. |

La base de datos pone el resto: el identificador, la fecha de creación y `reflejada`, que empieza en `false`.

Los números del vector se unen con `join`. Si se mapea la lista directamente, Make los separa con un espacio de no separación y la base de datos rechaza el vector. El `replace` pone los corchetes dentro de la fórmula, para que el campo quede de verdad vacío cuando no hay vector: con unos corchetes sueltos, la base de datos lo rechazaría.

### 5. Respuesta

Responde 200 con el identificador del recuerdo creado, el agente, el chat, la importancia y el tipo.

## Gestión de errores

**Si falla Gemini** (módulos 2 y 3), el manejador apunta el fallo en `errores` y hace Resume: el recuerdo sigue su camino y se guarda sin nota, sin vector o sin ninguno de los dos. Un recuerdo sin vector no se encuentra por su significado, solo por ser reciente o importante, y nada se lo pone después.

| Módulo | Manejador | Texto en `errores` |
|---|---|---|
| 2 | 914 → 916 | `Error en Memorizar › puntuación de importancia (Gemini) con el recuerdo «…».` |
| 3 | 915 → 917 | `Error en Memorizar › embedding del recuerdo (Gemini) con el recuerdo «…».` |

Si tampoco se puede apuntar el fallo, un manejador anidado hace Resume (918 y 919) y el recuerdo sigue igual.

**Si falla Supabase** (módulos 912 y 920), no hay dónde guardar nada. El manejador responde 500 con el origen del fallo y hace Commit, que detiene la ejecución sin marcarla como fallida, de modo que el escenario no se desactiva.

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 912 | 905 → 906 | `{"error": "Memorizar › guardado del recuerdo (Supabase)"}` |
| 920 | 922 → 924 | `{"error": "Memorizar › guardado del error (Supabase)"}` |
| 5, 921 | 909, 923 | Solo Commit. |

## La tabla `memory_stream`

Memorizar es el escenario que guarda los recuerdos. Todavía no pasan por él los recuerdos que Comprometer y Cumplir guardan por su cuenta cuando Memorizar falla, ni algunos avisos de fallo que otros escenarios escriben directamente en `memory_stream`. Se guardan sin importancia ni vector.

| Columna | La rellena |
|---|---|
| `memoria`, `tipo`, `agente`, `chat_id`, `autor`, `importancia`, `embedding` | Memorizar |
| `id`, `creado` | La base de datos |
| `ultimo_acceso` | Memorizar y Recuperar |
| `evidencias` | Memorizar |
| `reflejada` | Reflexionar |
| `plan_ubicacion`, `plan_inicio`, `plan_duracion_min` | Nadie, por ahora |

Los tipos de cada columna, las decisiones de diseño y el SQL para crearla están en [base-de-datos.md](../../docs/base-de-datos.md).

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_MEMORIZAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_MEMORIZAR__` en los escenarios que lo llaman. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulos 2 y 3). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulos 912, 914, 915 y 920). Las tablas `memory_stream` y `errores` tienen que estar creadas. |

Después de importar hay que fijar la programación en *Immediately*.
