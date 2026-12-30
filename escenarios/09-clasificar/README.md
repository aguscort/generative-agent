# 09 · Clasificar

**Escenario:** `[Human_proxy]:[03-Planning] (09/20) | Clasificar`
**Blueprint:** [`09-clasificar.blueprint.json`](09-clasificar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_CLASIFICAR__`).
**Lo llama:** el Loop (módulo 80), en cada mensaje.

## Función

Interpreta el mensaje del usuario y redacta la respuesta del agente. En una sola llamada a Gemini hace tres cosas:

1. **Examina el mensaje.** Determina qué dice el usuario, qué quiere y qué datos aporta.
2. **Decide el curso de acción y lo clasifica como acto de habla,** según el modelo de compromisos de Shoham (1993):

   | Acto | Curso de acción |
   |---|---|
   | `REQUEST` | Comprometerse a hacer algo más adelante. |
   | `UNREQUEST` | Dejar de ocuparse de algo. |
   | `INFORM` | Contestar ahora y nada más. |
   | `NINGUNO` | No hacer nada. |

3. **Extrae los datos del compromiso y redacta la respuesta,** en el papel del agente, que es la que recibe el usuario.

Antes de contestar mira lo que el agente sabe hacer, que son sus skills. Si el usuario pide para más adelante algo que no sabe hacer, el acto es `INFORM`: la respuesta lo dice y explica qué le falta, y queda apuntado.

Clasificar no tiene la última palabra sobre si el compromiso se acepta: la tiene Comprometer, que lo comprueba con código, y si lo rechaza, el Loop cambia la respuesta por el motivo. Lo que sí hace Clasificar es dar a Gemini todo el contexto que el Loop ha reunido, más los compromisos vigentes con este usuario, para que la clasificación y la respuesta sean coherentes con lo que el agente ya sabe y ya ha prometido.

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `chat_id` | Chat. |
| `usuario` | Nombre del usuario. |
| `mensaje` | Mensaje que se clasifica. |
| `descripcion` | Quién es el agente (perfil). |
| `resumen` | Resumen del agente en este chat (escenario Resumen). |
| `recuerdos` | Recuerdos relacionados con el mensaje (Recuperar). |
| `mensajes` | Mensajes anteriores del chat (Recuperar). |

## Respuesta

200, en JSON, con todos los campos de la clasificación:

```json
{"acto": "REQUEST", "examen": "…", "curso_accion": "…", "accion": "informar",
 "dia": "2026-11-17", "hora": "09:00", "fin": "", "condicion": "…", "simbolos": "SAN.MC",
 "contenido": "…", "detalle": "{…}", "respuesta": "…"}
```

`detalle` es la respuesta entera de Gemini, en JSON y como texto. Lleva además `necesita`, `comparacion`, `objetivo` y `criterio`, que son los que usa Comprometer para comprobar si el agente sabe hacerlo y para fijar los criterios de cumplimiento. El Loop todavía no se lo pasa ([issue 34](https://github.com/aguscort/generative-agent/issues/34)).

Si falla un paso, responde 500 con `{"error": "Clasificar › <paso> (<servicio>)"}`.

## Flujo

```
1 Webhook
54 Almacén Compromisos: compromisos vigentes con este chat
55 Agregador de texto: lista de compromisos
956 Supabase: lo que el agente sabe hacer
50 Gemini: clasificación y respuesta
3 Respuesta 200
957 Supabase: apunta lo que le falta  [Le han pedido algo que no sabe hacer]
```

## Módulos

### 1. Webhook

Recibe el mensaje y el contexto que ha reunido el Loop.

### 54. Compromisos vigentes (almacén Compromisos, *Search records*)

Busca los compromisos cuyos `agente` y `chat` son los de la llamada: los que ha pedido el usuario y los que el agente ha decidido por su cuenta en ese chat. Los ordena por momento y trae como mucho 20. Si no hay ninguno, sigue igualmente.

### 55. Lista de compromisos (agregador de texto)

Una línea por compromiso, en notación AGENT0. Gemini los ve para no prometer dos veces lo mismo y para entender a qué se refiere el usuario.

### 956. Lo que el agente sabe hacer (Supabase)

Llama a la función `catalogo_leer`, que devuelve tres textos listos para el prompt: las skills que funcionan, las averiadas y los datos que ya le han faltado otras veces. Cada skill dice para qué sirve, qué necesita y qué devuelve.

### 50. Clasificación y respuesta (Gemini 3.8 Flash, salida JSON)

Instrucción de sistema:

> Clasificas mensajes para un agente que funciona con el modelo de compromisos de Shoham. Respondes solo con el JSON pedido y no inventas datos que la conversación no da.

El prompt tiene cinco bloques.

**`<task_instructions>`.** Pide examinar el mensaje y, después, proponer el curso de acción, comprobar si el agente sabe hacerlo y clasificarlo en un acto.

**`<agent_capabilities>`.** Las únicas acciones a las que el agente puede comprometerse:

| Acción | Qué es |
|---|---|
| informar | Escribir más adelante al interlocutor por iniciativa propia, con cotizaciones si hacen falta. |
| preguntar | Hacerle más adelante una pregunta. |
| investigar | Buscar información sobre un tema. |
| cotizar | Consultar precios de valores para sí mismo, sin escribir a nadie. |
| estudiar | Analizar un evento o un dato económico cuando se publique. |
| abstenerse | No hacer algo que el interlocutor no quiere (informar o preguntar). |

Después van las skills que funcionan y las averiadas (módulo 956), y la regla: el agente sabe hacer algo si las que funcionan devuelven todos los datos que hacen falta. Para informar y preguntar siempre hace falta `mensaje_id`, la prueba de que el mensaje se ha enviado. Una condición solo sabe comprobarla si compara con un número un dato que devuelve una skill. Contestar ahora y abstenerse no necesitan ninguna.

El bloque dice también el horario de trabajo del agente, laborables de 8:00 a 20:30, y qué pasa con lo que se le pide para otro momento. Así la respuesta promete la fecha que Comprometer va a apuntar.

**`<speech_acts_definitions>`.** Cuándo corresponde cada acto:

| Acto | Cuándo |
|---|---|
| REQUEST | El interlocutor pide algo para más adelante (a una hora, en una fecha o cuando se cumpla una condición), o acepta algo que el agente le ofreció, y el agente sabe hacerlo. Si pide que no le escriba o no le pregunte por algo, el compromiso es abstenerse. |
| UNREQUEST | El interlocutor libera al agente de algo que le había pedido, o retira una prohibición; en este último caso, la acción es abstenerse. |
| INFORM | El interlocutor comunica un hecho, saluda, comenta, hace una pregunta que se puede contestar en el momento, o pide algo que el agente no sabe hacer o que no está entre sus acciones, y entonces le dice que no puede. |
| NINGUNO | No hay que hacer nada, ni siquiera contestar. |

**`<field_definitions>`.** Los campos de la salida y las reglas para rellenarlos:

| Campo | Contenido |
|---|---|
| `examen` | Qué dice, qué quiere y qué datos aporta el interlocutor, en dos o tres frases. |
| `curso_accion` | Lo que debe hacer el agente, con libertad y con datos. |
| `necesita` | Si pide algo para más adelante, todos los datos que hacen falta para cumplirlo, los dé o no una skill. De cada uno, su nombre, para qué sirve y la skill que lo da, o `ninguna`. |
| `acto` | REQUEST, UNREQUEST, INFORM o NINGUNO. |
| `accion` | Una de las acciones. En UNREQUEST, vacía si le libera de todo. |
| `dia`, `hora` | AAAA-MM-DD y HH:mm, hora de Madrid. |
| `fin` | AAAA-MM-DD, si el interlocutor dice hasta cuándo vale. |
| `condicion` | Comprobable con datos («Inditex por debajo de 50 euros»). |
| `comparacion` | La misma condición, escrita para un programa: skill, datos con los que se le pide, dato que devuelve, operador y valor. |
| `simbolos` | Tickers de Yahoo Finance separados por comas. |
| `contenido` | Qué hará el agente, en una frase y con datos. |
| `objetivo` | Lo que tiene que ser verdad cuando el compromiso esté cumplido. |
| `criterio` | Cómo se comprueba que lo hecho responde a lo que se pidió, en una afirmación que pueda ser cierta o falsa. |
| `respuesta` | El mensaje que el agente envía ahora: en su personaje, en el idioma del interlocutor, en una o dos frases y sin pasar de 20 palabras, sin inventar recuerdos ni cotizaciones y sin ofrecer nada que no sepa hacer. Si no sabe hacer lo que le piden, dice qué le falta, con palabras corrientes. |

Además, el prompt fija qué campos se rellenan en cada acto:

- `examen`, `curso_accion` y `acto` se rellenan siempre.
- En INFORM, se rellena además `respuesta`, y `necesita` si le piden algo que no sabe hacer.
- En REQUEST, se rellenan además `respuesta`, `necesita` y los datos del compromiso que correspondan.
- En UNREQUEST, lo mismo, salvo `necesita`, `comparacion`, `objetivo` y `criterio`.
- En NINGUNO, todo lo demás va vacío.

**`<context>`.** Todo el contexto que recibe Gemini:

- el día de la semana, la fecha y la hora de Madrid;
- quién es el agente (`descripcion`);
- lo que sabe de sí mismo y del interlocutor (`resumen`);
- lo que recuerda relacionado con el mensaje (`recuerdos`);
- los datos que le han faltado otras veces (módulo 956), para que llame igual a lo mismo;
- la conversación reciente (`mensajes`);
- los compromisos vigentes en este chat (módulo 55), o «ninguno»;
- el mensaje que hay que clasificar.

El módulo tiene fijado un esquema de respuesta JSON con los 15 campos, en el orden de la tabla. Todos son obligatorios salvo `comparacion`, que solo se pone si hay condición. `acto` está limitado a los cuatro valores posibles. El orden de los campos hace que Gemini examine y razone el curso de acción antes de clasificar y de redactar.

### 3. Respuesta

Devuelve en JSON, escapados, once campos de Gemini sueltos y su respuesta entera en `detalle`.

### 957. Lo que le falta (Supabase)

**Filtro: «Le han pedido algo que no sabe hacer».** El acto es INFORM y `necesita` trae algún dato.

Con la respuesta ya enviada, pasa la clasificación a la función `carencias_de_mensaje`, que apunta en la tabla `carencias` lo que no da ninguna skill. Lo que daría una skill averiada no se apunta.

## Gestión de errores

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 54 | 954 → 955 | `Clasificar › lectura de los compromisos (almacén Compromisos)` |
| 956 | 958 → 960 | `Clasificar › lectura de lo que sabe hacer (Supabase)` |
| 50 | 950 → 951 | `Clasificar › clasificación del mensaje (Gemini)` |
| 3 | 903 | Solo Commit. |

En los tres casos con cuerpo, el manejador responde 500 con ese cuerpo y hace Commit.

El 957 es distinto, porque cuando falla ya se ha respondido. Su manejador (959 → 961) deja el error en la memoria, a través de Escribir: `Error en Clasificar › registro de lo que le falta (Supabase) con el mensaje «…».`

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_CLASIFICAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_CLASIFICAR__` en el Loop. |
| `__ALMACEN_COMPROMISOS__` | El almacén de compromisos (módulo 54). |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 50). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulos 956 y 957). |
| `__CONEXION_API_KEY_MAKE__`, `__WEBHOOK_ESCRIBIR__` | La conexión de API key y la URL de Escribir, para el aviso de error del módulo 959. |

Después de importar hay que fijar la programación en *Immediately*.
