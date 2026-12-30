# Diseño de la ejecución

La ejecución es la parte que cumple los compromisos. Este documento fija cómo va a funcionar, qué guarda, qué hace cada escenario y con qué casos se prueba.

> [!NOTE]
> Es un diseño: nada de lo que se describe aquí está construido todavía. Lo que ya funciona, hasta que Cumplir entrega el compromiso, está en [ciclo-de-vida-del-compromiso.md](ciclo-de-vida-del-compromiso.md).

<p align="center">
  <img src="../assets/proceso-ejecucion.png" width="760" alt="Proceso de ejecución. Al aceptar un encargo se fijan el objetivo y sus criterios; si a algún criterio le falta una skill que lo pruebe, el agente no se compromete, lo dice y lo apunta. Cuando llega la hora, Actuar hace un plan con las skills disponibles y ejecuta sus acciones una a una. Observar comprueba los criterios después de cada acción: si se cumplen, el compromiso se cierra; si quedan pasos, sigue; si algo ha fallado, Refinar busca otro plan. Sin plazo, acciones ni opciones, el compromiso se cierra como fallido.">
</p>

## 1. Las cinco piezas

| Pieza | Qué es | Regla |
|---|---|---|
| **Compromiso** | Lo que el agente se ha obligado a hacer | Tiene un solo objetivo. Cambiar el objetivo es cancelar el compromiso y crear otro |
| **Objetivo** | Lo que tiene que ser verdad al final | Es fijo. Lleva los criterios con los que se comprueba |
| **Plan** | Los pasos para conseguirlo | Es sustituible: si uno no sirve, se prueba otro |
| **Acción** | Un paso: usar una skill, una vez, con unos datos | Deja un resultado y una prueba |
| **Skill** | Lo que el agente sabe hacer, haya o no un encargo | Tiene una ficha que dice qué necesita y qué devuelve |

El compromiso se cierra cuando se cumplen los criterios, no cuando se acaban los pasos. Un agente puede cotizar y enviar el mensaje, y aun así haber dado el precio de ayer: ha hecho todo el plan y no ha cumplido.

Que el objetivo describa un estado y no unos pasos es lo que en la literatura se llama objetivo declarativo (Winikoff *et al.*, 2002). Que un plan se componga de acciones, y más adelante también de subobjetivos, es el *goal-plan tree* de los agentes BDI (Logan *et al.*, 2017).

## 2. El objetivo y sus criterios

### Cuándo se fijan

Al aceptar el encargo, no al empezar a ejecutarlo. Si se dejara para después, el agente descubriría que no sabe hacer algo cuando ya lo ha prometido.

No hace falta otra llamada a Gemini. Clasificar ya hace una con cada mensaje, y Noticias y Reflexionar hacen la suya: cada una devolverá, además de lo que devuelve hoy, el objetivo y sus criterios.

Se guarda también la petición literal del usuario, para poder comparar lo que pidió con lo que se entendió.

### Qué lleva un criterio

| Campo | Contenido | Ejemplo |
|---|---|---|
| `texto` | Lo que tiene que ser verdad | El precio es el de apertura de ese día |
| `skill`, `dato` | Con qué se comprobó, al aceptar, que se puede probar | `cotizar`, `apertura` |
| `valor` | `sin comprobar`, `se cumple` o `no se cumple` | `se cumple` |
| `prueba` | Lo que lo demuestra | ITX.MC, 60,00 EUR, 30/12/2026 |

El plan puede acabar probando un criterio con otra skill, siempre que dé el mismo dato. Lo que no cambia es el criterio.

`sin comprobar` y `no se cumple` son cosas distintas. El primero significa que todavía no se ha hecho nada que lo pruebe; el segundo, que se ha hecho y ha salido mal.

### De dónde salen

Los criterios fijos los pone el código según la clase de encargo, y los comprueba el código. Gemini solo añade los propios de cada caso.

| Encargo | Criterios fijos | Ejemplo de criterio propio |
|---|---|---|
| Informar | Telegram ha aceptado el mensaje, en el chat correcto | El mensaje contiene el precio de apertura |
| Investigar, estudiar | Hay una respuesta, con su fuente | Explica el efecto sobre los fondos del interlocutor |
| Cotizar | Hay un precio del valor pedido, de la fecha pedida | |

