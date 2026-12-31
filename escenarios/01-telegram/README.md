# 01 · Telegram (Gateway)

**Escenario:** `[Human_proxy]:[00-Gateway] (01/20) | Telegram`
**Blueprint:** [`01-telegram.blueprint.json`](01-telegram.blueprint.json)
**Disparador:** instantáneo, por el webhook del bot de Telegram.
**Procesamiento:** secuencial (`sequential: true`). Los mensajes se atienden de uno en uno y en orden de llegada.

> [!NOTE]
> El blueprint publicado es anterior a esta ficha. Cambia el módulo 981: en el filtro falta la condición del chat, y en la consulta, `tipo` es `eq.observacion`.

## Función

Es la puerta de entrada del sistema. Recibe los mensajes que los usuarios escriben al bot de Telegram y hace tres comprobaciones:

1. que el mensaje sea texto y no un comando;
2. que el remitente sea el usuario autorizado y escriba desde su chat privado con el bot;
3. que no haya superado el límite de mensajes recientes.

Si pasa las tres, entrega el mensaje al Loop. No interpreta el mensaje ni escribe en la memoria.

Lo normal es que la respuesta no la mande este escenario, sino [Enviar](../17-enviar), al que llaman el Loop y Comprometer. Telegram solo escribe al usuario cuando el Loop le devuelve un texto que no ha podido salir por ahí, o un aviso de avería.

## Entrada

La actualización de Telegram que recibe el módulo *Watch Updates*. Se usan estos campos:

| Campo | Uso |
|---|---|
| `message.text` | Texto del mensaje. |
| `message.chat.id` | Chat al que se responde y que identifica la conversación. |
| `message.from.id` | Identificador del remitente, para la autorización. |
| `message.from.first_name` | Nombre del remitente, que se pasa al Loop como `usuario`. |

## Llamadas a otros escenarios

| Módulo | Destino | Cuerpo |
|---|---|---|
| 70 | Loop (`__WEBHOOK_LOOP__`) | `{"agente": "Borja", "chat_id": <chat>, "usuario": <nombre>, "mensaje": <texto>}` |

La llamada usa la conexión de API key de Make y espera la respuesta del Loop un máximo de 180 segundos. De la respuesta se usan `acto`, que es `NINGUNO` cuando no hay nada más que enviar, y `respuesta`, el texto que se envía en los demás casos.

## Flujo

```
1 Watch Updates
└─ 965 Router  [Mensaje de texto (no comandos)]
   ├─ Ruta 1
   │  981 Supabase: mensajes recientes  [Es Usuario Identificado]
   │  8 Router
   │  ├─ Ruta 1: 70 HTTP → Loop  [Límite: menos de 10 mensajes en 10 min]
   │  │          71 Telegram: respuesta del Loop  [Hay algo que contestar]
   │  └─ Ruta 2: 10 Telegram: aviso de límite  [Límite: mas de 10 mensajes en 10 min]
   └─ Ruta 2
      967 Telegram: aviso de usuario no autorizado  [No es Usuario Identificado]
```

## Módulos

### 1. Watch Updates (Telegram)

Recibe cada actualización del bot por webhook.

### 965. Router de entrada

Lleva el filtro **«Mensaje de texto (no comandos)»** en su entrada: el mensaje tiene que tener texto y no puede empezar por `/`. Las actualizaciones que no lo cumplen (fotos, stickers, comandos, ediciones…) se descartan sin respuesta.

Tiene dos rutas, que dependen del remitente.

### 981. Mensajes recientes (Supabase, *Make an API Call*)

**Filtro de entrada: «Es Usuario Identificado».** El identificador del remitente (`message.from.id`) y el del chat (`message.chat.id`) tienen que ser iguales a `__ID_USUARIO_TELEGRAM_AUTORIZADO__`. En un chat privado con el bot los dos coinciden con el del usuario. En un grupo no, así que el bot no atiende ahí ni al usuario autorizado.

Lee de la tabla `memory_stream` los mensajes que el usuario ha escrito en este chat en los últimos 10 minutos. Como mucho devuelve 10.

```
GET /rest/v1/memory_stream
    select=id
    agente=eq.Borja
    chat_id=eq.<chat>
    tipo=in.(observacion,compromiso)
    autor=eq.usuario
    creado=gt.<hace 10 minutos, en UTC>
    limit=10
```

Devuelve una lista en `body`, vacía si no hay mensajes recientes. Los filtros del router 8 cuentan sus elementos.

