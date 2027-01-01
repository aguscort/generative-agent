# 10 · Cumplir

**Escenario:** `[Human_proxy]:[03-Planning] (10/20) | Cumplir`
**Blueprint:** [`10-cumplir.blueprint.json`](10-cumplir.blueprint.json)
**Disparador:** programado. Cada 30 minutos: laborables de 8:00 a 22:30 y fines de semana de 8:00 a 20:30.
**También puede lanzarlo:** [Comprometer](../08-comprometer), para no esperar a la media hora siguiente. Hoy está apagado.

> [!IMPORTANT]
> Cumplir todavía no está adaptado a la planificación del 1 de enero de 2027. Comprometer ya no guarda el momento, el fin ni cada cuánto se repite un compromiso: todo eso va escrito en la frase, en el campo `linea`. Como Cumplir busca por `momento`, no encuentra los compromisos nuevos. Esta ficha describe cómo trabaja con los que sí lo llevan.

> [!WARNING]
> El blueprint publicado es anterior a esta ficha, que describe el escenario como está hoy en Make. Al anterior le faltan las rutas 4 y 5, y pide los avisos a Comprometer en vez de mandarlos con Enviar.

## Función

Es el puente entre la planificación y la ejecución, y el segundo bucle del agente: el Loop atiende lo que le dicen y Cumplir, lo que ha prometido. En cada vuelta recorre los compromisos cuyo momento ha llegado y hace con cada uno lo que le toca:

| Situación | Qué hace Cumplir |
|---|---|
| Está vigente y con menos de tres intentos | Lo reserva media hora, le suma un intento y le pasa su clave a Actuar. |
| Está cumplido | Lo borra y guarda en la memoria qué se pidió, cuándo y cómo lo ha hecho. |
| Ha pasado su fecha de fin | Lo borra, deja en la memoria que no se cumplió y, si era una promesa al usuario, se lo dice. |
| Lleva tres intentos sin completarse, o Refinar lo ha devuelto porque no tiene arreglo | Lo borra, deja en la memoria por qué falló y, si era una promesa al usuario, se lo dice. |
| Se repite, y esta vez ya ha acabado, bien o mal | Además de lo anterior, apunta la vez siguiente. |

Cumplir no planifica, no ejecuta, no decide y no crea compromisos nuevos. La vez siguiente de algo que se repite es el mismo compromiso con otra fecha.

Reservar un compromiso significa pasarlo a `en_curso` y aplazar su momento media hora. Mientras dura la reserva no vuelve a salir, así que no se hace dos veces. Si la ejecución se corta, a la media hora sale otra vez, con un intento más.

Lo que hay que decir al usuario lo manda por medio de [Enviar](../17-enviar).

El recorrido completo de un compromiso está en [ciclo-de-vida-del-compromiso.md](../../docs/ciclo-de-vida-del-compromiso.md).

## Flujo

```
20 Almacén Compromisos: compromisos cuyo momento ha llegado
21 Router (por cada compromiso)
├─ Ruta 1  [Ha pasado su fecha de fin]
│  70 Almacén: borrado
│  1219 HTTP → Memorizar: no se ha cumplido, y por qué
│  71 HTTP → Enviar: se lo dice al usuario  [Era una promesa a un chat]
├─ Ruta 2  [Ha fallado tres veces]
│  72 Almacén: borrado
│  1220 HTTP → Memorizar: no se ha cumplido, y por qué
│  73 HTTP → Enviar: se lo dice al usuario  [Era una promesa a un chat]
├─ Ruta 3  [Vigente y con menos de tres intentos: reservar]
│  80 Almacén: reserva (en_curso, +30 min, +1 intento)
│  1197 HTTP → Actuar
├─ Ruta 4  [Está cumplido]
│  1227 Almacén: borrado
│  1229 HTTP → Memorizar: se ha cumplido, y cómo
└─ Ruta 5  [Se repite y esta vez ya ha acabado]
   1228 Gemini: cuándo toca la próxima vez
   1230 Código: comprueba la fecha
   1233 Almacén: la próxima vez  [Cae dentro del plazo]
```

## Módulos

### 20. Compromisos cuyo momento ha llegado (almacén Compromisos, *Search records*)

Busca los compromisos que cumplen las dos condiciones:

- su momento es anterior o igual a ahora;
- no son de `abstenerse`, una acción de una versión anterior que no se ejecuta.

La primera se comprueba de dos formas, unidas por un «o», porque Make guarda `momento` de dos maneras: como texto, tal como lo guardaba Comprometer al dar de alta el compromiso, y como fecha cuando otro escenario lo actualiza. El filtro `date:lessorequal` solo encuentra las fechas, y `number:lessorequal`, contra la hora actual en UTC escrita como texto, solo los textos:

```
momento  date:lessorequal    {{now}}
momento  number:lessorequal  {{formatDate(now; "YYYY-MM-DD[T]HH:mm:ss.SSS[Z]"; "UTC")}}
```

Toma como mucho 100 por vuelta, en el orden en que los devuelve el almacén. Si no hay ninguno, la ejecución termina. Cada compromiso encontrado sigue su propio camino por el router.

