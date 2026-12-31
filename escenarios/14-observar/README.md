# 14 · Observar

**Escenario:** `[Human_proxy]:[Ejecución] (14/20) | Observar`
**Blueprint:** [`14-observar.blueprint.json`](14-observar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_OBSERVAR__`).

> [!WARNING]
> El blueprint publicado es anterior a esta ficha, que describe el escenario como está hoy en Make. El anterior borra el compromiso cumplido y lo guarda él mismo en la memoria, en vez de dejárselo a Cumplir.

## Función

Comprueba si lo que ha hecho Actuar cumple los criterios del compromiso y decide cómo seguir:

| Situación | Qué hace Observar |
|---|---|
| Se cumplen todos los criterios | Cierra el plan y marca el compromiso como `cumplido`, con las pruebas |
| Falta alguno y quedan pasos | Llama a Actuar |
| Algo ha fallado, un criterio no se cumple o no quedan pasos | Llama a Refinar |

No borra el compromiso ni escribe en la memoria que se ha cumplido: eso lo hace [Cumplir](../10-cumplir) en su vuelta siguiente, igual que con los que fallan. Así todos los compromisos se cierran en un solo sitio.

Recibe la clave del compromiso, de Actuar o de sí mismo: `{"clave": "<clave del compromiso>"}`.

> [!IMPORTANT]
> Necesita las tablas y funciones de la ejecución, que se crean con el último bloque de SQL de [base-de-datos.md](../../docs/base-de-datos.md#7-implementación).

## Flujo

```
1 Webhook
2 Almacén Compromisos: el compromiso  [Llega un compromiso]
1019 Supabase: el plan  [El compromiso existe]
1018 Código: comprueba y decide
8 Router
├─ Ruta 1  [Hay criterios que juzgar]
│  1020 Gemini: juzga los criterios propios
│  1028 Código: exige la prueba
│  1027 Almacén Compromisos: guarda los criterios
│  1026 HTTP → Observar
├─ Ruta 2  [Cumplido]
│  1021 Supabase: cierra el plan
│  1057 Almacén Compromisos: lo marca como cumplido
├─ Ruta 3  [Continuar]
│  1022 Almacén Compromisos: guarda los criterios
│  1031 HTTP → Actuar
└─ Ruta 4  [Refinar]
   1023 Almacén Compromisos: guarda los criterios
   1032 HTTP → Refinar
```

## Módulos

### 1018. Comprobar y decidir (código)

Da valor a los criterios fijos con los datos que han devuelto las skills, sin preguntar a Gemini. Por ejemplo, el mensaje se da por enviado si hay `mensaje_id` y el chat es el del compromiso.

Si queda algún criterio propio que se pueda juzgar con los resultados que hay, sale por la ruta 1. Si no, decide entre las otras tres.

### 1020 y 1028. Los criterios propios (Gemini y código)

Gemini recibe lo que se pidió, los criterios y los resultados, y para cada criterio dice si se cumple y copia la frase o el valor que lo demuestra. El código comprueba que esa cita está, letra por letra, en los resultados. Si no está, el criterio no se cumple, aunque Gemini diga que sí.

Después el escenario se llama a sí mismo (1026) para decidir con los criterios ya juzgados.

### 1021 y 1057. Cumplido

Cierra el plan como `cumplido` y pone en el compromiso tres campos:

| Campo | Valor |
|---|---|
| `estado` | `cumplido` |
| `momento` | Ahora, para que Cumplir lo recoja en la vuelta siguiente |
| `resultado` | Qué se hizo en cada paso, con su prueba, y lo que se ha averiguado |

El `resultado` lo escribe el módulo 1018 con los pasos hechos del plan:

> `1) enviar, con el mensaje «…» (prueba: Telegram, mensaje 1234, 30/12/2026 10:00).`

Si algún paso ha averiguado algo, se añade «Lo que averiguó: …», con su fuente. Es lo que Cumplir guarda después en la memoria como «Cómo lo hizo».

## Gestión de errores

Es un escenario de ejecución: no tiene a quién responder. Cuando falla un paso, el manejador lo apunta y termina con Commit, sin marcar la ejecución como fallida:

> `Error en Observar › <paso> (<servicio>) con el compromiso «<línea>».`

El compromiso no se pierde: sigue reservado, y Cumplir lo vuelve a enviar a la media hora con un intento más.

| Módulo | Manejador | Paso |
|---|---|---|
| 2 | 1017 → 902 | lectura del compromiso (almacén Compromisos) |
| 1019 | 1024 → 1033 | lectura del plan (Supabase) |
| 1018 | 1025 → 1034 | comprobación de los criterios (código) |
| 1020 | 1035 → 1039 | juicio de los criterios (Gemini) |
| 1028 | 1043 → 1050 | exigencia de la prueba (código) |
| 1027 | 1044 → 1051 | guardado del juicio (almacén Compromisos) |
| 1026 | 1045 → 1052 | llamada para decidir tras el juicio (webhook) |
| 1021 | 1036 → 1040 | cierre del plan (Supabase) |
| 1057 | 1058 → 1059 | marca del compromiso cumplido (almacén Compromisos) |
| 1022 | 1037 → 1041 | guardado de los criterios antes de continuar (almacén Compromisos) |
| 1031 | 1048 → 1055 | llamada a Actuar (webhook) |
| 1023 | 1038 → 1042 | guardado de los criterios antes de refinar (almacén Compromisos) |
| 1032 | 1049 → 1056 | llamada a Refinar (webhook) |

Hay un caso aparte. Si falla la marca (1057), el plan ya está cerrado pero el compromiso sigue `en_curso` y vuelve a salir: Actuar no repite nada, y Cumplir acaba cerrándolo como fallido aunque se haya cumplido.

El 1017 escribe directamente en Supabase, porque aún no se sabe de qué agente es el compromiso. Ese entra todavía en `memory_stream`. Los demás usan Memorizar, con tipo `error`, que los guarda en la tabla `errores`.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_OBSERVAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_OBSERVAR__`. |
| `__ALMACEN_COMPROMISOS__` | El almacén de compromisos. |
| `__CONEXION_SUPABASE__` | La conexión con Supabase. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 1020). |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key para las llamadas a otros escenarios. |
| `__WEBHOOK_OBSERVAR__`, `__WEBHOOK_ACTUAR__`, `__WEBHOOK_REFINAR__`, `__WEBHOOK_MEMORIZAR__` | Las URL de esos escenarios. La primera es la de este mismo: se conoce al crear su webhook. |
