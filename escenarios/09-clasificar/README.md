# 09 · Clasificar

**Escenario:** `[Human_proxy]:[03-Planning] (09/20) | Clasificar`
**Blueprint:** [`09-clasificar.blueprint.json`](09-clasificar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_CLASIFICAR__`).
**Lo llama:** el Loop (módulo 80), en cada mensaje.

## Función

Interpreta el mensaje del usuario. Es el primer paso de la planificación, y lo hace en dos llamadas a Claude, cada una con un solo encargo:

1. **Categorizar.** Dice qué hace el usuario con su mensaje, según los actos de habla del modelo de compromisos de Shoham (1993):

   | Acto | Cuándo |
   |---|---|
   | `REQUEST` | Pide algo. |
   | `UNREQUEST` | Pide que se deje de hacer algo. |
   | `INFORM` | Cuenta algo, o pregunta algo que se puede contestar ya. |
   | `NINGUNO` | No espera respuesta. |

2. **Según el acto:**
   - **Desambiguar**, si es REQUEST o UNREQUEST: reescribe la petición como un compromiso.
   - **Contestar**, si es INFORM: escribe la respuesta en neutro.
   - Si es NINGUNO, no hace nada más.

Clasificar no mira si el agente sabe hacer lo que le piden, ni si ya lo tenía apuntado, ni decide si se acepta. De eso se encarga [Comprometer](../08-comprometer). Tampoco escribe al usuario: devuelve el resultado al Loop.

## De la petición al compromiso

Un compromiso es una sola frase que dice lo que el agente tiene que hacer. Tiene que sostenerse sola: quien la lea sin haber visto la conversación sabe exactamente qué hay que hacer.

| | Ejemplo |
|---|---|
| **Petición** | «Avísame cuando salgan las entradas, si no son muy caras» |
| **Compromiso** | Avisar a Marta cuando salgan a la venta las entradas del concierto de la Filarmónica en Valencia, si no son muy caras, desde el 10/05/2027 hasta el 17/05/2027. [¿A partir de qué precio son caras?] |

- **Lo que aclara el contexto va dentro.** En el ejemplo, de qué concierto se habla sale de la conversación.
- **Lo que sigue sin definir va detrás, como preguntas entre corchetes.** No se inventa ni impide seguir: Comprometer lo resuelve en el plan.
- **Siempre lleva fechas completas.** Si se puede hacer ya, es para hoy. Si hay que esperar a que pase algo y no se dice hasta cuándo, es desde hoy y durante una semana.

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `chat_id` | Chat. Llega, pero este escenario no lo usa. |
| `usuario` | Nombre del usuario. |
| `mensaje` | Mensaje que se clasifica. |
| `descripcion` | Quién es el agente (perfil). |
| `cache` | Lo que el agente ha aprendido sobre cómo tratar al usuario. |
| `recuerdos` | Recuerdos relacionados con el mensaje. |
| `mensajes` | Mensajes anteriores del chat. |

Los cuatro últimos los reúne Recuperar y los pasa el Loop. Clasificar no lee ningún almacén ni la base de datos.

## Respuesta

200, en JSON, siempre con los mismos dos campos:

```json
{"acto": "REQUEST", "texto": "Avisar a Marta cuando salgan a la venta las entradas…"}
```

| `acto` | `texto` |
|---|---|
| `REQUEST` | El compromiso. |
| `UNREQUEST` | Lo que hay que dejar de hacer. |
| `INFORM` | La respuesta para el usuario, en neutro. |
| `NINGUNO` | Vacío. |

Si falla un paso, responde 500 con `{"error": "Clasificar › <paso> (<servicio>)"}`.

## Flujo

```
1 Webhook
975 Claude: categorizar
962 Router por acto
├─ Ruta 1: 976 Claude: desambiguar → 966 Respuesta 200  [REQUEST o UNREQUEST]
├─ Ruta 2: 977 Claude: contestar → 967 Respuesta 200  [INFORM]
└─ Ruta 3: 965 Respuesta 200  [NINGUNO]
```

## Módulos

Los tres módulos de Claude usan `claude-haiku-5-5`. Los tres prompts tienen la misma forma: la petición, un ejemplo y el contexto.

### 1. Webhook

Recibe el mensaje y el contexto que ha reunido el Loop.

### 975. Categorizar (Claude Haiku 5.5)

```
<peticion>
Di qué hace el usuario con su último mensaje:
REQUEST: pide algo.
UNREQUEST: pide que se deje de hacer algo.
INFORM: cuenta algo o pregunta algo que se puede contestar ya.
NINGUNO: no espera respuesta.
</peticion>

<ejemplo>
Conversación: el agente dijo: «¿Quieres que te avise cuando salgan las entradas?»
Mensaje del usuario: «Vale»
Resultado: REQUEST
</ejemplo>

<contexto>
Nombres del agente y del usuario, conversación y último mensaje.
</contexto>
```

Responde a través de una herramienta obligatoria, `resultado`, con un solo campo, `acto`, limitado a los cuatro valores. Así no puede devolver otra cosa.

### 962. Router por acto

Lleva cada mensaje a la ruta de su acto. Siempre se toma una.

### 976. Desambiguar (Claude Haiku 5.5)

```
<peticion>
Reescribe la petición del usuario como un compromiso: una sola frase, casi con sus mismas palabras, que diga lo que el agente tiene que hacer. Quien la lea sin haber visto la conversación tiene que saber exactamente qué hay que hacer, así que mete dentro lo que el contexto aclare. Lo que siga sin definir ponlo detrás, como preguntas entre corchetes. No inventes nada.
Todo compromiso lleva sus fechas completas, como 02/01/2027: el día en que hay que hacerlo o, si es para un periodo, desde cuándo y hasta cuándo. Si se puede hacer ya, es para hoy. Si hay que esperar a que pase algo y no se dice hasta cuándo, es desde hoy y durante una semana.
Escribe solo el compromiso.
</peticion>

<ejemplo>
Hoy es 10/05/2027.
Conversación: Marta dijo: «Quiero ir al concierto de la Filarmónica en Valencia»
Mensaje de Marta: «Avísame cuando salgan las entradas, si no son muy caras»
Compromiso: Avisar a Marta cuando salgan a la venta las entradas del concierto de la Filarmónica en Valencia, si no son muy caras, desde el 10/05/2027 hasta el 17/05/2027. [¿A partir de qué precio son caras?]
</ejemplo>

<contexto>
Día, fecha y hora de Madrid, quién es el agente, nombre del usuario, lo aprendido sobre él, recuerdos, conversación y último mensaje.
</contexto>
```

Responde en texto, no en JSON.

El límite de longitud de la respuesta (`max_tokens`) está en 8.192. Claude razona antes de escribir, y ese razonamiento cuenta para el límite: si es corto, lo puede gastar entero sin llegar a escribir nada.

### 977. Contestar (Claude Haiku 5.5)

```
<peticion>
Contesta al usuario en una o dos frases, en tono neutro y sin prometerle nada. Si pregunta un dato que no está en el contexto y puede haber cambiado, como un precio, di que no lo tienes.
</peticion>

<ejemplo>
Conversación: Marta dijo: «El jueves tengo el examen de conducir»
Mensaje de Marta: «He aprobado»
Resultado: Enhorabuena por el examen de conducir, Marta.
</ejemplo>

<contexto>
El mismo que en Desambiguar.
</contexto>
```

Responde a través de la herramienta obligatoria `resultado`, con un campo, `respuesta`. La voz del agente se la pone después [Enviar](../17-enviar).

### 966, 967 y 965. Respuesta

Devuelven al Loop `acto` y `texto`, escapados.

## Gestión de errores

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 975 | 978 → 979 | `Clasificar › clasificación del mensaje (Claude)` |
| 976 | 980 → 982 | `Clasificar › desambiguar la petición (Claude)` |
| 977 | 981 → 983 | `Clasificar › contestar al usuario (Claude)` |
| 966, 967, 965 | 973, 974, 970 | Solo Commit. |

En los tres casos con cuerpo, el manejador responde 500 con ese cuerpo y hace Commit.

## Comprobaciones

Probado el 1 de enero de 2027:

| Caso | Resultado |
|---|---|
| «Avísame cuando suba», hablando de Repsol y de vender a partir de 12 euros | `REQUEST`, con el valor y el precio dentro del compromiso. Antes de añadir las fechas |
| Pedir que mire un índice y diga qué valor conviene, por Telegram | `REQUEST`, con la fecha de ese día y dos preguntas entre corchetes |

Tarda unos 4 segundos en una petición.

Faltan por probar con esta versión `UNREQUEST`, `INFORM` y `NINGUNO`. En `UNREQUEST`, Desambiguar escribe también fechas, aunque el usuario no las diga: hay que ver si eso confunde a Comprometer al buscar qué se anula.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_CLASIFICAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_CLASIFICAR__` en el Loop. |
| `__CONEXION_CLAUDE__` | La conexión con Claude, con una clave de la API de Anthropic (módulos 975, 976 y 977). |

Después de importar hay que fijar la programación en *Immediately*.
