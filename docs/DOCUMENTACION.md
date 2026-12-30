# Human_proxy · Documentación técnica

Human_proxy es un agente conversacional hecho con escenarios de Make.com. Habla por Telegram, recuerda lo que se le cuenta y se compromete a hacer cosas. El agente de ejemplo es Borja, un asesor financiero ficticio.

Este documento explica cómo encajan los quince escenarios publicados: qué pasa con un mensaje, dónde están los datos, cómo se llaman unos a otros y qué ocurre cuando algo falla. El detalle de cada uno, módulo a módulo y con sus prompts, está en su ficha.

| Escenario | Parte | Se pone en marcha | Función |
| --- | --- | --- | --- |
| [01 · Telegram](../escenarios/01-telegram) | Entrada | Con cada mensaje del bot | Comprueba quién escribe, limita la frecuencia y envía la respuesta |
| [02 · Loop principal](../escenarios/02-loop) | Núcleo | Lo llama Telegram | Encadena a los demás, contesta y guarda la conversación |
| [03 · Escribir](../escenarios/03-escribir) | Memoria | Lo llaman otros escenarios | Puntúa, vectoriza y guarda un recuerdo |
| [04 · Reflexionar](../escenarios/04-reflexionar) | Memoria | Lo llama el Despertador | Saca conclusiones de lo ocurrido |
| [05 · Recuperar](../escenarios/05-recuperar) | Memoria | Lo llaman otros escenarios | Devuelve los recuerdos que vienen al caso y los últimos mensajes |
| [06 · Consolidar/Olvidar](../escenarios/06-olvidar) | Memoria | Lo llama el Despertador | Borra lo que ya no aporta nada |
| [07 · Resumen del agente](../escenarios/07-resumen) | Memoria | Lo llama el Loop | Describe al agente y a su interlocutor, con caché de 7 días |
| [08 · Comprometer](../escenarios/08-comprometer) | Planificación | Lo llaman otros escenarios | Acepta, rechaza o libera compromisos |
| [09 · Clasificar](../escenarios/09-clasificar) | Planificación | Lo llama el Loop | Interpreta el mensaje y redacta la respuesta |
| [10 · Cumplir](../escenarios/10-cumplir) | Planificación | Cada 30 minutos | Gestiona los compromisos cuya hora ha llegado |
| [11 · Despertador](../escenarios/11-despertador) | Planificación | Cada día a las 5:00 | Lanza las tareas diarias |
| [12 · Noticias](../escenarios/12-noticias) | Habilidades | Lo lanza el Despertador | Saca compromisos de la prensa económica |
| [13 · Actuar](../escenarios/13-actuar) | Ejecución | Lo llaman Cumplir, Observar, Refinar y él mismo | Hace el plan y da sus pasos de uno en uno |
| [14 · Observar](../escenarios/14-observar) | Ejecución | Lo llaman Actuar y él mismo | Comprueba los criterios y decide cómo seguir |
| [15 · Refinar](../escenarios/15-refinar) | Ejecución | Lo llama Observar | Reintenta, pide otro plan o cierra |