Abstenerse no se ejecuta. Preguntar queda para más adelante, porque no se cumple al hacer la pregunta, sino al recibir la respuesta.

## 3. Las skills

### La ficha

Cada skill tiene una fila en el catálogo:

| Campo | Contenido | En `cotizar` |
|---|---|---|
| `nombre` | Cómo la llama el plan | `cotizar` |
| `sirve_para` | Una frase, para que Gemini sepa cuándo elegirla | Saber el precio de un valor |
| `necesita` | Los datos de entrada | `simbolo` |
| `devuelve` | Los datos de salida, uno por uno | `precio`, `apertura`, `cierre_anterior`, `moneda`, `hora` |
| `efecto` | `lee` o `escribe` | `lee` |
| `estado` | `activa`, `averiada` o `retirada` | `activa` |
| `webhook` | La dirección de su escenario. Es privada y no se publica | |

El `efecto` decide qué se puede repetir. Una skill que solo lee se repite sin daño. Una que escribe al usuario, no: podría recibir el mismo mensaje dos veces.

### La respuesta común

Todas contestan con la misma forma, de modo que Actuar no necesita saber nada de cada una:

```json
{
  "estado": "hecho",
  "datos": {
    "precio": 59.76, "apertura": 60.00, "cierre_anterior": 59.80,
    "moneda": "EUR", "hora": "30/12/2026 13:23"
  },
  "prueba": "ITX.MC, Yahoo Finance, 30/12/2026 13:23",
  "motivo": "",
  "pasajero": false
}
```

| `estado` | Significa |
|---|---|
| `hecho` | Se ha hecho, y `prueba` lo demuestra |
| `fallo` | No se ha hecho. `motivo` dice por qué, y `pasajero`, si tiene sentido reintentarlo |
| `sin_confirmar` | No se sabe si se ha hecho |

Si Make contesta «Accepted» en lugar de la skill, es que el escenario está apagado o en cola. En una skill que lee cuenta como fallo pasajero; en una que escribe, como `sin_confirmar`.

### Cómo se elige

Hacia atrás, desde los criterios: qué dato prueba cada uno y qué skill devuelve ese dato. Si hay varias, se prefiere la de mejor fuente y menor coste.

Gemini propone la skill y el dato de cada criterio, o dice `ninguna`. El código lo comprueba en el catálogo: la skill existe, está activa y su ficha devuelve ese dato. La comprobación no se deja al modelo porque los modelos fallan a menudo al reconocer que no tienen la herramienta que hace falta (Ross *et al.*, 2025).

### Qué pasa si falta una

| Situación | Qué hace el agente |
|---|---|
| Ninguna skill devuelve ese dato | No se compromete, lo dice y lo apunta en la lista de carencias |
| La skill existe, pero no devuelve ese dato | Lo mismo: es una carencia de esa skill |
| La skill está averiada | No se compromete y dice que ahora no puede. No es una carencia |

Cuando puede, ofrece lo más cercano: «Puedo darte el precio de las 10 y el cierre de ayer, pero no la apertura. ¿Te vale?».

Si el encargo era del usuario, se lo dice en la misma respuesta. Si era una decisión propia, solo lo apunta. La lista lleva un contador de las veces que se ha echado en falta cada cosa, y sirve para decidir qué construir después.

En esta versión el catálogo es fijo: las skills se construyen a mano y el agente las usa.

### El catálogo de partida

| Skill | Sirve para | Efecto | Qué le falta |
|---|---|---|---|
| `cotizar` | Saber el precio de un valor | lee | Devolver la apertura, que Yahoo Finance ya da en la misma respuesta. Cambiar su token propio por la clave de Make |
| `calcular` | Hacer una cuenta exacta | lee | Salir de Actuar a su propio escenario |
| `enviar` | Escribir al usuario | escribe | Activarse, separar el identificador del mensaje, que hoy va dentro de un texto, y cambiar su token propio por la clave de Make |
| `recordar` | Buscar en la memoria | lee | La respuesta común. Se apoya en [Recuperar](../escenarios/05-recuperar) |
| `buscar` | Buscar en internet | lee | Salir de Actuar y devolver la fuente como dato aparte |
| `cartera` | Leer la cartera del usuario | lee | Salir de Actuar, y un escenario que rellene el almacén |

