# 05 · Recuperar

**Escenario:** `[Human_proxy]:[02-Memoria] (05/20) | Recuperar`
**Blueprint:** [`05-recuperar.blueprint.json`](05-recuperar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_RECUPERAR__`).
**Lo llaman:** el Loop y Reflexionar.

> [!NOTE]
> Esta versión es del 31 de diciembre de 2026 y todavía no se ha ejecutado en Make. El código del módulo 5 se probó aparte con seis casos inventados.

## Función

Implementa la recuperación de memoria de Park et al. (2023, §4.1). Dada una o varias consultas, puntúa los recuerdos del agente y devuelve los mejores. La puntuación de cada recuerdo suma tres componentes, cada uno normalizado entre 0 y 1:

| Componente | Cálculo |
|---|---|
| Recencia | 0,995 elevado a las horas que han pasado desde su último acceso. Un recuerdo recién creado cuenta desde su creación. |
| Importancia | La nota de 1 a 10 que puso Memorizar. |
| Relevancia | La similitud del coseno entre el vector del recuerdo y el de la consulta. |

Los tres pesan lo mismo, así que la puntuación va de 0 a 3. Los recuerdos devueltos se marcan con la hora actual como último acceso, como en Park: recuperar un recuerdo lo refresca. Quien llama puede pedir que no se marquen.

Además, hace dos cosas:

- **Mantiene la ventana del chat,** con los últimos mensajes de la conversación.
- **Consulta el perfil.** Le manda a [Resumen](../07-resumen) lo que ha encontrado y recibe la descripción original del agente y lo que ha aprendido sobre cómo tratar a su interlocutor.

Así, quien llama recibe de una vez los recuerdos, la conversación y el perfil.

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |
| `chat_id` | Chat. Se buscan los recuerdos de este chat y los de `GLOBAL`. |
| `consulta` | Una frase de consulta. |
| `consultas` | Lista de frases. Si llega, sustituye a `consulta`. |
| `k` | Recuerdos que se devuelven por consulta. Por defecto, 10. |
| `n` | Mensajes anteriores que se devuelven. Por defecto, 0. Si es mayor que 0, la consulta se apunta en la ventana. |
| `usuario` | Nombre del usuario, para apuntar el mensaje en la ventana. |
| `marcar` | `no` para no anotar el último acceso de los recuerdos devueltos. Con cualquier otro valor, o sin él, se anota. |

Los usos actuales son estos:

| Llamante | Consulta | `k` | `n` | Marca el acceso |
|---|---|---|---|---|
| Loop | El mensaje del usuario | 5 | 12 | sí |
| Reflexionar | Las preguntas de la reflexión (`consultas`) | 10 | 0 | sí |

Hoy nadie pide que no se marque el acceso.

## Respuesta

200, en JSON:

```json
{
  "agente": "Borja",
  "chat_id": "…",
  "descripcion": "…",
  "cache": "…",
  "recuerdos": "1. …\n2. …",
  "memorias": [{"id": "rec…", "memoria": "…", "tipo": "…", "creado": "…",
                "score": 2.41, "recencia": 0.98, "importancia": 0.67, "relevancia": 0.76}],
  "texto": "1. …\n2. …",
  "texto_ids": "(rec…) …\n(rec…) …",
  "mensajes": "…\n…",
  "ventana": "[\"…\", \"…\"]",
  "total_evaluadas": 277,
  "resultados": [{"memorias": […], "texto": "…", "texto_ids": "…"}]
}
```

`descripcion` y `cache` son los que devuelve Resumen: el texto original del personaje y lo que ha aprendido sobre su interlocutor. `recuerdos` lleva los recuerdos de todas las consultas como texto. `memorias`, `texto` y `texto_ids` corresponden a la primera consulta. `resultados` lleva un bloque por consulta, en el mismo orden en que llegaron. `mensajes` lleva los mensajes anteriores del chat, uno por línea, y `ventana`, la ventana con el mensaje actual ya añadido, como texto JSON. `total_evaluadas` es el número de recuerdos distintos que se han puntuado.

En caso de fallo responde 500 con `{"error": "Recuperar › <paso> (<servicio>)"}`.

## Flujo

```
1 Webhook
9 Iterador de consultas
2 Gemini: embedding de cada consulta
10 Agregador de vectores
917 Supabase: función recuperar
12 Almacén Caché: ventana del chat
5 Código: mensajes anteriores y respuesta
14 Almacén Caché: guarda la ventana
918 HTTP → Resumen: perfil del agente
6 Respuesta 200
```

## Módulos

### 1. Webhook

Recibe la consulta.

### 9 → 2 → 10. Vectores de las consultas

El iterador 9 entrega cada consulta (`consultas`, o una lista con `consulta`). El módulo 2 calcula su vector con Gemini Embedding 2, de 768 dimensiones, el mismo modelo que usa Memorizar. El agregador 10 junta los vectores en el orden de las consultas, separados por comas:

```
[{{join(2.embedding.values; ",")}}]
```

### 917. Búsqueda (Supabase, *Make an API Call*)

Llama a la función `recuperar` de la base de datos:

```
POST /rest/v1/rpc/recuperar
{"p_agente": "<agente>", "p_chat_id": "<chat>", "p_consultas": [<vectores>], "p_k": <k, o 10>, "p_marcar": <false si marcar es «no»; true si no>}
```

La función hace todo el trabajo en una sola llamada:

1. **Reúne los candidatos.** Son los 300 recuerdos más recientes del agente en el chat y en GLOBAL y, además, hasta 1.000 que sean reflexiones o tengan importancia 6 o más. Así, una conclusión o un hecho importante antiguo puede salir aunque no esté entre los 300 más recientes. Un recuerdo que esté en los dos grupos cuenta una sola vez.
2. **Puntúa.** Calcula los tres componentes, normaliza cada uno con min-max entre todos los candidatos y los suma. La recencia y la importancia son comunes a todas las consultas; la relevancia depende de cada una. Si todos los valores de un componente son iguales, ese componente vale 0 para todos.
3. **Ordena y corta.** Por cada consulta devuelve los `k` recuerdos con mejor puntuación, con su desglose.
4. **Marca el último acceso** de todos los recuerdos devueltos, salvo que se haya pedido lo contrario.

Su diseño y su SQL están en [base-de-datos.md](../../docs/base-de-datos.md#41-recuperar).

### 12. Ventana del chat (almacén Caché)

Lee el registro `ventana|<agente>|<chat>`, cuyo campo `ventana` guarda como texto JSON los últimos mensajes del chat.

### 5. Mensajes anteriores y respuesta (código JavaScript)

Recibe el resultado de la búsqueda, `n`, la ventana y los datos para apuntar el mensaje. Hace tres cosas:

- **Prepara la ventana.** Si `n` > 0, saca los `n` últimos mensajes de la ventana, hasta 12, sin el actual. Después prepara la ventana nueva añadiendo al final `<usuario> le dijo a <agente>: «<consulta>»` y conservando los 12 últimos. Lo que dice el agente lo añade después [Enviar](../17-enviar).
- **Separa lo que necesita Resumen:** los recuerdos de todas las consultas (`recuerdos`) y la conversación con el mensaje actual (`conversacion`), los dos como texto.
- **Monta la respuesta,** que es el resultado de la búsqueda con los recuerdos en `recuerdos` y los mensajes anteriores en `mensajes`.

Si lo que llega de Supabase no es el resultado de una búsqueda, da error.

### 14. Guardado de la ventana (almacén Caché)

Sobrescribe el registro `ventana|<agente>|<chat>` con la ventana nueva. Si `n` es 0, la ventana nueva es igual que la que había y no cambia nada.

### 918. Perfil del agente (HTTP → Resumen)

| Campo | Contenido |
|---|---|
| `agente`, `chat_id` | Los de la llamada. |
| `modo` | `ON`, siempre. |
| `recuerdos` | Los recuerdos encontrados y, debajo, la conversación reciente, de lo más antiguo a lo más nuevo. |

La conversación va incluida porque los recuerdos se eligen por el mensaje del usuario y pueden no decir nada de cómo tratarlo. Lo que ha pasado entre los dos se ve mejor en lo que se han dicho.

Casi siempre Resumen devuelve lo que tiene guardado. Solo llama a Gemini, y tarda más, cuando no hay nada aprendido o lleva 7 días o más sin actualizarse. Espera 120 segundos como máximo.

### 6. Respuesta

Añade `agente`, `chat_id`, `descripcion` y `cache` a la respuesta que ha montado el módulo 5.

## Gestión de errores

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 2 | 901 → 902 | `Recuperar › embedding de la consulta (Gemini)` |
| 917 | 903 → 904 | `Recuperar › búsqueda en la memoria (Supabase)` |
| 12 | 911 → 912 | `Recuperar › lectura de la ventana (almacén Caché)` |
| 5 | 905 → 906 | `Recuperar › mensajes anteriores y respuesta (código)` |
| 14 | 913 → 914 | `Recuperar › guardado de la ventana (almacén Caché)` |
| 918 | 919 → 920 | `Recuperar › consulta del perfil (Resumen)` |
| 6 | 909 | Solo Commit, porque la que falla es la propia respuesta. |

En todos los casos, el manejador responde 500 con ese cuerpo y hace Commit.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_RECUPERAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_RECUPERAR__` en el Loop y Reflexionar. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 2). |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulo 917). La función `recuperar` tiene que estar creada en la base de datos. |
| `__CONEXION_API_KEY_MAKE__`, `__WEBHOOK_RESUMEN__` | La conexión de API key y la URL de Resumen (módulo 918). |
| `__ALMACEN_CACHE__` | El almacén Caché, con clave de texto y los campos `agente`, `chat_id` y `ventana` (módulos 12 y 14). |

Después de importar hay que fijar la programación en *Immediately*.
