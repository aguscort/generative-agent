# El ciclo de vida de un compromiso

Un compromiso es algo que el agente se obliga a hacer en un momento dado. Este documento cuenta su recorrido: de dónde nace, por qué estados pasa y cómo termina. La idea viene de AGENT0 (Shoham, 1993).

Nace en la planificación, cuando el agente entiende lo que le piden, hace un plan y ve que sabe hacerlo. Termina en la ejecución. Entre las dos, [Cumplir](../escenarios/10-cumplir) hace de puente.

> [!NOTE]
> La primera parte, *Nace*, se rehízo el 1 de enero de 2027. Las otras dos todavía no se han adaptado: Cumplir busca los compromisos por una hora que ahora va escrita en la frase, así que **los que se apuntan hoy no los cumple nadie**. Lo que se cuenta de ellas es cómo trabajan con los compromisos que sí llevan esa hora.
>
> El agente solo tiene hoy una skill, `enviar`: puede comprometerse a decir o a preguntar algo, y rechaza lo demás diciendo qué no sabe hacer. Qué se ha comprobado está en el [apartado 5](#5-comprobaciones).

<p align="center">
  <img src="../assets/ciclo-compromiso.png" width="760" alt="Ciclo de vida de un compromiso. Nace de lo que pide el usuario, de la prensa o de una reflexión, y siempre pasa por Comprometer, que hace el objetivo y el plan y decide si lo acepta. Si no lo acepta, no se apunta, pero queda en la memoria. Aceptado, espera como pendiente en el almacén Compromisos. Cuando llega su hora, Cumplir lo pasa a en_curso y lo envía a Actuar. Si Observar comprueba que está hecho, lo marca como cumplido. Termina anulado, caducado, fallido o cumplido: en los cuatro casos se borra del almacén y lo que pasó queda en la memoria. Si se repite, Cumplir apunta la vez siguiente.">
</p>

## 1. Nace

Hay tres orígenes y una sola puerta. Solo [Comprometer](../escenarios/08-comprometer) apunta un compromiso nuevo en el almacén.

| Origen | Quién lo pide | Acto | `origen` | `usuario` |
|---|---|---|---|---|
| Lo que le pide el usuario | [Clasificar](../escenarios/09-clasificar) lo escribe y el [Loop](../escenarios/02-loop) lo envía | `REQUEST` | `request` | su nombre |
| Lo que lee en la prensa | [Noticias](../escenarios/12-noticias) | `DECISION` | `noticias` | vacío |
| Lo que concluye al reflexionar | [Reflexionar](../escenarios/04-reflexionar) | `DECISION` | `reflexion` | vacío |

La última columna separa las promesas de las decisiones. Una promesa se le ha hecho al usuario; una decisión es del agente consigo mismo. Solo cuando se rompe una promesa hay que dar explicaciones.

### De la petición al plan

Lo que pide el usuario pasa por tres formas antes de ser un compromiso apuntado:

| Forma | Quién la escribe | Ejemplo |
|---|---|---|
| **Petición** | El usuario | «Recuérdame el lunes a las 9 que llame al banco» |
| **Compromiso** | Clasificar. Es la misma petición en una frase que se entiende sola, con sus fechas y con lo que falta por definir a la vista | Recordar a Ana el 04/01/2027 a las 09:00 que llame al banco |
| **Objetivo y plan** | Comprometer | Objetivo: Ana ha recibido el 04/01/2027 a las 09:00 un mensaje que le recuerda que llame al banco. Plan: 1) enviar a Ana el recordatorio (`enviar`) |

Si la petición deja algo sin definir, Clasificar lo busca en la conversación y en los recuerdos. Lo que no encuentra lo deja escrito detrás, como preguntas entre corchetes. Comprometer las incluye en los criterios del objetivo, y el plan las resuelve: averiguándolo, si se puede, o preguntándoselo al usuario.

### Las reglas

Comprometer lo acepta si cumple todas estas reglas:

1. El agente tiene menos de 10 en ese chat.
2. No lo tenía ya apuntado. Lo mismo para dos días distintos son dos compromisos; la misma condición es el mismo, sea el día que sea.
3. Tiene todas las herramientas que pide su plan. Si le falta alguna, no sabe hacerlo.

