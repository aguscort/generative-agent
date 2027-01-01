# 04 · Reflexionar

**Escenario:** `[Human_proxy]:[02-Memoria] (04/20) | Reflexionar`
**Blueprint:** [`04-reflexionar.blueprint.json`](04-reflexionar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_REFLEXIONAR__`).
**Lo llama:** el Despertador, cada mañana, una vez por cada chat que tenga observaciones sin reflejar.

## Función

Implementa la reflexión de Park et al. (2023): a partir de las experiencias recientes, el agente saca conclusiones de nivel superior y las guarda en la memoria como recuerdos nuevos.

El proceso tiene cinco pasos:

1. **Umbral.** Suma la importancia de las observaciones que todavía no se han reflejado. Si no llega a 30, no reflexiona.
2. **Preguntas.** Con esas observaciones, Gemini formula hasta tres preguntas sobre el interlocutor, su economía o la actuación del agente.
3. **Recuperación.** Por cada pregunta, Recuperar trae los recuerdos relacionados, sean de cuando sean.
4. **Conclusiones.** Con lo recuperado, Gemini escribe como máximo dos conclusiones nuevas y decide si hace falta actuar.
5. **Cierre.** Guarda las conclusiones con sus evidencias, marca como reflejadas las observaciones de las que ha partido y, si hay acción, la pide a Comprometer.

Cada conclusión es algo que el agente debe tener presente a partir de ahora. Un encargo pendiente no lo es: las tareas van como acción a Comprometer. Para no repetirse, Gemini sabe cuáles de los recuerdos recuperados son conclusiones anteriores y tiene la instrucción de no volver a escribirlas.

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `chat_id` | Chat sobre el que se reflexiona. |

## Respuesta

| Caso | Código | Cuerpo |
|---|---|---|
| Sin observaciones o por debajo del umbral | 200 | `{"estado": "sin material suficiente", "agente": "<agente>", "chat_id": "<chat>"}` |
| Sin preguntas | 200 | `{"estado": "reflexion completada", "agente": "<agente>", "chat_id": "<chat>", "reflexiones": 0}` |
| Reflexión hecha | 200 | `{"estado": "reflexion completada", "agente": "<agente>", "chat_id": "<chat>", "reflexiones": <n>}` |
| Fallo | 500 | `{"error": "Reflexionar › <paso> (<servicio>)"}` |

## Llamadas a otros escenarios

| Módulo | Destino | Cuerpo | Espera |
|---|---|---|---|
| 16 | Recuperar | `agente`, `chat_id`, `consultas` (lista de preguntas), `k: 10` | 180 s |
| 11 | Memorizar | `memoria` (la conclusión), `tipo: "reflexion"`, `agente`, `chat_id`, `autor: "sistema"`, `evidencias` (lista de identificadores) | 120 s |
| 31 | Comprometer | `acto: "DECISION"`, `agente`, `chat_id`, `accion`, `dia`, `hora`, `fin: ""`, `condicion`, `simbolos`, `contenido`, `origen: "reflexion"`, `nivel: 1`. Comprometer ya solo lee `acto`, `agente`, `chat_id`, `contenido` y `origen` | 120 s |

Todas usan la conexión de API key de Make. A Recuperar se le espera más porque él, a su vez, puede esperar a Resumen hasta 120 segundos.

## Flujo

```
1 Webhook
972 Supabase: observaciones sin reflejar
22 Router del umbral
├─ Ruta 1  [No llega al umbral]
│  23 Respuesta «sin material suficiente»
└─ Ruta 2  [Llega al umbral]
   7 Gemini: preguntas
   15 Iterador de líneas
   24 Agregador de preguntas  [Es una pregunta]
   25 Router de preguntas
   ├─ Ruta 1  [Hay preguntas]
   │  16 HTTP → Recuperar
   │  26 Iterador de resultados
   │  17 Agregador de texto: recuerdos por pregunta
   │  8 Gemini: conclusiones y acción
   │  9 Lectura del JSON
   │  30 Router de cierre
   │  ├─ Ruta 1: 10 Iterador de conclusiones → 11 HTTP → Memorizar
   │  ├─ Ruta 2: 974 Supabase: función marcar_reflejadas → 31 HTTP → Comprometer  [La reflexión exige actuar]
   │  └─ Ruta 3: 32 Respuesta «reflexion completada»
   └─ Ruta 2  [No hay preguntas]
      975 Supabase: función marcar_reflejadas
      43 Respuesta «reflexion completada», 0 reflexiones
```

## Módulos

### 1. Webhook

Recibe el agente y el chat.

### 972. Observaciones sin reflejar (Supabase, *Make an API Call*)

Lee de la tabla `memory_stream` las observaciones del chat que todavía no se han reflejado. Entran también los recuerdos de tipo `compromiso`, que cuentan qué se pidió, qué se decidió y cómo acabó: de ahí puede salir una conclusión sobre cómo trabaja el agente.

```
GET /rest/v1/memory_stream
    select=id,memoria,importancia
    agente=eq.<agente>
    chat_id=eq.<chat>
    tipo=in.(observacion,compromiso)
    reflejada=is.false
    order=creado.desc
    limit=500
```

Las trae de la más reciente a la más antigua. Las que pasen de 500 quedan para la siguiente reflexión.

Devuelve una sola lista en `body`, vacía si no hay ninguna. Esa misma lista se usa tres veces: para sumar el umbral, para formular las preguntas y para marcar las observaciones al final. Así, las observaciones que se cuentan, las que se analizan y las que se marcan son siempre las mismas.

### 22. Router del umbral

Los dos filtros calculan la suma de las importancias de la lista:

```
ifempty(sum(map(972.body; "importancia")); 0)
```

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | No llega al umbral | suma < 30 |
| 2 | Llega al umbral | suma ≥ 30 |

Si no hay ninguna observación, la suma es 0 y va por la ruta 1. Un recuerdo guardado sin importancia, porque Gemini falló, suma 0.

En Park et al. el umbral es 150, con agentes que acumulan sucesos durante todo el día. Aquí es 30, porque el agente solo tiene lo que se habla en un chat.

### 23. Respuesta «sin material suficiente»

Responde 200 y termina, sin escribir ni marcar nada. Las observaciones se vuelven a sumar en la siguiente llamada, junto con las nuevas.

### 7. Preguntas (Gemini 3.8 Flash)

```
Esto es lo que ha vivido {{agente}} desde su última reflexión, de lo más reciente a lo más antiguo:
{{un recuerdo por línea}}

¿Cuáles son las tres preguntas más importantes que estos recuerdos permiten responder sobre su interlocutor, su economía o la actuación de {{agente}}?

Escribe una pregunta por línea, sin numerarlas. Si no dan para ninguna, responde NINGUNA.
```

Sigue a Park et al., donde las preguntas salen de los propios recuerdos y tratan de quienes aparecen en ellos. Todavía no se saca ninguna conclusión. Las preguntas sirven para buscar en toda la memoria.

### 15. Iterador de líneas

Parte la respuesta de Gemini por saltos de línea y entrega cada línea por separado.

### 24. Agregador de preguntas

**Filtro de entrada: «Es una pregunta».** La línea tiene que tener texto y ser distinta de `NINGUNA`, sin distinguir mayúsculas.

Junta las preguntas en una lista, vacía si no hay ninguna, y guarda de cada una dos versiones:

| Campo | Contenido | Uso |
|---|---|---|
| `pregunta` | El texto tal cual. | El prompt del módulo 8. |
| `json` | El texto entre comillas y escapado. | El cuerpo de la llamada a Recuperar. |

### 25. Router de preguntas

| Ruta | Filtro | Qué hace |
|---|---|---|
| 1 | Hay preguntas | Sigue la reflexión. |
| 2 | No hay preguntas | Marca las observaciones como reflejadas (975) y responde con 0 reflexiones (43). |

Las observaciones se marcan aunque no haya preguntas, para no volver a leer lo mismo cada mañana.

### 16. Recuperación (HTTP → Recuperar)

Hace una sola llamada con todas las preguntas:

```json
{"agente": "…", "chat_id": "…", "consultas": ["pregunta 1", "pregunta 2"], "k": 10}
```

Recuperar devuelve en `resultados` un bloque por pregunta, en el mismo orden. Cada bloque trae los 10 recuerdos mejor puntuados de dos formas: como texto con sus identificadores (`texto_ids`) y como lista con el tipo de cada uno (`memorias`).

### 26. Iterador de resultados

Recorre los bloques. Su número de orden indica a qué pregunta de la lista del módulo 24 corresponde cada uno.

### 17. Recuerdos por pregunta (agregador de texto)

Monta un bloque por pregunta:

```
Pregunta: <pregunta>
(rec…) <recuerdo>
(rec…) <recuerdo>
…
Conclusiones anteriores entre estas afirmaciones: rec…, rec…
```

La última línea lista los identificadores de los recuerdos de tipo `reflexion`, sacados de `memorias`:

```
join(map(26.memorias; "id"; "tipo"; "reflexion"); ", ")
```

Los nombres de los campos van entre comillas en todas las fórmulas `map`. Sin ellas, Make los lee como vacíos y da el error «'{empty}' is not a valid key».

### 8. Conclusiones y acción (Gemini 3.8 Flash, salida JSON)

```
Eres {{agente}} y estás repasando lo que recuerdas. Ahora es {{fecha y hora}}, hora de Madrid.

{{bloques del módulo 17}}

Primero, escribe como máximo dos conclusiones nuevas que se deduzcan de estos recuerdos: algo que debas tener presente a partir de ahora sobre tu interlocutor, su economía o tu manera de actuar. Cada una en una frase, con los identificadores de los recuerdos en los que se apoya. No repitas las conclusiones anteriores. Si no hay ninguna nueva, no escribas ninguna. Un encargo pendiente no es una conclusión.

Después, decide si lo que has visto te obliga a hacer algo concreto, de un solo paso. Casi nunca hará falta. Si hace falta, di qué harás y, si importan, el día, la hora o la condición.
```

El formato de la respuesta no está en el texto, sino en el esquema JSON del módulo, con una descripción de cada campo:

| Campo | Contenido |
|---|---|
| `insights` | Lista de conclusiones. Cada una lleva `insight`, el texto, y `evidencias`, los identificadores `rec…`. |
| `accion.necesaria` | Si hace falta actuar. Si es `false`, los demás campos van vacíos. |
| `accion.accion` | `informar`, `preguntar`, `investigar`, `cotizar` o `estudiar`. |
| `accion.dia`, `accion.hora` | `AAAA-MM-DD` y `HH:mm`, vacíos si es para ahora. |
| `accion.condicion` | Condición de la que depende. |
| `accion.simbolos` | Tickers de Yahoo Finance, separados por comas. |
| `accion.contenido` | Lo que hará, en una frase con todos los datos. |

### 9. Lectura del JSON

Convierte la respuesta de Gemini en datos: la lista `insights` y el objeto `accion`. Hace también de control: si la respuesta llegara a medias, la ejecución se detiene aquí y las observaciones no se marcan.

### 30. Router de cierre

No elige: las tres rutas se ejecutan en orden, y una no empieza hasta que acaba la anterior.

| Ruta | Módulos | Qué hace |
|---|---|---|
| 1 | 10 → 11 | Por cada conclusión, la guarda con Memorizar como `reflexion` en el chat, junto con sus evidencias. |
| 2 | 974 → 31 | Marca como reflejadas todas las observaciones que leyó el módulo 972, con la función `marcar_reflejadas`. Después, si `necesaria` es true y hay `accion` y `contenido`, pide a Comprometer el compromiso como DECISION. Comprometer aplica sus reglas, hace el plan y decide si lo acepta. |
| 3 | 32 | Responde con el número de conclusiones. |

Si algo falla, la ejecución se detiene y lo que venía detrás no se hace. Por eso el orden importa:

- si falla el guardado de una conclusión, las observaciones no se marcan y entran de nuevo en la siguiente reflexión;
- si falla Comprometer, las conclusiones ya están guardadas y las observaciones marcadas. Solo se pierde esa acción, y no se repiten las conclusiones al día siguiente.

Las evidencias viajan en el cuerpo como una lista JSON. Las comillas entre identificadores se ponen con `decodeURL("%22,%22")`, porque las fórmulas de Make no admiten comillas escapadas:

```
"evidencias": ["{{join(10.evidencias; decodeURL("%22,%22"))}}"]
```

## Gestión de errores

Cada módulo que puede fallar responde 500 con el origen del fallo y hace Commit. Las respuestas solo hacen Commit.

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 972 | 957 → 958 | `Reflexionar › búsqueda de observaciones sin reflejar (Supabase)` |
| 7 | 943 → 944 | `Reflexionar › preguntas de alto nivel (Gemini)` |
| 16 | 945 → 946 | `Reflexionar › recuperación de recuerdos (Recuperar)` |
| 8 | 947 → 948 | `Reflexionar › conclusiones (Gemini)` |
| 9 | 949 → 950 | `Reflexionar › lectura de las conclusiones (JSON)` |
| 11 | 951 → 952 | `Reflexionar › guardado de la reflexión (Memorizar)` |
| 31 | 955 → 956 | `Reflexionar › decisión de actuar (Comprometer)` |
| 974 | 959 → 960 | `Reflexionar › marcado de observaciones reflejadas (Supabase)` |
| 975 | 969 → 970 | `Reflexionar › marcado de observaciones reflejadas (Supabase)` |
| 23, 32, 43 | 962, 961, 971 | Solo Commit. |

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_REFLEXIONAR__` | Un webhook nuevo. Su URL es la que usa el Despertador. |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulos 972, 974 y 975). La función `marcar_reflejadas` tiene que estar creada en la base de datos. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulos 7 y 8). |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key para las llamadas a otros escenarios. |
| `__WEBHOOK_RECUPERAR__`, `__WEBHOOK_MEMORIZAR__`, `__WEBHOOK_COMPROMETER__` | Las URL de esos escenarios. |

Después de importar:

- fija la programación en *Immediately*;
- comprueba que el agregador 24 muestra sus campos, pregunta y json.
