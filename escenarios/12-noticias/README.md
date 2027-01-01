# 12 · Noticias

**Escenario:** `[Human_proxy]:[Skills] (12/20) | Noticias`
**Blueprint:** [`12-noticias.blueprint.json`](12-noticias.blueprint.json)
**Disparador:** a petición (*On demand*).
**Lo lanza:** el [Despertador](../11-despertador), los días laborables a las 5:00.

## Función

Lee los titulares de la prensa económica y genera compromisos a partir de ellos. Es lo único que hace: no escribe al usuario, no estudia nada y no guarda las noticias en la memoria.

Un compromiso que nace de una noticia puede ser de tres clases:

| Clase | Acciones | Ejemplo |
|---|---|---|
| Escribir al interlocutor | `informar`, `preguntar` | Informar de que una empresa de su cartera vuelve a repartir dividendos. |
| Adquirir conocimiento | `investigar`, `estudiar` | Investigar los riesgos de los que habla un titular y que pueden afectar a sus fondos. |
| Actuar más adelante | Cualquiera de las anteriores, o `cotizar`, otro día o cuando se cumpla una condición | Estudiar los resultados de una empresa el día en que se publiquen. |

Noticias propone el compromiso y se lo envía a [Comprometer](../08-comprometer), que aplica sus reglas y decide si lo acepta. De cumplirlo se encargan después Cumplir y Actuar.

Trabaja por separado para cada chat. De la misma prensa pueden salir compromisos distintos para cada interlocutor, y para alguno puede no salir ninguno. Si una noticia no da lugar a un compromiso, no queda constancia de ella.

## Flujo

```
1 RSS: titulares de Google News
2 Agregador: lista de titulares
12 Almacén Caché: chats con resumen
7 Almacén Cartera: cartera del chat  [Chat válido]
8 Gemini: elección de los compromisos
9 JSON: lectura de los compromisos
10 Iterador de compromisos
11 HTTP → Comprometer  [Compromiso con acción y contenido]
```

## Módulos

### 1. Titulares (RSS, *Watch RSS feed items*)

Lee una búsqueda de Google News: noticias del último día sobre el Ibex, el BCE, la bolsa española o los mercados, publicadas en Expansión, Cinco Días o El Economista.

- Recuerda cuál fue la última noticia que leyó, así que no repite ninguna.
- Trae como mucho 20 por ejecución, de la más antigua a la más reciente. Si ese día hay más, las últimas quedan para la ejecución siguiente, y solo si siguen en la búsqueda, que abarca un día.
- De cada noticia solo se usa el titular, que incluye el nombre del periódico. No se lee el artículo.

### 2. Lista de titulares (agregador de texto)

Junta los titulares, uno por línea. Desde aquí, la prensa se lee una vez y sirve para todos los chats.

### 12. Chats con resumen (almacén Caché, *Search records*)

Busca los registros que tienen `resumen` y `chat_id`, con un `chat_id` distinto de `GLOBAL`. Toma como mucho 100. Los módulos siguientes se ejecutan una vez por chat.

### 7. Cartera del chat (almacén Cartera, *Get a record*)

Lee el registro con clave `<agente>|<chat_id>`. Si no existe o no tiene cartera, sigue igualmente: el prompt lo indica con «NO HAY CARTERA REGISTRADA» y la elección se basa solo en lo que el agente sabe de su interlocutor.

Ninguno de los escenarios publicados rellena este almacén.

### 8. Elección de los compromisos (Gemini 3.8 Flash, salida JSON)

La instrucción de sistema es el resumen del agente en ese chat, que viene del módulo 12: quién es y qué sabe de su interlocutor.

Prompt:

```
Titulares de prensa económica publicados en las últimas horas:
{{titulares del módulo 2}}

Cartera e intereses de su interlocutor: {{cartera, o "NO HAY CARTERA REGISTRADA"}}

Elige como máximo 3 titulares, los que más interesen a su interlocutor según su cartera y los intereses que muestra en la conversación. De cada uno, escribe un compromiso: la acción concreta, de un solo paso, que {{agente}} se compromete a hacer por esa noticia. Elige la clase de compromiso que pida la noticia:
- Escribir a su interlocutor: informar (contarle algo) o preguntar (hacerle una pregunta).
- Adquirir conocimiento: investigar (buscar la información que el titular no da) o estudiar (analizar un evento o un dato económico cuando se publique).
- Actuar más adelante: cualquiera de las anteriores, o cotizar (consultar precios de valores para sí mismo), otro día o cuando se cumpla una condición.
Si ningún titular le interesa, devuelve la lista vacía.

Campos de cada compromiso:
accion: informar, preguntar, investigar, estudiar o cotizar.
dia: AAAA-MM-DD en hora de Madrid; vacío si es para hoy.
hora: HH:mm en hora de Madrid; vacío si no importa la hora.
condicion: condición de la que depende; vacío si no hay.
simbolos: tickers de Yahoo Finance separados por comas; vacío si no hay.
contenido: una frase en infinitivo que describe lo que hará, sin redactar el mensaje, y termina con el titular entre comillas latinas, copiado tal como aparece, con su fuente.

Ahora es {{fecha y hora}}, hora de Madrid.
```

