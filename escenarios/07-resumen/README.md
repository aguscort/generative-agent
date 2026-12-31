# 07 · Resumen del agente

**Escenario:** `[Human_proxy]:[02-Memoria] (07/20) | Resumen del agente`
**Blueprint:** [`07-resumen.blueprint.json`](07-resumen.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_RESUMEN__`).
**Lo llaman:** Recuperar (módulo 918), que le manda recuerdos, y el Loop (módulo 61), que no.

> [!NOTE]
> Esta versión es del 31 de diciembre de 2026 y todavía no se ha ejecutado. Quedan por adaptar los escenarios que usaban la anterior; están en [Pendiente](#pendiente).

## Función

Mantiene al día cómo debe tratar el agente a su interlocutor, sin que se aparte de su personaje. Para eso maneja dos textos separados, guardados en el mismo registro del almacén Caché, uno por agente y chat:

| Campo | Qué es |
|---|---|
| `descripcion` | El texto original del personaje. No cambia nunca: Resumen lo lee y lo devuelve tal cual. |
| `cache` | Lo que el agente ha aprendido sobre cómo tratar a su interlocutor en este chat. Cinco aprendizajes como máximo. |

Van separados para evitar la deriva del personaje. Gemini solo reescribe `cache`, y no recibe `descripcion`, así que no puede deformarla. Además, en cada actualización hace un solo cambio, de modo que un mal día no le da la vuelta a lo aprendido.

Resumen no busca en la memoria. Los recuerdos se los manda [Recuperar](../05-recuperar), que es quien los ha encontrado.

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `chat_id` | Chat. |
| `modo` | `ON` permite renovar `cache` cuando tiene 7 días o más. Cualquier otro valor, o ninguno, cuenta como `OFF`. |
| `recuerdos` | Texto con los recuerdos y la conversación reciente. Si no llega, Resumen solo lee. |

## Cuándo lee y cuándo escribe

| `recuerdos` | `cache` guardada | `modo` | Qué hace |
|---|---|---|---|
| No llegan | Cualquiera | Cualquiera | Lee |
| Llegan | Vacía | Cualquiera | Escribe |
| Llegan | De hace menos de 7 días | Cualquiera | Lee |
| Llegan | De hace 7 días o más | `OFF` | Lee |
| Llegan | De hace 7 días o más | `ON` | Escribe |

Leer es devolver lo guardado. Escribir es pedirle a Gemini que actualice `cache`, guardarla y devolverla.

## Respuesta

200, en JSON, con los mismos cuatro campos en los dos casos:

```json
{
  "agente": "Borja",
  "chat_id": "…",
  "descripcion": "Borja es un ejecutivo de una firma de hedge funds…",
  "cache": "Cuando pide detalles, dárselos a la primera."
}
```

Si todavía no hay nada aprendido, `cache` llega vacía. En caso de fallo responde 500 con `{"error": "Resumen › <paso> (<servicio>)"}`.

## Flujo

```
1 Webhook
4 Almacén Caché: descripción original y lo aprendido
5 Router
├─ Ruta 1: 6 Respuesta con lo guardado  [Leer: no llegan recuerdos, o lo guardado sirve]
└─ Ruta 2  [Escribir: llegan recuerdos y no hay nada guardado, o bien ON con 7 días o más]
   11 Gemini: actualiza lo aprendido
   18 Almacén Caché: guarda lo aprendido
   19 Respuesta con lo actualizado
```

## Módulos

### 1. Webhook

Recibe el agente, el chat, el modo y los recuerdos.

### 4. Lo guardado (almacén Caché, *Get a record*)

Lee el registro con clave `<agente>|<chat_id>`, del que salen `descripcion`, `cache` y la fecha de la última actualización, `actualizado`. Si el registro no existe no da error: los campos llegan vacíos.

### 5. Router

| Ruta | Filtro | Se cumple si |
|---|---|---|
| 1 | Leer: no llegan recuerdos, o lo guardado sirve | `recuerdos` está vacío; o hay `cache` y el modo no es `ON`; o hay `cache` y `actualizado` es de hace menos de 7 días. |
| 2 | Escribir: llegan recuerdos y no hay nada guardado, o bien ON con 7 días o más | Llegan `recuerdos` y `cache` está vacía; o llegan `recuerdos`, hay `cache`, el modo es `ON` y `actualizado` es de hace 7 días o más. |

Los dos filtros son contrarios, así que solo se recorre una ruta.

### 6. Respuesta con lo guardado

Devuelve `agente` y `chat_id`, que llegaron en la llamada, y `descripcion` y `cache`, del registro.

### 11. Actualización de lo aprendido (Gemini 3.8 Flash, salida JSON)

Parte de lo que ya hay en `cache` y lo modifica con los recuerdos:

```
Lo que {{agente}} ya ha aprendido sobre cómo tratar a su interlocutor:
{{cache, o "nada todavía"}}

Recuerdos:
{{recuerdos}}

Extrae de estos recuerdos el aprendizaje que más ayude a {{agente}} a mejorar el trato, la relación o la conversación con su interlocutor, sin cambiar su carácter. Con él, haz un solo cambio en lo que ya ha aprendido: añade uno, corrige uno o sustituye uno. Copia los demás palabra por palabra. Cinco como máximo. Si los recuerdos no enseñan nada nuevo, copia todo como está.
```

El módulo tiene fijado un esquema de respuesta JSON con un solo campo, `cache`, de texto y obligatorio.

### 18. Guardado (almacén Caché, *Add/replace a record*)

Escribe el registro `<agente>|<chat_id>` con el texto nuevo en `cache` y la fecha actual en `actualizado`. Los campos `descripcion` y `resumen` se guardan como estaban, porque este módulo sustituye el registro entero.

### 19. Respuesta con lo actualizado

Los mismos cuatro campos que el módulo 6, con la `cache` recién escrita. Responde después de guardar, así que lo que devuelve ya está en el almacén.

## Gestión de errores

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 4 | 101 → 102 | `Resumen › lectura del resumen guardado (almacén Caché)` |
| 11 | 105 → 106 | `Resumen › redacción del resumen (Gemini)` |
| 18 | 128 → 129 | `Resumen › guardado del texto (almacén Caché)` |
| 6, 19 | 123, 124 | Solo Commit, porque la que falla es la propia respuesta. |

En todos los casos con cuerpo, el manejador responde 500 y hace Commit, que termina la ejecución sin marcarla como fallida.

## Pendiente

- **Loop.** El módulo 61 llama a Resumen sin recuerdos y usa el campo `resumen` de la respuesta, que ya no existe. Hasta que se cambie, Clasificar trabaja sin esa información.
- **Despertador, Noticias y Actuar.** Leen el campo `resumen` del registro del chat. El campo se conserva con su último contenido, pero ya no se actualiza. En un chat nuevo no existe, y Despertador y Noticias no lo encontrarían.
- **Chats nuevos.** Nadie copia todavía `descripcion` en el registro de un chat que empieza. Hay que ponerla a mano.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_RESUMEN__` | Un webhook nuevo. Su URL es `__WEBHOOK_RESUMEN__` en Recuperar y en el Loop. |
| `__ALMACEN_CACHE__` | El almacén Caché (módulos 4 y 18), con los campos de la tabla de abajo. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 11). |

Después de importar hay que fijar la programación en *Immediately*.

## Almacén Caché

Este almacén lo comparten varios escenarios. Cada uno usa su propio prefijo de clave:

| Clave | Contenido | Escribe | Lee |
|---|---|---|---|
| `perfil\|<agente>` | Texto original del personaje (`resumen`) | — (se crea a mano) | Loop, Enviar |
| `<agente>\|<chat_id>` | El texto original (`descripcion`), lo aprendido (`cache`), su fecha (`actualizado`) y el resumen anterior (`resumen`) | Resumen. `descripcion` se pone a mano | Resumen. El campo `resumen`, también Despertador, Noticias y Actuar |
| `ventana\|<agente>\|<chat_id>` | Los 12 últimos mensajes del chat, del usuario y del agente (`ventana`) | Recuperar, Enviar | Recuperar, Enviar |

El texto original está en dos sitios: en `perfil|<agente>` y en `descripcion`. Si se cambia, hay que cambiarlo en los dos.
