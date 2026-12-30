# 02 · Loop principal

**Escenario:** `[Human_proxy]:[01-Core] | (02/20) Loop Principal`
**Blueprint:** [`02-loop.blueprint.json`](02-loop.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_LOOP__`).
**Lo llama:** [01 · Telegram](../01-telegram/), módulo 70.

## Función

Es el núcleo de la conversación. Por cada mensaje del usuario, el Loop hace cinco cosas:

1. Lee el perfil del agente.
2. Pide el resumen de la relación con el usuario.
3. Recupera los recuerdos relevantes y los mensajes anteriores.
4. Pide a Clasificar que interprete el mensaje y redacte la respuesta.
5. Si el mensaje pide o cancela algo, pasa la petición a Comprometer.

Entonces devuelve a Telegram el texto con el que responde Borja. Con la respuesta ya enviada, la apunta en la ventana de la conversación y guarda en la memoria lo que se ha dicho y lo que se ha decidido, para que el usuario no tenga que esperar al guardado.

Borja nunca promete algo que no se ha aceptado: si Comprometer rechaza la petición, el usuario recibe el motivo en lugar de la respuesta que había redactado Clasificar.

El Loop no razona por sí mismo. Toda la inteligencia está en los escenarios a los que llama. El Loop los encadena y escribe la memoria.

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
| Correcto | 200 | `{"respuesta": "<texto de Borja>"}` |
| El mensaje no pide contestación | 200 | `{"respuesta": "", "acto": "NINGUNO"}` |
| Fallo en un paso anterior a la respuesta | 500 | `{"respuesta": "Perdona, no puedo atenderte: … (escenario X) …"}` |

Los avisos de error van también en el campo `respuesta` y están redactados como si los dijera Borja. Telegram los envía al usuario igual que una respuesta normal.

## Llamadas a otros escenarios

Todas las llamadas usan la conexión de API key de Make y tienen activado *Return error if HTTP request fails*: si el escenario llamado responde con un código de error, el módulo falla y actúa su manejador.

| Módulo | Destino | Cuerpo | Espera |
|---|---|---|---|
| 61 | Resumen (`__WEBHOOK_RESUMEN__`) | `agente`, `chat_id`, `modo: "ON"` | 180 s |
| 2 | Recuperar (`__WEBHOOK_RECUPERAR__`) | `agente`, `chat_id`, `usuario`, `consulta` (el mensaje), `k: 5`, `n: 12` | 60 s |
| 80 | Clasificar (`__WEBHOOK_CLASIFICAR__`) | `agente`, `chat_id`, `usuario`, `mensaje`, `descripcion`, `resumen`, `recuerdos`, `mensajes` | 60 s |
| 96 | Comprometer (`__WEBHOOK_COMPROMETER__`) | `agente`, `chat_id`, `acto`, `accion`, `dia`, `hora`, `fin`, `condicion`, `simbolos`, `contenido` | 60 s |
| 97, 98, 100, 93, 94, 980 | Escribir (`__WEBHOOK_ESCRIBIR__`) | `memoria`, `tipo`, `agente`, `chat_id`, `autor` | 120 s |

## Flujo

```
1 Webhook
960 Almacén Caché: perfil del agente
61 HTTP → Resumen
2 HTTP → Recuperar
80 HTTP → Clasificar
90 Router
├─ Ruta 1  [REQUEST o UNREQUEST]
│  96 HTTP → Comprometer
│  972 Variables: respuesta definitiva
│  99 Respuesta 200
│  977 Almacén Caché: apunta la respuesta en la ventana
│  97 HTTP → Escribir: mensaje del usuario
│  98 HTTP → Escribir: respuesta de Borja
│  100 HTTP → Escribir: decisión de Comprometer
├─ Ruta 2  [INFORM]
│  95 Respuesta 200
│  973 Almacén Caché: apunta la respuesta en la ventana
│  93 HTTP → Escribir: mensaje del usuario
│  94 HTTP → Escribir: respuesta de Borja
└─ Ruta 3  [NINGUNO]
   976 Respuesta 200, vacía
   980 HTTP → Escribir: mensaje del usuario
```

## Módulos

### 1. Webhook

Recibe el mensaje desde Telegram.

### 960. Perfil del agente (almacén Caché, *Get a record*)

Lee el registro con clave `perfil|<agente>`. De él se usa el campo `resumen`, que es la descripción del agente. Si el registro no existe o no tiene resumen, en su lugar se envía a Clasificar el nombre del agente.

### 61. Resumen de la relación (HTTP → Resumen)

Pide al escenario Resumen el resumen de lo que el agente sabe de sí mismo, de su trabajo y de su interlocutor en este chat. Se usa el campo `resumen` de la respuesta. Es la llamada que más puede tardar, porque puede tener que regenerar el resumen; por eso su espera máxima es de 180 segundos.

### 2. Recuerdos y mensajes anteriores (HTTP → Recuperar)

Envía el mensaje como consulta. Pide los 5 recuerdos más útiles (`k: 5`) y los 12 últimos mensajes de la conversación (`n: 12`), que son los del usuario y los de Borja. Como `n` es mayor que 0, Recuperar apunta además este mensaje en la ventana de la conversación. De la respuesta se usan `texto`, los recuerdos numerados; `mensajes`; y `ventana`, la ventana ya actualizada, a la que después se añade la respuesta de Borja.

### 80. Clasificación y respuesta (HTTP → Clasificar)

Envía a Clasificar el mensaje con todo el contexto reunido:

| Campo | Origen |
|---|---|
| `descripcion` | Perfil del agente (960) o, si falta, su nombre. |
| `resumen` | Resumen de la relación (61). |
| `recuerdos` | Recuerdos recuperados (2). |
| `mensajes` | Mensajes anteriores (2). |

Clasificar devuelve el acto comunicativo (`acto`), la respuesta redactada (`respuesta`) y, si el mensaje pide algo, los datos del posible compromiso: `accion`, `dia`, `hora`, `fin`, `condicion`, `simbolos` y `contenido`.

### 90. Router por acto

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | REQUEST o UNREQUEST | `acto` es REQUEST o UNREQUEST. |
| 2 | INFORM | `acto` es INFORM. |
| 3 | NINGUNO | `acto` es NINGUNO. |

Son los cuatro actos que puede devolver Clasificar, así que siempre se toma una ruta.

### 96. Decisión sobre el compromiso (HTTP → Comprometer)

Solo en la ruta 1. Pasa a Comprometer el acto y los datos del compromiso tal como los devuelve Clasificar. Comprometer decide si lo acepta, lo rechaza o, en un UNREQUEST, qué compromisos libera, y responde con un texto que empieza por ACEPTADO, RECHAZADO, LIBERADO o NADA.

### 972. Respuesta definitiva (*Set multiple variables*)

Clasificar redacta su respuesta antes de que Comprometer decida. Este módulo elige qué se le dice al usuario según la primera palabra de la decisión:

| Decisión | Respuesta |
|---|---|
| `ACEPTADO` o `LIBERADO` | La que redactó Clasificar. |
| `NADA` | «No tenía nada apuntado sobre eso.» |
| `RECHAZADO`, porque ya lo tenía apuntado | «Eso ya lo tengo apuntado.» |
| `RECHAZADO`, porque tiene demasiados compromisos | «No puedo: ya tengo demasiados compromisos pendientes. Líbrame antes de alguno.» |
| `RECHAZADO`, porque no está claro qué hay que hacer | «No me queda claro qué quieres que haga. Dímelo con más detalle.» |
| `RECHAZADO`, por cualquier otro motivo | «Eso no puedo hacerlo.» |
| Cualquier otro texto | «Perdona, no he podido apuntarlo (escenario Comprometer). Repítemelo en un momento.» |

La última fila cubre el caso de que Make conteste en lugar de Comprometer, por ejemplo con «Accepted» cuando el escenario está desactivado.

### 99, 95 y 976. Respuesta a Telegram

Responden 200. El 99 envía la respuesta definitiva del módulo 972, y el 95, la que redactó Clasificar. El 976 envía una respuesta vacía con `"acto": "NINGUNO"`, para que Telegram no escriba nada.

Make entrega la respuesta en cuanto se ejecuta este módulo, y el escenario sigue con el guardado.

### 977 y 973. Ventana de la conversación (almacén Caché, *Update a record*)

Añaden la respuesta de Borja al final de la ventana que devolvió Recuperar, en el registro `ventana|<agente>|<chat>`. Así, el mensaje siguiente del usuario se interpreta con lo que Borja acaba de decir: un «sí» puede aceptar algo que él ha ofrecido.

### 97, 93 y 980. Mensaje del usuario (HTTP → Escribir)

Guarda en la memoria una observación con autor `usuario`:

> `<usuario> le dijo a <agente>: «<mensaje>»`

### 98 y 94. Respuesta de Borja (HTTP → Escribir)

Guarda una observación con autor `agente` con lo que se ha respondido al usuario:

> `<agente> le respondió a <usuario>: «<respuesta>»`

### 100. Decisión de Comprometer (HTTP → Escribir)

Solo en la ruta 1. Guarda una observación con autor `agente`:

> `Decisión de <agente> sobre sus compromisos: <respuesta de Comprometer>`

### Si llega otro mensaje durante el guardado

El guardado dura unos segundos. Si el usuario escribe otra vez en ese rato, Borja ya cuenta con el mensaje anterior y con su propia respuesta, porque los dos están en la ventana de la conversación. Lo que puede faltar todavía es que aparezcan como recuerdos.

## Gestión de errores

Cada fallo se convierte en un aviso para el usuario, y la forma de avisar depende de si ya se le ha contestado. En los dos casos, el manejador termina con Commit, que detiene la ejecución sin marcarla como fallida, de modo que el escenario no se desactiva.

**Antes de la respuesta.** El manejador responde 500 a Telegram con un texto que dice qué ha fallado.

| Módulo | Manejador | Aviso |
|---|---|---|
| 960 | 101 → 102 | «Perdona, no puedo atenderte: ha fallado la lectura de mi perfil (Loop › almacén Caché). Escríbeme de nuevo en un momento.» |
| 61 | 105 → 106 | «… ha fallado el resumen de nuestra conversación (escenario Resumen) …» |
| 2 | 107 → 108 | «… ha fallado la recuperación de mis recuerdos (escenario Recuperar) …» |
| 80 | 117 → 118 | «… ha fallado la clasificación de tu mensaje (escenario Clasificar) …» |
| 96 | 135 → 136 | «… ha fallado la decisión sobre lo que me pides (escenario Comprometer) …» |

**Después de la respuesta.** La respuesta solo se puede enviar una vez, así que el manejador manda otro mensaje de Telegram al chat, en el que Borja pide al usuario que repita lo que ha dicho. Commit detiene también los guardados que quedaban.

| Módulo | Manejador | Aviso |
|---|---|---|
| 97, 93, 980 | 964 → 138, 962 → 132, 982 → 983 | «Perdona, ¿qué me has dicho? No he podido guardarlo (escenario Escribir).» |
| 98, 94 | 965 → 140, 963 → 134 | «Perdona, ¿me repites lo que me has dicho? No he podido guardar mi respuesta (escenario Escribir).» |
| 100 | 966 → 142 | «Perdona, ¿me repites lo que me has pedido? No he podido guardar lo que he decidido (escenario Escribir).» |

Si falla también ese envío, un manejador anidado hace Commit (967 a 971 y 984) y el fallo queda solo en el historial de ejecuciones de Make.

**La ventana.** Si falla su actualización (977 o 973), el manejador hace Resume (981 o 978) y el guardado sigue. Solo se pierde esa respuesta en la ventana.

**La propia respuesta.** Si falla el envío a Telegram (99, 95 o 976), el manejador solo hace Commit (974, 975 y 979).

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_LOOP__` | Un webhook nuevo para este escenario. Su URL es la que usa Telegram (módulo 70) como `__WEBHOOK_LOOP__`. |
| `__ALMACEN_CACHE__` | El almacén Caché: el perfil del agente, con la clave `perfil\|<agente>` y el campo `resumen` (módulo 960), y la ventana de la conversación (977 y 973). |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key con la que se llaman los webhooks de los escenarios. |
| `__CONEXION_TELEGRAM__` | La conexión con el bot de Telegram, para los avisos posteriores a la respuesta (módulos 962 a 966 y 982). |
| `__WEBHOOK_RESUMEN__`, `__WEBHOOK_RECUPERAR__`, `__WEBHOOK_CLASIFICAR__`, `__WEBHOOK_COMPROMETER__`, `__WEBHOOK_ESCRIBIR__` | Las URL de los webhooks de esos escenarios. |

Después de importar hay que fijar la programación en *Immediately*.