Esquema de respuesta: `{"compromisos": [{"accion", "dia", "hora", "condicion", "simbolos", "contenido"}]}`. El esquema solo admite esas cinco acciones.

### 9 y 10. Lectura e iterador

El módulo 9 convierte la respuesta en datos y el 10 recorre los compromisos de uno en uno. Si la lista está vacía, el trabajo con ese chat termina aquí.

### 11. Alta del compromiso (HTTP → Comprometer)

**Filtro: «Compromiso con acción y contenido».** Tienen que estar los dos.

Envía el compromiso como una decisión propia del agente:

| Campo | Valor |
|---|---|
| `acto` | `DECISION` |
| `agente`, `chat_id` | Los del chat (módulo 12). |
| `accion`, `dia`, `hora`, `condicion`, `simbolos`, `contenido` | Los que propone Gemini. |
| `fin` | Vacío. |
| `origen` | `noticias` |
| `nivel` | 0, porque no nace de otro compromiso. |

Desde el 1 de enero de 2027, Comprometer solo lee `acto`, `agente`, `chat_id`, `contenido` y `origen`. Lo demás se pierde, también el día y la hora, si no está dicho en `contenido`. Noticias está por adaptar. Comprometer puede rechazar el compromiso, por ejemplo porque ya estaba apuntado o porque el agente tiene 10 pendientes en ese chat. Hoy lo normal es que lo rechace porque al agente le falta alguna herramienta, como buscar. En los dos casos la decisión queda en la memoria, y al usuario no se le dice nada. Noticias no usa la respuesta.

## Gestión de errores

Noticias no tiene a quién responder. Cuando falla un paso, el manejador apunta el error y después continúa con lo que queda. Lo manda a Memorizar con tipo `error`, que lo guarda en la tabla `errores`. Los dos que se escriben directamente en Supabase entran todavía en `memory_stream`, como una observación de autor `sistema`:

> `Error en Noticias › <paso> (<servicio>).`

| Módulo | Registro | Paso | Después |
|---|---|---|---|
| 12 | 1113, directo en Supabase, sin agente, en GLOBAL | lectura de los resúmenes de los chats (almacén Caché) | Commit (912) |
| 7 | 1107, por Memorizar, en el chat | lectura de la cartera del chat (almacén de carteras) | Ignore (1115) |
| 8 | 1108, por Memorizar, en el chat | elección de los compromisos (Gemini) | Ignore (1116) |
| 9 | 1109, por Memorizar, en el chat | lectura de los compromisos elegidos (JSON) | Ignore (1117) |
| 11 | 1114, directo en Supabase, en el chat | alta del compromiso (Comprometer), con el contenido del compromiso | Ignore (1118) |

Ignore descarta solo el chat o el compromiso que ha fallado y sigue con los demás. La búsqueda inicial de chats es la excepción. Si falla, no hay lista que recorrer, y Commit termina la ejecución sin marcarla como fallida.

Si falla también el registro del error, ese segundo fallo tiene su propio Ignore (1119 a 1123).

La lectura del RSS (módulo 1) no tiene manejador. Si falla, la ejecución queda como fallida en el historial de Make y ese día no hay compromisos de la prensa.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__ALMACEN_CACHE__` | El almacén Caché (módulo 12). |
| `__ALMACEN_CARTERA__` | El almacén Cartera (módulo 7), con los campos de texto `agente`, `chat_id` y `cartera`. Puede estar vacío. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 8). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulos 1113 y 1114). |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key para las llamadas a otros escenarios. |
| `__WEBHOOK_COMPROMETER__`, `__WEBHOOK_MEMORIZAR__` | Las URL de esos escenarios. |

Después de importar hay que dejar la programación en *On demand* y activar el escenario, para que el Despertador pueda lanzarlo. Make preguntará desde qué noticia empieza a leer: basta con las nuevas.
