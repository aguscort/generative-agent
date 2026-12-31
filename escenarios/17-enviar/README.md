# 17 · Enviar

**Escenario:** `[Human_proxy]:[Skills] (17/20) | Enviar`
**Blueprint:** todavía no está publicado.
**Disparador:** instantáneo, por webhook (`__HOOK_ENVIAR__`).
**Lo llaman:** el Loop, Comprometer y Cumplir. Actuar lo llamará como cualquier otra skill.

## Función

Es la voz del agente: todo lo que dice pasa por aquí. Recibe un texto escrito en neutro, lo reescribe como lo diría el agente y se lo manda al usuario por Telegram.

Quien decide qué se dice es otro escenario. Enviar solo cambia la forma: no añade, no quita y no tuerce lo que se ha decidido antes. Como no se puede confiar en que Gemini lo respete siempre, un código lo comprueba, y si algo no cuadra se envía el texto neutro.

Es también la primera skill del catálogo. La tabla `skills` de Supabase tiene una fila con su ficha, en estado `activa`, y su respuesta sigue el [formato común](../../docs/ARQUITECTURA.md#43-las-skills).

Solo quedan fuera los avisos de avería, que mandan directamente el Loop y Telegram: si algo ha fallado, no conviene depender de otro escenario para decirlo.

## Entrada

| Campo | Contenido |
|---|---|
| `texto` | Lo que hay que decir, en neutro. |
| `agente` | Nombre del agente. |
| `chat_id` | Chat al que se escribe. |
| `usuario` | Nombre del interlocutor. Opcional. |

## Respuesta

Siempre 200, con el formato común de las skills:

```json
{
  "estado": "hecho",
  "datos": {"mensaje_id": 1234, "chat_id": "…", "texto": "el mensaje, tal como se ha enviado"},
  "prueba": "Telegram, mensaje 1234, 31/12/2026 06:10",
  "motivo": "",
  "pasajero": false
}
```

| `estado` | Cuándo |
|---|---|
| `hecho` | Telegram ha aceptado el mensaje. El identificador es la prueba. |
| `fallo` | No había nada que enviar o Telegram no lo ha aceptado. `motivo` dice cuál de las dos. |

## Flujo

```
1 Webhook
2 Almacén Caché: cómo es el agente
3 Gemini: el mensaje con su voz
4 Código: comprueba que dice lo mismo
5 Telegram: envío
6 Respuesta
14 Almacén Caché: la conversación reciente
15 Almacén Caché: apunta lo que ha dicho
```

## Módulos

### 2. Cómo es el agente (almacén Caché, *Get a record*)

Lee el registro `perfil|<agente>`, que tiene la descripción del personaje en el campo `resumen`. Si no existe, en su lugar se usa el nombre del agente.

### 3. Su voz (Gemini 3.8 Flash, salida JSON)

Usa el nivel de razonamiento bajo. Prompt:

```
Eres {{agente}}. Así eres:
{{descripción, o el nombre}}

Vas a escribir por Telegram a {{usuario, o "tu interlocutor"}}. Esto es lo que tienes que decirle, escrito en neutro:
«{{texto}}»

Dilo con tu voz. Cambia las palabras y el tono, nunca lo que dice:
- di todo lo que dice y nada más: sin añadir datos, opiniones, consejos, promesas ni preguntas;
- copia igual las cifras, las fechas, las horas y los nombres;
- si habla de tu interlocutor en tercera persona, dirígete a él: «avisar a Ana» pasa a ser «avisarte»;
- si dice que no puedes hacer algo, que quede igual de claro;
- no lo alargues.

Escribe en el mismo idioma, en frases corridas y en texto plano, sin Markdown ni corchetes.
```

Esquema de respuesta: `{"mensaje": <texto>}`.

### 4. Comprobación (código JavaScript)

Compara el mensaje con el texto neutro. Se envía el neutro si se da alguno de estos casos:

| Se comprueba | Falla si |
|---|---|
| Que haya mensaje | Gemini no ha devuelto nada. |
| Las cifras, fechas y horas | Falta alguna de las que había o hay alguna nueva. |
| Los nombres propios | Falta alguno. No cuentan el del agente ni el del usuario. |
| La negación | El texto decía que no y el mensaje ya no lo dice. |

Es una comprobación de datos, no de sentido. Una opinión añadida sin cifras ni nombres podría pasar.

### 5. Envío (Telegram, *Send a Text Message or a Reply*)

Manda el mensaje al chat, en texto plano.

### 6. Respuesta

Contesta a quien ha llamado con el identificador del mensaje y el texto que se ha enviado. Lo que sigue ya no le hace esperar.

### 14 y 15. La conversación reciente (almacén Caché)

Añade al final de la ventana del chat, el registro `ventana|<agente>|<chat>`, la frase `<agente> le dijo a <usuario>: «<mensaje>»`. Así el mensaje siguiente del usuario se interpreta con lo que el agente acaba de decir, también cuando ha escrito por iniciativa propia, como en un aviso de Cumplir. Si el registro no existe, lo crea.

La ventana la recorta [Recuperar](../05-recuperar) a los 12 últimos mensajes la próxima vez que el usuario escribe.

## Gestión de errores

| Módulo | Manejador | Qué hace |
|---|---|---|
| 2 | 7 | Resume: sigue sin la descripción del personaje. |
| 3 | 8 | Resume: sigue sin el mensaje de Gemini, y se envía el texto neutro. |
| 4 | 9 → 10 | Responde `fallo`, «Enviar: no había ningún texto que mandar.», y hace Commit. |
| 5 | 11 → 12 | Responde `fallo`, «Telegram no ha aceptado el mensaje.», y hace Commit. |
| 6 | 13 | Solo Commit. |
| 14, 15 | 16, 17 | Solo Commit: el mensaje ya ha salido, y solo se pierde su apunte en la ventana. |

Si Gemini no funciona, el agente sigue hablando, aunque con un tono neutro.

## Comprobaciones

Probado el 31 de diciembre de 2026:

| Caso | Resultado |
|---|---|
| Cuatro mensajes a un chat real | Enviados, con su identificador |
| Un mensaje con una cifra cambiada, con un nombre perdido y con una negación perdida (solo el módulo 4) | Se queda con el texto neutro |
| Apunte en la ventana vacía, en una que ya tiene mensajes y con comillas en el texto (solo el módulo 15) | Correcto |

Falta ver el apunte en la ventana dentro de un envío completo y la llamada desde Actuar.

## Configuración al importar

| Marcador | Qué poner |
|---|---|
| `__HOOK_ENVIAR__` | Un webhook nuevo. Su URL es `__WEBHOOK_ENVIAR__` en el Loop, Comprometer y Cumplir, y va también en la columna `webhook` de su fila de la tabla `skills`. |
| `__ALMACEN_CACHE__` | El almacén Caché (módulos 2, 14 y 15). |
| `__CONEXION_GEMINI__` | La conexión con Gemini (módulo 3). |
| `__CONEXION_TELEGRAM__` | La conexión con el bot de Telegram (módulo 5). |

La fila del catálogo se crea con este SQL:

```sql
insert into public.skills (nombre, sirve_para, necesita, devuelve, efecto, estado, webhook) values (
  'enviar',
  'escribir a su interlocutor, para decirle o preguntarle algo',
  '{"texto": "lo que se le dice o se le pregunta, escrito en neutro"}',
  '{"mensaje_id": "el número del mensaje en Telegram, que prueba que ha salido",
    "chat_id": "el chat al que ha llegado",
    "texto": "el mensaje, tal como se ha enviado"}',
  'escribe', 'activa', '<URL del webhook de Enviar>');
```

Después de importar hay que fijar la programación en *Immediately*.