El recuento se hace sobre lo que ya está guardado en la memoria: los mensajes, que guarda el Loop como `observacion`, y las peticiones, que guarda Comprometer como `compromiso`. Por eso el mensaje que se está procesando todavía no cuenta.

### 8. Router del límite

El recuento es `length(981.body)`.

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | Límite: menos de 10 mensajes en 10 min | recuento < 10 |
| 2 | Límite: mas de 10 mensajes en 10 min | recuento ≥ 10 |

### 70. Llamada al Loop (HTTP)

Envía el mensaje al Loop. Tiene desactivado *Return error if HTTP request fails* (`stopOnHttpError: false`). Si el Loop responde con un código de error, eso no se trata como un fallo de este módulo: su respuesta se entrega igualmente al módulo 71. Así llegan al usuario los avisos que el Loop redacta cuando falla alguno de sus pasos.

### 71. Respuesta al usuario (Telegram, *Send a Text Message or a Reply*)

**Filtro de entrada: «Hay algo que contestar».** El campo `acto` de la respuesta es distinto de `NINGUNO`. El Loop envía `NINGUNO` cuando el usuario ya tiene la respuesta, porque se la ha mandado Enviar, y cuando el mensaje no pide contestación, por ejemplo un «👍». En los dos casos este módulo no escribe nada.

Envía al chat el campo `respuesta` del Loop. Si viene vacío, envía:

> Perdona, no puedo atenderte: el Loop ha respondido sin texto. Escríbeme de nuevo en un momento.

### 10. Aviso de límite (Telegram)

Si se ha alcanzado el límite, envía:

> Descansamos un poco. Intentalo en un par de minutos

El mensaje no llega al Loop.

### 967. Aviso de usuario no autorizado (Telegram)

**Filtro de entrada: «No es Usuario Identificado».** El remitente es distinto del usuario autorizado. Si es él pero escribe desde un grupo, no se cumple ninguno de los dos filtros y el bot no contesta. En los demás casos envía:

> No eres un usuario autentificado. Si necesitas un agente, puedes informarte de como despliegar tu propia infraestructura en: https://github.com/aguscort/generative-agent

## Gestión de errores

En este escenario el canal de aviso es el propio chat de Telegram. Por eso, cuando falla un paso, el manejador avisa al usuario y después hace Commit. Commit detiene la ejecución sin marcarla como fallida, así que el escenario no se desactiva.

| Módulo | Manejador | Mensaje al usuario |
|---|---|---|
| 981 | 974 Telegram → 975 Commit | «Perdona, no puedo atenderte: ha fallado el control de mensajes recientes (Telegram › Supabase). Escríbeme de nuevo en un momento.» |
| 70 | 972 Telegram → 973 Commit | «Perdona, no puedo atenderte: no he podido comunicarme con el Loop (no responde o rechaza la conexión). Escríbeme de nuevo en un momento.» |
| 71 | 977 Commit | — |
| 10 | 976 Commit | — |
| 967 | 978 Commit | — |

Si falla el propio envío del aviso (974 o 972), su manejador anidado (980 o 979) solo hace Commit. El fallo queda en el historial de ejecuciones de Make.

Fallar, en el módulo 70, significa que el Loop no responde, que la conexión se rechaza o que se agota el tiempo de espera. Un código de error devuelto por el Loop no es un fallo, como se explica en el módulo 70.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_TELEGRAM__` | El webhook del bot. Se crea desde el módulo 1 al elegir la conexión de Telegram. |
| `__CONEXION_TELEGRAM__` | La conexión con el bot de Telegram (token de BotFather). Se usa en 1, 71, 10, 967, 974 y 972. |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulo 981). |
| `__CONEXION_API_KEY_MAKE__` | La conexión de tipo API key con la que se llaman los webhooks de los escenarios (módulo 70). |
| `__WEBHOOK_LOOP__` | La URL del webhook del escenario Loop. |
| `__ID_USUARIO_TELEGRAM_AUTORIZADO__` | El identificador numérico de Telegram del usuario autorizado, en los filtros de los módulos 981 y 967. |

Después de importar hay que fijar la programación en *Immediately*, porque es un escenario instantáneo.

La tabla `memory_stream` se crea con el SQL de [base-de-datos.md](../../docs/base-de-datos.md).

El nombre del agente, `Borja`, está escrito literalmente en la consulta del módulo 981 y en el cuerpo del módulo 70.
