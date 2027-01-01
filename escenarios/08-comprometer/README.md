# 08 · Comprometer

**Escenario:** `[Human_proxy]:[03-Planning] (08/20) | Comprometer`
**Blueprint:** [`08-comprometer.blueprint.json`](08-comprometer.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_COMPROMETER__`).
**Lo llaman:** el Loop (lo que pide o anula el usuario), y Reflexionar y Noticias (decisiones propias).

## Función

Convierte un compromiso en un objetivo y un plan, y comprueba si el agente tiene las herramientas para llevarlo a cabo. Es el segundo paso de la planificación: [Clasificar](../09-clasificar) ya ha dejado la petición escrita como un compromiso completo, con sus fechas.

1. **Mira si ya lo tiene apuntado** y si le quedan sitios.
2. **Escribe el objetivo:** qué habrá ocurrido cuando el compromiso se haya cumplido, y las preguntas que sirven para comprobarlo.
3. **Escribe el plan:** los pasos para llegar ahí, cada uno con una herramienta.
4. **Comprueba las herramientas.** Si las tiene todas, lo apunta. Si le falta alguna, lo rechaza.
5. **Lo recuerda.** Guarda en la memoria qué se pidió, qué decidió y cómo pensaba hacerlo.
6. **Devuelve la respuesta** para el usuario. No se la manda: eso lo hace el Loop.

| Acto | Origen | Qué puede pasar |
|---|---|---|
| `REQUEST` | El usuario pide algo. | Se acepta o se rechaza. |
| `DECISION` | El propio agente decide hacer algo. | Se acepta o se rechaza. |
| `UNREQUEST` | El usuario pide que se deje de hacer algo. | Se anulan los compromisos que correspondan. |

Un compromiso nuevo se rechaza por una de estas tres razones, en este orden:

1. **Tope.** El agente ya tiene 10 compromisos vigentes en ese chat.
2. **Repetido.** Ya tiene apuntado uno que pide lo mismo para el mismo día, o con la misma condición. Lo juzga Claude por el significado, no por las palabras.
3. **Falta una herramienta.** El plan pide alguna que el agente no tiene.

Una petición rechazada está cerrada: no queda en espera.

> [!IMPORTANT]
> Comprometer ya no calcula fechas ni horas. Van escritas en la frase del compromiso, y es [Cumplir](../10-cumplir) quien tendrá que leerlas. Todavía no lo hace: busca los compromisos por unos campos que ya no se rellenan, así que **los que se aceptan hoy quedan apuntados pero nadie los cumple**. Adaptarlo es lo siguiente.

El recorrido completo está en [ciclo-de-vida-del-compromiso.md](../../docs/ciclo-de-vida-del-compromiso.md).

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `chat_id` | Chat al que pertenece el compromiso, o `GLOBAL`. |
| `usuario` | Nombre del usuario. Solo lo envía el Loop. |
| `acto` | `REQUEST`, `UNREQUEST` o `DECISION`. |
| `contenido` | El compromiso, en una frase. Lo que no se ha podido concretar va al final, como preguntas entre corchetes. |
| `peticion` | Lo que dijo el usuario, literal. Solo lo envía el Loop. |
| `origen` | De dónde viene una decisión propia: `noticias` o `reflexion`. |

Reflexionar y Noticias mandan además los campos de la versión anterior (`accion`, `dia`, `hora`, `fin`, `condicion`, `simbolos` y `nivel`). Ya no se leen, y la fecha que proponen se pierde si no está en la frase. Queda por decidir cómo se adaptan.

## Respuesta

Siempre 200, en JSON y con un solo campo, sea cual sea la decisión:

```json
{"respuesta": "No puedo hacer lo que me pides. Todavía no sé consultar cotizaciones ni calcular."}
```

Va en neutro. El Loop se la manda al usuario por medio de [Enviar](../17-enviar), que le pone la voz del agente. A las decisiones propias también se les responde, pero quien llama no usa la respuesta y el usuario no recibe nada.

Si falla un paso, responde 500 con `{"error": "Comprometer › <paso> (<servicio>)"}`.

## El almacén Compromisos

Cada compromiso es un registro del almacén, con clave generada por Make. Solo están los vigentes.

Comprometer rellena estos campos al darlo de alta:

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `usuario` | Quién lo ha pedido. Vacío en las decisiones propias. |
| `chat` | Chat del compromiso o `GLOBAL`. |
| `peticion` | Lo que dijo el usuario, literal. Vacío en las decisiones propias. |
| `linea` | El compromiso, en una frase, tal como llega. |
| `objetivo` | El objetivo con sus criterios, en texto. |
| `plan` | Los pasos, en JSON (ver el módulo 1084). |
| `estado` | `pendiente`. |
| `creado` | Fecha del alta. |
| `origen` | De dónde viene: `noticias`, `reflexion` o, si no se dice, el acto en minúsculas. |
| `intentos`, `gastadas` | Los dos contadores, a 0. |

Estos los usan los escenarios que lo cumplen:

| Campo | Contenido | Quién lo escribe |
|---|---|---|
| `estado` | `en_curso`, `pendiente` otra vez o `cumplido`. | Cumplir, Actuar, Observar y Refinar |
| `momento` | Cuándo hacerlo. | Cumplir, Actuar, Observar y Refinar |
| `intentos` | Veces que Cumplir lo ha enviado a Actuar sin que se haya completado. | Cumplir, Actuar y Refinar |
| `criterios` | Cómo comprueba Actuar el objetivo, en JSON. No son los criterios que escribe Comprometer, que van dentro de `objetivo`. | Actuar, Observar y Refinar |
| `gastadas` | Acciones hechas hasta ahora. | Actuar |
| `motivo` | Por qué no se ha podido cumplir. | Refinar |
| `resultado` | Cómo se ha cumplido, con sus pruebas. | Observar |

El almacén conserva los campos `accion`, `destinatario`, `condicion`, `simbolos`, `nivel`, `cada`, `fin` y `comprometido_con`, de la versión anterior. Comprometer ya no los rellena. Cumplir y la ejecución todavía leen algunos, y desaparecerán cuando se adapten.

## Flujo

```
1 Webhook
31 Variables: comienzo del recuerdo
80 Router de entrada
├─ Ruta 1: 6 Almacén: compromisos vigentes
│          50 Agregador: compromisos de este chat
│          7 Router
│          ├─ Ruta 1  [Es una liberación]
│          │  1108 Claude: qué compromisos anula
│          │  61 Router
│          │  ├─ Ruta 1: 62 Iterador → 1064 Almacén: borrado  [La línea está en la lista]
│          │  └─ Ruta 2: 1091 Variables: anulada, o nada que anular
│          └─ Ruta 2: 70 Router  [Es un compromiso nuevo]
│             ├─ Ruta 1: 1089 Variables: rechazada  [Ya tiene 10 pendientes con este chat]
│             └─ Ruta 2: 1107 Claude: ¿está repetido?  [Hay sitio]
│                        32 Router
│                        ├─ Ruta 1: 1081 Supabase: herramientas que tiene  [No está duplicado]
│                        │          1106 Claude: objetivo
│                        │          1105 Claude: plan
│                        │          1084 Código: ¿puede hacerlo?
│                        │          1087 Variables: aceptada o rechazada
│                        │          33 Almacén: alta  [Puede hacerlo]
│                        └─ Ruta 2: 1090 Variables: rechazada  [Está duplicado]
└─ Ruta 2: 1092 Variables: lo que se ha decidido
           1093 Router
           ├─ Ruta 1: 1096 Respuesta al Loop
           ├─ Ruta 2: 1100 HTTP → Memorizar  [Hay una decisión]
           └─ Ruta 3: 1103 Make: poner en marcha Cumplir  [Aceptado y toca ahora]
```

La primera ruta del router 80 decide y la segunda actúa. Cada salida posible deja la misma pareja de variables, `decision` y `respuesta`, y la segunda ruta las recoge. Así, responder y recordar se hacen en un solo sitio, sea cual sea la decisión. Se usan variables porque en Make una ruta no puede leer los datos de los módulos de otra.

## Módulos

Los cuatro módulos de Claude usan `claude-haiku-5-5`.

### 1. Webhook

Recibe el compromiso.

### 31. Comienzo del recuerdo (*Set multiple variables*)

Escribe el principio del recuerdo, que es igual para todas las decisiones: `cm_inicio` y `cm_sujeto`.

- Si lo pide el usuario: «El 01/01/2027 Ana pidió a Borja: «…».»
- Si es una decisión propia: «El 01/01/2027 Borja quiso hacer esto por su cuenta, a partir de la prensa: «…».»

### 6. Compromisos vigentes (almacén, *Search records*)

Busca los compromisos cuyos `agente` y `chat` son los de la llamada, del más antiguo al más nuevo, salvo los que están en estado `cumplido`. Como mucho trae 100. Si no hay ninguno, sigue igualmente (`continueWhenNoRes`).

### 50. Compromisos de este chat (agregador de texto)

Junta en un texto los compromisos encontrados, uno por línea, con el formato `<clave> · <compromiso>`. Este texto sirve para tres cosas: el tope, los repetidos y las anulaciones.

### 7. Router por tipo de llamada

| Ruta | Filtro |
|---|---|
| 1 | Es una liberación (UNREQUEST) |
| 2 | Es un compromiso nuevo (REQUEST o DECISION) |

### 1108. Qué compromisos anula (Claude Haiku 5.5)

```
Recibes lo que el interlocutor de un agente le pide que deje de hacer y los compromisos vigentes del agente con él. Juzgas por el significado, no por las palabras.

<context>
Compromisos vigentes de {{agente}} con su interlocutor, uno por línea, cada uno precedido de su clave:
<lista_vigentes>
{{líneas del módulo 50, o "ninguno"}}
</lista_vigentes>

Petición del interlocutor para dejar de hacer algo:
«{{contenido}}»
</context>

<instructions>
¿Qué compromisos de <lista_vigentes> quedan anulados por esta petición? Si la petición dice un día, solo los de ese día. En lineas, copia sus líneas tal como aparecen en la lista. Si no hay ninguno, deja la lista vacía.
</instructions>
```

Responde a través de la herramienta obligatoria `resultado`, con un campo: `lineas`, una lista de textos.

### 62 → 1064. Borrado de los anulados

El iterador 62 recorre esas líneas. El módulo 1064 borra el compromiso cuya clave es la parte de la línea anterior a `·`.

**Filtro: «La línea está en la lista».** Solo se borra si la línea aparece literalmente en el texto del módulo 50. Así, una línea inventada por el modelo nunca borra nada.

### 70. Router del tope

La expresión comprueba si existe una décima línea en el texto del módulo 50:

```
if(get(remove(split(50.text; newline); ""); 10); "si"; "no")
```

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | Ya tiene 10 pendientes con este chat | La expresión da «si». |
| 2 | Hay sitio | La expresión da «no». |

### 1107. ¿Está repetido? (Claude Haiku 5.5)

```
Comparas un compromiso nuevo de un agente con los compromisos que ya tiene. Juzgas por el significado, no por las palabras: dos compromisos son el mismo aunque estén redactados de forma distinta.

<context>
Compromisos vigentes de {{agente}} con su interlocutor, uno por línea:
<lista_vigentes>
{{líneas del módulo 50, o "ninguno"}}
</lista_vigentes>

Nuevo compromiso recibido:
«{{contenido}}»
</context>

<instructions>
¿Hay en <lista_vigentes> un compromiso que ya pide lo mismo que el nuevo, aunque esté dicho de otra forma? Es el mismo si coinciden la acción, a quién va dirigida, lo que hay que hacer y la condición o los valores de los que depende. Sin condición, además tiene que ser para el mismo día: lo mismo para dos días distintos son dos compromisos. Con condición, el día no cuenta.
En duplicado, copia su línea tal como aparece en la lista. Solo puede haber uno. Si no lo hay, déjalo vacío.
</instructions>
```

Responde a través de la herramienta obligatoria `resultado`, con un campo: `duplicado`.

### 32. Router de repetido

| Ruta | Filtro | Módulos |
|---|---|---|
| 1 | No está duplicado | 1081 → 1106 → 1105 → 1084 → 1087 → 33 |
| 2 | Está duplicado | 1090 |

Está repetido solo si la clave que ha copiado Claude existe en la lista del módulo 50. Si devuelve otra cosa, como «ninguno», cuenta como que no lo está.

### 1081. Herramientas que tiene (Supabase)

Llama a la función `catalogo_leer`, que devuelve las skills activas en texto, una por línea: nombre, para qué sirve, qué necesita y qué devuelve.

### 1106. Objetivo (Claude Haiku 5.5)

El objetivo dice qué habrá ocurrido, no qué hay que hacer. Los criterios son las preguntas que hay que contestar con un dato para saber si se ha cumplido.

```
<peticion>
Escribe de forma operacional y concreta el estado de cosas que se lograría si el agente lleva a cabo con éxito el compromiso. Ese es el objetivo.

El objetivo dice qué habrá ocurrido, no qué hay que hacer. Tiene que ser algo que se pueda ver o contar, para que cualquiera que lo lea sepa qué mirar y diga si ha ocurrido o no. Si el compromiso usa una palabra amplia, como «ayudar» o «mejorar», di en qué hechos se notaría.

Después escribe los criterios: las preguntas que hay que contestar con un dato para saber si el objetivo se ha cumplido. Empieza por cómo están las cosas antes de hacer nada. Si el compromiso depende de una condición, pregunta también qué ha pasado si no se ha dado. Incluye las preguntas que el compromiso traiga entre corchetes.

No inventes cantidades, fechas ni condiciones.
Escribe solo el objetivo y los criterios.
</peticion>

<ejemplo>
Compromiso: Avisar a Marta cuando salgan a la venta las entradas del concierto de la Filarmónica en Valencia, si no son muy caras, desde el 10/05/2027 hasta el 17/05/2027. [¿A partir de qué precio son caras?]

Objetivo: Marta ha recibido un aviso de que las entradas del concierto de la Filarmónica en Valencia están a la venta, si han salido entre el 10/05/2027 y el 17/05/2027 y no son muy caras.

Criterios:
¿Están ya a la venta antes de empezar?
¿Han salido a la venta entre esas fechas, y qué día?
¿Cuánto cuestan?
¿A partir de qué precio son caras?
¿Qué día recibió Marta el aviso?
Si no han salido o son muy caras, ¿se ha quedado Marta sin aviso?
</ejemplo>

<contexto>
Compromiso: {{contenido}}
</contexto>
```

Solo recibe el compromiso, porque tiene que sostenerse solo. Las preguntas que venían entre corchetes pasan a ser criterios, y así no se pierden.

### 1105. Plan (Claude Haiku 5.5)

```
<peticion>
Escribe el plan: los pasos que tiene que dar el agente para que se cumpla el objetivo, en el orden en que se dan.

Para encontrarlos, parte del paso que deja cumplido el objetivo y ve hacia atrás, mirando qué hace falta antes de cada uno. Las preguntas de los criterios te dicen qué datos hay que conseguir. Si un dato solo lo sabe el usuario, un paso se lo pregunta. Su respuesta llega sola: leerla no es un paso. Esperar no es un paso.

Cada paso hace una sola cosa con una herramienta. Elígela de la lista. Si ninguna puede hacerlo, escribe el paso igualmente, ponle nombre a la herramienta que falta y di qué tendría que hacer. No quites ni cambies un paso porque falte su herramienta.

De cada paso di qué se hace, con qué herramienta, qué se obtiene y qué tiene que haber pasado para seguir.

Escribe solo los pasos.
</peticion>

<ejemplo>
Usuario: Marta

Objetivo: Marta ha recibido un aviso de que las entradas del concierto de la Filarmónica en Valencia están a la venta, si han salido entre el 10/05/2027 y el 17/05/2027 y no son muy caras.

Criterios:
¿Han salido a la venta entre esas fechas, y qué día?
¿Cuánto cuestan?
¿A partir de qué precio son caras?

Herramientas:
buscar: buscar en internet.
enviar: escribir al usuario, para decirle o preguntarle algo.

Plan:
1. Preguntar a Marta a partir de qué precio son caras.
Herramienta: enviar.
Se obtiene: el precio que diga Marta.
Para seguir: Marta ha dicho un precio.

2. Buscar si han salido a la venta y cuánto cuestan.
Herramienta: buscar.
Se obtiene: el día de salida y el precio.
Para seguir: han salido a la venta.

3. Comparar el precio de las entradas con el que dijo Marta.
Herramienta que falta: calcular. Tendría que comparar dos cantidades.
Se obtiene: cuál es mayor.
Para seguir: las entradas cuestan menos de lo que dijo Marta.

4. Escribir a Marta que están a la venta y cuánto cuestan.
Herramienta: enviar.
Se obtiene: el día y la hora del mensaje.
Para terminar: el mensaje ha llegado.
</ejemplo>

<contexto>
Usuario: {{usuario}}

{{objetivo y criterios del módulo 1106}}

Herramientas:
{{lista del módulo 1081}}
</contexto>
```

Los pasos se piensan sin mirar si el agente puede darlos, porque solo con el plan entero se sabe qué falta. «Para seguir» es el control entre un paso y el siguiente: sin él, el agente avisaría a Marta aunque las entradas fueran caras.

Los dos módulos tienen el límite de longitud (`max_tokens`) en 8.192. Claude razona antes de escribir y eso cuenta para el límite: con 2.048, en las pruebas, el plan salió vacío.

### 1084. ¿Puede hacerlo? (código JavaScript)

El plan dice qué herramienta pide cada paso, y hasta cuál cree que falta. Si el agente la tiene o no lo dice el catálogo, no el plan. El código hace tres cosas:

1. **Lee el plan** y marca cada paso con `tiene`, `si` o `no`. Así queda guardado:

   ```json
   [{"n": 3, "accion": "Comparar el precio de las entradas con el que dijo Marta.",
     "herramienta": "calcular", "tiene": "no", "haria": "Tendría que comparar dos cantidades.",
     "obtiene": "cuál es mayor.", "seguir": "las entradas cuestan menos de lo que dijo Marta."}]
   ```

2. **Decide.** Si a algún paso le falta su herramienta, rechaza el compromiso.
3. **Escribe el recuerdo y la respuesta.** El recuerdo lleva el plan entero. La respuesta es corta y no cuenta los pasos:

| Decisión | Recuerdo | Respuesta |
|---|---|---|
| Aceptada | «El 01/01/2027 Ana pidió a Borja: «…». Borja la aceptó: … Cómo decidió hacerlo: 1) … (enviar).» | «Acepto este encargo: …» |
| Rechazada | «El 01/01/2027 Ana pidió a Borja: «…». Cómo pensaba hacerlo: 1) … Borja la rechazó porque le falta: calcular.» | «No puedo hacer lo que me pides. Todavía no sé calcular.» |

Si el plan llega sin pasos, o un paso sin herramienta, el código falla y actúa el manejador.

### 1087, 1089, 1090 y 1091. Las decisiones (*Set multiple variables*)

Cada módulo deja escritas la `decision`, para la memoria, y la `respuesta`, en neutro, para el usuario:

| Módulo | Decisión | Lo que se le dice al usuario |
|---|---|---|
| 1087 | Aceptada, o rechazada porque le falta una herramienta | Lo que escribe el módulo 1084. |
| 1089 | Rechazada: demasiados | «No puedo aceptar otro encargo: ya tengo 10 pendientes contigo. Antes tendrías que anular alguno.» |
| 1090 | Rechazada: ya lo tenía | «No hace falta que lo apunte otra vez, porque ya lo tenía: …» |
| 1091 | Anulada, o nada que anular | «Anulado. Dejo de ocuparme de esto: …» o «No hay nada que anular: no tenía ningún encargo sobre eso.» |

El 1087 deja además la variable `empezar`, que decide si se pone en marcha Cumplir. Hoy vale siempre `no`.

### 33. Alta (almacén, *Add a record*)

**Filtro: «Puede hacerlo».** Guarda el compromiso con los campos descritos en «El almacén Compromisos». Lo que se rechaza no se guarda aquí, pero sí en la memoria.

### 1092 y 1093. Lo que se ha decidido

El 1092 recoge `decision`, `respuesta` y `empezar`. El router 1093 tiene tres rutas, que se ejecutan en orden:

| Ruta | Filtro | Qué hace |
|---|---|---|
| 1 | — | 1096: devuelve la respuesta a quien ha llamado. |
| 2 | Hay una decisión | 1100: guarda el recuerdo con [Memorizar](../03-memorizar). |
| 3 | Aceptado y toca ahora | 1103: lanza Cumplir con el módulo *Run a scenario* de Make, sin esperar a que termine. Apagada mientras `empezar` valga `no`. |

La respuesta sale antes de guardar el recuerdo, para no hacer esperar al usuario.

### 1100. El recuerdo (HTTP → Memorizar)

Guarda la `decision` como un recuerdo de tipo `compromiso`, uno por petición, se acepte o no. El `autor` es `usuario` si la petición es suya y `agente` si es una decisión propia. El objetivo no va en el recuerdo.

Tiene tipo propio para que Olvidar no lo borre, porque solo borra los de tipo `observacion`.

## Gestión de errores

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 6 | 906 → 1006 | `Comprometer › lectura de los compromisos (almacén Compromisos)` |
| 1108 | 960 → 1060 | `Comprometer › compromisos a liberar (Claude)` |
| 1064 | 1065 → 1066 | `Comprometer › liberación de compromisos (almacén Compromisos)` |
| 1107 | 943 → 1043 | `Comprometer › comprobación de duplicados (Claude)` |
| 1081 | 1082 → 1083 | `Comprometer › lectura de las herramientas (Supabase)` |
| 1106 | 1079 → 1080 | `Comprometer › objetivo (Claude)` |
| 1105 | 903 → 1003 | `Comprometer › plan (Claude)` |
| 1084 | 1085 → 1086 | `Comprometer › herramientas que le faltan (código)` |
| 33 | 933 → 1033 | `Comprometer › alta del compromiso (almacén Compromisos)` |
| 1096 | 1099 | Solo Commit. |

En todos los casos con cuerpo, el manejador responde 500 con ese cuerpo y hace Commit.

Los que vienen después de responder son distintos:

| Módulo | Manejador | Qué hace |
|---|---|---|
| 1100 | 1101 → 1102 | Guarda el recuerdo directamente en Supabase, sin importancia ni vector, y hace Commit. |
| 1103 | 1104 | Ignore. |

## Comprobaciones

Probado el 1 de enero de 2027 con mensajes reales de Telegram, que pasaron por Clasificar:

| Caso | Resultado |
|---|---|
| Pedir que mire un índice y diga qué valor conviene | Rechazado: le faltan herramientas para consultar precios y calcular. Guardado en la memoria y no en el almacén |
| El mismo caso, con las reglas de la respuesta corta y de no contar como paso la lectura de lo que conteste el usuario | La respuesta cabe en una frase, y «leer mensajes» ya no sale como herramienta que falta |

Desde que llega el compromiso hasta que responde pasan entre 23 y 30 segundos, casi todos en el objetivo y el plan.

En esas pruebas se vio algo que mejorar: el plan va más allá de lo que se pide. En la última tenía doce pasos, con cinco preguntas al usuario, y seguía después de darle la respuesta.

Faltan por probar con esta versión: que se acepte y se apunte un compromiso, que se reconozca uno repetido, el tope, anular y una decisión propia.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_COMPROMETER__` | Un webhook nuevo. Su URL es `__WEBHOOK_COMPROMETER__` en los escenarios que lo llaman. |
| `__ALMACEN_COMPROMISOS__` | El almacén de compromisos (módulos 6, 1064 y 33), con los campos descritos arriba. |
| `__CONEXION_CLAUDE__` | La conexión con Claude, con una clave de la API de Anthropic (módulos 1105, 1106, 1107 y 1108). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulos 1081 y 1101). |
| `__CONEXION_API_KEY_MAKE__`, `__WEBHOOK_MEMORIZAR__` | La conexión de API key y la URL de Memorizar (módulo 1100). |
| `__CONEXION_MAKE__`, `__ID_ESCENARIO_CUMPLIR__` | La conexión con Make que lanza Cumplir y el escenario Cumplir, que se elige en la lista del módulo 1103. Cumplir tiene que estar importado antes. |

Después de importar hay que fijar la programación en *Immediately*.