Salen también los compromisos atrasados de vueltas anteriores, y los cumplidos: Observar les pone el momento en que se cumplieron, así que salen en la vuelta siguiente.

### 21. Router

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | Ha pasado su fecha de fin | No está `cumplido`, tiene `fin` y `fin` es anterior a ahora. |
| 2 | Ha fallado tres veces | No está `cumplido`, `intentos` ≥ 3, y no tiene `fin` o `fin` aún no ha pasado. |
| 3 | Vigente y con menos de tres intentos: reservar | No está `cumplido`, `intentos` < 3, y no tiene `fin` o `fin` aún no ha pasado. |
| 4 | Está cumplido | `estado` es `cumplido`. |
| 5 | Se repite y esta vez ya ha acabado | Tiene `cada`, y está `cumplido` o lleva tres intentos o más. |

Las cuatro primeras son excluyentes: cada compromiso toma una sola. La quinta se suma a la 2 o a la 4.

### 70, 72 y 1227. Borrado (almacén, *Delete a record*)

Borra el compromiso por su clave.

### 1219, 1220 y 1229. Constancia en la memoria (HTTP → Memorizar)

Guardan en el chat del compromiso un recuerdo de tipo `compromiso` y autor `agente`, con la misma forma con la que Comprometer guardó la petición:

| Módulo | Recuerdo |
|---|---|
| 1219 | «El 31/12/2026 Borja dejó sin cumplir lo que le habían pedido el 24/12/2026: … Motivo: se acabó el plazo.» |
| 1220 | «El 31/12/2026 Borja no pudo cumplir lo que le habían pedido el 30/12/2026: … Motivo: …» |
| 1229 | «El 31/12/2026 Borja cumplió lo que le habían pedido el 29/12/2026: … Cómo lo hizo: 1) enviar, con el mensaje «…» (prueba: Telegram, mensaje 1234, 30/12/2026 10:00).» |

En las decisiones propias dicen «lo que se propuso» en lugar de «lo que le habían pedido». El encargo sale de la `linea` del compromiso, sin la parte que quedó sin definir.

El motivo es el que [Refinar](../15-refinar) deja en el campo `motivo`. Si no hay ninguno, el 1219 dice «se acabó el plazo» o, si el compromiso llevaba condición, «se acabó el plazo sin que se diera la condición»; y el 1220, «la ejecución se cortó tres veces sin terminar». Cómo lo hizo sale del campo `resultado`, que escribe [Observar](../14-observar).

### 71 y 73. Decírselo al usuario (HTTP → Enviar)

**Filtro: «Era una promesa a un chat».** `comprometido_con` no es `yo`, es decir, era una petición del usuario. De lo que el agente se había propuesto por su cuenta no se avisa.

Mandan a Enviar el texto en neutro, que le pone la voz del agente:

| Módulo | Texto |
|---|---|
| 71 | «Se ha acabado el plazo de este encargo y no lo he cumplido: …», con el motivo si lo hay. |
| 73 | «No he podido cumplir este encargo: … Motivo: …» |

El motivo está escrito en tercera persona, para la memoria. Aquí se pasa a primera: «No sabe» por «No sé», «Le falta» por «Me falta» y «no puede» por «no puedo».

El aviso sale en el momento, sin pasar por el almacén de compromisos.

### 80. Reserva (almacén, *Update a record*)

Pone el estado `en_curso`, aplaza el momento a dentro de 30 minutos y suma 1 a `intentos`. Los demás campos se conservan.

### 1197. Envío a Actuar (HTTP)

Envía a Actuar (`__WEBHOOK_ACTUAR__`) la clave del compromiso, con la conexión de API key y una espera de 120 segundos:

```json
{"clave": "<clave del compromiso>"}
```

No hace falta nada más: quien lo ejecuta lee el compromiso del almacén, que es donde está siempre la versión vigente.

### 1228. Cuándo toca la próxima vez (Gemini 3.8 Flash, salida JSON)

Recibe el encargo, cada cuánto se repite, cuándo tocaba esta vez y la fecha y hora de ahora. Usa el nivel de razonamiento bajo. Devuelve `dia` y `hora`: la primera fecha que corresponde a esa repetición y es posterior a esta vez y a ahora, dentro del horario de trabajo del agente.

### 1230. Comprobar la fecha (código JavaScript)

No se fía de Gemini. Si la fecha no existe o no es posterior a ahora, da error. Si pasa del `fin` del compromiso, no se apunta ninguna vez más, y ahí acaba la repetición.

### 1233. La próxima vez (almacén, *Add a record*)

Da de alta el mismo compromiso con el `momento` nuevo: `pendiente`, con 0 intentos y 0 acciones gastadas, y sin criterios, motivo ni resultado. Conserva el objetivo, el plan, la petición, la fecha de fin y `creado`, que es cuando se pidió.

Que una vez falle no acaba con la repetición: se avisa y se sigue con la siguiente.

## Gestión de errores

