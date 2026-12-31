# 06 · Consolidar/Olvidar

**Escenario:** `[Human_proxy]:[02-Memoria] (06/20) | Consolidar/Olvidar`
**Blueprint:** [`06-olvidar.blueprint.json`](06-olvidar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_OLVIDAR__`).
**Lo llama:** el Despertador, cada día después de la reflexión.

## Función

Borra de la memoria los recuerdos que ya no aportan nada. Un recuerdo se olvida si cumple todas estas condiciones:

- es una observación, es decir, su `tipo` es `observacion`;
- ya se ha reflejado, es decir, su contenido ya ha pasado por una reflexión;
- tiene importancia, y es menor que 4;
- ninguna reflexión lo cita como evidencia;
- se creó hace más de 15 días.

Así la memoria no crece sin límite, y no se pierde nada que sostenga una conclusión ni nada importante. Si borra alguno, deja constancia en la memoria de cuántos han sido.

## Entrada

| Campo | Contenido |
|---|---|
| `agente` | Nombre del agente. |

## Respuesta

| Caso | Código | Cuerpo |
|---|---|---|
| Correcto | 200 | `{"estado": "olvido completado", "agente": "<agente>", "borrados": <n>}` |
| Fallo | 500 | `{"error": "Olvidar › <paso> (Supabase)"}` |

## Flujo

```
1 Webhook
1007 Supabase: función olvidar  [Llega el agente]
6 Respuesta 200
```

## Módulos

### 1. Webhook

Recibe el agente.

### 1007. Olvido (Supabase, *Make an API Call*)

**Filtro de entrada: «Llega el agente».** El campo `agente` tiene que venir con valor.

Llama a la función `olvidar` de la base de datos:

```
POST /rest/v1/rpc/olvidar
{"p_agente": "<agente>"}
```

La función borra los recuerdos que cumplen las condiciones de arriba, 1.000 como mucho por llamada. El borrado es definitivo. Un recuerdo sin importancia no se borra nunca: no tener importancia no es lo mismo que tener poca. Tampoco se borran las reflexiones ni los recuerdos de tipo `compromiso`, para que el agente pueda decir siempre qué se le ha pedido y qué hizo.

Si ha borrado alguno, crea además una observación en GLOBAL, con autor `sistema`:

> `Olvido diario de <agente>: <n> recuerdos de poca importancia borrados (observaciones ya reflejadas, sin citar en ninguna reflexión y de hace más de 15 días).`

Esa nota no pasa por Escribir, y por eso no lleva importancia. Como no la tiene, el propio Olvidar nunca la borra. Si no hay nada que borrar, no escribe nada.

El borrado y la nota van en la misma transacción: o se hacen los dos, o ninguno. El diseño de la función y su SQL están en [base-de-datos.md](../../docs/base-de-datos.md#43-olvidar).

### 6. Respuesta

Responde 200 con el número de recuerdos borrados, que es 0 si no había ninguno.

## Gestión de errores

| Módulo | Manejador | Cuerpo |
|---|---|---|
| 1007 | 905 → 1005 | `Olvidar › borrado de los recuerdos y registro del olvido (Supabase)` |
| 6 | 1006 | Solo Commit. |

Si falla el módulo 1007, el manejador responde 500 con ese cuerpo y hace Commit. Si lo que falla es la función, no se borra nada, y los recuerdos se intentan borrar al día siguiente.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_OLVIDAR__` | Un webhook nuevo. Su URL es la que usa el Despertador. |
| `__CONEXION_SUPABASE__` | La conexión con Supabase (módulo 1007). La función `olvidar` tiene que estar creada en la base de datos. |

Después de importar hay que fijar la programación en *Immediately*.
