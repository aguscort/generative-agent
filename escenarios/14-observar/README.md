# 14 · Observar

**Escenario:** `[Human_proxy]:[Ejecución] (14/20) | Observar`
**Blueprint:** [`14-observar.blueprint.json`](14-observar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_OBSERVAR__`).

## Función

Comprueba si lo que ha hecho Actuar cumple los criterios del compromiso y decide cómo seguir:

| Situación | Qué hace Observar |
|---|---|
| Se cumplen todos los criterios | Cierra el plan, borra el compromiso y guarda en la memoria lo conseguido |
| Falta alguno y quedan pasos | Llama a Actuar |
| Algo ha fallado, un criterio no se cumple o no quedan pasos | Llama a Refinar |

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
│  1030 Almacén Compromisos: borrado
│  1029 HTTP → Escribir: lo ha cumplido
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

### 1021, 1030 y 1029. Cumplido

Cierra el plan como `cumplido`, borra el compromiso del almacén y guarda en la memoria del chat:

> `<agente> cumplió su compromiso «<contenido>». Pruebas: <pruebas>.`

## Gestión de errores

Es un escenario de ejecución: no tiene a quién responder. Cuando falla un paso, el manejador lo deja escrito en la memoria y termina con Commit, sin marcar la ejecución como fallida:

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
| 1030 | 1046 → 1053 | borrado del compromiso cumplido (almacén Compromisos) |
| 1029 | 1047 → 1054 | recuerdo del compromiso cumplido (Escribir) |
| 1022 | 1037 → 1041 | guardado de los criterios antes de continuar (almacén Compromisos) |
| 1031 | 1048 → 1055 | llamada a Actuar (webhook) |
| 1023 | 1038 → 1042 | guardado de los criterios antes de refinar (almacén Compromisos) |
| 1032 | 1049 → 1056 | llamada a Refinar (webhook) |

Hay dos casos aparte. Si falla el borrado (1030), el compromiso vuelve a salir aunque ya esté cumplido: Actuar no repite nada, pero Cumplir acaba cerrándolo como fallido. Si falla el recuerdo (1029), el compromiso ya se ha borrado, y el aviso del error lleva el texto de lo que se ha conseguido.

El 1017 y el 1047 escriben directamente en Supabase: el primero, porque aún no se sabe de qué agente es el compromiso; el segundo, porque lo que ha fallado es Escribir. Los demás usan Escribir.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_OBSERVAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_OBSERVAR__`. |
| `__ALMACEN_COMPROMISOS__` | El almacén de compromisos. |
| `__CONEXION_SUPABASE__` | La conexión con Supabase. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 1020). |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key para las llamadas a otros escenarios. |
| `__WEBHOOK_OBSERVAR__`, `__WEBHOOK_ACTUAR__`, `__WEBHOOK_REFINAR__`, `__WEBHOOK_ESCRIBIR__` | Las URL de esos escenarios. La primera es la de este mismo: se conoce al crear su webhook. |
