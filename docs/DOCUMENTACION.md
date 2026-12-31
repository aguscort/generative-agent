# Human_proxy · Documentación técnica

Human_proxy es un agente conversacional hecho con escenarios de Make.com. Habla por Telegram, recuerda lo que se le cuenta y se compromete a hacer cosas. El agente de ejemplo es Borja, un asesor financiero ficticio.

Este documento explica cómo encajan los dieciséis escenarios que forman hoy el agente: qué pasa con un mensaje, dónde están los datos, cómo se llaman unos a otros y qué ocurre cuando algo falla. El detalle de cada uno, módulo a módulo y con sus prompts, está en su ficha.

| Escenario | Parte | Se pone en marcha | Función |
| --- | --- | --- | --- |
| [01 · Telegram](../escenarios/01-telegram) | Entrada | Con cada mensaje del bot | Comprueba quién escribe, limita la frecuencia y pasa el mensaje al Loop |
| [02 · Loop principal](../escenarios/02-loop) | Núcleo | Lo llama Telegram | Encadena a los demás y guarda la conversación |
| [03 · Memorizar](../escenarios/03-memorizar) | Memoria | Lo llaman otros escenarios | Puntúa, vectoriza y guarda un recuerdo. Los avisos de fallo los aparta en su propia tabla |
| [04 · Reflexionar](../escenarios/04-reflexionar) | Memoria | Lo llama el Despertador | Saca conclusiones de lo ocurrido |
| [05 · Recuperar](../escenarios/05-recuperar) | Memoria | Lo llaman otros escenarios | Devuelve los recuerdos que vienen al caso, los últimos mensajes y el perfil del agente |
| [06 · Olvidar](../escenarios/06-olvidar) | Memoria | Lo llama el Despertador | Borra lo que ya no aporta nada |
| [07 · Resumen del agente](../escenarios/07-resumen) | Memoria | Lo llama Recuperar | Guarda lo que el agente aprende sobre cómo tratar a su interlocutor, junto a su descripción original |
| [08 · Comprometer](../escenarios/08-comprometer) | Planificación | Lo llaman otros escenarios | Hace el objetivo y el plan; acepta, rechaza o anula compromisos, y lo recuerda |
| [09 · Clasificar](../escenarios/09-clasificar) | Planificación | Lo llama el Loop | Interpreta el mensaje y convierte la petición en un compromiso |
| [10 · Cumplir](../escenarios/10-cumplir) | Planificación | Cada 30 minutos, y cuando Comprometer acepta algo para ahora | Pasa a la ejecución los compromisos cuya hora ha llegado y cierra los que han terminado |
| [11 · Despertador](../escenarios/11-despertador) | Planificación | Cada día a las 5:00 | Lanza las tareas diarias |
| [12 · Noticias](../escenarios/12-noticias) | Habilidades | Lo lanza el Despertador | Saca compromisos de la prensa económica |
| [13 · Actuar](../escenarios/13-actuar) | Ejecución | Lo llaman Cumplir, Observar, Refinar y él mismo | Hace el plan y da sus pasos de uno en uno |
| [14 · Observar](../escenarios/14-observar) | Ejecución | Lo llaman Actuar y él mismo | Comprueba los criterios y decide cómo seguir |
| [15 · Refinar](../escenarios/15-refinar) | Ejecución | Lo llama Observar | Reintenta, pide otro plan o cierra |
| [17 · Enviar](../escenarios/17-enviar) | Habilidades | Lo llaman el Loop, Comprometer y Cumplir | Dice las cosas con la voz del agente y las manda por Telegram |