## 4. Los límites

| Límite | Valor inicial | Qué evita |
|---|---|---|
| **Plazo** | Informar y cotizar, el mismo día. Investigar y estudiar, dos días | Hacer algo cuando ya no sirve |
| **Acciones** | Ocho por compromiso, contando las de todos sus planes | Gastar sin fin en un encargo |
| **No repetir** | Una acción que falló no se repite con los mismos datos. Si el fallo es pasajero, se reintenta una vez | Insistir en lo que no funciona |
| **Iniciativa propia** | Cuatro acciones al día para lo que decide el agente por su cuenta | Que las noticias dejen sin créditos a lo que pide el usuario |

Las ocho acciones son del compromiso, no del plan. Si cada plan nuevo empezara a contar de cero, no habría límite. Los tres intentos de Cumplir se mantienen, pero solo para las ejecuciones que se cortan sin terminar.

El plazo del mismo día acaba a las 20:30, y nunca antes de dos horas después del momento del compromiso. Las decisiones propias que no quepan en el tope del día pasan al siguiente, si su plazo lo permite.

Los valores son un punto de partida. En las pruebas del 30 de diciembre de 2026, cada acción costó unos 30 créditos de Make entre hacerla y comprobarla. Con ocho, un compromiso gastaría como mucho unos 240. Habrá que medirlo otra vez cuando esté construido.

## 5. Qué se guarda

### En el almacén Compromisos

Se añaden cuatro campos a los que ya tiene:

| Campo | Contenido |
|---|---|
| `peticion` | Lo que dijo el usuario, literal. Vacío en las decisiones propias |
| `objetivo` | Lo que tiene que ser verdad, en una frase |
| `criterios` | Los criterios de la sección 2, en JSON |
| `gastadas` | Acciones hechas hasta ahora |

`fin` pasa a llevarlo todo compromiso, salvo las abstenciones. El campo `plan` deja de usarse.

### En Supabase

Tres tablas nuevas, cerradas al público como `memory_stream`:

**`skills`**, el catálogo, con los campos de la ficha.

**`planes`**, una fila por plan. No se borran al terminar: son el histórico que hoy no existe y los planes que más adelante se podrán reutilizar.

| Columna | Contenido |
|---|---|
| `id` | Identificador |
| `compromiso` | Clave del compromiso |
| `agente`, `chat_id` | De quién y de qué conversación |
| `objetivo` | Copia del objetivo, porque el compromiso se borra al cerrarse |
| `numero` | 1 para el primer plan, 2 para el que lo sustituye, y así |
| `pasos` | Las acciones en JSON: skill, datos, criterios que cubre, estado, resultado, prueba y hora |
| `estado` | `en_curso`, `cumplido`, `sustituido` o `fallido` |
| `motivo` | Por qué se sustituyó o falló |
| `creado`, `cerrado` | Fechas |

**`carencias`**, lo que se ha echado en falta: qué dato, para qué, qué encargo se quedó sin hacer, cuántas veces y desde cuándo.

## 6. Qué hace cada escenario

| Escenario | Qué cambia |
|---|---|
| [Clasificar](../escenarios/09-clasificar) | Lee el catálogo y devuelve también el objetivo y los criterios, cada uno con su skill y su dato |
| [Noticias](../escenarios/12-noticias), [Reflexionar](../escenarios/04-reflexionar) | Lo mismo, para lo que deciden por su cuenta |
| [Comprometer](../escenarios/08-comprometer) | Una regla nueva: cada criterio tiene una skill activa que devuelve su dato. Si no, rechaza y apunta la carencia. Pone los criterios fijos y el plazo |
| [Cumplir](../escenarios/10-cumplir) | Aplica el tope diario de la iniciativa propia. Lo demás sigue igual |
| **Actuar** | Hace el plan y ejecuta la acción siguiente |
| **Observar** | Comprueba los criterios y decide cómo seguir |
| **Refinar** | Busca otro plan |
| **Un escenario por skill** | Hace una sola cosa y contesta con la respuesta común |

### Actuar

