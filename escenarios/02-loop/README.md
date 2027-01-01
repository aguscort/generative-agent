# 02 · Loop principal

**Escenario:** `[Human_proxy]:[01-Core] | (02/20) Loop Principal`
**Blueprint:** [`02-loop.blueprint.json`](02-loop.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_LOOP__`).
**Lo llama:** [01 · Telegram](../01-telegram/), módulo 70.

## Función

Es el núcleo de la conversación. Por cada mensaje del usuario, el Loop hace tres cosas:

1. Pide a Recuperar todo lo que hace falta para entenderlo: quién es el agente, lo que ha aprendido sobre su interlocutor, los recuerdos que vienen al caso y los mensajes anteriores.
2. Pide a Clasificar que interprete el mensaje y diga qué hay que hacer.
3. Según lo que sea, actúa:
   - si el mensaje pide o anula algo, se lo pasa a Comprometer, que decide y lo guarda en la memoria, y manda al usuario la respuesta por medio de Enviar;
   - si basta con contestar, manda también la respuesta por medio de Enviar y guarda la conversación en la memoria;
   - si no pide nada, solo lo guarda.

El Loop no razona por sí mismo ni escribe lo que dice Borja. Toda la inteligencia está en los escenarios a los que llama; él los encadena. Todo lo que se le contesta al usuario sale de aquí, por medio de Enviar. La memoria se guarda siempre después de contestar, para que el usuario no tenga que esperar.

## Entrada

Cuerpo JSON del webhook:

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente (`Borja`). |
| `chat_id` | Identificador del chat de Telegram. |
| `usuario` | Nombre de pila del usuario. |
| `mensaje` | Texto del mensaje. |

## Respuesta

| Caso | Código | Cuerpo |
|---|---|---|
| El usuario ya ha recibido la respuesta, o el mensaje no pide ninguna | 200 | `{"respuesta": "…", "acto": "NINGUNO"}` |
| La respuesta no ha podido salir por Enviar | 200 | `{"respuesta": "<texto en neutro>", "acto": "REQUEST"}` o `"INFORM"` |
| Fallo en un paso anterior a la respuesta | 500 | `{"respuesta": "Perdona, no puedo atenderte: … (escenario X) …"}` |

Lo normal es que el usuario ya tenga la respuesta cuando el Loop contesta a Telegram, porque se la ha mandado Enviar. `"acto": "NINGUNO"` le dice a Telegram que no escriba nada más. Cualquier otro valor le dice que mande el texto él mismo.

Los avisos de error van también en el campo `respuesta` y están redactados como si los dijera Borja.

## Llamadas a otros escenarios

Todas las llamadas usan la conexión de API key de Make y tienen activado *Return error if HTTP request fails*: si el escenario llamado responde con un código de error, el módulo falla y actúa su manejador.

| Módulo | Destino | Cuerpo | Espera |
|---|---|---|---|
| 2 | Recuperar (`__WEBHOOK_RECUPERAR__`) | `agente`, `chat_id`, `usuario`, `consulta` (el mensaje), `k: 5`, `n: 12` | 90 s |
| 80 | Clasificar (`__WEBHOOK_CLASIFICAR__`) | `agente`, `chat_id`, `usuario`, `mensaje`, `descripcion`, `cache`, `recuerdos`, `mensajes` | 60 s |
| 96 | Comprometer (`__WEBHOOK_COMPROMETER__`) | `agente`, `chat_id`, `usuario`, `acto`, `contenido` (el compromiso), `peticion` (el mensaje literal) | 120 s |
| 989, 985 | Enviar (`__WEBHOOK_ENVIAR__`) | `agente`, `chat_id`, `usuario`, `texto` | 60 s |
| 93, 94, 980 | Memorizar (`__WEBHOOK_MEMORIZAR__`) | `memoria`, `tipo`, `agente`, `chat_id`, `autor` | 120 s |

A Comprometer se le espera más que a los otros porque llama varias veces a Claude. Si el Loop se rindiera antes de tiempo, el usuario recibiría un aviso de fallo aunque la petición quedara apuntada.

Las esperas no pueden crecer mucho más: si un webhook tarda más de 180 segundos en responder, [Make contesta por él](https://apps.make.com/gateway) con «Accepted».

## Flujo

```
1 Webhook
2 HTTP → Recuperar
80 HTTP → Clasificar
90 Router
├─ Ruta 1  [REQUEST o UNREQUEST]
│  96 HTTP → Comprometer
│  989 HTTP → Enviar: contesta al usuario
│  99 Respuesta 200
├─ Ruta 2  [INFORM]
│  985 HTTP → Enviar: contesta al usuario
│  95 Respuesta 200
│  93 HTTP → Memorizar: mensaje del usuario
│  94 HTTP → Memorizar: respuesta de Borja
└─ Ruta 3  [NINGUNO]
   976 Respuesta 200, vacía
   980 HTTP → Memorizar: mensaje del usuario
```

## Módulos

### 1. Webhook

Recibe el mensaje desde Telegram.

### 2. Contexto del mensaje (HTTP → Recuperar)

Envía el mensaje como consulta. Pide los 5 recuerdos más útiles (`k: 5`) y los 12 últimos mensajes de la conversación (`n: 12`), que son los del usuario y los de Borja. Como `n` es mayor que 0, Recuperar apunta además este mensaje en la ventana de la conversación.

De la respuesta se usan cuatro datos:

| Dato | Contenido |
|---|---|
| `descripcion` | Quién es el agente. No cambia. |
| `cache` | Lo que el agente ha aprendido sobre cómo tratar a su interlocutor. |
| `texto` | Los recuerdos, numerados. |
| `mensajes` | Los mensajes anteriores. |

Los dos primeros los pone Resumen, al que llama Recuperar. El Loop no lee ningún almacén ni llama a Resumen.

### 80. Clasificación (HTTP → Clasificar)

Envía a Clasificar el mensaje con todo el contexto reunido:

| Campo | Origen |
|---|---|
| `descripcion` | `descripcion` del módulo 2 o, si falta, el nombre del agente. |
| `cache` | `cache` del módulo 2. |
| `recuerdos` | `texto` del módulo 2. |
| `mensajes` | `mensajes` del módulo 2. |

Clasificar devuelve siempre dos datos: el acto comunicativo (`acto`) y un `texto`, que es el compromiso si el usuario pide o anula algo, y la respuesta en neutro si basta con contestar.

### 90. Router por acto

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | REQUEST o UNREQUEST | `acto` es REQUEST o UNREQUEST. |
| 2 | INFORM | `acto` es INFORM. |
| 3 | NINGUNO | `acto` es NINGUNO. |

Son los cuatro actos que puede devolver Clasificar, así que siempre se toma una ruta.

### 96. Decisión sobre el compromiso (HTTP → Comprometer)

Solo en la ruta 1. Pasa a Comprometer el acto y el compromiso tal como los devuelve Clasificar, y el mensaje literal del usuario. Comprometer hace el objetivo y el plan, decide y guarda la petición y la decisión en la memoria. Devuelve un solo dato: la `respuesta` para el usuario, en neutro.

En esta ruta el Loop no guarda nada: hay un solo recuerdo por petición, y lo escribe Comprometer.

### 989 y 985. Contestar al usuario (HTTP → Enviar)

Mandan a [Enviar](../17-enviar) la respuesta en neutro: el 989, en la ruta 1, la que devuelve Comprometer; el 985, en la ruta 2, la que ha escrito Clasificar. Enviar le pone la voz del agente, la manda por Telegram y la apunta en la ventana de la conversación.

### 99, 95 y 976. Respuesta a Telegram

Responden 200 y le dicen a Telegram si queda algo que mandar:

| Módulo | `respuesta` | `acto` |
|---|---|---|
| 99 | La que devuelve Comprometer. Si no llega ninguna, «Perdona, no he podido apuntarlo (escenario Comprometer). Repítemelo en un momento.» | `NINGUNO` si Enviar la ha entregado. Si no, `REQUEST`. |
| 95 | La respuesta en neutro que ha escrito Clasificar. | `NINGUNO` si Enviar la ha entregado. Si no, `INFORM`. |
| 976 | Vacía. | `NINGUNO` |

El texto de reserva del 99 cubre el caso de que Make conteste en lugar de Comprometer, por ejemplo con «Accepted» cuando el escenario está desactivado.

Make entrega la respuesta en cuanto se ejecuta este módulo, y el escenario sigue con el guardado.

### 93 y 980. Mensaje del usuario (HTTP → Memorizar)

Guarda en la memoria una observación con autor `usuario`:

> `<usuario> le dijo a <agente>: «<mensaje>»`

### 94. Respuesta de Borja (HTTP → Memorizar)

Guarda una observación con autor `agente` con lo que se ha respondido al usuario, tal como lo ha recibido:

> `<agente> le respondió a <usuario>: «<respuesta>»`

### Si llega otro mensaje durante el guardado

El guardado dura unos segundos. Si el usuario escribe otra vez en ese rato, Borja ya cuenta con el mensaje anterior y con su propia respuesta, porque Recuperar y Enviar los han apuntado en la ventana de la conversación. Lo que puede faltar todavía es que aparezcan como recuerdos.

## Gestión de errores

Cada fallo se convierte en un aviso para el usuario, y la forma de avisar depende de si ya se le ha contestado. En los dos casos, el manejador termina con Commit, que detiene la ejecución sin marcarla como fallida, de modo que el escenario no se desactiva.

**Antes de la respuesta.** El manejador responde 500 a Telegram con un texto que dice qué ha fallado.

| Módulo | Manejador | Aviso |
|---|---|---|
| 2 | 107 → 108 | «Perdona, no puedo atenderte: ha fallado la recuperación de mis recuerdos (escenario Recuperar). Escríbeme de nuevo en un momento.» |
| 80 | 117 → 118 | «… ha fallado la clasificación de tu mensaje (escenario Clasificar) …» |
| 96 | 135 → 136 | «… ha fallado la decisión sobre lo que me pides (escenario Comprometer) …» |

**Al contestar.** Si Enviar no responde, el manejador hace Resume (990 para el 989 y 986 para el 985), y el 99 o el 95 le dan la respuesta en neutro a Telegram para que la mande. Si Enviar tarda más de los 60 segundos que se le esperan pero acaba mandándola, el usuario la recibe dos veces.

**Después de la respuesta.** La respuesta solo se puede enviar una vez, así que el manejador manda otro mensaje de Telegram al chat, en el que Borja pide al usuario que repita lo que ha dicho. Commit detiene también los guardados que quedaban.

| Módulo | Manejador | Aviso |
|---|---|---|
| 93, 980 | 962 → 132, 982 → 983 | «Perdona, ¿qué me has dicho? No he podido guardarlo (escenario Memorizar).» |
| 94 | 963 → 134 | «Perdona, ¿me repites lo que me has dicho? No he podido guardar mi respuesta (escenario Memorizar).» |

Si falla también ese envío, un manejador anidado hace Commit (967, 968 y 984) y el fallo queda solo en el historial de ejecuciones de Make.

**La propia respuesta.** Si falla la respuesta a Telegram en el 95 o en el 976, el manejador hace Resume (987 y 988) y el escenario sigue hasta guardar la conversación. En el 99 hace Commit (974), porque detrás no queda nada: en ese camino guarda Comprometer.

Los avisos de avería no pasan por Enviar: los manda el Loop directamente, para que no dependan de otro escenario.

## Comprobaciones

Probado el 1 de enero de 2027 con mensajes reales de Telegram: una petición pasa por Recuperar, Clasificar, Comprometer y Enviar, y el usuario recibe la respuesta. Si falla Recuperar o Comprometer, recibe el aviso que corresponde. Con Gemini saturado, Enviar tardó 84 segundos y la respuesta llegó dos veces. Falta por probar con esta versión un mensaje que solo haya que contestar y otro que no pida nada.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_LOOP__` | Un webhook nuevo para este escenario. Su URL es la que usa Telegram (módulo 70) como `__WEBHOOK_LOOP__`. |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key con la que se llaman los webhooks de los escenarios. |
| `__CONEXION_TELEGRAM__` | La conexión con el bot de Telegram, para los avisos posteriores a la respuesta (módulos 962, 963 y 982). |
| `__WEBHOOK_RECUPERAR__`, `__WEBHOOK_CLASIFICAR__`, `__WEBHOOK_COMPROMETER__`, `__WEBHOOK_ENVIAR__`, `__WEBHOOK_MEMORIZAR__` | Las URL de los webhooks de esos escenarios. |

Después de importar hay que fijar la programación en *Immediately*.