Enviar es la primera skill del agente y, por ahora, la única: con ella solo puede cumplir encargos que consistan en decir o preguntar algo. La ejecución (Actuar, Observar y Refinar) se explica en la [sección 4 de ARQUITECTURA.md](ARQUITECTURA.md#41-las-cinco-piezas), y la planificación, en la [sección 3](ARQUITECTURA.md#31-de-la-petición-al-plan).

Los modelos son Gemini 3.8 Flash para el lenguaje y Gemini Embedding 2, con 768 dimensiones, para los vectores. Clasificar, el plan de Comprometer, Enviar y el cálculo de fechas de Cumplir usan el nivel de razonamiento bajo de Gemini, para no hacer esperar.

---

## 1. Recorrido de un mensaje

1. **Telegram** recibe el mensaje, comprueba que lo envía el usuario autorizado, desde su chat privado, y que no ha superado el límite de frecuencia, y llama al Loop.
2. El **Loop** pide a **Recuperar** todo lo que hace falta para entenderlo: los 5 recuerdos más útiles para ese mensaje, los 12 últimos de la conversación, la descripción del agente y lo que ha aprendido sobre el usuario.
3. **Recuperar** apunta el mensaje nuevo en la ventana, busca los recuerdos en Supabase y se los pasa a **Resumen**, que le devuelve la descripción y lo aprendido.
4. **Clasificar** decide qué acto de habla es el mensaje, con todo ese contexto, las peticiones anteriores y los compromisos vigentes. A partir de aquí hay tres caminos:

| El mensaje | Quién contesta | Qué se guarda en la memoria |
|---|---|---|
| Pide o anula algo | **Comprometer** hace el plan, decide y manda la respuesta a **Enviar** | Comprometer, un solo recuerdo con la petición, la decisión y el plan |
| Solo pide una contestación | Clasificar la escribe en neutro y el Loop la manda a **Enviar** | El Loop, el mensaje y la respuesta |
| No pide nada, como un «👍» | Nadie | El Loop, el mensaje |

5. **Enviar** le pone la voz de Borja, comprueba que dice lo mismo, la manda por Telegram y la apunta en la ventana.
6. El Loop le dice a Telegram que no hay nada más que enviar. Si Enviar ha fallado, le da el texto en neutro para que lo mande él.
7. Con el usuario ya contestado, se guarda en la memoria a través de **Memorizar**.

Se guarda después de responder para no hacer esperar al usuario. Si falla el guardado de una conversación, Borja pregunta en otro mensaje qué le ha dicho, para que se lo repita. En las pruebas del 31 de diciembre de 2026, una petición tardaba entre 18 y 20 segundos en tener respuesta, y 36 cuando había que rehacer el resumen.

Esos tiempos son de antes de los últimos cambios de la memoria y del Loop, que no se han probado todavía con un mensaje real.

Los demás escenarios trabajan aparte. **Cumplir** es el segundo bucle: cada 30 minutos lleva los compromisos cuya hora ha llegado de la planificación a la ejecución, y cierra los que han terminado. El **Despertador** lanza cada día a las 5:00, por este orden, Noticias (los laborables), Reflexionar y Olvidar. El recorrido de un compromiso tiene [su propio documento](ciclo-de-vida-del-compromiso.md).

---

## 2. Datos

### 2.1. La memoria: tabla de Supabase

La memoria es la tabla `memory_stream` de una base de datos PostgreSQL. Cada fila es un recuerdo en lenguaje natural, con su importancia, su vector y sus fechas. La búsqueda, el marcado de lo reflejado y el olvido los hacen tres funciones de la base de datos, no el modelo. Los fallos técnicos van a otra tabla, `errores`, para que el agente no los recuerde como algo vivido. El diseño completo está en [base-de-datos.md](base-de-datos.md).

### 2.2. El almacén Caché

Almacén de datos de Make con tres clases de registros, distinguidos por la clave:

| Clave | Contenido | Quién lo escribe | Quién lo lee |
| --- | --- | --- | --- |
| `perfil\|<agente>` | Descripción del personaje, en el campo `resumen` | Se crea a mano | Enviar |
| `<agente>\|<chat>` | Descripción original del personaje (`descripcion`), lo aprendido sobre el interlocutor (`cache`), su fecha (`actualizado`) y el resumen anterior (`resumen`) | Resumen. `descripcion` se pone a mano | Resumen. El campo `resumen`, también Despertador, Noticias y Actuar |
| `ventana\|<agente>\|<chat>` | Los 12 últimos mensajes de la conversación, del usuario y del agente, como texto JSON (`ventana`) | Recuperar añade el mensaje del usuario; Enviar, todo lo que dice el agente | Recuperar, Enviar |

Despertador y Noticias usan el campo `resumen` para saber qué agentes y qué chats hay. Resumen ya no lo escribe, solo lo conserva, así que un chat nuevo no les aparecería hasta que se adapten.

### 2.3. El almacén Compromisos

Guarda los compromisos vigentes, uno por registro. Lo escriben Comprometer, Cumplir, Actuar, Observar y Refinar, y lo lee también Clasificar. Sus campos están en la [ficha de Comprometer](../escenarios/08-comprometer#el-almacén-compromisos).

### 2.4. El almacén Cartera

Guarda la cartera de cada interlocutor, con la clave `<agente>|<chat>` y los campos `agente`, `chat_id` y `cartera`. Lo lee Noticias. Ningún escenario publicado lo rellena.

---

## 3. Comunicación entre escenarios

### 3.1. Llamadas y autenticación

Un escenario llama a otro con una petición HTTP POST a su webhook, en JSON. Todas van autenticadas con una conexión de clave API de Make, que envía la clave en la cabecera `x-make-apikey`. Hay dos excepciones, que se lanzan con el módulo *Run a scenario* de Make porque no tienen webhook: el Despertador lanza Noticias, y Comprometer, Cumplir.

Un webhook solo devuelve la respuesta del escenario si este está activo y procesa las llamadas en paralelo. Si está desactivado, o tiene marcada la opción *Sequential processing*, Make contesta enseguida «Accepted» y quien llama sigue sin la respuesta. Por eso ninguno de los escenarios que se llaman por webhook es secuencial. Telegram sí lo es: nadie espera su respuesta, y así los mensajes se atienden en orden.

### 3.2. Contratos

| Escenario | Recibe | Devuelve |
| --- | --- | --- |
| Loop | `agente`, `chat_id`, `usuario`, `mensaje` | 200 `{"respuesta": "…", "acto": "…"}`, con `"acto": "NINGUNO"` si no queda nada que enviar, o 500 `{"respuesta": "<aviso>"}` |
| Resumen | `agente`, `chat_id`, `modo`, `recuerdos` | 200 con `agente`, `chat_id`, `descripcion` y `cache` |
| Recuperar | `agente`, `chat_id`, `consulta` o `consultas`, `k`, `n`, `usuario`, `marcar` | 200 con `agente`, `chat_id`, `descripcion`, `cache`, `recuerdos`, `memorias`, `texto`, `texto_ids`, `mensajes`, `ventana`, `total_evaluadas` y `resultados` |
| Clasificar | `agente`, `chat_id`, `usuario`, `mensaje`, `descripcion`, `resumen`, `recuerdos`, `mensajes` | 200 con `acto` y, según el caso, `respuesta` o los datos del posible compromiso |
| Comprometer | `agente`, `chat_id`, `usuario`, `acto`, `accion`, `dia`, `hora`, `fin`, `cada`, `condicion`, `simbolos`, `contenido`, `peticion`, `origen`, `nivel` | 200 con `decision`, `enviada` y `respuesta` |
| Enviar | `agente`, `chat_id`, `usuario`, `texto` | 200 con el formato común de las skills: `estado`, `datos`, `prueba`, `motivo` y `pasajero` |
| Memorizar | `agente`, `chat_id`, `memoria`, `tipo`, `autor`, `evidencias` | 200 con `id`, `agente`, `chat_id`, `importancia` y `tipo` del recuerdo. Sin `importancia` si `tipo` es `error` |
| Reflexionar | `agente`, `chat_id` | 200 `{"estado": "reflexion completada", "agente": "…", "chat_id": "…", "reflexiones": N}`, o «sin material suficiente» |
| Olvidar | `agente` | 200 `{"estado": "olvido completado", "agente": "…", "borrados": N}` |

Si fallan, todos menos el Loop y Enviar responden 500 con `{"error": "<Escenario> › <paso> (<servicio>)"}`. Enviar responde siempre 200, y dice en `estado` si lo ha conseguido.

### 3.3. Tiempos de espera

| Llamada | Espera máxima |
| --- | --- |
| Telegram → Loop | 180 s |
| Loop → Recuperar | 90 s |
| Loop → Clasificar o Enviar | 60 s |
| Loop → Comprometer | 120 s |
| Loop → Memorizar (cada una) | 120 s |
| Recuperar → Resumen | 120 s |
| Reflexionar → Recuperar | 180 s |
| Reflexionar → Memorizar o Comprometer | 120 s |
| Comprometer → Enviar | 60 s |
| Comprometer → Memorizar | 120 s |
| Cumplir → Enviar | 60 s |
| Cumplir → Memorizar o Actuar | 120 s |
| Noticias → Comprometer | 120 s |
| Despertador → Reflexionar u Olvidar | 300 s |

Recuperar puede esperar a Resumen más de lo que el Loop espera a Recuperar. Solo se notaría si Gemini tardase más de un minuto en actualizar lo aprendido. No se ha subido más porque el Loop tiene que responder a Telegram antes de 180 segundos: pasado ese tiempo, [Make contesta por él](https://apps.make.com/gateway) con «Accepted».

---

## 4. Gestión de errores

Todos los escenarios siguen la misma regla: si algo falla, se informa del origen. Después, la ejecución se detiene o, en los escenarios que recorren una lista, continúa con el elemento siguiente.

- **Escenarios llamados (Resumen, Recuperar, Clasificar, Comprometer, Memorizar, Reflexionar y Olvidar).** Cada módulo que puede fallar antes de responder tiene un manejador que responde 500 con el escenario, el paso y el servicio, y después hace Commit. Commit detiene la ejecución sin marcarla como fallida, de modo que el escenario no se desactiva.
- **Loop.** Cuando falla una llamada anterior a la respuesta, su manejador responde a Telegram con un 500 y un aviso de Borja que dice qué ha fallado. Si falla el guardado, que va después de la respuesta, el aviso sale como un mensaje de Telegram aparte.
- **Telegram.** Envía al usuario el texto que devuelva el Loop, sea respuesta o aviso. Si el Loop no contesta, envía su propio aviso.
- **Escenarios que recorren una lista (Despertador, Cumplir y Noticias).** Nadie espera su respuesta, así que mandan el error a Memorizar con tipo `error`, que lo guarda en la tabla `errores`. Después hacen Ignore, que descarta solo el elemento que ha fallado y sigue con los demás. Si falla la búsqueda inicial no queda nada que recorrer, y hacen Commit. El registro del error lleva también su propio Ignore, para que un segundo fallo no desactive el escenario.
- **Enviar.** Como cualquier skill, no responde con un error sino con `"estado": "fallo"` y su motivo.
- **Pasos prescindibles.** Cuando lo que falla no impide seguir, el manejador hace Resume. Ocurre al llamar a Enviar (Loop y Comprometer), que tiene a Telegram como alternativa; al ponerle la voz al mensaje (Enviar), que puede salir en neutro; al dejar constancia de un compromiso no cumplido (Cumplir); y al puntuar o vectorizar un recuerdo (Memorizar), que se guarda con lo que haya.
- **Recuerdos que no se pueden perder.** Si Gemini falla, Memorizar guarda el recuerdo igualmente, sin importancia o sin vector, y apunta el fallo en `errores`. Además, si Memorizar no responde al guardar una petición (Comprometer) o el final de un compromiso (Cumplir), el manejador guarda el mismo texto directamente en Supabase, sin importancia ni vector.
- **Fallos sin canal.** Si lo que falla es la propia respuesta, o el envío por Telegram, el manejador solo hace Commit y el fallo queda en el historial de Make.

Un escenario con disparador instantáneo se desactiva en cuanto tiene un error no gestionado. La excepción son los errores de conexión y de tiempo de espera: con esos, Make no lo desactiva, sino que [repite la ejecución con esperas cada vez más largas](https://help.make.com/exponential-backoff). Por eso tienen manejador todos los módulos que llaman a otro servicio, leen o escriben datos, o ejecutan código. La excepción es la lectura del RSS en Noticias, que es su disparador.

---

## 5. Límites conocidos

- **Créditos.** Los escenarios se paran si la cuenta de Make se queda sin créditos. Un mensaje normal pone en marcha siete escenarios, y ocho si pide algo.
- **Todo depende de Gemini.** Si se queda sin saldo o no responde, Borja no puede entender los mensajes ni hacer planes. Los recuerdos se guardan, pero sin importancia ni vector, y nada se los pone después: solo aparecen en una búsqueda por ser recientes.
- **El registro del error también puede fallar.** Cumplir, Despertador y Noticias tienen un manejador para ese segundo fallo. Actuar, Observar y Refinar, no: si Memorizar tampoco responde, la ejecución queda como errónea y Make la repite por su cuenta. Es más raro que antes, porque Memorizar ya no usa Gemini para apuntar un error.
- **Algunos avisos de fallo entran todavía en la memoria.** Ocho módulos de Cumplir, Despertador, Noticias, Actuar, Observar y Refinar escriben el suyo directamente en `memory_stream`, sin pasar por Memorizar.
- **Un solo usuario.** Telegram deja pasar solo al usuario autorizado y solo desde su chat privado con el bot, aunque los demás escenarios ya separan los datos por chat.
- **Cotizaciones.** Al conversar, Borja no consulta precios. Solo puede decir los que ya están en su memoria.
- **Compromisos y memoria** tienen sus propios límites, descritos en [ciclo-de-vida-del-compromiso.md](ciclo-de-vida-del-compromiso.md#6-límites-conocidos) y en [base-de-datos.md](base-de-datos.md#10-límites-conocidos).
- **Pruebas.** Los escenarios se probaron el 30 y el 31 de diciembre de 2026 con un chat de prueba. Qué se ha comprobado de los más recientes está en las fichas de Clasificar, Comprometer, Cumplir y Enviar. Recuperar, Resumen y el Loop cambiaron después de esas pruebas y no se han vuelto a ejecutar. De Memorizar, Reflexionar y Olvidar se ha comprobado, con un agente de prueba, lo que no depende de Gemini: el reparto entre recuerdos y errores, el guardado cuando Gemini falla, el umbral, las evidencias, el marcado y la regla del olvido. Faltan sus textos nuevos para Gemini. El Despertador hizo su primera ejecución completa con esta versión el 31 de diciembre a las 5:00. En Telegram falta comprobar con un mensaje real que no se conteste a lo que no lo pide. Falta también ver un compromiso que recorra todo el camino, desde la petición hasta el cierre, y uno que se repita. La importación de los blueprints en una cuenta nueva tampoco se ha probado.

---

## 6. Referencias

- Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P. y Bernstein, M. S. (2023). *Generative Agents: Interactive Simulacra of Human Behavior*. [arXiv 2304.03442](https://arxiv.org/abs/2304.03442). Memoria, recuperación y reflexión.
- Shoham, Y. (1993). *Agent-oriented programming*. Artificial Intelligence, 60(1), 51–92. [doi:10.1016/0004-3702(93)90034-9](https://doi.org/10.1016/0004-3702(93)90034-9). Compromisos.
- Shinn, N., Cassano, F., Berman, E., Gopinath, A., Narasimhan, K. y Yao, S. (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning*. [arXiv 2303.11366](https://arxiv.org/abs/2303.11366). Ejecución.
