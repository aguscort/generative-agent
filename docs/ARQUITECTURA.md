# Arquitectura
La arquitectura del agente **Human\_proxy** ("Borja") puede conceptualizarse bajo el marco del **modelo BDI (** **Belief-Desire-Intention** **)**, el cual establece que los modelos de lenguaje no actúan como meros generadores de texto, sino como simuladores de **comunicación intencional** capaces de inferir y mantener representaciones sobre las creencias, deseos e intenciones del usuario[1].

A continuación se reescribe la arquitectura del agente integrando las bases teóricas de la literatura científica, identificando los detalles clave de su diseño actual y proponiendo vías concretas de expansión basadas en el estado del arte[6].

---

### 1\. **Perfil del Agente y Coherencia de Personalidad (** **Agent Profiling** **)**

* **Diseño actual**: El agente define su identidad ("Borja", asesor financiero de los años 90) mediante una combinación de *prompts* descriptivos (*Descriptive Personas*) e inyección periódica de resúmenes de memoria en el contexto[10].
* **Fundamentación teórica**:
  * **Ubicación latente de la personalidad**: Las representaciones semánticas de alto nivel sobre rasgos de personalidad (modelo OCEAN), ética e ideología se codifican de forma diferenciada en el **último tercio de las capas del** **decoder** del LLM[13].
  * **Auto-conciencia conductual**: Los LLMs demuestran una capacidad de *razonamiento fuera de contexto* (*Out-of-Context Reasoning* \- OOCR), lo que les permite reconocer y describir sus propias políticas de conducta y diferenciar la personalidad propia (*self*) de la de otros interlocutores sin confundirlas[16].
  * **Deriva en el discurso dinámico**: La adherencia a rasgos de personalidad en conversaciones dinámicas tiende a fluctuar debido a los cambios de contexto[19]. Asimismo, las descripciones puramente narrativas de la personalidad (*Descriptive Personas*) introducen sesgos sistemáticos hacia respuestas excesivamente positivas[12].
* **Propuestas de expansión**:
  1. **Tipificación mediante** **Tabular Personas**: Reestructurar el perfil de Borja desde descripciones narrativas libres hacia esquemas estructurados (*Tabular Personas* con atributos objetivos y subjetivos delimitados) para evitar sesgos de simulación[24][25].
  2. **Monitoreo de consistencia mediante** **Judge Agents**: Incorporar un evaluador automatizado basado en el inventario BFI (*Big Five Inventory*) para medir la deriva de personalidad durante interacciones extensas[26].

---

### 2\. **Módulo de Memoria Persistente (** **Memory-Augmented Systems** **)**

* **Diseño actual**: Implementa la arquitectura de **Stream de Memoria** (*Generative Agents*, Park et al., 2023) sobre Supabase[10][29]. Cada experiencia se almacena y se recupera calculando una puntuación combinada de **Recencia**, **Relevancia** (vía *embeddings*) e **Importancia** (evaluada de 1 a 10)[10]. Además, ejecuta un flujo periódico de **autorreflexión** para extraer conclusiones de alto nivel[10][31].
* **Fundamentación teórica**: Dentro de la taxonomía de planificación y arquitectura de agentes, este enfoque corresponde a los sistemas de **memoria augmentada basada en RAG** (*RAG-based Memory*)[32].
* **Propuestas de expansión**:
  1. **Jerarquía estilo** **MemGPT**: Implementar una gestión de memoria inspirada en los sistemas operativos, distinguiendo entre memoria principal de contexto (RAM) y almacenamiento externo persistente (Disco), permitiendo al LLM decidir cuándo recuperar o guardar información de forma autónoma[31].
  2. **Consolidación y Olvido Activo**: Integrar la **Curva del Olvido de Ebbinghaus** (*MemoryBank*) para atenuar o podar recuerdos episódicos antiguos y consolidar múltiples hechos en nodos abstractos, reduciendo el ruido en las búsquedas vectoriales[31][35].
  3. **Memoria Procedimental (** **Skill Library** **)**: Construir un banco persistente de rutinas exitosas (*Skill Memory* como en *Voyager* o *AdaPlanner*) para guardar secuencias de código de Make.com o estrategias de análisis financiero aprobadas, evitando reevaluar el procedimiento ante solicitudes idénticas[35][36].

---