Los tres últimos todavía no pueden cumplir nada, porque faltan las skills. La ejecución no se trata en este documento: se explica en la [sección 4 de ARQUITECTURA.md](ARQUITECTURA.md#41-las-cinco-piezas).

Los modelos son Gemini 3.8 Flash para el lenguaje y Gemini Embedding 2, con 768 dimensiones, para los vectores.

---

## 1. Recorrido de un mensaje

1. **Telegram** recibe el mensaje, comprueba que lo envía el usuario autorizado y que no ha superado el límite de frecuencia, y llama al Loop.
2. El **Loop** lee el perfil del agente y pide a **Resumen** la descripción de lo que sabe en esa conversación. Resumen la devuelve desde su caché o la rehace.
3. El Loop pide a **Recuperar** los 5 recuerdos más útiles para ese mensaje y los 12 últimos mensajes de la conversación. Recuperar apunta el mensaje nuevo en la ventana.
4. **Clasificar** decide qué acto de habla es el mensaje y redacta la respuesta con todo ese contexto y los compromisos vigentes.
5. Si el usuario pide algo o lo anula, **Comprometer** decide. Si lo rechaza, el Loop cambia la respuesta por el motivo.
6. El Loop devuelve la respuesta a Telegram, que la envía. Si el mensaje no pedía contestación, no se envía nada.
7. Con la respuesta ya enviada, el Loop la apunta en la ventana y guarda en la memoria, a través de **Escribir**, el mensaje, la respuesta y la decisión.

Se guarda después de responder para no hacer esperar al usuario. Si falla el guardado, Borja pregunta en otro mensaje qué le ha dicho, para que se lo repita.

Los demás escenarios trabajan aparte. El **Despertador** lanza cada día a las 5:00, por este orden, Noticias (los laborables), Reflexionar y Olvidar. **Cumplir** repasa los compromisos cada 30 minutos. El recorrido de un compromiso tiene [su propio documento](ciclo-de-vida-del-compromiso.md).

---

## 2. Datos

### 2.1. La memoria: tabla de Supabase

La memoria es la tabla `memory_stream` de una base de datos PostgreSQL. Cada fila es un recuerdo en lenguaje natural, con su importancia, su vector y sus fechas. La búsqueda, el marcado de lo reflejado y el olvido los hacen tres funciones de la base de datos, no el modelo. El diseño completo está en [base-de-datos.md](base-de-datos.md).

### 2.2. El almacén Caché

Almacén de datos de Make con tres clases de registros, distinguidos por la clave:

| Clave | Contenido | Quién lo escribe | Quién lo lee |
| --- | --- | --- | --- |
| `perfil\|<agente>` | Descripción del personaje, en el campo `resumen` | Se crea a mano | Loop |
| `<agente>\|<chat>` | Resumen del agente en esa conversación (`resumen`) y su fecha (`actualizado`) | Resumen | Resumen, Despertador, Noticias |
| `ventana\|<agente>\|<chat>` | Los 12 últimos mensajes de la conversación, del usuario y del agente, como texto JSON (`ventana`) | Recuperar añade el mensaje del usuario; el Loop, la respuesta | Recuperar |

Despertador y Noticias usan los resúmenes para saber qué agentes y qué chats hay. Un chat aparece ahí en cuanto se ha hecho su primer resumen.

### 2.3. El almacén Compromisos

Guarda los compromisos vigentes, uno por registro. Lo escriben Comprometer y Cumplir, y lo lee también Clasificar. Sus campos están en la [ficha de Comprometer](../escenarios/08-comprometer#el-almacén-compromisos).

### 2.4. El almacén Cartera

Guarda la cartera de cada interlocutor, con la clave `<agente>|<chat>` y los campos `agente`, `chat_id` y `cartera`. Lo lee Noticias. Ningún escenario publicado lo rellena.

---

## 3. Comunicación entre escenarios

### 3.1. Llamadas y autenticación

Un escenario llama a otro con una petición HTTP POST a su webhook, en JSON. Todas van autenticadas con una conexión de clave API de Make, que envía la clave en la cabecera `x-make-apikey`. La única excepción es Noticias, que no tiene webhook: el Despertador lo lanza con el módulo *Run a scenario* de Make.

Un webhook solo devuelve la respuesta del escenario si este está activo y procesa las llamadas en paralelo. Si está desactivado, o tiene marcada la opción *Sequential processing*, Make contesta enseguida «Accepted» y quien llama sigue sin la respuesta. Por eso ninguno de los escenarios que se llaman por webhook es secuencial. Telegram sí lo es: nadie espera su respuesta, y así los mensajes se atienden en orden.

### 3.2. Contratos

| Escenario | Recibe | Devuelve |
| --- | --- | --- |
| Loop | `agente`, `chat_id`, `usuario`, `mensaje` | 200 `{"respuesta": "…"}`, con `"acto": "NINGUNO"` si no hay nada que contestar, o 500 `{"respuesta": "<aviso>"}` |
| Resumen | `agente`, `chat_id`, `modo` | 200 `{"resumen": "…", "estado": "cache"}` (o `regenerado`, u `OFF`) |
| Recuperar | `agente`, `chat_id`, `consulta` o `consultas`, `k`, `n`, `usuario`, `marcar` | 200 con `memorias`, `texto`, `texto_ids`, `mensajes`, `ventana`, `total_evaluadas` y `resultados` |
| Clasificar | `agente`, `chat_id`, `usuario`, `mensaje`, `descripcion`, `resumen`, `recuerdos`, `mensajes` | 200 con `acto`, `respuesta` y los datos del posible compromiso |
| Comprometer | `agente`, `chat_id`, `acto`, `accion`, `dia`, `hora`, `fin`, `condicion`, `simbolos`, `contenido`, `origen`, `nivel` | 200, en texto, que empieza por `ACEPTADO`, `RECHAZADO`, `LIBERADO` o `NADA` |
| Escribir | `agente`, `chat_id`, `memoria`, `tipo`, `autor`, `evidencias` | 200 con `id`, `importancia` y `tipo` del recuerdo |
| Reflexionar | `agente`, `chat_id` | 200 `{"estado": "reflexion completada", "agente": "…", "reflexiones": N}`, o «sin material suficiente» |
| Olvidar | `agente` | 200 `{"estado": "olvido completado", "agente": "…", "borrados": N}` |

Si fallan, todos menos el Loop responden 500 con `{"error": "<Escenario> › <paso> (<servicio>)"}`.

### 3.3. Tiempos de espera

| Llamada | Espera máxima |
| --- | --- |
| Telegram → Loop | 180 s |
| Loop → Resumen | 180 s |
| Loop → Recuperar, Clasificar o Comprometer | 60 s |
| Loop → Escribir (cada una) | 120 s |
| Resumen → Recuperar | 120 s |
| Reflexionar → Recuperar | 60 s |
| Reflexionar → Escribir o Comprometer | 120 s |
| Cumplir → Comprometer | 60 s |
| Cumplir → Escribir o Actuar | 120 s |
| Noticias → Comprometer | 120 s |
| Despertador → Reflexionar u Olvidar | 300 s |

---

## 4. Gestión de errores

Todos los escenarios siguen la misma regla: si algo falla, se informa del origen. Después, la ejecución se detiene o, en los escenarios que recorren una lista, continúa con el elemento siguiente.

- **Escenarios llamados (Resumen, Recuperar, Clasificar, Comprometer, Escribir, Reflexionar y Olvidar).** Cada módulo que puede fallar tiene un manejador que responde 500 con el escenario, el paso y el servicio, y después hace Commit. Commit detiene la ejecución sin marcarla como fallida, de modo que el escenario no se desactiva.
- **Loop.** Cuando falla una llamada anterior a la respuesta, su manejador responde a Telegram con un 500 y un aviso de Borja que dice qué ha fallado. Si falla el guardado, que va después de la respuesta, el aviso sale como un mensaje de Telegram aparte.
- **Telegram.** Envía al usuario el texto que devuelva el Loop, sea respuesta o aviso. Si el Loop no contesta, envía su propio aviso.
- **Escenarios que recorren una lista (Despertador, Cumplir y Noticias).** Nadie espera su respuesta, así que guardan el error en la memoria. Después hacen Ignore, que descarta solo el elemento que ha fallado y sigue con los demás. Si falla la búsqueda inicial no queda nada que recorrer, y hacen Commit. El registro del error lleva también su propio Ignore, para que un segundo fallo no desactive el escenario.
- **Pasos prescindibles.** Cuando lo que falla no impide seguir, el manejador hace Resume. Ocurre al apuntar la respuesta en la ventana (Loop) y al dejar constancia de un compromiso no cumplido (Cumplir).
- **Fallos sin canal.** Si lo que falla es la propia respuesta, o el envío por Telegram, el manejador solo hace Commit y el fallo queda en el historial de Make.

Un escenario con disparador instantáneo se desactiva en cuanto tiene un error no gestionado. Por eso tienen manejador todos los módulos que llaman a otro servicio, leen o escriben datos, o ejecutan código. La excepción es la lectura del RSS en Noticias, que es su disparador.

---

## 5. Límites conocidos

- **Créditos.** Los escenarios se paran si la cuenta de Make se queda sin créditos. Un mensaje normal pone en marcha seis escenarios, y siete si pide algo.
- **Un solo usuario.** Telegram deja pasar solo al usuario autorizado, aunque los demás escenarios ya separan los datos por chat.
- **Cotizaciones.** Al conversar, Borja no consulta precios. Solo puede decir los que ya están en su memoria.
- **Compromisos y memoria** tienen sus propios límites, descritos en [ciclo-de-vida-del-compromiso.md](ciclo-de-vida-del-compromiso.md#6-límites-conocidos) y en [base-de-datos.md](base-de-datos.md#10-límites-conocidos).
- **Pruebas.** Los escenarios se probaron el 30 de diciembre de 2026 con un chat de prueba. El Despertador se ha probado por partes; su primera ejecución completa con esta versión está pendiente. En Telegram falta probar con un mensaje real que no se conteste a lo que no lo pide. La importación de los blueprints en una cuenta nueva tampoco se ha probado.

---

## 6. Referencias

- Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P. y Bernstein, M. S. (2023). *Generative Agents: Interactive Simulacra of Human Behavior*. [arXiv 2304.03442](https://arxiv.org/abs/2304.03442). Memoria, recuperación y reflexión.
- Shoham, Y. (1993). *Agent-oriented programming*. Artificial Intelligence, 60(1), 51–92. [doi:10.1016/0004-3702(93)90034-9](https://doi.org/10.1016/0004-3702(93)90034-9). Compromisos.
- Shinn, N., Cassano, F., Berman, E., Gopinath, A., Narasimhan, K. y Yao, S. (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning*. [arXiv 2303.11366](https://arxiv.org/abs/2303.11366). Ejecución.