Sea cual sea la decisión, Comprometer la guarda en la memoria junto con la petición y el plan, y devuelve la respuesta. Si el encargo era del usuario, el Loop se la manda por medio de Enviar. Así el agente puede contestar después a «¿qué te he pedido esta semana?», «¿por qué no aceptaste lo de Santander?» o «¿qué te falta por aprender?».

Una petición rechazada queda cerrada. Si el usuario quiere que el agente aprenda lo que le falta, es una petición nueva, con su propio ciclo.

### El tiempo

Cuándo hay que hacerlo y hasta cuándo vale van escritos en la frase del compromiso. Las fechas las pone Clasificar:

| Lo que pide el usuario | Fecha del compromiso |
|---|---|
| Dice cuándo, o desde cuándo y hasta cuándo | La que dice, completa |
| Algo que se puede hacer ya | Hoy |
| Algo que depende de que pase otra cosa, sin decir hasta cuándo | Desde hoy y durante una semana |

Comprometer no las toca. Leerlas, y decidir cuándo toca hacer cada cosa, le corresponde a Cumplir, que todavía no lo hace.

## 2. Vive

Mientras está vigente, el compromiso es un registro del almacén Compromisos. Sus campos se describen en la [ficha de Comprometer](../escenarios/08-comprometer#el-almacén-compromisos). Tiene uno de estos tres estados:

| Estado | Qué significa | Quién lo pone |
|---|---|---|
| `pendiente` | Espera a que llegue su momento. | Comprometer, al darlo de alta. Actuar y Refinar, al devolverlo |
| `en_curso` | Ha llegado su momento y está en manos de la ejecución. | Cumplir, al reservarlo |
| `cumplido` | Está hecho y comprobado. Espera a que Cumplir lo cierre. | Observar |

En cada vuelta, Cumplir busca los compromisos cuyo momento ha llegado. Los que están vigentes y llevan menos de tres intentos los **reserva**: los pasa a `en_curso`, aplaza su momento media hora y les suma un intento. Después envía la clave a Actuar.

La reserva evita dos problemas. Mientras dura, el compromiso no vuelve a salir, así que no se hace dos veces. Y si la ejecución se corta sin decir nada, el compromiso no se pierde: a la media hora sale otra vez, con un intento más.

Un compromiso `cumplido` ya no cuenta para el tope de 10 ni como duplicado, aunque siga unos minutos en el almacén.

## 3. Termina

Un compromiso terminado se borra del almacén, en el que solo quedan los vigentes. Lo que pasó con él se guarda en la memoria, que es donde el agente recuerda.

| Final | Cuándo | Quién lo cierra | Qué queda en la memoria | ¿Se le dice al usuario? |
|---|---|---|---|---|
| **Anulado** | El usuario dice que ya no hace falta. | Comprometer | «El 31/12/2026 Ana pidió a Borja: «…». Borja anuló: …» | Sí, al momento. |
| **Caducado** | Ha pasado su fecha de fin. | Cumplir | «El 31/12/2026 Borja dejó sin cumplir lo que le habían pedido el 24/12/2026: … Motivo: se acabó el plazo.» | Sí, si era una promesa. |
| **Fallido** | La ejecución no ha encontrado forma de hacerlo, o se ha cortado tres veces. | Cumplir | «El 31/12/2026 Borja no pudo cumplir lo que le habían pedido el 30/12/2026: … Motivo: …» | Sí, si era una promesa, con la razón. |
| **Cumplido** | Observar ha comprobado que está hecho. | Cumplir | «El 31/12/2026 Borja cumplió lo que le habían pedido el 29/12/2026: … Cómo lo hizo: …» | No hace falta: cumplirlo ya es decírselo, o hacer lo que pidió. |

Cumplir lo dice en el momento, por medio de [Enviar](../escenarios/17-enviar), que le pone la voz del agente. De las decisiones propias que no se cumplen no se avisa: solo quedan en la memoria.

Estos recuerdos son de tipo `compromiso`, el mismo que los de las peticiones, y tienen la misma forma: qué se pidió, cuándo y qué pasó. Olvidar no los borra. Reflexionar los lee como cualquier observación, y de ahí puede salir una conclusión sobre cómo trabaja el agente.

### Si se repite

Un compromiso con `cada` («todos los lunes») no acaba la primera vez. Cuando se cumple, o cuando falla, Cumplir cierra esa vez como todas las demás y apunta la siguiente: el mismo compromiso, con otra fecha. Que una vez salga mal no corta la repetición. Se acaba cuando la fecha siguiente pasa del fin que puso el usuario, o cuando este lo anula.

## 4. La frontera con la ejecución

La frontera entre la planificación y la ejecución es una sola llamada: Cumplir envía a Actuar `{"clave": "<clave del compromiso>"}`. Todo lo demás se lee del almacén.

A cambio, la ejecución tiene que dejar el compromiso en una de estas cuatro situaciones:

| Resultado | Qué hace con el registro |
|---|---|
| Cumplido | Lo pone en `cumplido`, con el momento actual y cómo lo ha hecho en `resultado`. Cumplir lo cierra en la vuelta siguiente. |
| Todavía no: la condición no se da, o conviene esperar | Lo devuelve a `pendiente` con un `momento` nuevo. |
| No tiene arreglo | Lo devuelve a `pendiente`, con el momento actual, 3 en `intentos` y la razón en `motivo`. Cumplir lo cierra como fallido en la vuelta siguiente. |
| Se ha cortado sin terminar | Nada: vuelve a salir solo cuando pasa la reserva. |

Así, la ejecución no necesita saber nada de plazos, repeticiones, avisos ni constancia en la memoria. De eso se ocupa Cumplir.

## 5. Comprobaciones

Probado el 31 de diciembre de 2026 con un agente y compromisos de prueba, por tramos:

| Tramo | Caso | Resultado |
|---|---|---|
| Nace | Un recordatorio | Aceptado, con su objetivo y su plan |
| | «Avísame si Santander baja de 6 euros» | Rechazado: le falta saber el precio |
| | Una decisión de Noticias que pide buscar | Rechazada, sin escribir al usuario |
| | Repetir una petición con otras palabras | Rechazada: ya la tenía |
| | Anular un compromiso, y anular algo que no estaba | Anulado, y «No hay nada que anular» |
| | Preguntar después qué se había pedido y por qué se rechazó | Contesta con lo que hay en la memoria |
| Vive | Compromiso cuya hora ha llegado | Reservado y enviado a Actuar |
| Termina | Compromiso cumplido | Borrado y anotado en la memoria, con cómo se hizo |
| | Compromiso con tres intentos | Borrado, anotado en la memoria y con el aviso mandado a Enviar |
| | Compromiso con el plazo vencido | Borrado y anotado en la memoria |

Falta por probar que Observar marque un compromiso como cumplido, que se apunte la vez siguiente de uno que se repite y el camino completo de una sola vez.

El 1 de enero de 2027 se rehízo la primera parte. Con esa versión se ha probado, con mensajes reales de Telegram, una petición que se rechaza porque faltan herramientas. Los demás casos de *Nace* son de la versión anterior y hay que repetirlos. El tope de 10 compromisos por chat se ha comprobado solo en su fórmula, con listas de 0, 9 y 10 líneas, no con diez compromisos reales.

## 6. Límites conocidos

- **Los compromisos nuevos no se cumplen.** Cumplir los busca por su hora, que ahora va escrita en la frase. Es lo siguiente que se va a cambiar.
- **La ejecución todavía no usa el plan.** Comprometer guarda el objetivo y el plan, pero Actuar hace otro cuando llega la hora.
- **Las condiciones no se pueden mirar.** Hacen falta herramientas que el agente no tiene, así que hoy se rechazan.
- **No hay prioridades.** Todos los compromisos valen lo mismo. Cuando hay varios a la misma hora, salen en el orden en que los devuelve el almacén.
- **No hay un histórico con todos los datos.** De un compromiso terminado queda la frase de la memoria y, en Supabase, los planes con los que se ejecutó, pero no el registro.
- **Una repetición se puede cortar.** Si falla el cálculo de la vez siguiente, el error queda en la tabla `errores` y no se apunta otra.
- **Dos peticiones a la vez podrían duplicarse.** Si dos llamadas a Comprometer coinciden en el mismo segundo, ninguna ve todavía el compromiso de la otra.

## Referencia

Shoham, Y. (1993). *Agent-oriented programming*. Artificial Intelligence, 60(1), 51–92. [doi:10.1016/0004-3702(93)90034-9](https://doi.org/10.1016/0004-3702(93)90034-9)
