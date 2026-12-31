# 08 · Comprometer

**Escenario:** `[Human_proxy]:[03-Planning] (08/20) | Comprometer`
**Blueprint:** [`08-comprometer.blueprint.json`](08-comprometer.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_COMPROMETER__`).
**Lo llaman:** el Loop (lo que pide o anula el usuario), y Reflexionar y Noticias (decisiones propias).

## Función

Es la única puerta de entrada al almacén de compromisos y el segundo paso de la planificación. [Clasificar](../09-clasificar) ya ha convertido la petición en el enunciado de un compromiso; Comprometer decide si el agente puede asumirlo:

1. **Aplica las reglas** de AGENT0 (Shoham, 1993): si la petición está completa, si hay sitio y si no está repetida.
2. **Hace el objetivo y el plan.** El objetivo es lo que tiene que ser verdad al final. El plan son los pasos para conseguirlo, y cada paso dice qué herramienta necesita.
3. **Compara el plan con lo que el agente sabe hacer.** Si le falta una herramienta, rechaza la petición. Si las tiene todas, la acepta.
4. **Se lo dice al usuario,** con la razón, a través de [Enviar](../17-enviar).
5. **Lo recuerda.** Guarda en la memoria qué se pidió, qué decidió y cómo pensaba hacerlo.

| Acto | Origen | Decisión posible |
|---|---|---|
| `REQUEST` | El usuario pide algo. | Aceptarlo o rechazarlo. |
| `DECISION` | El propio agente decide hacer algo. | Aceptarlo o rechazarlo. |
| `UNREQUEST` | El usuario dice que ya no hace falta. | Anular los compromisos que correspondan. |

Las reglas para aceptar un compromiso nuevo, en el orden en que se comprueban:

1. **Acción.** Es una de las que el agente conoce.
2. **Contenido.** Está claro qué hay que hacer: hay contenido.
3. **Destinatario.** Si la acción es escribir al chat, hay un chat real al que escribir (no GLOBAL).
4. **Cadena.** El nivel es 0, 1 o 2. Un compromiso que nace de otro sube un nivel, y así se cortan las cadenas largas.
5. **Tope.** El agente no tiene ya 10 compromisos vigentes en ese chat.
6. **Duplicado.** No tiene ya apuntado uno que pida lo mismo para el mismo día o con la misma condición. Lo juzga Gemini por el significado, no por las palabras.
7. **Capacidad.** Tiene todas las herramientas que pide el plan.

Una petición rechazada está cerrada: no queda en espera. Si el usuario quiere que el agente aprenda lo que le falta, eso es una petición nueva.

El momento se ajusta al horario de trabajo del agente: laborables de 8:00 a 20:30, hora de Madrid. Si el compromiso es para ahora y cae dentro del horario, Comprometer pone en marcha [Cumplir](../10-cumplir) al terminar, para no esperar a la media hora siguiente.

El recorrido completo, hasta que un compromiso termina, está en [ciclo-de-vida-del-compromiso.md](../../docs/ciclo-de-vida-del-compromiso.md).

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `chat_id` | Chat al que pertenece el compromiso, o `GLOBAL`. |
| `usuario` | Nombre del interlocutor. Opcional: solo lo envía el Loop. |
| `acto` | `REQUEST`, `UNREQUEST` o `DECISION`. Por defecto, `DECISION`. |
| `accion` | `informar`, `preguntar`, `investigar`, `cotizar` o `estudiar`. |
| `contenido` | El enunciado del compromiso. Lo que no se ha podido concretar va al final, como `[Sin definir: …]`. |
| `condicion` | Condición de la que depende, en texto, si la hay. |
| `simbolos` | Símbolos de Yahoo Finance separados por comas, si los hay. |
| `dia` | `AAAA-MM-DD`, hora de Madrid. Si falta, hoy. |
| `hora` | `HH:mm`, hora de Madrid. Si falta: las 08:00 cuando hay día, o la hora actual cuando no lo hay. |
| `fin` | `AAAA-MM-DD`. Hasta cuándo vale; acaba ese día a las 20:30. |
| `cada` | Cada cuánto se repite, si se repite: «todos los lunes». |
| `peticion` | Lo que dijo el usuario, literal. Opcional. |
| `nivel` | Longitud de la cadena de compromisos. Por defecto, 0. |
| `origen` | De dónde viene el compromiso: `noticias`, `reflexion`. Si falta, se guarda el acto en minúsculas. |

El código admite también la acción `abstenerse`, de una versión anterior. Ya no llega ninguna: pedir que no se avise más de algo es anular un compromiso, no crear otro.

## Respuesta

Siempre 200, en JSON:

```json
{"decision": "El 31/12/2026 Ana pidió a Borja: «…». Borja la aceptó: …",
 "enviada": "si",
 "respuesta": "…"}
```

| Campo | Contenido |
|---|---|
| `decision` | Lo que se guarda en la memoria: la petición, la decisión y el plan. |
| `enviada` | `si` cuando el usuario ya ha recibido la respuesta. En las decisiones propias es siempre `no`, porque no se le escribe. |
| `respuesta` | Lo que se le ha dicho al usuario. Si `enviada` es `no`, el Loop se la da a Telegram para que la envíe. Vacía en las decisiones propias. |

Si falla un paso, responde 500 con `{"error": "Comprometer › <paso> (<servicio>)"}`.

## El almacén Compromisos

Cada compromiso es un registro del almacén, con clave generada por Make. Solo están los vigentes: cuando un compromiso termina, Cumplir lo borra, y lo que pasó con él queda en la memoria.

| Campo | Contenido | Quién lo escribe |
|---|---|---|
| `agente` | Nombre del agente. | Comprometer |
| `chat` | Chat del compromiso o `GLOBAL`. | Comprometer |
| `accion`, `simbolos`, `condicion` | Datos de la acción. La condición va en texto. | Comprometer |
| `linea` | El compromiso en una línea legible (ver abajo). Contiene el enunciado. | Comprometer |
| `peticion` | Lo que dijo el usuario, literal. Vacío en las decisiones propias. | Comprometer |
| `objetivo` | Lo que tiene que ser verdad al final. | Comprometer. Actuar pone el enunciado si falta |
| `plan` | Los pasos para conseguirlo, en JSON (ver el módulo 1084). | Comprometer |
| `cada` | Cada cuánto se repite. Vacío si es una sola vez. | Comprometer |
| `momento` | Cuándo hacerlo (ISO 8601, UTC). | Comprometer, Cumplir, Actuar, Observar y Refinar |
| `fin` | Cuándo caduca. Vacío en lo que se repite sin fecha final. | Comprometer |
| `nivel` | Longitud de la cadena. | Comprometer |
| `origen` | De dónde viene. | Comprometer |
| `creado` | Fecha del alta. | Comprometer |
| `destinatario` | Chat al que escribir, en las acciones que escriben al chat. | Comprometer |
| `comprometido_con` | El chat, si es una petición del usuario; `yo`, si es una decisión propia. | Comprometer |
| `estado` | `pendiente`, `en_curso` o `cumplido`. | Comprometer, Cumplir, Actuar, Observar y Refinar |
| `intentos` | Veces que Cumplir lo ha enviado a Actuar sin que se haya completado. | Cumplir, Actuar y Refinar |
| `criterios` | Cómo se comprueba el objetivo, en JSON. | Actuar, Observar y Refinar |
| `gastadas` | Acciones hechas hasta ahora. | Actuar |
| `motivo` | Por qué no se ha podido cumplir. | Refinar |
| `resultado` | Cómo se ha cumplido, con sus pruebas. | Observar |

En lo que se repite, Cumplir da de alta la vez siguiente con los mismos datos y una fecha nueva.

Los tres campos que identifican a alguien no son lo mismo. `chat` dice en qué conversación vale el compromiso, y es el que se usa para buscarlo. `destinatario` dice a quién se escribe. `comprometido_con` distingue lo que se ha prometido al usuario de lo que el agente ha decidido por su cuenta: solo si se rompe una promesa se avisa.

La `linea` es lo que ven Gemini y los avisos:

```
<DD/MM> <HH:mm>[ chat:<chat>] «<enunciado>»
```

El enunciado no tiene columna propia: los demás escenarios lo sacan de la `linea`, de lo que hay entre las comillas.

## Flujo

```
1 Webhook
3 Código: preparación del compromiso
31 Variables: comprobaciones y comienzo del recuerdo
80 Router de entrada
├─ Ruta 1: 1088 Variables: rechazada  [Faltan datos]
├─ Ruta 2: 6 Almacén: compromisos vigentes  [Es una liberación o los datos están completos]
│          50 Agregador: compromisos de este chat
│          7 Router
│          ├─ Ruta 1  [Es una liberación]
│          │  60 Gemini: compromisos que se anulan
│          │  61 Router
│          │  ├─ Ruta 1: 62 Iterador → 1064 Almacén: borrado  [La línea está en la lista]
│          │  └─ Ruta 2: 1091 Variables: anulada, o nada que anular
│          └─ Ruta 2: 70 Router  [Es un compromiso nuevo]
│             ├─ Ruta 1: 1089 Variables: rechazada  [Ya tiene 10 pendientes con este chat]
│             └─ Ruta 2: 43 Gemini: duplicados  [Hay sitio]
│                        32 Router
│                        ├─ Ruta 1: 1081 Supabase: herramientas que tiene  [No está duplicado]
│                        │          1078 Gemini: objetivo y plan
│                        │          1084 Código: ¿puede hacerlo?
│                        │          1087 Variables: aceptada o rechazada
│                        │          33 Almacén: alta  [Puede hacerlo]
│                        └─ Ruta 2: 1090 Variables: rechazada  [Está duplicado]
└─ Ruta 3: 1092 Variables: lo que se ha decidido
           1093 Router
           ├─ Ruta 1: 1094 HTTP → Enviar → 1096 Respuesta  [Lo ha pedido el usuario]
           ├─ Ruta 2: 1095 Respuesta  [Lo ha decidido el agente]
           ├─ Ruta 3: 1100 HTTP → Memorizar  [Hay una decisión]
           └─ Ruta 4: 1103 Make: poner en marcha Cumplir  [Aceptado y toca ahora]
```

Las dos primeras rutas del router 80 deciden y la tercera actúa. Cada salida posible deja la misma pareja de variables, `decision` y `respuesta`, y la tercera ruta las recoge. Así, contestar, responder y recordar se hacen en un solo sitio, sea cual sea la decisión. Se usan variables porque en Make una ruta no puede leer los datos de los módulos de otra.

## Módulos

### 1. Webhook

Recibe el acto y los datos del compromiso.

### 3. Preparación del compromiso (código JavaScript)

Recibe los datos del webhook y la hora actual, y hace cuatro cosas:

1. **Normaliza la entrada.**
   - Quita los espacios sobrantes.
   - Pone el acto en mayúsculas, con `DECISION` si no llega.
   - Pone la acción en minúsculas.
   - Pone los símbolos en mayúsculas y sin espacios.
2. **Calcula el momento en hora de Madrid,** con el cambio de hora incluido. Si el momento pedido cae en un laborable entre las 8:00 y las 20:30, se queda tal cual. Si cae antes de las 8:00 de un laborable, pasa a las 8:00 de ese día. En cualquier otro caso pasa a las 8:00 del siguiente laborable. Si el resultado no es posterior a la hora actual, `cm_ya` vale `si`: toca ahora.
3. **Decide destinatario y tipo.** Informar y preguntar escriben al chat, y su destinatario es el chat si no es GLOBAL. `comprometido_con` es el chat en un REQUEST, y `yo` en los demás casos.
4. **Calcula la fecha de fin:**
   - si llega `fin`, ese día a las 20:30;
   - si se repite, no tiene fin;
   - si hay condición, una semana después del momento;
   - si es investigar o estudiar, dos días después a las 20:30;
   - si es informar, preguntar o cotizar, el mismo día a las 20:30, y nunca antes de dos horas.

Devuelve, con prefijo `cm_`: acto, accion, chat, contenido, simbolos, condicion, nivel_txt, momento, aplazado, ya, dest, con, fin y cuando. Si la fecha o la hora no tienen el formato esperado, el código falla y actúa el manejador.

### 31. Comprobaciones y comienzo del recuerdo (*Set multiple variables*)

Calcula cuatro respuestas de sí o no, que usa el router 80:

| Variable | Pregunta | Regla |
|---|---|---|
| `cm_ok_accion` | ¿Es una de sus acciones? | La acción es informar, preguntar, estudiar, investigar, cotizar o abstenerse. |
| `cm_ok_dest` | ¿Hay a quién escribir? | Si la acción es informar, preguntar o abstenerse, tiene que haber destinatario. En otro caso, sí. |
| `cm_ok_nivel` | ¿La cadena es corta? | El nivel es 0, 1 o 2. |
| `cm_ok_cont` | ¿Hay contenido? | El contenido no está vacío. |

Escribe también el comienzo del recuerdo, que es igual para todas las decisiones: `cm_inicio` («El 31/12/2026 Ana pidió a Borja: «…».» o, si es una decisión propia, «El 31/12/2026 Borja quiso hacer esto por su cuenta, a partir de la prensa: «…».») y `cm_sujeto`.

### 80. Router de entrada

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | Faltan datos | No es UNREQUEST y alguna comprobación da «no». |
| 2 | Es una liberación o los datos están completos | Es UNREQUEST, o las cuatro comprobaciones dan «sí». |
| 3 | — | Siempre, después de las otras dos. |

Una liberación nunca se rechaza por falta de datos.

### 1088, 1089, 1090, 1091 y 1087. Las decisiones (*Set multiple variables*)

Cada módulo deja escritas la `decision`, para la memoria, y la `respuesta`, en neutro, para el usuario:

| Módulo | Decisión | Lo que se le dice al usuario |
|---|---|---|
| 1088 | Rechazada: faltan datos | «No puedo aceptar este encargo: …», con el primer motivo que falle: no sabe hacer eso o no le corresponde, no está claro qué hay que hacer, no sabe a quién escribir o la cadena es demasiado larga. |
| 1089 | Rechazada: demasiados | «No puedo aceptar otro encargo: ya tengo 10 pendientes contigo. Antes tendrías que anular alguno.» |
| 1090 | Rechazada: ya lo tenía | «No hace falta que lo apunte otra vez, porque ya lo tenía: …» |
| 1091 | Anulada, o nada que anular | «Anulado. Dejo de ocuparme de esto: …» o «No hay nada que anular: no tenía ningún encargo sobre eso.» |
| 1087 | Aceptada, o rechazada porque le falta una herramienta | Lo que escribe el módulo 1084. |

El 1087 deja además la variable `empezar`, que vale `si` cuando el compromiso se ha aceptado y toca ahora.

### 6. Compromisos vigentes (almacén, *Search records*)

Busca los compromisos cuyos `agente` y `chat` son los de la llamada, ordenados por momento, salvo los que están en estado `cumplido`. Como mucho trae 100. Si no hay ninguno, sigue igualmente (`continueWhenNoRes`).

### 50. Compromisos de este chat (agregador de texto)

Junta en un texto los compromisos encontrados, uno por línea, con el formato `<clave> · <linea>`. Este texto sirve para tres cosas: el tope, los duplicados y las anulaciones.

### 7. Router por tipo de llamada

| Ruta | Filtro |
|---|---|
| 1 | Es una liberación (UNREQUEST) |
| 2 | Es un compromiso nuevo (REQUEST o DECISION) |

### 60. Compromisos que se anulan (Gemini 3.8 Flash, salida JSON)

Instrucción de sistema:

> Recibes lo que el interlocutor de un agente le pide que deje de hacer y los compromisos vigentes del agente con él. Juzgas por el significado, no por las palabras. Respondes solo con el JSON pedido.

Prompt:

```
<context>
Compromisos vigentes de {{agente}} con su interlocutor, uno por línea, cada uno precedido de su clave:
<lista_vigentes>
{{líneas del módulo 50, o "ninguno"}}
</lista_vigentes>

Petición del interlocutor para dejar de hacer algo:
- acción: {{accion}}
- contenido: {{contenido}}
- condición: {{condicion}}
- valores: {{simbolos}}
- día: {{dia, o "no lo dice"}}
</context>

<instructions>
¿Qué compromisos de <lista_vigentes> quedan anulados por esta petición? Si la petición dice un día, solo los de ese día. En lineas, copia sus líneas tal como aparecen en la lista. Si no hay ninguno, deja la lista vacía.
</instructions>
```

Esquema de respuesta: `{"lineas": [<texto>, …]}`.

### 62 → 1064. Borrado de los anulados

El iterador 62 recorre las líneas que devuelve Gemini. El módulo 1064 borra el compromiso cuya clave es la parte de la línea anterior a `·`.

**Filtro: «La línea está en la lista».** Solo se borra si la línea aparece literalmente en el texto del módulo 50. Así, una línea inventada por Gemini nunca borra nada.

### 70. Router del tope

La expresión comprueba si existe una décima línea en el texto del módulo 50:

```
if(contains(split("abstenerse"; ","); accion); "no"; if(get(remove(split(50.text; newline); ""); 10); "si"; "no"))
```

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | Ya tiene 10 pendientes con este chat | La expresión da «si». |
| 2 | Hay sitio | La expresión da «no». |

### 43. Duplicados (Gemini 3.8 Flash, salida JSON)

Instrucción de sistema:

> Comparas un compromiso nuevo de un agente con los compromisos que ya tiene. Juzgas por el significado, no por las palabras: dos compromisos son el mismo aunque estén redactados de forma distinta. Respondes solo con el JSON pedido.

Prompt:

```
<context>
Compromisos vigentes de {{agente}} con su interlocutor, uno por línea:
<lista_vigentes>
{{líneas del módulo 50, o "ninguno"}}
</lista_vigentes>

Nuevo compromiso recibido:
- acción: {{accion}}
- contenido: {{contenido}}
- condición: {{condicion}}
- valores: {{simbolos}}
- cuándo: {{cuando}}, hasta {{fin o "sin fecha de fin"}}
</context>

<instructions>
¿Hay en <lista_vigentes> un compromiso que ya pide lo mismo que el nuevo, aunque esté dicho de otra forma? Es el mismo si coinciden la acción, a quién va dirigida, lo que hay que hacer y la condición o los valores de los que depende. Sin condición, además tiene que ser para el mismo día: lo mismo para dos días distintos son dos compromisos. Con condición, el día no cuenta.
En duplicado, copia su línea tal como aparece en la lista. Solo puede haber uno. Si no lo hay, déjalo vacío.
</instructions>
```

Esquema de respuesta: `{"duplicado": <texto>}`.

### 32. Router de duplicado

| Ruta | Filtro | Módulos |
|---|---|---|
| 1 | No está duplicado (`duplicado` vacío) | 1081 → 1078 → 1084 → 1087 → 33 |
| 2 | Está duplicado | 1090 |

### 1081. Herramientas que tiene (Supabase)

Llama a la función `catalogo_leer`, que devuelve las skills activas en texto, una por línea: nombre, para qué sirve, qué necesita y qué devuelve.

### 1078. Objetivo y plan (Gemini 3.8 Flash, salida JSON)

Recibe el enunciado del compromiso, la acción, cuándo empieza y hasta cuándo vale, la condición, los valores y las herramientas que tiene el agente. Usa el nivel de razonamiento bajo. Devuelve:

| Campo | Contenido |
|---|---|
| `objetivo` | Lo que tiene que ser verdad cuando el compromiso esté cumplido. Es un resultado, no una acción: para «Avisar a Ana si Repsol baja de 10 euros», «Ana sabe que Repsol ha bajado de 10 euros». |
| `pasos` | Todo lo que hay que hacer para que el objetivo sea verdad, tenga el agente las herramientas o no. De cada paso, `accion`, `herramienta`, `necesita` y `devuelve`. |

Las reglas del plan:

- Los pasos se piensan desde el objetivo hacia atrás y se escriben en el orden en que se hacen.
- Cada cosa sin definir es un paso aparte, antes de los que dependen de ella. Si el agente la puede averiguar estudiando el mercado o buscando, el paso la averigua. Si solo la sabe el usuario, porque depende de lo que prefiera, el paso se la pregunta.
- Cada paso usa una sola herramienta.
- Esperar a que llegue el momento no es un paso.

Hay seis herramientas con nombre fijo: `cotizar`, `calcular`, `buscar`, `recordar`, `cartera` y `enviar`. Si no sirve ninguna, Gemini le pone nombre a la que haría falta, con un infinitivo. Si no se puede saber hasta terminar un paso anterior, escribe «depende del paso N».

### 1084. ¿Puede hacerlo? (código JavaScript)

Gemini dice qué herramienta pide cada paso, pero si el agente la tiene o no lo dice el catálogo, no Gemini. El código hace tres cosas:

1. **Marca cada paso** con `tiene`: `si`, `no` o `no se sabe`, cuando depende de un paso anterior. Así queda guardado el plan:

   ```json
   [{"n": 1, "accion": "Enviar a Ana el recordatorio", "herramienta": "enviar", "tiene": "si",
     "necesita": "el texto del recordatorio", "devuelve": "el mensaje enviado"}]
   ```

2. **Decide.** Si a algún paso le falta su herramienta, rechaza la petición. Un paso que no se sabe no la bloquea.
3. **Escribe el recuerdo y la respuesta.** El recuerdo lleva la petición, la decisión, las fechas enteras y el plan. La respuesta va en neutro:

| Decisión | Recuerdo | Respuesta |
|---|---|---|
| Aceptada | «El 31/12/2026 Ana pidió a Borja: «…». Borja la aceptó: … Empieza el … Cómo decidió hacerlo: 1) … (enviar).» | «Acepto este encargo: … Empiezo el … a las …» |
| Rechazada | «El 31/12/2026 Ana pidió a Borja: «…». Cómo pensaba hacerlo: 1) … Borja la rechazó porque le falta: cotizar.» | «No puedo aceptar este encargo: … Todavía no sé hacer esto: …» |

Lo que sigue sin definir se dice también: «Queda por definir: …».

### 33. Alta (almacén, *Add a record*)

**Filtro: «Puede hacerlo».** Guarda el compromiso con los campos descritos en «El almacén Compromisos», en estado `pendiente`, con 0 intentos y 0 acciones gastadas. Lo que se rechaza no se guarda en el almacén, pero sí en la memoria.

### 1092 y 1093. Lo que se ha decidido

El 1092 recoge `decision`, `respuesta` y `empezar`. El router 1093 tiene cuatro rutas, que se ejecutan en orden:

| Ruta | Filtro | Qué hace |
|---|---|---|
| 1 | Lo ha pedido el usuario | 1094: le manda la respuesta con [Enviar](../17-enviar), que le pone la voz del agente. 1096: responde a quien ha llamado, y dice si ha llegado. |
| 2 | Lo ha decidido el agente | 1095: responde, sin escribir al usuario. |
| 3 | Hay una decisión | 1100: guarda el recuerdo con [Memorizar](../03-memorizar). |
| 4 | Aceptado y toca ahora | 1103: lanza Cumplir con el módulo *Run a scenario* de Make, sin esperar a que termine. |

Si Enviar no contesta, el manejador del 1094 (1097) sigue adelante, `enviada` queda en `no` y el Loop le da la respuesta a Telegram.

### 1100. El recuerdo (HTTP → Memorizar)

Guarda la `decision` como un recuerdo de tipo `compromiso`, uno por petición. El `autor` es `usuario` si la petición es suya y `agente` si es una decisión propia. Sustituye a los recuerdos sueltos que guardaba el Loop con el mensaje, la respuesta y la decisión.

Tiene tipo propio por dos razones: Clasificar puede encontrar las peticiones anteriores sin buscar entre las demás observaciones, y Olvidar no las borra, porque solo borra las de tipo `observacion`.

## Gestión de errores

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 3 | 903 → 1003 | `Comprometer › preparación del compromiso (código)` |
| 6 | 906 → 1006 | `Comprometer › lectura de los compromisos (almacén Compromisos)` |
| 60 | 960 → 1060 | `Comprometer › compromisos a liberar (Gemini)` |
| 1064 | 1065 → 1066 | `Comprometer › liberación de compromisos (almacén Compromisos)` |
| 43 | 943 → 1043 | `Comprometer › comprobación de duplicados (Gemini)` |
| 1081 | 1082 → 1083 | `Comprometer › lectura de las herramientas (Supabase)` |
| 1078 | 1079 → 1080 | `Comprometer › objetivo y plan (Gemini)` |
| 1084 | 1085 → 1086 | `Comprometer › herramientas que le faltan (código)` |
| 33 | 933 → 1033 | `Comprometer › alta del compromiso (almacén Compromisos)` |
| 1096, 1095 | 1099, 1098 | Solo Commit. |

En todos los casos con cuerpo, el manejador responde 500 con ese cuerpo y hace Commit.

Los que vienen después de decidir son distintos, porque el compromiso ya está apuntado:

| Módulo | Manejador | Qué hace |
|---|---|---|
| 1094 | 1097 | Resume: sigue sin la confirmación de Enviar. |
| 1100 | 1101 → 1102 | Guarda el recuerdo directamente en Supabase, sin importancia ni vector, y hace Commit. |
| 1103 | 1104 | Ignore: el compromiso sale en la vuelta siguiente de Cumplir. |

## Comprobaciones

Probado el 31 de diciembre de 2026, llamando al escenario con un agente de prueba:

| Caso | Resultado |
|---|---|
| Un recordatorio, que solo necesita `enviar` | Aceptado y apuntado, con su objetivo y su plan |
| «Avísame si Santander baja de 6 euros» | Rechazado: no sabe mirar el precio. No se guarda en el almacén, pero sí en la memoria |
| Una decisión de Noticias que necesita buscar | Rechazada y guardada en la memoria, sin escribir al usuario |
| La misma petición, dicha de otra forma | Rechazada: ya lo tenía |
| Anular un compromiso | Anulado |
| Anular algo que no estaba | «No hay nada que anular» |
| Algo que se repite cada lunes | Sin fecha de fin. Probados solo los módulos 3 y 1084 |

El arranque inmediato de Cumplir (1103) está probado por partes: el cálculo de `empezar` y el lanzamiento del escenario. Falta verlo con una petición real.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_COMPROMETER__` | Un webhook nuevo. Su URL es `__WEBHOOK_COMPROMETER__` en los escenarios que lo llaman. |
| `__ALMACEN_COMPROMISOS__` | El almacén de compromisos (módulos 6, 1064 y 33), con los campos descritos arriba. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulos 60, 43 y 1078). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulos 1081 y 1101). |
| `__CONEXION_API_KEY_MAKE__`, `__WEBHOOK_ENVIAR__`, `__WEBHOOK_MEMORIZAR__` | La conexión de API key y las URL de Enviar (módulo 1094) y de Memorizar (módulo 1100). |
| `__CONEXION_MAKE__`, `__ID_ESCENARIO_CUMPLIR__` | La conexión con Make que lanza Cumplir y el escenario Cumplir, que se elige en la lista del módulo 1103. Cumplir tiene que estar importado antes. |

Después de importar hay que fijar la programación en *Immediately*.
