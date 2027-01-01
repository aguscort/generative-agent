# Cómo funciona Borja

Se trata de un bot de Telegram como parte de un MVP que implemente diferentes ideas importantes en la creación de agentes de IA. El personaje es **Borja**, un asesor financiero. Borja recuerda lo que le cuentas, se forma una opinión sobre ti con el tiempo, sigue la actualidad financiera y se compromete a lo que le pides. No hay comandos: se le escribe con naturalidad, y cada conversación tiene su propia memoria.

Está construido en Make.com sobre tres ideas, cada una tomada de un trabajo de investigación:

| Parte | Pregunta que resuelve | Se basa en |
| --- | --- | --- |
| [Memoria](#2-memoria) | ¿Qué sabe Borja y qué recuerda en cada momento? | Park *et al.* (2023), *Generative Agents* |
| [Planificación](#3-planificación) | ¿A qué se compromete y cuándo? | Shoham (1993), *Agent-oriented programming* |
| [Ejecución](#4-ejecución) | ¿Cómo cumple lo que ha prometido? | Shinn *et al.* (2023), *Reflexion* |

La memoria vive en Supabase, los compromisos en un almacén de datos de Make y el lenguaje lo ponen Gemini y Claude.

> [!NOTE]
> La memoria y la planificación funcionan. La ejecución, que es la parte que cumple los compromisos, está construida, pero solo tiene una herramienta, la de escribirte, y todavía no lee los compromisos que se apuntan con la planificación nueva. Lo que aquí se dice de las demás es su diseño, no algo que Borja haga ya.
>
> El detalle técnico está en [DOCUMENTACION.md](DOCUMENTACION.md) y en la ficha de cada escenario.

## 1. Qué hace

| | Qué hace Borja |
| --- | --- |
| **Recuerda** | Guarda cada mensaje y, antes de responder, recupera lo que viene al caso. |
| **Reflexiona** | De vez en cuando saca conclusiones de lo vivido y las guarda como recuerdos nuevos. |
| **Se compromete** | Si le pides algo («recuérdame el lunes que llame al banco»), piensa cómo lo haría y solo acepta si sabe hacerlo. Si no, te dice qué le falta. Si le liberas de algo («olvida lo del lunes»), lo anula. |
| **Lleva la cuenta de lo que debe** | Cada media hora repasa los compromisos cuya hora ha llegado y cierra los que han terminado. Si uno caduca o falla, lo recuerda y, si te lo había prometido, te lo dice. Si se repite, apunta la vez siguiente. |
| **Habla con su voz** | Todo lo que te dice pasa por un solo sitio, que le pone su personalidad sin cambiar lo que se ha decidido. |
| **Lee la prensa** | Cada día laborable, a las 5:00, lee los titulares económicos y se compromete a hacer algo por los que te interesan: escribirte, informarse mejor o actuar más adelante. |
| **Cumple** *(en construcción)* | Hace lo que ha prometido con sus herramientas. Hoy solo tiene la de escribirte; faltan cotizar, calcular con código, buscar en la web, recordar y consultar tu cartera. |

Las tres partes trabajan juntas: lo que dices entra en la memoria y en la planificación; la planificación deja compromisos; la ejecución los cumple, y lo que hace vuelve a la memoria.

```mermaid
flowchart LR
    U([Tu mensaje]) --> M["Memoria<br/>recordar y reflexionar"]
    U --> P["Planificación<br/>hacer un plan y comprometerse"]
    M -- conclusiones que exigen actuar --> P
    P --> C[("Compromisos")]
    C --> E["Ejecución<br/>cumplir"]
    E -- lo que hace y aprende --> M
    E --> T([Mensaje de Borja])
```

## 2. Memoria

**Para qué sirve.** Para que Borja se comporte de forma coherente con lo que ha vivido: que no te pregunte dos veces lo mismo, que recuerde tu cartera y que su opinión sobre ti cambie con el tiempo.

**La idea.** Toda la experiencia del agente se guarda en un único registro, como un diario: cada entrada es un recuerdo escrito en lenguaje natural. Lo difícil no es guardar, sino elegir qué recordar en cada momento. Para eso cada recuerdo lleva tres medidas:

- **Recencia:** cuánto hace que se usó por última vez. Se desvanece con las horas.
- **Importancia:** de 1 (un saludo) a 10 (una pérdida importante, una queja seria por el trato). La puntúa Gemini al guardar el recuerdo. En el trabajo original mide cuánto marca el recuerdo, sea del tema que sea; aquí, cuánto cambia tu economía o vuestra relación.
- **Relevancia:** cuánto se parece a lo que se está hablando. Se calcula con su *vector*, una representación numérica del significado que permite buscar por parecido.

**Cómo funciona.**

1. **Memorizar.** Todo entra por un único escenario, (3) Memorizar: tus mensajes, las respuestas de Borja, lo que le pides con lo que decidió y cómo acabó, y sus reflexiones. Cada recuerdo se guarda en Supabase con su importancia y su vector. Los fallos técnicos van a otra tabla, porque no son algo que Borja haya vivido.
2. **Recuperar.** Ante una pregunta, (5) Recuperar suma las tres medidas y devuelve los recuerdos con mejor puntuación. La cuenta la hace la base de datos, no el modelo.
3. **Reflexionar.** Cuando se acumula bastante importancia sin procesar, (4) Reflexionar se hace hasta tres preguntas sobre ti, tu economía o cómo lo ha hecho, busca los recuerdos que vienen al caso y guarda como mucho dos conclusiones que los citan. Las conclusiones son también recuerdos, así que pueden alimentar reflexiones posteriores.
4. **Aprender a tratarte.** Con lo que Recuperar ha encontrado y lo último que habéis hablado, (7) Resumen del agente apunta qué le conviene a Borja para tratarte mejor, sin cambiar su carácter. Hace un solo cambio cada vez, como mucho cada 7 días.
5. **Olvidar.** (6) Olvidar borra cada día las observaciones que llevan más de 15 días sin usarse, importan poco, ya se han reflejado y no sostienen ninguna conclusión. Lo que le has pedido no lo olvida nunca.

**Referencia.** Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P. y Bernstein, M. S. (2023). *Generative Agents: Interactive Simulacra of Human Behavior*. UIST '23. [arXiv:2304.03442](https://arxiv.org/abs/2304.03442). Apartados 4.1 (memoria y recuperación) y 4.2 (reflexión).

## 3. Planificación

**Para qué sirve.** Para que Borja decida qué va a hacer y cuándo, y para que solo prometa lo que sabe hacer.

**La idea.** Planificar es comprometerse. Un compromiso es la obligación de hacer algo en un momento dado, ante alguien o ante uno mismo; cuando es ante uno mismo, es una decisión. «Te recuerdo el lunes a las 9 que llames al banco» es un compromiso con un momento, un destinatario y un contenido. Borja no improvisa promesas: antes de aceptar hace un plan, y solo acepta si tiene con qué cumplirlo.

**De lo que pides a un plan.** Son tres pasos:

1. **Entender la petición.** (9) Clasificar decide si tu mensaje pide algo, anula algo o solo espera una contestación. Si pide algo, lo escribe como un compromiso que se entiende solo: con las fechas enteras, con lo que aclara la conversación y con lo que has dejado sin concretar a la vista, como preguntas.
2. **Hacer el objetivo y el plan.** (8) Comprometer escribe qué habrá ocurrido al final, con las preguntas que sirven para comprobarlo, y todos los pasos para llegar ahí, sepa Borja darlos o no. Lo que siga sin concretar se resuelve en esos pasos: averiguarlo o preguntártelo.
3. **Ver si sabe hacerlo.** Cada paso pide una herramienta. Un código, no el modelo, comprueba si Borja la tiene. Si falta alguna, rechaza la petición y te dice qué no sabe hacer.

**De dónde salen los compromisos.**

| Fuente | Cómo |
| --- | --- |
| **Lo que pides** | (9) Clasificar enuncia el compromiso y el Loop se lo pasa a (8) Comprometer. |
| **La prensa** | (12) Noticias elige cada día laborable hasta tres titulares que te interesen y saca de cada uno un compromiso. |
| **Sus reflexiones** | Si una conclusión le exige actuar, (4) Reflexionar le pide a Comprometer que se comprometa consigo mismo. |

**Las reglas.** Comprometer acepta un compromiso solo si se cumplen todas:

1. Tiene menos de **10 pendientes con ese usuario**.
2. No repite un compromiso que ya tiene. Lo mismo para dos días distintos son dos compromisos.
3. Tiene todas las herramientas que pide su plan.

Cuándo hay que hacerlo va escrito en el propio compromiso. Si no lo dices y se puede hacer ya, es para hoy; si hay que esperar a que pase algo, vale una semana.

**Qué te contesta.** Aceptada, rechazada o anulada, toda petición tiene una respuesta con su razón. Comprometer la escribe en neutro y el Loop te la manda por medio de (17) Enviar, que le pone la voz de Borja. Un código comprueba que por el camino no se ha perdido ni añadido ningún dato.

**Qué recuerda.** La petición, la decisión y el plan quedan en la memoria como un solo recuerdo. Por eso puedes preguntarle qué le has pedido esta semana, por qué no aceptó algo o qué le falta por aprender.

**Cómo terminan.** Un compromiso se anula cuando dices que ya no hace falta, caduca cuando pasa su plazo, falla tras tres intentos o se cumple. En todos los casos se borra del almacén y lo que pasó queda en la memoria. Si se repite, (10) Cumplir apunta la vez siguiente. El recorrido completo está en [ciclo-de-vida-del-compromiso.md](ciclo-de-vida-del-compromiso.md).

**Referencia.** Shoham, Y. (1993). *Agent-oriented programming*. Artificial Intelligence, 60(1), 51–92. [doi:10.1016/0004-3702(93)90034-9](https://doi.org/10.1016/0004-3702(93)90034-9). De ahí salen el estado mental del agente (creencias, capacidades y compromisos), las reglas de compromiso, los actos de pedir (REQUEST) y liberar (UNREQUEST) y el ciclo del intérprete AGENT-0.

## 4. Ejecución

**Para qué sirve.** Para que Borja cumpla lo que ha prometido y compruebe que lo ha logrado antes de darlo por hecho.

**La idea.** Cada compromiso tiene un objetivo, que es lo que tiene que ser verdad al final, con los criterios que lo comprueban. Para conseguirlo, Borja hace un plan con las skills que tiene, que son las cosas que sabe hacer. El plan puede cambiar; el objetivo, no. Ningún compromiso se da por cumplido por haber acabado los pasos: hace falta una prueba de cada criterio.

> [!NOTE]
> Actuar, Observar y Refinar están construidos, pero solo hay una skill, `enviar`. Hoy Borja acepta lo que consiste en decirte o preguntarte algo, como un recordatorio, y rechaza lo demás. Actuar tampoco usa todavía el plan que hace Comprometer: hace otro cuando llega la hora. El detalle técnico está en la [sección 4 de ARQUITECTURA.md](ARQUITECTURA.md#41-las-cinco-piezas).

**Cómo funciona.** Cada media hora, (10) Cumplir toma los compromisos cuya hora ha llegado. Antes de nada reserva cada uno, para no hacerlo dos veces, y se lo pasa a tres escenarios que se llaman en cadena. En el ejemplo se supone que Borja ya tiene las herramientas que le faltan:

| Escenario | Papel | Ejemplo con «Mañana a las 10 dime cómo abre Inditex» |
| --- | --- | --- |
| **Actuar** | Hace el plan y da un solo paso cada vez, con una skill: cotizar, recordar, buscar, calcular, consultar la cartera o enviar un mensaje | Primero cotiza Inditex; después te envía el mensaje |
| **Observar** | Comprueba los criterios: con código los que se puedan, y con Gemini el resto | Ve que el precio es el de apertura y pide el paso siguiente; luego ve que Telegram aceptó el mensaje y lo da por cumplido |
| **Refinar** | Si algo falla, reintenta, pide otro plan sin repetir lo que ya falló o cierra | Si Yahoo Finance no contesta, busca la apertura en internet |

Algunos compromisos llevan además una condición, como «avísame si Santander baja de 6 euros». Cuando llega su hora, Actuar mira primero si se da. Si todavía no, el compromiso vuelve a quedar pendiente y se mira otra vez dos horas después, durante una semana como máximo. Mirar no cuenta como acción.

Cada compromiso admite como mucho ocho acciones, contando las de todos sus planes, y tiene un plazo. Los mensajes solo van al destinatario del compromiso, y ningún paso puede crear compromisos nuevos.

La ejecución no cierra el compromiso: dice cómo ha ido, y (10) Cumplir lo cierra, lo recuerda y, si hace falta, te lo cuenta.

**Referencia.** Shinn, N. *et al.* (2023). *Reflexion: Language Agents with Verbal Reinforcement Learning*. NeurIPS 2023. [arXiv:2303.11366](https://arxiv.org/abs/2303.11366). Su arquitectura tiene los mismos tres papeles:

| Reflexion | Human_proxy |
| --- | --- |
| Actor: da los pasos | Actuar |
| Evaluador: juzga el resultado | Observar |
| Autorreflexión: convierte el fallo en una instrucción para el intento siguiente | Refinar |

## 5. Borja frente al estado del arte

Esta sección sitúa Human_proxy, área por área, frente a las técnicas recientes de la investigación sobre agentes. No es una hoja de ruta aprobada, sino un mapa de lo que separa al proyecto de esas técnicas y de lo que costaría acercarse a cada una.

| Área | Qué hace Borja | Qué propone la investigación | Distancia |
| --- | --- | --- | --- |
| [Personalidad](#personalidad) | Una descripción fija y breve, y aparte lo que ha aprendido sobre cómo tratar a su interlocutor | Un núcleo estable de atributos y la medición de la coherencia con jueces | Media: el núcleo fijo es solo prosa y no se mide la deriva |
| [Memoria](#memoria) | Registro único de recuerdos, reflexión por umbral y olvido de lo que no se usa | Memoria jerárquica, olvido gradual según el uso, habilidades reutilizables y grafos | Media: la base es la misma; falta la reutilización de lo que ha funcionado |
| [Planificación](#planificación) | Plan explícito antes de comprometerse, evaluación de cada paso y replanificación | Exploración de varias alternativas y planificadores formales | Baja en lo útil para este dominio |
| [Herramientas](#herramientas) | Un escenario de Make por skill; el cálculo con código | Código como acción universal y protocolo MCP | Media: Make ya ofrece un servidor MCP |
| [Orquestación](#orquestación) | Escenarios de Make que se invocan entre sí como funciones | Marcos en código con ejecución duradera y varios agentes | Alta, y no siempre conviene recorrerla |
| [Evaluación](#evaluación) | Pruebas manuales | Baterías de evaluación automáticas | Alta |

### Personalidad

La identidad de Borja tiene dos partes. La fija es una descripción breve del personaje, escrita a mano y guardada en la Caché. La otra es lo que ha aprendido sobre cómo tratar a su interlocutor en cada chat: cinco aprendizajes como máximo, que el escenario Resumen del agente actualiza a partir de los recuerdos y de la conversación.

En Generative Agents, el resumen describe también los rasgos del agente, sacados de su memoria. Aquí se dejó de hacer porque favorecía la deriva: si Borja se comportaba mal unos días, el resumen lo apuntaba como si fuera su carácter. Ahora Gemini no recibe la descripción ni escribe sobre ella, y solo puede hacer un cambio cada vez en lo aprendido.

La voz se la pone Enviar, que solo usa la descripción. Lo aprendido llega a la conversación por otro lado: Recuperar se lo devuelve al Loop, y Clasificar lo tiene en cuenta al decidir qué contestar.

Sobre la coherencia de la personalidad hay tres líneas de trabajo, y ninguna dice exactamente lo que se le suele atribuir.

| Hallazgo | Alcance |
| --- | --- |
| **Deriva de la persona.** Un modelo deja de seguir la personalidad de su *system prompt* en unas ocho rondas de diálogo. Los autores lo atribuyen, como hipótesis, a que la atención al *system prompt* decae a medida que crece la conversación (Li *et al.*, 2024). | Afecta a conversaciones largas dentro de una misma llamada. Proponen dos remedios: *split-softmax*, que actúa sobre la atención del modelo y no se puede usar con Gemini desde Make, y la repetición del *system prompt*. |
| **Personas descriptivas y tabulares.** Cuanto más texto genera el LLM al crear perfiles sintéticos, más sesgada sale la población simulada (Li *et al.*, 2025). | El artículo trata de simular poblaciones para encuestas y elecciones, no de mantener el carácter de un agente. Los perfiles tabulares quedan entre los perfiles sin texto generado y los descriptivos, y el artículo no recomienda ninguno. |
| **Jueces de personalidad.** Otro modelo infiere los rasgos de los cinco grandes factores (Big Five u OCEAN) a partir de lo que dice el agente, con entrevistas psicológicas (InCharacter) o con debates entre agentes (*Can LLM Agents Maintain a Persona in Discourse?*). | Son métodos de evaluación posterior, no controles en tiempo real. Su fiabilidad varía por rasgo: en la extraversión, por ejemplo, los jueces coinciden poco. |

Separar lo que Borja es de lo que Borja sabe ya está hecho a medias. Lo que falta es convertir la descripción en una ficha estructurada, con su papel, su tono, sus límites y sus niveles OCEAN. Para comprobar que lo consigue bastaría un juez diario. Despertador llamaría a un escenario que puntuara los mensajes de Borja del día frente a los rasgos de la ficha y que, si encontrara una desviación, escribiera una observación que Reflexionar pudiera usar. Hacerlo en tiempo real duplicaría las llamadas a Gemini por mensaje, y la fiabilidad actual de estos jueces no lo justifica.

### Memoria

Todos los recuerdos de Borja están en una única tabla en Supabase, el *memory stream* de Generative Agents. Cada recuerdo se puntúa por recencia, importancia y relevancia, y la importancia mide cuánto cambia la economía del usuario o su relación con Borja. Cuando la importancia acumulada de las observaciones sin reflejar llega a 30, Reflexionar extrae conclusiones y las guarda como recuerdos nuevos. Olvidar, por su parte, borra cada día las observaciones de importancia menor que 4 que llevan más de 15 días sin usarse, ya se han reflejado y no están citadas en ninguna conclusión.

La investigación ha propuesto otras formas de organizar la memoria de un agente, con un encaje muy desigual en este proyecto.

| Técnica | Qué hace | Encaje en Human_proxy |
| --- | --- | --- |
| **Memoria jerárquica** (MemGPT) | Trata el contexto del modelo como memoria de trabajo y el almacenamiento como disco. El propio agente decide, con llamadas a funciones, qué sube al contexto y qué guarda. | Bajo. Recuperar ya decide qué entra en cada llamada, con una fórmula fija. Ceder esa decisión al modelo añadiría llamadas y quitaría control. |
| **Olvido según el uso** (MemoryBank) | Aplica la curva de olvido de Ebbinghaus: un recuerdo se debilita con el tiempo y se refuerza cada vez que se recupera. | Hecho en parte. Olvidar cuenta el plazo desde el último uso, así que usar un recuerdo lo protege. Pero el plazo es siempre de 15 días: no se alarga con cada uso, como en la curva de Ebbinghaus. |
| **Biblioteca de habilidades** (Voyager) | Guarda como programas reutilizables las soluciones que han funcionado. | Medio. El [diseño de la ejecución](ARQUITECTURA.md#41-las-cinco-piezas) guarda los planes que han cumplido su objetivo, para reutilizarlos más adelante en encargos parecidos. |
| **Grafos de conocimiento** (Zep) | Guarda entidades y relaciones con su vigencia en el tiempo. | Medio. Encajaría con la cartera y los valores que sigue el usuario, que son datos relacionados que cambian. Supone otra base de datos y otro proceso de extracción. |

### Planificación

Borja planifica en dos niveles. Primero decide si se compromete: hace un plan completo del encargo, comprueba que tiene las herramientas y aplica unas reglas fijas, tomadas de Shoham (1993). Después, cuando llega el momento de cumplirlo, Actuar escribe hoy su propio plan antes de dar ningún paso, con ocho acciones como máximo; la idea es que use el primero y solo haga otro si falla. Observar comprueba los criterios después de cada una y, si algo falla, Refinar pide otro plan o da el compromiso por fallido. Es una descomposición previa del problema con replanificación, en la línea de Plan-and-Solve (Wang *et al.*, 2023), y no una sucesión de pasos improvisados.

Las técnicas que van más allá exploran varias soluciones a la vez o delegan el plan en un planificador formal. Ninguna de las dos encaja bien con encargos tan cortos como los de Borja.

| Técnica | Qué hace | Encaje en Human_proxy |
| --- | --- | --- |
| **Árboles de pensamiento** (Tree of Thoughts) | Explora varias alternativas a la vez y retrocede si un camino no lleva a ninguna parte. | Bajo para los encargos actuales, que son cortos (cotizar y avisar, consultar y calcular). Multiplicaría las llamadas a Gemini, y con ellas los créditos, por el número de ramas. |
| **Planificadores formales** (LLM+P) | Traduce el problema a PDDL y lo resuelve un planificador clásico, que garantiza que el plan es factible. | Muy bajo. Sirve para problemas con estados y acciones bien definidos, no para conversar sobre finanzas. |

### Herramientas

Las herramientas de Borja se llaman skills. Cada una es un escenario de Make que hace una sola cosa, con una ficha en un catálogo que dice qué necesita y qué devuelve, y todas contestan con el mismo formato. La primera, enviar, está hecha; faltan cotizar, calcular, recordar, buscar y consultar la cartera. Calcular ejecutará código escrito por el modelo, en el entorno aislado de Make, que es justo lo que la investigación propone generalizar.

| Técnica | Qué hace | Encaje en Human_proxy |
| --- | --- | --- |
| **Código como acción** (CodeAct) | El agente actúa escribiendo código ejecutable en vez de llamadas JSON, y puede combinar varias herramientas en un solo paso. | Parcial. Está previsto para calcular. Extenderlo a todo exigiría un entorno de ejecución con acceso a las herramientas, que Make no da dentro de un módulo de código. |
| **Model Context Protocol** (MCP) | Protocolo abierto para exponer herramientas y datos a cualquier cliente de IA. | Alto. Make tiene un servidor MCP que expone como herramientas los escenarios con programación bajo demanda y entradas y salidas definidas. Las habilidades de Borja se podrían usar desde otros clientes sin reescribirlas. Hoy se disparan por webhook y habría que adaptarlas. |

### Orquestación

Human_proxy está hecho con escenarios de Make: hay 16 de los 20 previstos. Cada uno tiene una entrada y una salida definidas, y los demás lo invocan por webhook, como a una función. El diseño es modular, y las llamadas van en un solo sentido, salvo en la ejecución, donde Actuar, Observar y Refinar se llaman en círculo hasta terminar un compromiso. Un fallo a mitad de camino tampoco hace perder un compromiso, porque Cumplir lo vuelve a lanzar media hora después, y así hasta tres veces.

La investigación reciente va en otra dirección. Marcos de trabajo como LangGraph sustituyen la orquestación visual por código y guardan el estado de cada ejecución, de modo que pueden reanudarla donde se cortó. Otros, como MetaGPT, reparten el trabajo entre varios agentes especializados que se comunican a través de un espacio de mensajes compartido.

Pasar a un marco en código acabaría con el gasto en créditos de Make y con la fragilidad de encadenar escenarios por webhook. A cambio habría que pagar y mantener un alojamiento, y se perderían la cola de los webhooks, el historial de ejecuciones y el editor visual, que hoy son la principal herramienta para depurar el sistema. Repartir a Borja entre varios agentes, como un analista, un auditor de riesgos y un comunicador, tendría sentido con encargos largos y complejos. Con los actuales, que se resuelven en uno o en pocos pasos, solo añadiría coordinación.

### Evaluación

Hoy las pruebas son manuales. Se llama a los escenarios con casos preparados o se conversa con Borja por Telegram, y se revisa en el historial de Make qué ha hecho cada uno.

En la investigación se usan baterías de pruebas automáticas. AgentBench mide cómo se desempeñan los modelos cuando actúan como agentes en varios entornos. PersonaMem mide otra cosa: si un modelo sigue la evolución del perfil y las preferencias de su usuario a lo largo del tiempo. No evalúa la personalidad del agente, pero sí algo cercano a lo que Borja aprende sobre su interlocutor.

Para Human_proxy bastaría un conjunto fijo de conversaciones de prueba, cada una con lo que se espera que ocurra: si Borja acepta o no el compromiso, qué acciones ejecuta y qué recuerdos guarda. Lanzarlas después de cada cambio sustituiría las pruebas sueltas por una comprobación repetible.