1. Recibe la clave y lee el compromiso y su plan en curso.
2. Si no hay plan, Gemini lo hace con el objetivo, los criterios y el catálogo. El código comprueba que todas las skills existen y están activas, que cada criterio tiene un paso que lo cubre y que los pasos caben en las acciones que quedan.
3. Toma el primer paso pendiente, prepara sus datos con los resultados anteriores, lo marca `en marcha` y llama a la skill. Es una sola llamada para todas, con la dirección que da el catálogo.
4. Apunta el resultado, suma una acción y llama a Observar.

Si la ejecución se corta, Cumplir la retoma a la media hora y Actuar continúa sin repetir los pasos hechos. Si encuentra uno `en marcha`, es que el corte llegó antes de apuntar el resultado: si la skill solo lee, lo repite; si escribe al usuario, lo trata como `sin_confirmar`.

### Observar

1. Da valor a los criterios que la última acción puede probar. Los fijos los comprueba el código. Los demás, Gemini, que recibe el dato y tiene que citar la prueba.
2. Decide:

| Situación | Qué hace |
|---|---|
| Todos los criterios se cumplen | Cierra el plan y el compromiso, y guarda en la memoria lo que se ha conseguido |
| Faltan criterios y quedan pasos | Llama a Actuar para el siguiente |
| Una acción ha fallado, un criterio no se cumple o no quedan pasos | Llama a Refinar |

Observar no puede dar por cumplido un criterio sin prueba, aunque Gemini lo diga.

### Refinar

1. Comprueba si quedan plazo y acciones.
2. Si el fallo es pasajero y no se ha reintentado, repite la acción una vez.
3. Si no, pide a Gemini otro plan, con la lista de lo que ya ha fallado. El código rechaza el que repita una acción fallida con los mismos datos.
4. Si no hay otro plan posible, devuelve el compromiso para que Cumplir lo cierre como fallido.

Refinar cambia el plan, nunca el objetivo ni los criterios. Si pudiera, bajaría el listón para aprobar.

