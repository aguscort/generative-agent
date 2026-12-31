# 13 · Actuar

**Escenario:** `[Human_proxy]:[Ejecución] (13/20) | Actuar`
**Blueprint:** [`13-actuar.blueprint.json`](13-actuar.blueprint.json)
**Disparador:** instantáneo, por webhook (`__HOOK_ACTUAR__`).

> [!WARNING]
> El blueprint publicado es anterior a esta ficha. Cambian los módulos 1142 y 1151: leen el encargo del campo `contenido`, que ya no existe, en vez de sacarlo de la `linea`.

## Función

Hace lo que el agente ha prometido. En cada vuelta hace una sola cosa: mirar la condición, hacer un plan o dar un paso. Después llama a Observar, que comprueba el resultado, o se llama a sí mismo para seguir.

Recibe la clave del compromiso, de Cumplir, de Observar, de Refinar o de sí mismo:

```json
{"clave": "<clave del compromiso>"}
```

El objetivo, los criterios, los límites y las skills se explican en la [sección 4 de ARQUITECTURA.md](../../docs/ARQUITECTURA.md#41-las-cinco-piezas).

> [!IMPORTANT]
> Necesita las tablas `skills`, `planes` y `carencias` de Supabase y sus funciones, que se crean con el último bloque de SQL de [base-de-datos.md](../../docs/base-de-datos.md#7-implementación). En el catálogo solo hay una skill, `enviar`.
>
> Actuar es anterior al plan de [Comprometer](../08-comprometer): todavía hace el suyo cuando llega la hora, con criterios propios, y no mira el que ya trae el compromiso. Adaptarlo es el paso siguiente.

## Flujo

```
1 Webhook
2 Almacén Compromisos: el compromiso  [Llega un compromiso]
3 Almacén Caché: resumen del chat  [El compromiso existe]
1143 Supabase: el plan y el catálogo
1142 Código: qué toca
4 Router
├─ Ruta 1  [No hay plan]
│  1144 Gemini: el plan
│  1151 Código: comprobación del plan
│  1150 Supabase: guarda el plan y lo que falta
│  1149 Almacén Compromisos: fija el objetivo y los criterios
│  1148 HTTP → Actuar si hay plan, Observar si no
├─ Ruta 2  [Hay un paso que dar]
│  1145 Supabase: el paso, en marcha
│  1156 HTTP → la skill
│  1155 Código: apunta el resultado
│  1154 Supabase: guarda el resultado
│  1153 Almacén Compromisos: suma una acción
│  1152 HTTP → Observar
├─ Ruta 3  [Hay una condición que mirar]
│  1146 HTTP → la skill que da el dato
│  1159 Código: compara
│  1158 Almacén Compromisos: apunta la condición
│  1157 HTTP → Actuar  [Se da, o no se puede mirar]
└─ Ruta 4  [No hay nada que llamar, solo que apuntar]
   1147 Supabase: guarda el plan
   1160 HTTP → Observar
```

## Módulos

### 2, 3 y 1143. Lo que hace falta saber

Lee el compromiso por su clave, y de él el encargo, que saca de la `linea`; el resumen de lo que el agente sabe en ese chat; y, con una sola llamada a la función `ejecucion_leer`, el último plan, los anteriores, las skills y las carencias. Si el compromiso ya no existe, termina.

### 1142. Qué toca (código)

Decide el modo de esta vuelta:

| Modo | Cuándo | Ruta |
|---|---|---|
| `planear` | No hay plan, o Refinar ha dado el anterior por sustituido | 1 |
| `accion` | El plan tiene un paso pendiente | 2 |
| `condicion` | No hay plan y el compromiso lleva una condición que aún no se ha dado | 3 |
| `apuntar` | El paso no se puede dar: la skill está averiada, falta un dato, se repetiría una acción o se han gastado las ocho | 4 |
| `nada` | El compromiso no está `en_curso` o el plan ya está cerrado | Ninguna |

Prepara los datos del paso: `{1.precio}` se cambia por el dato `precio` que devolvió el paso 1, y `{0.precio}`, por el que probó la condición. En un mensaje al usuario, los decimales van con coma.

Si encuentra un paso `en_marcha`, la ejecución se cortó antes de apuntar el resultado. Si la skill solo lee, lo repite. Si escribe al usuario, lo da por `sin_confirmar` y no lo repite.

### 1144. El plan (Gemini)

Con el objetivo, los criterios y las skills, devuelve dos listas:

| Campo | Contenido |
|---|---|
| `necesita` | Todo lo que hace falta para cumplir el objetivo, con la skill que lo da o `ninguna` |
| `pasos` | Los pasos nuevos, cada uno con una skill, sus datos y los criterios que ayuda a probar |

### 1151. Comprobación del plan (código)

No se fía de Gemini. Comprueba que las skills existen y están activas, que cada criterio tiene un paso que lo prueba, que los datos de pasos anteriores existen, que ninguna acción se repite y que los pasos caben en las que quedan. Lo que no da ninguna skill es una carencia.

Si algo falla, el plan se guarda como `fallido` con su motivo, y decide Refinar.

### 1148. Seguir

Si hay plan, se llama a sí mismo para dar el primer paso. Si no, llama a Observar, que lo pasa a Refinar.

### 1145 a 1153. Un paso

El paso se guarda `en_marcha` antes de llamar a la skill, y su resultado, después. La llamada es igual para todas las skills: la dirección sale del catálogo y la respuesta tiene siempre la misma forma. Si la skill no contesta, el módulo 1170 deja seguir sin respuesta, y el 1155 lo apunta como fallo, si la skill solo lee, o como `sin_confirmar`, si escribe.

### 1146 a 1158. La condición

Esta ruta solo se toma si la condición llega escrita como una comparación que el código pueda hacer: skill, dato, operador y valor. Hoy Comprometer la guarda en texto, así que los compromisos con condición van por la ruta 1 y Actuar los da por imposibles: «La condición «…» no se puede comparar con ningún dato». Lo normal es que no llegue ninguno, porque mirar una condición pide herramientas que el agente todavía no tiene y Comprometer los rechaza antes.

Pide el dato a la skill y lo compara sin Gemini. Si no se da, el compromiso vuelve a `pendiente`, para mirarla dos horas después dentro del horario de trabajo, sin gastar acciones ni intentos. Si se da, guarda el dato que lo prueba y sigue.

## Gestión de errores

Es un escenario de ejecución: no tiene a quién responder. Cuando falla un paso, el manejador lo apunta y termina con Commit, sin marcar la ejecución como fallida:

> `Error en Actuar › <paso> (<servicio>) con el compromiso «<línea>».`

El compromiso no se pierde: sigue reservado, y Cumplir lo vuelve a enviar a la media hora con un intento más.

| Módulo | Manejador | Paso |
|---|---|---|
| 2 | 1141 → 902 | lectura del compromiso (almacén Compromisos) |
| 3 | 1003 → 903 | lectura del resumen del chat (almacén Caché) |
| 1143 | 1162 → 1180 | lectura del plan y del catálogo (Supabase) |
| 1142 | 1163 → 1181 | decisión de lo que toca (código) |
| 1144 | 1164 → 1182 | plan (Gemini) |
| 1151 | 1165 → 1183 | comprobación del plan (código) |
| 1150 | 1166 → 1184 | guardado del plan (Supabase) |
| 1149 | 1167 → 1185 | guardado de los criterios (almacén Compromisos) |
| 1148 | 1168 → 1186 | llamada para seguir con el plan (webhook) |
| 1145 | 1169 → 1187 | marca del paso en marcha (Supabase) |
| 1155 | 1171 → 1188 | lectura del resultado (código) |
| 1154 | 1172 → 1189 | guardado del resultado (Supabase) |
| 1153 | 1173 → 1190 | cuenta de las acciones (almacén Compromisos) |
| 1152 | 1174 → 1191 | llamada a Observar (webhook) |
| 1159 | 1175 → 1192 | comparación de la condición (código) |
| 1158 | 1176 → 1193 | guardado de la condición (almacén Compromisos) |
| 1157 | 1177 → 1194 | llamada para seguir tras la condición (webhook) |
| 1147 | 1178 → 1195 | anotación en el plan (Supabase) |
| 1160 | 1179 → 1196 | llamada a Observar tras la anotación (webhook) |

El 1141 escribe directamente en Supabase, en GLOBAL, porque todavía no se sabe de qué agente es el compromiso. Ese entra todavía en `memory_stream`. Los demás usan Memorizar, con tipo `error`, que los guarda en la tabla `errores`. Las llamadas a las skills (1146 y 1156) tienen un Resume (1161 y 1170): que una skill falle no es un error del escenario, sino un resultado que hay que apuntar.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_ACTUAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_ACTUAR__`. |
| `__ALMACEN_COMPROMISOS__`, `__ALMACEN_CACHE__` | Los almacenes de compromisos y de caché. |
| `__CONEXION_SUPABASE__` | La conexión con Supabase. |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 1144). |
| `__CONEXION_API_KEY_MAKE__` | La conexión de API key para las llamadas a otros escenarios. |
| `__WEBHOOK_ACTUAR__`, `__WEBHOOK_OBSERVAR__`, `__WEBHOOK_MEMORIZAR__` | Las URL de esos escenarios. La primera es la de este mismo: se conoce al crear su webhook. |
