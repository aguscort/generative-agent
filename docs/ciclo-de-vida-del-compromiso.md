# El ciclo de vida de un compromiso

Un compromiso es algo que el agente se obliga a hacer, o a no hacer, en un momento dado. Este documento cuenta su recorrido: de dónde nace, por qué estados pasa y cómo termina. La idea viene de AGENT0 (Shoham, 1993).

El ciclo está completo salvo una pieza. Un compromiso nace, espera, se reserva, se libera, caduca o falla con los escenarios publicados en este repositorio. **Cumplirlo, es decir, hacer lo prometido y comprobar que está hecho, corresponde a la ejecución, que todavía no puede hacerlo porque le faltan las skills.** Se explica en la [sección 4 de ARQUITECTURA.md](ARQUITECTURA.md#41-las-cinco-piezas).

<p align="center">
  <img src="../assets/ciclo-compromiso.png" width="760" alt="Ciclo de vida de un compromiso. Nace de lo que pide el usuario, de la prensa, de una reflexión o de un aviso de Cumplir, y siempre pasa por Comprometer, que decide si lo acepta. Aceptado, espera como pendiente en el almacén Compromisos. Cuando llega su hora, Cumplir lo pasa a en_curso y lo envía a Actuar. Termina liberado, caducado, fallido o cumplido: en los cuatro casos se borra del almacén y lo que pasó queda en la memoria.">
</p>

## 1. Nace

Hay cuatro orígenes y una sola puerta. Ningún escenario escribe un compromiso nuevo en el almacén si no es [Comprometer](../escenarios/08-comprometer).

| Origen | Quién lo pide | Acto | `origen` | `comprometido_con` |
|---|---|---|---|---|
| Lo que le pide el usuario | [Clasificar](../escenarios/09-clasificar) lo detecta y el [Loop](../escenarios/02-loop) lo envía | `REQUEST` | `request` | el chat |
| Lo que lee en la prensa | [Noticias](../escenarios/12-noticias) | `DECISION` | `noticias` | `yo` |
| Lo que concluye al reflexionar | [Reflexionar](../escenarios/04-reflexionar) | `DECISION` | `reflexion` | `yo` |
| El aviso de que no ha cumplido algo | [Cumplir](../escenarios/10-cumplir) | `DECISION` | `cumplir:caducado` o `cumplir:fallido` | `yo` |

La última columna separa las promesas de las decisiones. Una promesa se le ha hecho al usuario; una decisión es del agente consigo mismo. Solo cuando se rompe una promesa hay que dar explicaciones.

Comprometer lo acepta si cumple todas estas reglas:

1. Es una de las cosas a las que puede comprometerse: informar, preguntar, investigar, estudiar, cotizar o abstenerse.
2. Está claro qué hay que hacer.
3. Si hay que escribir a alguien, hay un chat al que escribir.
4. No es el cuarto eslabón de una cadena de compromisos que nacen unos de otros.
5. El agente tiene menos de 10 en ese chat. Las abstenciones se aceptan aunque haya más.
6. No lo tenía ya apuntado. Lo mismo para dos días distintos son dos compromisos; la misma condición es el mismo, sea el día que sea.
7. Sus skills le dan todo lo que hace falta para cumplirlo. Si no, no sabe hacerlo, y apunta qué le ha faltado. Las abstenciones no necesitan ninguna skill.

Hoy no tiene ninguna skill, así que solo acepta abstenciones. La séptima regla se explica en la [sección 4 de ARQUITECTURA.md](ARQUITECTURA.md#43-las-skills).

Si no lo acepta, no se guarda nada, y cuando lo ha pedido el usuario, Borja le dice por qué. Si lo acepta, ajusta el momento al horario de trabajo (laborables de 8:00 a 20:30, hora de Madrid) y fija hasta cuándo vale:

| Compromiso | Cuándo caduca |
|---|---|
| Con una fecha límite dada por el usuario | Ese día a las 20:30 |
| Con una condición («si Santander baja de 6 euros») | Una semana después de su momento |
| Investigar o estudiar | Dos días después, a las 20:30 |
| Informar, preguntar o cotizar | El mismo día a las 20:30, y nunca antes de dos horas |
| Abstenerse, sin fecha límite | Nunca: vale hasta que el usuario lo libera |

## 2. Vive

Mientras está vigente, el compromiso es un registro del almacén Compromisos. Sus campos se describen en la [ficha de Comprometer](../escenarios/08-comprometer#el-almacén-compromisos). Tiene uno de estos dos estados:

| Estado | Qué significa | Quién lo pone |
|---|---|---|
| `pendiente` | Espera a que llegue su momento. | Comprometer, al darlo de alta |
| `en_curso` | Ha llegado su momento y está en manos de la ejecución. | Cumplir, al reservarlo |

Cada 30 minutos, Cumplir busca los compromisos cuyo momento ha llegado y comprueba, por este orden, si han caducado y si llevan ya tres intentos. Los que siguen adelante los **reserva**: los pasa a `en_curso`, aplaza su momento media hora y les suma un intento. Después envía la clave a Actuar.

La reserva evita dos problemas. Mientras dura, el compromiso no vuelve a salir, así que no se hace dos veces. Y si la ejecución se corta sin decir nada, el compromiso no se pierde: a la media hora sale otra vez, con un intento más.

Las abstenciones no pasan de `pendiente`. No hay nada que ejecutar: están en el almacén para que Gemini las tenga en cuenta al interpretar los mensajes del usuario.

## 3. Termina

Un compromiso terminado se borra del almacén, en el que solo quedan los vigentes. Lo que pasó con él se guarda en la memoria, que es donde el agente recuerda.

| Final | Cuándo | Quién lo cierra | Qué queda en la memoria | ¿Se avisa al usuario? |
|---|---|---|---|---|
| **Liberado** | El usuario dice que ya no hace falta. | Comprometer | «Decisión de Borja sobre sus compromisos: LIBERADO. Borja queda libre de…» | Se lo dice en la misma respuesta. |
| **Caducado** | Ha pasado su fecha de fin. | Cumplir | «Borja no ha cumplido su compromiso «…»: ha vencido su plazo.» | Sí, si era una promesa. |
| **Fallido** | La ejecución no ha encontrado forma de hacerlo, o se ha cortado tres veces. | Cumplir | «Borja no ha cumplido su compromiso «…».» y la razón, o «ha fallado tres veces» si se ha cortado. | Sí, si era una promesa, y se le dice la razón. |
| **Cumplido** | Se comprueba que está hecho. | La ejecución | En construcción. | En construcción. |

El aviso es a su vez un compromiso: Cumplir se lo pide a Comprometer, pasa por las mismas reglas y sale cuando le toca, dentro del horario de trabajo. Un aviso que falla no genera otro aviso.

Las observaciones de lo que no se cumplió llegan a [Reflexionar](../escenarios/04-reflexionar) como cualquier otra, y de ahí puede salir una conclusión sobre cómo trabaja el agente.

## 4. Lo que recibirá la ejecución

La frontera entre la planificación y la ejecución es una sola llamada: Cumplir envía a Actuar `{"clave": "<clave del compromiso>"}`. Todo lo demás se lee del almacén.

A cambio, la ejecución tiene que dejar el compromiso en una de estas cuatro situaciones:

| Resultado | Qué hace con el registro |
|---|---|
| Cumplido | Lo borra. |
| Todavía no: la condición no se da, o conviene esperar | Lo devuelve a `pendiente` con un `momento` nuevo. |
| No tiene arreglo | Lo devuelve a `pendiente`, con el momento actual, 3 en `intentos` y la razón en `motivo`. Cumplir lo cierra como fallido en la vuelta siguiente. |
| Se ha cortado sin terminar | Nada: vuelve a salir solo cuando pasa la reserva. |

Así, la ejecución no necesita saber nada de plazos, avisos ni constancia en la memoria. De eso ya se ocupa Cumplir.

## 5. Comprobaciones

Probado el 30 de diciembre de 2026 con un chat de prueba, llamando al Loop, a Comprometer y a Cumplir:

| Caso | Resultado |
|---|---|
| Pedir algo para el lunes a las 10:00 | Aceptado, para ese momento |
| Pedir lo mismo para el martes | Aceptado: es otro compromiso |
| Repetir una petición con otras palabras | Rechazado: «Eso ya lo tengo apuntado.» |
| Pedir algo para el sábado | Aceptado, para el lunes a las 8:00, y Borja lo dice |
| «Olvida lo del lunes, pero lo del martes no» | Se borra solo el del lunes |
| Liberar algo que no estaba apuntado | «No tenía nada apuntado sobre eso.» |
| Pedir que no escriba sobre un tema | Aceptado como abstención, y Cumplir no lo toma |
| Pedir algo que no sabe hacer | Rechazado. Borja dice qué le falta y queda apuntado |
| Pedir algo que sí sabe hacer, con dos skills simuladas | Aceptado, con su objetivo y sus criterios, y cumplido |
| Pedir algo con una skill averiada | Rechazado: dice que ahora no puede |
| Compromiso con el plazo vencido | Borrado, anotado en la memoria y con el aviso apuntado |
| Compromiso con tres intentos | Borrado y anotado en la memoria |
| Compromiso cuya hora ha llegado | Reservado y enviado a Actuar |

El tope de 10 compromisos por chat se ha comprobado solo en su fórmula, con listas de 0, 9 y 10 líneas, no con diez compromisos reales.

## 6. Límites conocidos

- **No hay prioridades.** Todos los compromisos valen lo mismo. Cuando hay varios a la misma hora, salen en el orden en que los devuelve el almacén.
- **No hay un histórico.** De un compromiso terminado queda la frase de la memoria, no el registro con sus datos.
- **Las abstenciones no bloquean por código.** Comprometer no compara un compromiso nuevo con las abstenciones vigentes. Clasificar sí las ve cuando el usuario escribe; Noticias y Reflexionar, no.
- **Dos peticiones a la vez podrían duplicarse.** Si dos llamadas a Comprometer coinciden en el mismo segundo, ninguna ve todavía el compromiso de la otra.

## Referencia

Shoham, Y. (1993). *Agent-oriented programming*. Artificial Intelligence, 60(1), 51–92. [doi:10.1016/0004-3702(93)90034-9](https://doi.org/10.1016/0004-3702(93)90034-9)
