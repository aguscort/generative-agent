# 11 · Despertador

**Escenario:** `[Human_proxy]:[03-Planning] (11/20) | Despertador`
**Blueprint:** [`11-despertador.blueprint.json`](11-despertador.blueprint.json)
**Disparador:** programado. Cada día a las 5:00.

> [!NOTE]
> El blueprint publicado es anterior a esta ficha. Cambia el módulo 1120: en la consulta, `tipo` es `eq.observacion`.

## Función

Lanza cada mañana las tareas diarias del agente, sin hacer él ningún trabajo de lógica. Busca en la Caché los chats que tienen resumen, saca de ellos la lista de agentes y hace tres llamadas:

1. **Noticias.** Los días laborables, lanza [Noticias](../12-noticias), que lee la prensa económica y genera compromisos para cada chat.
2. **Reflexión.** Llama a Reflexionar una vez por cada chat que tenga observaciones sin reflejar. Es Reflexionar quien decide, con su umbral, si hay material suficiente para reflexionar.
3. **Olvido.** Llama a Olvidar una vez por agente, para que borre los recuerdos que ya no aportan nada.

## Flujo

```
1 Almacén Caché: chats con resumen
2 Agregador: nombres de los agentes
6 Router
├─ Ruta 1  [Es laborable]
│  117 Make: lanzar Noticias
├─ Ruta 2  [Hay agentes]
│  3 Iterador de agentes sin repetir
│  1120 Supabase: chats con observaciones sin reflejar  [Agente no vacío]
│  9 Iterador de chats sin repetir
│  10 HTTP → Reflexionar  [Chat no vacío]
└─ Ruta 3  [Hay agentes]
   4 Iterador de agentes sin repetir
   12 HTTP → Olvidar  [Agente no vacío]
```

Las rutas se ejecutan en orden: primero las noticias, después la reflexión y por último el olvido.

## Módulos

### 1. Chats con resumen (almacén Caché, *Search records*)

Busca los registros que tienen `resumen`, `agente` y `chat_id`, con un `chat_id` distinto de `GLOBAL`. Toma como mucho 100. La condición de `GLOBAL` deja fuera la ficha del personaje (`perfil|<agente>`), que está en el mismo almacén. Si no hay ninguno, la ejecución termina.

### 2. Lista de agentes (agregador de texto)

Junta el `agente` de cada registro, uno por línea.

### 6. Router

| Ruta | Filtro | Condición |
|---|---|---|
| 1 | Es laborable | El día de la semana en Madrid no es domingo (0) ni sábado (6). |
| 2 | Hay agentes | La lista del módulo 2 no está vacía. |
| 3 | Hay agentes | La lista del módulo 2 no está vacía. |

### 117. Noticias (Make, *Run a scenario*)

Lanza el escenario Noticias sin esperar a que termine. Noticias tiene que estar activo y con la programación *On demand*.

### 3 y 4. Iteradores de agentes

Recorren los agentes de la lista sin repetir: `deduplicate(split(2.text; newline))`.

### 1120. Chats con observaciones sin reflejar (Supabase, *Make an API Call*)

```
GET /rest/v1/memory_stream
    select=chat_id
    agente=eq.<agente>
    tipo=in.(observacion,compromiso)
    reflejada=is.false
    chat_id=neq.GLOBAL
    limit=1000
```

Devuelve en `body` una lista con el chat de cada observación. Los recuerdos de tipo `compromiso` cuentan igual que las observaciones, porque Reflexionar también los lee.

### 9. Iterador de chats

Recorre los chats de esa lista sin repetir: `deduplicate(map(1120.body; "chat_id"))`.

### 10. Reflexión (HTTP → Reflexionar)

**Filtro: «Chat no vacío».**

Llama a Reflexionar con `agente` y `chat_id`, una vez por chat. Espera hasta 300 segundos, porque una reflexión completa hace varias llamadas a Gemini y a Recuperar.

### 12. Olvido (HTTP → Olvidar)

Llama a Olvidar con `agente`. Espera hasta 300 segundos.

## Gestión de errores

El Despertador es un escenario programado y no tiene a quién responder. Cuando falla un paso, el manejador apunta el error y después continúa con lo que queda. Lo manda a Memorizar con tipo `error`, que lo guarda en la tabla `errores`. Los dos que se escriben directamente en Supabase entran todavía en `memory_stream`, como una observación de autor `sistema`:

> `Error en Despertador › <paso> (<servicio>).`

| Módulo | Registro | Paso | Después |
|---|---|---|---|
| 1 | 1118, directo en Supabase, sin agente, en GLOBAL | lectura de los resúmenes de los chats (almacén Caché) | Commit (101) |
| 117 | 1119, directo en Supabase, sin agente, en GLOBAL | lanzamiento de Noticias (Make) | Ignore (1121) |
| 1120 | 1107, por Memorizar, en GLOBAL | búsqueda de observaciones sin reflejar (Supabase) | Ignore (1122) |
| 10 | 1110, por Memorizar, en el chat | reflexión del chat (Reflexionar) | Ignore (1123) |
| 12 | 1112, por Memorizar, en GLOBAL | olvido de recuerdos (Olvidar) | Ignore (1124) |

Ignore descarta solo el agente o el chat que ha fallado y sigue con los demás y con las rutas siguientes: si falla Noticias, se reflexiona y se olvida igual. La búsqueda inicial es la excepción. Si falla, no hay lista que recorrer, y Commit termina la ejecución sin marcarla como fallida.

Si falla también el registro del error, ese segundo fallo tiene su propio Ignore (1125 a 1129). Así, no poder apuntar un error no desactiva el escenario. En ese caso el fallo queda solo en el historial de ejecuciones de Make.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__ALMACEN_CACHE__` | El almacén Caché. |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulos 1118, 1119 y 1120). |
| `__CONEXION_MAKE__` | La conexión con Make que lanza Noticias (módulo 117). |
| `__ID_ESCENARIO_NOTICIAS__` | El escenario Noticias. Se elige en la lista del módulo 117, así que Noticias tiene que estar importado antes. |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key para las llamadas a otros escenarios. |
| `__WEBHOOK_REFLEXIONAR__`, `__WEBHOOK_OLVIDAR__`, `__WEBHOOK_MEMORIZAR__` | Las URL de esos escenarios. |

Después de importar hay que programar el escenario: cada día a las 5:00. La programación no se guarda en el blueprint.
