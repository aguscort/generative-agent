# 15 · Refinar

**Escenario:** `[Human_proxy]:[Ejecución] (15/20) | Refinar`
**Blueprint:** [`15-refinar.blueprint.json`](15-refinar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_REFINAR__`).

## Función

Entra cuando algo ha salido mal y decide si reintentar, pedir otro plan o cerrar. Puede cambiar el plan, nunca el objetivo ni los criterios.

Recibe la clave del compromiso, de Observar: `{"clave": "<clave del compromiso>"}`. No usa Gemini: el plan nuevo lo hace Actuar, con la lista de lo que ya ha fallado.

> [!IMPORTANT]
> Necesita las tablas y funciones de la ejecución, que se crean con el último bloque de SQL de [base-de-datos.md](../../docs/base-de-datos.md#7-implementación).

## Flujo

```
1 Webhook
2 Almacén Compromisos: el compromiso  [Llega un compromiso]
1017 Supabase: el plan  [El compromiso existe]
1016 Código: reintentar, cambiar de plan o cerrar
4 Router
├─ Ruta 1  [Reintentar o cambiar de plan]
│  1018 Supabase: guarda el plan
│  1023 Almacén Compromisos: guarda los criterios
│  1022 HTTP → Actuar
└─ Ruta 2  [Cerrar]
   1019 Supabase: cierra el plan como fallido
   1025 Almacén Compromisos: lo devuelve a Cumplir
```

## Módulos

### 1016. Decisión (código)

Mira estas situaciones por orden y se queda con la primera que se dé:

| Situación | Qué hace |
|---|---|
| Ha vencido el plazo | Cierra |
| No sabe hacerlo, o la skill está averiada | Cierra |
| No se sabe si un mensaje llegó a salir | Cierra, para no enviarlo dos veces |
| Se han gastado las ocho acciones | Cierra |
| El fallo es pasajero y ese paso no se ha reintentado | Repite el paso, una vez |
| Ya se ha escrito al usuario | Cierra, para no escribirle otra vez |
| Gemini ha hecho dos planes no válidos | Cierra |
| Ya van cuatro planes | Cierra |
| Ninguna de las anteriores | Da el plan por `sustituido` y pide otro a Actuar |

### 1019 y 1025. Cierre

Guarda el plan como `fallido`, con su motivo, y devuelve el compromiso a `pendiente` con el momento actual, 3 en `intentos` y la razón en `motivo`. [Cumplir](../10-cumplir) lo borra en la vuelta siguiente, guarda la razón en la memoria y, si era una promesa, se lo dice al usuario.

Refinar no escribe nada en la memoria sobre el fallo: lo hace solo Cumplir, para que no quede dos veces.

## Gestión de errores

Es un escenario de ejecución: no tiene a quién responder. Cuando falla un paso, el manejador lo apunta y termina con Commit, sin marcar la ejecución como fallida:

> `Error en Refinar › <paso> (<servicio>) con el compromiso «<línea>».`

El compromiso no se pierde: sigue reservado, y Cumplir lo vuelve a enviar a la media hora con un intento más.

| Módulo | Manejador | Paso |
|---|---|---|
| 2 | 1015 → 902 | lectura del compromiso (almacén Compromisos) |
| 1017 | 1020 → 1026 | lectura del plan (Supabase) |
| 1016 | 1021 → 1027 | decisión (código) |
| 1018 | 1028 → 1030 | guardado del plan (Supabase) |
| 1023 | 1032 → 1036 | guardado de los criterios (almacén Compromisos) |
| 1022 | 1033 → 1037 | llamada a Actuar (webhook) |
| 1019 | 1029 → 1031 | cierre del plan (Supabase) |
| 1025 | 1034 → 1038 | devolución a Cumplir (almacén Compromisos) |

El 1015 escribe directamente en Supabase, en GLOBAL, porque todavía no se sabe de qué agente es el compromiso. Ese entra todavía en `memory_stream`. Los demás usan Memorizar, con tipo `error`, que los guarda en la tabla `errores`.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_REFINAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_REFINAR__` en Observar. |
| `__ALMACEN_COMPROMISOS__` | El almacén de compromisos. |
| `__CONEXION_SUPABASE__` | La conexión con Supabase. |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key para las llamadas a otros escenarios. |
| `__WEBHOOK_ACTUAR__`, `__WEBHOOK_MEMORIZAR__` | Las URL de esos escenarios. |
