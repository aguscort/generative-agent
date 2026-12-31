# 09 · Clasificar

**Escenario:** `[Human_proxy]:[03-Planning] (09/20) | Clasificar`
**Blueprint:** [`09-clasificar.blueprint.json`](09-clasificar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_CLASIFICAR__`).
**Lo llama:** el Loop (módulo 80), en cada mensaje.

## Función

Interpreta el mensaje del usuario y, si es una petición, la convierte en el enunciado de un compromiso. Es el primer paso de la planificación. Lo hace todo en una sola llamada a Gemini:

1. **Examina el mensaje.** Determina qué dice el usuario, qué quiere, a qué se refiere y qué datos aporta.
2. **Decide el curso de acción y lo clasifica como acto de habla,** según el modelo de compromisos de Shoham (1993):

   | Acto | Curso de acción |
   |---|---|
   | `REQUEST` | Hacer, averiguar o calcular algo, para ahora o para más adelante. |
   | `UNREQUEST` | Dejar de ocuparse de algo. |
   | `INFORM` | Contestar ahora y nada más. |
   | `NINGUNO` | No hacer nada. |

3. **Enuncia el compromiso.** Separa lo que la petición deja definido de lo que deja sin definir, y completa lo indefinido con el contexto y con las peticiones anteriores.
4. **Si basta con contestar, escribe la respuesta,** en neutro. La voz del agente se la pone después [Enviar](../17-enviar).

La frontera entre REQUEST e INFORM no es el plazo, sino lo que cuesta contestar. Si la respuesta está entera en el contexto, es INFORM. Si hay que hacer, averiguar o calcular algo, es una petición, aunque sea para ahora mismo.

Clasificar no mira si el agente sabe hacer lo que le piden ni decide si se acepta. De eso se encarga [Comprometer](../08-comprometer), que hace el plan y contesta al usuario.

## De la petición al compromiso

Una petición casi nunca lo dice todo. «El próximo año vigila NVIDIA» deja claro qué valor y durante cuánto tiempo, pero no qué hay que vigilar ni cuándo avisar. Clasificar lo resuelve en cuatro pasos, que son otros tantos campos de su salida:

| Paso | Campo | Ejemplo |
|---|---|---|
| Se reescribe la petición como algo que hace el agente, con las fechas enteras | `frase` | Vigilar NVIDIA durante 2027 |
| Se pregunta por todo lo que queda sin definir | `preguntas` | ¿Qué aspecto de NVIDIA hay que vigilar? |
| Se busca la respuesta en el contexto, sobre todo en peticiones parecidas de antes | `preguntas[].respuesta` y `origen` | Si antes pidió que le avisaran de las subidas y bajadas de otro valor, quiere lo mismo |
| Se escribe el enunciado con las respuestas dentro. Lo que sigue sin definir va al final | `contenido` | Vigilar NVIDIA durante 2027 e informar a Ana. [Sin definir: ¿Qué aspecto?] |

Las fechas se escriben enteras («el 04/01/2027 a las 09:00», no «el lunes») para que el compromiso se entienda igual cualquier otro día, también cuando se lea en la memoria meses después.

Lo que se queda en `[Sin definir: …]` no se inventa ni impide seguir: Comprometer lo convierte en los primeros pasos del plan.

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `chat_id` | Chat. |
| `usuario` | Nombre del usuario. |
| `mensaje` | Mensaje que se clasifica. |
| `descripcion` | Quién es el agente (perfil). |
| `resumen` | Lo que el agente ha aprendido sobre cómo tratar a su interlocutor (el campo `cache` de Resumen, que llega por Recuperar y el Loop). |
| `recuerdos` | Recuerdos relacionados con el mensaje (Recuperar). |
| `mensajes` | Mensajes anteriores del chat (Recuperar). |

## Respuesta

200, en JSON, con doce campos de texto:

```json
{"acto": "REQUEST", "examen": "…", "curso_accion": "…", "accion": "informar",
 "dia": "2027-01-04", "hora": "09:00", "fin": "", "cada": "todos los lunes",
 "condicion": "", "simbolos": "", "contenido": "…", "respuesta": ""}
```

`frase` y `preguntas` no se devuelven: sirven para que Gemini razone el enunciado paso a paso, y quedan en el historial de Make.

Si falla un paso, responde 500 con `{"error": "Clasificar › <paso> (<servicio>)"}`.

## Flujo

```
1 Webhook
54 Almacén Compromisos: compromisos vigentes con este chat
55 Agregador de texto: lista de compromisos
956 Supabase: peticiones anteriores
50 Gemini: clasificación y enunciado del compromiso
3 Respuesta 200
```

## Módulos

### 1. Webhook

Recibe el mensaje y el contexto que ha reunido el Loop.

### 54. Compromisos vigentes (almacén Compromisos, *Search records*)

Busca los compromisos cuyos `agente` y `chat` son los de la llamada: los que ha pedido el usuario y los que el agente ha decidido por su cuenta en ese chat. Deja fuera los que ya están en estado `cumplido`, que solo esperan a que Cumplir los cierre. Los ordena por momento y trae como mucho 20. Si no hay ninguno, sigue igualmente.

### 55. Lista de compromisos (agregador de texto)

La `linea` de cada compromiso, una por renglón. Gemini los ve para entender a qué se refiere el usuario cuando habla de algo ya apuntado.

### 956. Peticiones anteriores (Supabase, *Make an API Call*)

Lee de la memoria los 40 últimos recuerdos del chat que dicen qué ha pedido el usuario y qué se decidió:

```
GET /rest/v1/memory_stream
    select=memoria
    agente=eq.<agente>
    chat_id=eq.<chat>
    or=(tipo.eq.compromiso,autor.eq.usuario,memoria.like.*su compromiso*)
    order=creado.desc
    limit=40
```

Entran los recuerdos de tipo `compromiso`, que son los que guardan Comprometer y Cumplir con la petición, la decisión y el plan; los mensajes del usuario; y las frases con las que se registraban antes los compromisos.

Sirven para dos cosas: completar una petición con lo que el usuario quiso en otra parecida, y contestar a preguntas como «¿qué te he pedido esta semana?» o «¿por qué no aceptaste lo de Santander?».

### 50. Clasificación y enunciado (Gemini 3.8 Flash, salida JSON)

Usa el nivel de razonamiento bajo (`thinking_level: low`). Con el nivel por defecto llegó a tardar más de 80 segundos en las pruebas; con el bajo, unos 4.

Instrucción de sistema:

> Clasificas mensajes para un agente que funciona con el modelo de compromisos de Shoham. Respondes solo con el JSON pedido y no inventas datos que la conversación no da.

El prompt tiene cinco bloques.

**`<task_instructions>`.** Pide examinar el mensaje, proponer el curso de acción, clasificarlo en un acto y, si es una petición, convertirla en el enunciado de un compromiso.

**`<agent_capabilities>`.** Las acciones del agente:

| Acción | Qué es |
|---|---|
| informar | Escribir al interlocutor para avisarle de algo, darle un dato o contestarle. Es la que corresponde siempre que quiera enterarse de algo, aunque antes haya que buscarlo o vigilarlo. |
| preguntar | Hacerle una pregunta. |
| investigar | Buscar información sobre un tema, sin escribir a nadie. |
| cotizar | Consultar precios de valores, sin escribir a nadie. |
| estudiar | Analizar un evento o un dato económico, sin escribir a nadie. |

Dice también el horario de trabajo del agente, laborables de 8:00 a 20:30, y qué pasa con lo que se le pide para otro momento.

**`<speech_acts_definitions>`.** Cuándo corresponde cada acto:

| Acto | Cuándo |
|---|---|
| REQUEST | El interlocutor pide algo, o acepta algo que el agente le ofreció en su último mensaje, y para dárselo hay que hacer, averiguar o calcular algo. Da igual que sea para ahora o para más adelante, y que el agente sepa hacerlo o no. |
| UNREQUEST | Le pide que deje de hacer algo: «ya no hace falta que me avises», «no me escribas más sobre Repsol», «olvida lo de Inditex». |
| INFORM | Le comunica un hecho, le saluda, le comenta algo o le hace una pregunta que se contesta entera con el contexto. |
| NINGUNO | No hay que hacer nada, ni siquiera contestar. |

**`<field_definitions>`.** Los campos de la salida y las reglas para rellenarlos:

| Campo | Contenido |
|---|---|
| `examen` | Qué dice, qué quiere y qué datos aporta el interlocutor, en dos o tres frases. |
| `curso_accion` | Lo que debe hacer el agente, con libertad y con datos. |
| `acto` | REQUEST, UNREQUEST, INFORM o NINGUNO. |
| `accion` | Una de las acciones. En UNREQUEST, vacía si le libera de todo. |
| `dia`, `hora` | AAAA-MM-DD y HH:mm, hora de Madrid. Vacíos si es para ahora o no se dice. |
| `fin` | AAAA-MM-DD, si el interlocutor dice hasta cuándo vale. |
| `cada` | Cada cuánto se repite, si lo dice: «cada lunes», «todos los días». |
| `condicion` | La condición de la que depende, comprobable con datos: «Inditex por debajo de 50 euros». |
| `simbolos` | Símbolos de Yahoo Finance separados por comas. |
| `frase` | La petición como algo que el agente tiene que hacer. Conserva sus palabras y cambia solo las personas y las fechas. |
| `preguntas` | Todo lo que la petición deja sin definir: `pregunta`, `respuesta` y `origen`. |
| `contenido` | En REQUEST, el enunciado del compromiso. En UNREQUEST, de qué le libera. |
| `respuesta` | Solo en INFORM: lo que contesta el agente, en neutro, en una o dos frases y sin inventar recuerdos ni precios. |

Algo está sin definir si se puede entender de varias maneras y habría que hacer cosas distintas según cuál se elija, o si falta un dato sin el que no se puede hacer. No cuenta como indefinido lo que el usuario quiere averiguar, porque eso es el encargo, ni cuándo empezar ni por dónde escribirle: si no dice cuándo, es ahora, y siempre es por este chat.

Además, el prompt fija qué campos se rellenan en cada acto:

- `examen`, `curso_accion` y `acto` se rellenan siempre.
- En REQUEST, se rellenan también los demás que correspondan, salvo `respuesta`: quien contesta es Comprometer.
- En UNREQUEST, lo mismo, salvo `frase` y `preguntas`.
- En INFORM, se rellena además `respuesta`.
- En NINGUNO, todo lo demás va vacío.

**`<context>`.** Todo el contexto que recibe Gemini:

- el día de la semana, la fecha y la hora de Madrid;
- cómo se llama el interlocutor (`usuario`);
- quién es el agente (`descripcion`);
- lo que sabe de sí mismo y del interlocutor (`resumen`);
- lo que recuerda relacionado con el mensaje (`recuerdos`);
- las peticiones anteriores, con lo que se decidió (módulo 956);
- la conversación reciente (`mensajes`);
- los compromisos vigentes en este chat (módulo 55), o «ninguno»;
- el mensaje que hay que clasificar.

El módulo tiene fijado un esquema de respuesta JSON con los 14 campos, en el orden de la tabla y todos obligatorios. `acto` está limitado a los cuatro valores posibles. El orden hace que Gemini razone el curso de acción antes de clasificar, y que responda a las preguntas antes de escribir el enunciado.

### 3. Respuesta

Devuelve en JSON, escapados, todos los campos menos `frase` y `preguntas`.

## Gestión de errores

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 54 | 954 → 955 | `Clasificar › lectura de los compromisos (almacén Compromisos)` |
| 956 | 958 → 960 | `Clasificar › lectura de las peticiones anteriores (Supabase)` |
| 50 | 950 → 951 | `Clasificar › clasificación del mensaje (Gemini)` |
| 3 | 903 | Solo Commit. |

En los tres casos con cuerpo, el manejador responde 500 con ese cuerpo y hace Commit.

## Comprobaciones

Probado el 31 de diciembre de 2026, llamando al escenario con un chat de prueba:

| Mensaje | Acto |
|---|---|
| Peticiones sobre NVIDIA, Santander y BBVA | `REQUEST` |
| «No me avises más de Inditex» | `UNREQUEST` |
| Una pregunta que se contesta con la memoria | `INFORM` |
| «👍» | `NINGUNO` |

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_CLASIFICAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_CLASIFICAR__` en el Loop. |
| `__ALMACEN_COMPROMISOS__` | El almacén de compromisos (módulo 54). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulo 956). |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 50). |

Después de importar hay que fijar la programación en *Immediately*.