### 3\. **Módulo de Planificación y Gestión de Compromisos (** **Task Planning** **)**

* **Diseño actual**: Sigue el principio de que **«planificar es comprometerse»**, derivado de la *Agent-Oriented Programming* (Shoham, 1993)[10]. Clasifica los mensajes entrantes en actos de habla (`REQUEST`, `UNREQUEST`, `INFORM`, `NINGUNO`) y registra compromisos rígidos con metadatos explícitos (acción, fecha/hora, fin, condición y símbolos)[10].
* **Fundamentación teórica**: El marco estándar de planificación exige desacoplar formalmente el **Planificador de Tareas** (*Task Planner*), el **Ejecutor del Plan** (*Plan Executor*) y el **Entorno**[8]. La literatura clasifica la planificación en cinco direcciones estratégicas[39][40]:

```
                     ┌────────────────────────────────────────┐
                     │          Evolución del Módulo          │
                     │            de Planificación            │
                     └───────────────────┬────────────────────┘
                                         │
 ┌──────────────────────┬────────────────┼──────────────────────┬──────────────────────┐
 │                      │                │                      │                      │
 ▼                      ▼                ▼                      ▼                      ▼
Task Decomposition   Multi-Plan      External Planners      Reflection &amp;          Memory-Augmented
(Divide &amp; Conquer)    Selection      (PDDL / Solvers)        Refinement               Planning
 [41, 42]          [43, 44]         [33, 45]          [33, 46]             [33, 34]

```

* **Propuestas de expansión**:
  1. **Descomposición Jerárquica (** **Task Decomposition** **)**: Evolucionar desde la clasificación puntual hacia enfoques *Decomposition-First* (como *Plan-and-Solve* o *HuggingGPT*) o descomposiciones intercaladas (*Interleaved* / *ReAct*) que desglosen peticiones complejas en un grafo de sub-objetivos antes de aceptar la tarea[36].
  2. **Búsqueda y Selección Multi-Ruta (** **Multi-Plan Selection** **)**: Implementar estructuras de pensamiento en árbol (*Tree of Thoughts* \- ToT) o en grafo (*Graph of Thoughts* \- GoT) para explorar múltiples alternativas de inversión o análisis financiero y aplicar algoritmos de búsqueda (MCTS, BFS) para seleccionar la ruta óptima antes de comprometerse[36].
  3. **Planificadores Simbólicos Externos (** **External Planners** **)**: Conectar el LLM con resolvedores lógicos formales (como lenguajes PDDL o ASP en sistemas *LLM+P*) para verificar matemáticamente que las condiciones temporales y restricciones de cartera son realizables antes de guardar el compromiso[33].

---

### 4\. **Módulo de Ejecución y Autocorrección (** **Execution &amp; Refinement** **)**

* **Diseño actual**: El escenario en segundo plano `Cumplir` se ejecuta cada 30 minutos y entrega los compromisos cuya hora ha llegado a tres escenarios, que aplican la arquitectura **Reflexion** (Shinn et al., 2023)[11]. Su diseño completo empieza en el apartado 4.1:
  * **(13) Actuar (** **Actor** **)**: Hace el plan y ejecuta sus acciones de una en una, cada una con una skill (`cotizar`, `calcular`, `enviar`, `recordar`, `buscar`, `cartera`)[11].
  * **(14) Observar (** **Evaluator** **)**: Comprueba los criterios del objetivo con la prueba que deja cada acción[11].
  * **(15) Refinar (** **Self-Reflection** **)**: Si algo falla, reintenta la acción, pide a Actuar otro plan a partir de lo que ya ha fallado o cierra el compromiso, sin cambiar el objetivo[11].
* **Fundamentación teórica**: El ciclo de refinamiento mediante retroalimentación verbal actúa como un aprendizaje por refuerzo cualitativo en el espacio de texto, donde el agente ajusta sus salidas sin modificar los pesos del modelo[33].
* **Propuestas de expansión**:
  1. **Supervisión de Trazas de Razonamiento (** **CoT Monitoring** **)**: Al utilizar modelos de razonamiento (como DeepSeek-R1 u o3-mini), es fundamental auditar la traza interna (*Chain-of-Thought*) para verificar que las explicaciones intermedias coincidan con las acciones ejecutadas, previniendo justificaciones engañosas o sesgos de alineación emergente[54].
  2. **Banco de Reflexiones Persistente (** **Long-Term Reflexion Pool** **)**: Guardar las instrucciones verbales de corrección generadas por el escenario *Refinar* en la base de datos de largo plazo de Supabase. De este modo, ante fallos recurrentes de cotización o búsqueda, el agente consultará sus errores pasados durante el paso *Actuar* y no repetirá el mismo intento fallido[31].