La frontera con Cumplir es la que ya está publicada: recibe la clave y deja el compromiso en una de las [cuatro situaciones previstas](ciclo-de-vida-del-compromiso.md#4-lo-que-recibirá-la-ejecución).

## 7. Un ejemplo completo

«Mañana a las 10 dime cómo abre Inditex.»

| Momento | Qué ocurre |
|---|---|
| Al pedirlo | El objetivo es que el usuario sepa a qué precio ha abierto Inditex. Criterios: el precio es la apertura de ITX.MC de ese día (`cotizar`, `apertura`), el mensaje lo contiene (`enviar`, `texto`) y Telegram lo ha aceptado (`enviar`, `mensaje_id`). Hay skill para todo: Borja se compromete |
| A las 10:00 | Cumplir lo entrega. Actuar hace el plan: cotizar y enviar |
| Acción 1 | `cotizar` no contesta. Es pasajero: se reintenta |
| Acción 2 | Tampoco contesta. Refinar cambia de plan: buscar y enviar |
| Acción 3 | `buscar` devuelve la apertura con su fuente. Observar da por cumplido el primer criterio |
| Acción 4 | `enviar` devuelve el identificador del mensaje. Se cumplen los que faltaban |
| Cierre | El compromiso se borra, el plan queda como `cumplido` y Borja recuerda que lo hizo. Ha gastado cuatro acciones de ocho |

## 8. Orden de construcción

Cada fase se prueba entera antes de empezar la siguiente.

1. **Las tres primeras skills.** El catálogo, la respuesta común y `cotizar`, `calcular` y `enviar`, probadas una a una sin Actuar.
2. **Prometer solo lo que se sabe hacer.** Objetivo y criterios en Clasificar, y la regla nueva en Comprometer, con la lista de carencias.
3. **Cumplir un encargo.** Actuar, Observar y Refinar, con el ejemplo de Inditex de principio a fin.
4. **Las demás skills.** `recordar`, `buscar` y `cartera`, y los criterios en Noticias y Reflexionar.

El cambio de plan del ejemplo necesita `buscar`, que llega en la fase 4. En la fase 3 se prueba con el fallo y el reintento, y con un compromiso que acaba como fallido.

Hasta que termine la fase 3, los compromisos no se cumplen.

## 9. Casos de prueba

| Caso | Resultado esperado |
|---|---|
| Encargo que se cumple a la primera | Un plan `cumplido`, un mensaje en Telegram y el compromiso borrado |
| Un corte pasajero de Yahoo Finance | Un reintento y, si va bien, se cumple |
| Un símbolo que no existe | Fallo definitivo: no se reintenta con el mismo símbolo |
| Un precio de otro día, por ser festivo | El criterio no se cumple y no se envía como si fuera de hoy |
| Un dato que ninguna skill devuelve | Borja no se compromete, dice por qué y aparece la carencia |
| Pedir lo mismo otra vez | La misma carencia, con el contador en 2 |
| Una skill averiada | Dice que ahora no puede. No se apunta como carencia |
| Telegram rechaza el mensaje | Fallo, no cumplido |
| Make contesta «Accepted» en lugar de la skill | No se da por hecho |
| Gemini da por cumplido un criterio sin prueba | El código no lo acepta |
| Gemini propone un plan con una skill que no existe | El código lo rechaza |
| Se gastan las ocho acciones | Se cierra como fallido y se avisa al usuario |
| Vence el plazo a mitad del plan | Se cierra como caducado y se avisa al usuario |
| La ejecución se corta entre dos acciones | Se retoma sin repetir la primera |
| La ejecución se corta mientras se envía un mensaje | No se envía otra vez: queda `sin_confirmar` |
| Quinta acción del día por iniciativa propia | Espera al día siguiente. Lo que pide el usuario sigue adelante |

Cada caso se comprueba en tres sitios: la fila de `planes`, el historial de Make y, si toca, el chat de Telegram.

## 10. Por decidir

**El mensaje sin confirmar.** Si `enviar` no puede asegurar que el mensaje salió, no hay prueba para cerrar el compromiso, y repetir el envío podría duplicarlo. Hay que elegir qué hacer antes de empezar la fase 3.

## 11. Para más adelante

- **Esperar.** Preguntar y esperar la respuesta del usuario, y vigilar condiciones («avísame si Santander baja de 6 euros»). Vigilar un precio es comparar dos números y no necesita a Gemini: tendrá su propio camino, más barato. Hasta entonces, un encargo de estos es una carencia, y Borja no se compromete.
- **Subobjetivos.** Que un paso del plan sea un objetivo más pequeño, con su propio plan. Los encargos de hoy se resuelven con unas pocas acciones seguidas.
- **Reutilizar planes.** Empezar por uno que ya sirvió para un encargo parecido, como hace Voyager (Wang *et al.*, 2023). Los planes se guardan desde el primer día para tener casos cuando se construya.
- **Aprender skills.** Que el agente proponga una skill nueva a partir de las que tiene, la pruebe con casos y la incorpore, como en LATM (Cai *et al.*, 2023). Un ajuste dirá si la aprueba el usuario o entra sola. Empezará en la primera opción.

## Referencias

- Cai, T. *et al.* (2023). *Large Language Models as Tool Makers*. [arXiv:2305.17126](https://arxiv.org/abs/2305.17126)
- Höller, D. *et al.* (2019). *HDDL - A Language to Describe Hierarchical Planning Problems*. [arXiv:1911.05499](https://arxiv.org/abs/1911.05499). La descomposición jerárquica, para los subobjetivos
- Logan, B., Thangarajah, J. y Yorke-Smith, N. (2017). *Progressing Intention Progression: A Call for a Goal-Plan Tree Contest*. AAMAS 2017
- Ross, H., Mahabaleshwarkar, A. S. y Suhara, Y. (2025). *When2Call: When (not) to Call Tools*. NAACL 2025. [arXiv:2504.18851](https://arxiv.org/abs/2504.18851)
- Shinn, N. *et al.* (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning*. [arXiv:2303.11366](https://arxiv.org/abs/2303.11366). Los papeles de Actuar, Observar y Refinar
- Shoham, Y. (1993). *Agent-oriented programming*. [doi:10.1016/0004-3702(93)90034-9](https://doi.org/10.1016/0004-3702(93)90034-9). El compromiso
- Wang, G. *et al.* (2023). *Voyager: An Open-Ended Embodied Agent with Large Language Models*. [arXiv:2305.16291](https://arxiv.org/abs/2305.16291)
- Winikoff, M., Padgham, L., Harland, J. y Thangarajah, J. (2002). *Declarative & Procedural Goals in Intelligent Agent Systems*. KR 2002. [PDF](https://winikoff.github.io/pdf/kr2002.pdf)