Cumplir es un escenario programado: no tiene a quién responder. Por eso, cuando falla un paso, el manejador apunta el error y después continúa con el compromiso siguiente. Lo manda a Memorizar con tipo `error`, y Memorizar lo guarda en la tabla `errores`, fuera de la memoria del agente:

> `Error en Cumplir › <paso> (<servicio>) con el compromiso «<línea>».`

Lleva el chat del compromiso, o GLOBAL si no tiene chat.

| Módulo | Registro | Paso | Después |
|---|---|---|---|
| 20 | 1205, directo en Supabase, sin agente, en GLOBAL | búsqueda de compromisos vencidos (almacén Compromisos) | Commit (920) |
| 70 | 1170, por Memorizar | borrado del compromiso caducado (almacén Compromisos) | Ignore (1206) |
| 71 | 1171, por Memorizar | aviso de caducidad al chat (Enviar) | Ignore (1207) |
| 72 | 1172, por Memorizar | borrado del compromiso fallido (almacén Compromisos) | Ignore (1208) |
| 73 | 1173, por Memorizar | aviso de fallo al chat (Enviar) | Ignore (1209) |
| 80 | 1180, por Memorizar | reserva del compromiso (almacén Compromisos) | Ignore (1210) |
| 1197 | 1198, por Memorizar | envío del compromiso a Actuar (Actuar) | Ignore (1211) |
| 1227 | 1231, por Memorizar | cierre del compromiso cumplido (almacén Compromisos) | Ignore (1234) |
| 1228 | 1232, por Memorizar | cálculo de la próxima vez (Gemini) | Ignore (1236) |
| 1230 | 1238, por Memorizar | comprobación de la próxima fecha (código) | Ignore (1240) |
| 1233 | 1244, por Memorizar | alta de la próxima vez (almacén Compromisos) | Ignore (1245) |

Si falla la búsqueda inicial, todavía no se sabe de qué agente es el error. Por eso ese registro se escribe directamente en Supabase, sin agente. Es el único que entra todavía en `memory_stream`, como una observación de autor `sistema`.

**La constancia en la memoria** (1219, 1220 y 1229) no guarda un error, sino el mismo recuerdo, directamente en Supabase y sin importancia ni vector (1221, 1222 y 1239). Después, las dos primeras siguen con el aviso al usuario (Resume, 1223 y 1224) y la tercera termina con ese compromiso (Ignore, 1242).

Ignore descarta solo el compromiso que ha fallado y sigue con los demás. La búsqueda inicial es la excepción: si falla, no hay compromisos que tratar, y Commit termina la vuelta sin marcarla como fallida.

Lo que ocurre con el compromiso depende del paso que falle:

- **Borrado (70, 72 y 1227).** Sigue en el almacén y vuelve a salir en la vuelta siguiente.
- **Aviso (71 y 73).** El compromiso ya se ha borrado, así que el aviso al chat se pierde. En la memoria queda que no se cumplió.
- **Reserva (80).** No se envía a Actuar y vuelve a salir en la vuelta siguiente.
- **Envío a Actuar (1197).** Ya está reservado: vuelve a salir pasada media hora, con un intento más.
- **La próxima vez (1228, 1230 y 1233).** El compromiso de esta vez ya se ha cerrado y no se apunta otra: la repetición se corta. Solo queda el error en la tabla `errores`.

Si falla también el registro del error, ese segundo fallo tiene su propio Ignore (1212 a 1218, 1225, 1226, 1235, 1237, 1241, 1243 y 1246). Así, no poder apuntar un error no desactiva el escenario. En ese caso el fallo queda solo en el historial de ejecuciones de Make.

## Comprobaciones

Probado el 31 de diciembre de 2026 con compromisos inventados de un agente de prueba:

| Caso | Resultado |
|---|---|
| Un compromiso cumplido | Borrado y guardado en la memoria, con cómo se hizo |
| Un compromiso con tres intentos y su motivo | Borrado, guardado en la memoria y con el aviso mandado a Enviar |
| Un compromiso con el plazo vencido y condición | Borrado y guardado en la memoria |
| La fecha siguiente cae después del fin | No se apunta (solo el módulo 1230) |
| Una fecha pasada | Error, y no se apunta (solo el módulo 1230) |

El chat de la prueba no existía, así que Telegram rechazó el aviso, como era de esperar. Falta ver un aviso que llegue, el cálculo de la fecha con Gemini y una repetición completa.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__ALMACEN_COMPROMISOS__` | El almacén de compromisos (módulos 20, 70, 72, 80, 1227 y 1233). |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key para las llamadas a otros escenarios. |
| `__WEBHOOK_ENVIAR__`, `__WEBHOOK_ACTUAR__`, `__WEBHOOK_MEMORIZAR__` | Las URL de esos escenarios. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 1228). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase, para los registros directos de los módulos 1205, 1221, 1222 y 1239. |

Después de importar hay que programar el escenario: cada 30 minutos, laborables de 8:00 a 22:30 y fines de semana de 8:00 a 20:30. La programación no se guarda en el blueprint.