> [!NOTE]
> Las dos primeras fases del apartado 4.8 están construidas en Make y probadas con skills simuladas: el ciclo de ejecución y prometer solo lo que se sabe hacer. Todavía no hay ninguna skill de verdad en el catálogo, así que hoy el agente dice que no sabe hacer cualquier cosa que se le pida para más adelante. Solo acepta abstenerse de algo.
>
> Falta que el Loop pase a Comprometer el objetivo y el criterio que escribe Clasificar ([issue 34](https://github.com/aguscort/generative-agent/issues/34)) y que Noticias y Reflexionar escriban los suyos. También falta que el agente ofrezca lo más cercano a lo que no sabe hacer. Los blueprints y las fichas de Clasificar y Comprometer son todavía los anteriores a estos cambios.

<p align="center">
  <img src="../assets/proceso-ejecucion.png" width="760" alt="Proceso de ejecución. Al aceptar un encargo se fijan el objetivo y sus criterios; si a algún criterio le falta una skill que lo pruebe, el agente no se compromete, lo dice y lo apunta. Cuando llega la hora, Actuar mira si lleva una condición: si todavía no se da, el compromiso vuelve a quedar pendiente y se mira dos horas después. Si se da, o si no lleva ninguna, hace un plan con las skills disponibles y ejecuta sus acciones una a una. Observar comprueba los criterios después de cada acción: si se cumplen, el compromiso se cierra; si quedan pasos, sigue; si algo ha fallado, Refinar busca otro plan. Sin plazo, acciones ni opciones, el compromiso se cierra como fallido.">
</p>

#### 4.1. Las cinco piezas

| Pieza | Qué es | Regla |
|---|---|---|
| **Compromiso** | Lo que el agente se ha obligado a hacer | Tiene un solo objetivo. Cambiar el objetivo es cancelar el compromiso y crear otro |
| **Objetivo** | Lo que tiene que ser verdad al final | Es fijo. Lleva los criterios con los que se comprueba |
| **Plan** | Los pasos para conseguirlo | Es sustituible: si uno no sirve, se prueba otro |
| **Acción** | Un paso: usar una skill, una vez, con unos datos | Deja un resultado y una prueba |
| **Skill** | Lo que el agente sabe hacer, haya o no un encargo | Tiene una ficha que dice qué necesita y qué devuelve |

El compromiso se cierra cuando se cumplen los criterios, no cuando se acaban los pasos. Un agente puede cotizar y enviar el mensaje, y aun así haber dado el precio de ayer: ha hecho todo el plan y no ha cumplido.

Que el objetivo describa un estado y no unos pasos es lo que en la literatura se llama objetivo declarativo (Winikoff *et al.*, 2002). Que un plan se componga de acciones, y más adelante también de subobjetivos, es el *goal-plan tree* de los agentes BDI (Logan *et al.*, 2017).

#### 4.2. El objetivo y sus criterios

##### Cuándo se fijan

Al aceptar el encargo, no al empezar a ejecutarlo. Si se dejara para después, el agente descubriría que no sabe hacer algo cuando ya lo ha prometido.

No hace falta otra llamada a Gemini. Clasificar ya hace una con cada mensaje, y en ella escribe también el objetivo, el criterio propio del encargo y todos los datos que hacen falta para cumplirlo. Noticias y Reflexionar harán lo mismo en la suya.

Se guarda también la petición literal del usuario, para poder comparar lo que pidió con lo que se entendió.

##### Qué lleva un criterio

| Campo | Contenido | Ejemplo |
|---|---|---|
| `id` | Su número, con el que lo citan los pasos del plan | 2 |
| `texto` | Lo que tiene que ser verdad | El precio es el de apertura de ese día |
| `fijo` | Si lo comprueba el código o es propio del encargo | no |
| `skill`, `dato` | Con qué se comprobó, al aceptar, que se puede probar | `cotizar`, `apertura` |
| `valor` | `sin comprobar`, `se cumple` o `no se cumple` | `se cumple` |
| `prueba` | Lo que lo demuestra | ITX.MC, 60,00 EUR, 30/12/2026 |

El plan puede acabar probando un criterio con otra skill, siempre que dé el mismo dato. Lo que no cambia es el criterio.

`sin comprobar` y `no se cumple` son cosas distintas. El primero significa que todavía no se ha hecho nada que lo pruebe; el segundo, que se ha hecho y ha salido mal.

##### De dónde salen

Los criterios fijos los pone el código según la clase de encargo, y los comprueba el código. Gemini solo añade los propios de cada caso.

Los pone Comprometer al aceptar. Si no le llega ningún criterio propio, pone uno general: que lo hecho responda a lo que se pidió. Actuar solo los pone si el compromiso llega sin ellos.

| Encargo | Criterios fijos | Ejemplo de criterio propio |
|---|---|---|
| Informar | Telegram ha aceptado el mensaje, en el chat correcto | El mensaje contiene el precio de apertura |
| Investigar, estudiar | Hay una respuesta, con su fuente | Explica el efecto sobre los fondos del interlocutor |
| Preguntar | Telegram ha aceptado la pregunta, en el chat correcto | La pregunta es si ha vendido las acciones |
| Cotizar | Hay un precio del valor pedido, de la fecha pedida | |

Preguntar se cumple al hacer la pregunta. La respuesta del usuario entra después como cualquier otro mensaje.

Abstenerse no se ejecuta.

##### La hora y la condición

Todos los compromisos esperan a que llegue su hora, y de eso se ocupa Cumplir. Algunos llevan además una condición: «avísame si Santander baja de 6 euros». Cuando llega la hora hay que mirar si se da, y puede que todavía no.

La condición no es un criterio. Decide cuándo se empieza; los criterios deciden cuándo se ha terminado. Se guarda como una comparación que el código puede hacer solo:

| Campo | Contenido | Ejemplo |
|---|---|---|
| `texto` | La condición, como la dijo el usuario | Si Santander baja de 6 euros |
| `skill`, `datos` | De dónde sale el dato, y con qué se pide | `cotizar`, `SAN.MC` |
| `dato` | El dato que se mira | `precio` |
| `comparacion`, `valor` | Con qué se compara | `menor que`, 6 |

Si no se da, no ha fallado nada. El compromiso vuelve a quedar pendiente, con una hora nueva, y se mira otra vez más tarde. Si pasa una semana sin que se dé, caduca y el agente lo dice.

Mirar un precio no necesita a Gemini. Una condición que no se pueda reducir a una comparación («si el BCE baja los tipos») se mira con `buscar` y Gemini, una sola vez al día.

#### 4.3. Las skills

##### La ficha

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

##### La respuesta común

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

##### Cómo se elige

Hacia atrás, desde los criterios: qué dato prueba cada uno y qué skill devuelve ese dato. Si hay varias, se prefiere la de mejor fuente y menor coste.

Gemini propone la skill y el dato de cada criterio, o dice `ninguna`. El código lo comprueba en el catálogo: la skill existe, está activa y su ficha devuelve ese dato. Se hace dos veces. La primera, al aceptar: Gemini escribe en Clasificar todo lo que hace falta para el encargo, de principio a fin, y qué skill da cada cosa, y Comprometer lo comprueba. La segunda, en Actuar al planear, porque desde que se aceptó el encargo una skill puede haberse averiado. Lo que no da ninguna es una carencia. Si un criterio fijo necesita un dato que ninguna skill activa devuelve, el código lo apunta aunque Gemini no lo haya visto. La comprobación no se deja al modelo porque los modelos fallan a menudo al reconocer que no tienen la herramienta que hace falta (Ross *et al.*, 2025).

##### Qué pasa si falta una

| Situación | Qué hace el agente |
|---|---|
| Ninguna skill devuelve ese dato | No se compromete, lo dice y lo apunta en la lista de carencias |
| La skill existe, pero no devuelve ese dato | Lo mismo: es una carencia de esa skill |
| La skill está averiada | No se compromete y dice que ahora no puede. No es una carencia |

Cuando puede, ofrece lo más cercano: «Puedo darte el precio de las 10 y el cierre de ayer, pero no la apertura. ¿Te vale?».

Si el encargo era del usuario, se lo dice en la misma respuesta: Clasificar ya la redacta sabiendo lo que el agente sabe hacer. Si aun así Clasificar diera por bueno algo que no lo es, Comprometer lo rechaza y el Loop cambia la respuesta. Si era una decisión propia, solo lo apunta. La lista lleva un contador de las veces que se ha echado en falta cada cosa, y sirve para decidir qué construir después.

En esta versión el catálogo es fijo: las skills se construyen a mano y el agente las usa.

##### El catálogo de partida

| Skill | Sirve para | Efecto | Qué le falta |
|---|---|---|---|
| `cotizar` | Saber el precio de un valor | lee | Devolver la apertura, que Yahoo Finance ya da en la misma respuesta. Cambiar su token propio por la clave de Make |
| `calcular` | Hacer una cuenta exacta | lee | Salir de Actuar a su propio escenario |
| `enviar` | Escribir al usuario, para informarle o preguntarle | escribe | Activarse, separar el identificador del mensaje, que hoy va dentro de un texto, y cambiar su token propio por la clave de Make |
| `recordar` | Buscar en la memoria | lee | La respuesta común. Se apoya en [Recuperar](../escenarios/05-recuperar) |
| `buscar` | Buscar en internet | lee | Salir de Actuar y devolver la fuente como dato aparte |
| `cartera` | Leer la cartera del usuario | lee | Salir de Actuar, y un escenario que rellene el almacén |

#### 4.4. Los límites

| Límite | Valor inicial | Qué evita |
|---|---|---|
| **Plazo** | Informar, preguntar y cotizar, el mismo día. Investigar y estudiar, dos días. Con condición, una semana | Hacer algo cuando ya no sirve |
| **Acciones** | Ocho por compromiso, contando las de todos sus planes | Gastar sin fin en un encargo |
| **Condición** | Se mira cada dos horas, dentro del horario del agente. Si necesita a Gemini, una vez al día | Gastar en algo que aún no ha ocurrido |
| **Planes** | Cuatro por compromiso, y como mucho dos que no se puedan hacer | Cambiar de plan sin fin |
| **No repetir** | Una acción no se repite con los mismos datos, haya fallado o haya salido bien. Si el fallo es pasajero, se reintenta una vez | Insistir en lo que no funciona |
| **Un solo mensaje** | Si ya se ha escrito al usuario y falta la prueba de algún criterio, se cierra. No se hace otro plan | Mandarle lo mismo varias veces |
| **Iniciativa propia** | Cuatro acciones al día para lo que decide el agente por su cuenta | Que las noticias dejen sin créditos a lo que pide el usuario |

Las ocho acciones son del compromiso, no del plan. Si cada plan nuevo empezara a contar de cero, no habría límite. Los tres intentos de Cumplir se mantienen, pero solo para las ejecuciones que se cortan sin terminar.

Mirar una condición no gasta acciones ni intentos. Si los gastara, un encargo que vale una semana se cerraría como fallido el primer día.

El plazo del mismo día acaba a las 20:30, y nunca antes de dos horas después del momento del compromiso. Las decisiones propias que no quepan en el tope del día pasan al siguiente, si su plazo lo permite.

Los valores son un punto de partida. Esto gastó el ciclo en las pruebas del 30 de diciembre de 2026, sin contar lo que gaste cada skill:

| Qué | Créditos de Make |
|---|---|
| Reconocer que no sabe hacer algo, apuntarlo y cerrarlo | 32 |
| Hacer un plan | 12 |
| Dar un paso y comprobarlo | 20 |
| Juzgar los criterios propios, cerrar y recordar | 23 |
| Mirar una condición que todavía no se da | 10 |

Un encargo de dos pasos cumplido a la primera gasta unos 68, más las dos skills. Mirar una condición cada dos horas, unos 60 al día, más la skill.

#### 4.5. Qué se guarda

##### En el almacén Compromisos

Se añaden cinco campos a los que ya tenía:

| Campo | Contenido |
|---|---|
| `peticion` | Lo que dijo el usuario, literal. Vacío en las decisiones propias |
| `objetivo` | Lo que tiene que ser verdad, en una frase |
| `criterios` | Los criterios del apartado 4.2, en JSON |
| `gastadas` | Acciones hechas hasta ahora |
| `motivo` | Por qué no se ha podido cumplir. Lo escribe Refinar al cerrarlo, y Cumplir lo guarda en la memoria y se lo dice al usuario |

`condicion`, que era un texto, lleva los campos del apartado 4.2, en JSON. En las abstenciones sigue siendo un texto. `fin` lo lleva todo compromiso, salvo las abstenciones. El campo `plan` ya no se usa.

##### En Supabase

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

**`carencias`**, lo que se ha echado en falta: qué dato, para qué, qué encargo se quedó sin hacer, cuántas veces y desde cuándo. El mismo encargo no se cuenta dos veces.

Los escenarios no leen ni escriben en estas tablas directamente, sino con funciones de la base de datos:

| Función | Quién la usa | Qué hace |
|---|---|---|
| `ejecucion_leer` | Comprometer, Actuar, Observar y Refinar | Devuelve de una vez el último plan, los anteriores, el catálogo y las carencias |
| `plan_guardar` | Actuar, Observar y Refinar | Guarda un plan y apunta lo que ha faltado |
| `catalogo_leer` | Clasificar | Devuelve las skills que funcionan, las averiadas y las carencias, escritas para el prompt |
| `carencias_de_mensaje` | Clasificar | Apunta lo que faltaba para un encargo que ha contestado que no sabe hacer |
| `carencias_apuntar` | Comprometer, y por dentro las otras dos que apuntan | Suma uno a lo que ya se había echado en falta y añade lo nuevo |

#### 4.6. Qué hace cada escenario

| Escenario | Qué cambia |
|---|---|
| [Clasificar](../escenarios/09-clasificar) | Lee el catálogo antes de contestar. Si el agente no sabe hacer lo que le piden, lo dice en la respuesta y apunta lo que falta. Si sabe, devuelve también el objetivo, el criterio propio y los datos que hacen falta, cada uno con su skill. Si hay condición, la devuelve como comparación |
| [Noticias](../escenarios/12-noticias), [Reflexionar](../escenarios/04-reflexionar) | Lo mismo, para lo que deciden por su cuenta. Pendiente: hoy Comprometer les pone los criterios fijos y rechaza lo que no se sabe hacer |
| [Comprometer](../escenarios/08-comprometer) | Una regla nueva: cada dato que hace falta, y el de la condición si la lleva, lo devuelve una skill activa. Si no, rechaza y apunta la carencia. Pone los criterios fijos y el plazo |
| [Cumplir](../escenarios/10-cumplir) | Guarda y comunica la razón real por la que no se ha cumplido un compromiso. Pendiente: aplicar el tope diario de la iniciativa propia |
| [Actuar](../escenarios/13-actuar) | Mira la condición, hace el plan y ejecuta la acción siguiente |
| [Observar](../escenarios/14-observar) | Comprueba los criterios y decide cómo seguir |
| [Refinar](../escenarios/15-refinar) | Reintenta, pide otro plan o cierra |
| **Un escenario por skill** | Hace una sola cosa y contesta con la respuesta común |

##### Actuar

1. Recibe la clave y lee el compromiso y su plan en curso.
2. Si no hay plan y el compromiso lleva una condición, la mira. Si no se da, lo devuelve a `pendiente` con una hora nueva y los intentos a cero, y termina ahí. Si se da, el dato que lo prueba queda disponible para el plan.
3. Si no hay plan, Gemini lo hace con el objetivo, los criterios y el catálogo. El código comprueba que todas las skills existen y están activas, que cada criterio tiene un paso que lo cubre y que los pasos caben en las acciones que quedan.
4. Toma el primer paso pendiente, prepara sus datos con los resultados anteriores, lo marca `en marcha` y llama a la skill. Es una sola llamada para todas, con la dirección que da el catálogo.
5. Apunta el resultado, suma una acción y llama a Observar.

Si la ejecución se corta, Cumplir la retoma a la media hora y Actuar continúa sin repetir los pasos hechos. Si encuentra uno `en marcha`, es que el corte llegó antes de apuntar el resultado: si la skill solo lee, lo repite; si escribe al usuario, lo trata como `sin_confirmar`.

##### Observar

1. Da valor a los criterios que la última acción puede probar. Los fijos los comprueba el código. Los demás, Gemini, que tiene que citar la prueba. El código comprueba que la cita está, letra por letra, en lo que han devuelto las skills.
2. Decide:

| Situación | Qué hace |
|---|---|
| Todos los criterios se cumplen | Cierra el plan y el compromiso, y guarda en la memoria lo que se ha conseguido |
| Faltan criterios y quedan pasos | Llama a Actuar para el siguiente |
| Una acción ha fallado, un criterio no se cumple o no quedan pasos | Llama a Refinar |

Observar no puede dar por cumplido un criterio sin prueba, aunque Gemini lo diga.

##### Refinar

1. Comprueba si quedan plazo y acciones.
2. Si el fallo es pasajero y no se ha reintentado, repite la acción una vez.
3. Si no, da el plan por sustituido y llama a Actuar, que hace otro con la lista de lo que ya ha fallado. Así los planes se hacen y se comprueban en un solo sitio.
4. Si no hay otro plan posible, apunta el motivo en el compromiso y lo devuelve para que Cumplir lo cierre como fallido. El motivo lo guarda en la memoria Cumplir, para que no quede dos veces.

Refinar cambia el plan, nunca el objetivo ni los criterios. Si pudiera, bajaría el listón para aprobar.

La frontera con Cumplir es la que ya está publicada: recibe la clave y deja el compromiso en una de las [cuatro situaciones previstas](ciclo-de-vida-del-compromiso.md#4-lo-que-recibirá-la-ejecución).

#### 4.7. Un ejemplo completo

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

#### 4.8. Orden de construcción

Cada fase se prueba entera antes de empezar la siguiente.

1. **El ciclo.** Actuar, Observar y Refinar, con las tablas `skills`, `planes` y `carencias`. El catálogo está vacío a propósito: lo primero que tiene que hacer bien el agente es reconocer lo que no sabe hacer. Los demás casos se prueban con una skill simulada.
2. **Prometer solo lo que se sabe hacer.** Objetivo, criterios y condición en Clasificar, y la regla nueva en Comprometer, con la lista de carencias. Desde aquí el agente dice que no sabe hacer algo en el momento en que se le pide. Queda el [issue 34](https://github.com/aguscort/generative-agent/issues/34), que tiene que estar resuelto antes de activar la primera skill: sin él se rechazan los encargos con condición.
3. **Las tres primeras skills.** `cotizar`, `calcular` y `enviar`, con la respuesta común, probadas primero una a una y después con el ejemplo de Inditex, un encargo con condición sobre un precio y una pregunta.
4. **Las demás skills.** `recordar`, `buscar` y `cartera`, las condiciones que se miran con `buscar` y los criterios en Noticias y Reflexionar.

Hasta que termine la fase 3, los compromisos no se cumplen.

#### 4.9. Casos de prueba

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
| Una condición que no se da | Vuelve a `pendiente` dos horas después, sin gastar acciones ni intentos y sin llamar a Gemini |
| Una condición que se da | Un mensaje en Telegram con el dato, y el compromiso borrado |
| Una condición que no se da en una semana | Se cierra como caducado y se avisa al usuario |
| Una condición con un dato que ninguna skill devuelve | Borja no se compromete y aparece la carencia |
| «Pregúntame el viernes si he vendido» | La pregunta llega el viernes, el compromiso se cierra y la respuesta entra como un mensaje más |
| La ejecución se corta entre dos acciones | Se retoma sin repetir la primera |
| La ejecución se corta mientras se envía un mensaje | No se envía otra vez: queda `sin_confirmar` |
| Quinta acción del día por iniciativa propia | Espera al día siguiente. Lo que pide el usuario sigue adelante |

Cada caso se comprueba en tres sitios: la fila de `planes`, el historial de Make y, si toca, el chat de Telegram.

#### 4.10. Por decidir

**El mensaje sin confirmar.** Si `enviar` no puede asegurar que el mensaje salió, no hay prueba para cerrar el compromiso, y repetir el envío podría duplicarlo. Hay que elegir qué hacer antes de terminar la fase 3. Mientras tanto no se repite: el compromiso se cierra como fallido y la memoria dice que no se sabe si llegó.

#### 4.11. Para más adelante

- **Preguntar a mitad de un plan.** Que el agente se pare, pida al usuario un dato que le falta y siga con la respuesta. En esta versión puede hacer una pregunta como encargo, pero no detener otro encargo para hacerla.
- **Distinguir «no sé» de «no tengo».** Saber leer la cartera no sirve si está vacía. Hoy la skill fallaría y el compromiso se cerraría como fallido. Lo correcto es pedir al usuario lo que falta.
- **Subobjetivos.** Que un paso del plan sea un objetivo más pequeño, con su propio plan. Los encargos de hoy se resuelven con unas pocas acciones seguidas.
- **Reutilizar planes.** Empezar por uno que ya sirvió para un encargo parecido, como hace Voyager (Wang *et al.*, 2023). Los planes se guardan desde el primer día para tener casos cuando se construya.
- **Aprender skills.** Que el agente proponga una skill nueva a partir de las que tiene, la pruebe con casos y la incorpore, como en LATM (Cai *et al.*, 2023). Un ajuste dirá si la aprueba el usuario o entra sola. Empezará en la primera opción.

#### 4.12. Referencias de la ejecución

- Cai, T. *et al.* (2023). *Large Language Models as Tool Makers*. [arXiv:2305.17126](https://arxiv.org/abs/2305.17126)
- Höller, D. *et al.* (2019). *HDDL - A Language to Describe Hierarchical Planning Problems*. [arXiv:1911.05499](https://arxiv.org/abs/1911.05499). La descomposición jerárquica, para los subobjetivos
- Logan, B., Thangarajah, J. y Yorke-Smith, N. (2017). *Progressing Intention Progression: A Call for a Goal-Plan Tree Contest*. AAMAS 2017
- Ross, H., Mahabaleshwarkar, A. S. y Suhara, Y. (2025). *When2Call: When (not) to Call Tools*. NAACL 2025. [arXiv:2504.18851](https://arxiv.org/abs/2504.18851)
- Shinn, N. *et al.* (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning*. [arXiv:2303.11366](https://arxiv.org/abs/2303.11366). Los papeles de Actuar, Observar y Refinar
- Shoham, Y. (1993). *Agent-oriented programming*. [doi:10.1016/0004-3702(93)90034-9](https://doi.org/10.1016/0004-3702(93)90034-9). El compromiso
- Wang, G. *et al.* (2023). *Voyager: An Open-Ended Embodied Agent with Large Language Models*. [arXiv:2305.16291](https://arxiv.org/abs/2305.16291)
- Winikoff, M., Padgham, L., Harland, J. y Thangarajah, J. (2002). *Declarative & Procedural Goals in Intelligent Agent Systems*. KR 2002. [PDF](https://winikoff.github.io/pdf/kr2002.pdf)

---

### 5\. **Orquestación y Arquitectura Multi-Agente (** **Multi-Agent Systems** **)**

* **Diseño actual**: SISTEMA Monolítico/Centralizado basado en 20 escenarios de Make.com organizados de forma secuencial mediante *webhooks*[11][59].
* **Fundamentación teórica**: Los sistemas multi-agente basados en LLM se estructuran según cuatro patrones de comunicación: *Jerárquico/Layered*, *Descentralizado*, *Centralizado* y *Pool de Mensajes Compartido* (*Shared Message Pool*)[59].

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Estructuras de Comunicación                      │
├───────────────────┬──────────────────┬─────────────────┬───────────────┤
│   Hierarchical    │   Decentralized  │   Centralized   │ Shared Message│
│     (Layered)     │   (Peer-to-Peer) │   (Coordinator) │      Pool     │
│       [61]       │       [61]      │      [61]      │     [63]     │
└───────────────────┴──────────────────┴─────────────────┴───────────────┘

```

* **Propuestas de expansión**:
  1. **Implementación de un** **Shared Message Pool** **(estilo MetaGPT)**: Sustituir las llamadas circulares entre escenarios por un bus central de eventos donde distintos sub-agentes especializados (p. ej., *Agente Analista Macro*, *Agente de Gestión de Riesgos*, *Agente de Ejecución*) publiquen y suscriban mensajes según sus perfiles[61][62].
  2. **Mecanismos de Debate Multilateral (** **Multi-Agent Debate** **)**: Introducir discusiones entre un agente proponente de inversiones y un agente auditor de riesgos antes de emitir recomendaciones financieras al usuario, lo que incrementa la factibilidad de los análisis y reduce las alucinaciones[63][64].
