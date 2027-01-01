<p align="center">
  <img src="assets/banner.png" alt="Borja, un agente generativo en Make.com" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/escenarios-15_de_20-EE4A30?style=flat-square&labelColor=0B0B0C" alt="15 de 20 escenarios publicados">
  <img src="https://img.shields.io/badge/Make.com-blueprints-0B0B0C?style=flat-square&logo=make&logoColor=white" alt="Make.com">
  <img src="https://img.shields.io/badge/Telegram-interfaz-0B0B0C?style=flat-square&logo=telegram&logoColor=26A5E4" alt="Telegram">
  <img src="https://img.shields.io/badge/Supabase-memoria-0B0B0C?style=flat-square&logo=supabase&logoColor=3FCF8E" alt="Supabase">
  <img src="https://img.shields.io/badge/Gemini-lenguaje-0B0B0C?style=flat-square&logo=googlegemini&logoColor=8E75B2" alt="Gemini">
  <img src="https://img.shields.io/badge/Claude_Code-despliegue-0B0B0C?style=flat-square&logo=claude&logoColor=D97757" alt="Claude Code">
  <img src="https://img.shields.io/badge/licencia-MIT-EE4A30?style=flat-square&labelColor=0B0B0C" alt="Licencia MIT">
</p>

<h3 align="center">Escríbele por Telegram. Borja recuerda lo que le cuentas y se compromete a lo que sabe hacer.</h3>

<p align="center">
  Un asesor financiero hecho con escenarios de Make.com, como MVP de varias ideas clave en la creación de agentes de IA.<br>
  La memoria vive en Supabase, los compromisos en un almacén de datos de Make y el lenguaje lo ponen Gemini y Claude.
</p>

---

## Cómo trabaja

<p align="center">
  <img src="assets/flujo.png" width="820" alt="Flujo entre los escenarios. Cuando le escribes: Telegram pasa el mensaje al Loop, que llama a Recuperar; Recuperar busca los recuerdos que vienen al caso, pide a Resumen del agente quién es Borja y cómo tratarte, y lo devuelve todo junto. Después, Clasificar entiende qué quieres y se sigue uno de dos caminos. Si pides o anulas algo, Comprometer hace el objetivo y el plan, ve si tiene las herramientas y lo guarda con Memorizar, y Enviar te dice qué ha decidido. Si solo hay que contestarte, Enviar te responde con la voz de Borja y Memorizar lo guarda. Si no pides nada, no te contesta: solo lo guarda. Cada 30 minutos: Cumplir pasa a Actuar los compromisos cuya hora ha llegado; lo que ha terminado, bien o mal, lo guarda en la memoria con Memorizar, y si no ha podido cumplir algo que te prometió, te lo dice por medio de Enviar; si se repite, apunta la vez siguiente. Cada día a las 5:00: Despertador lanza, por este orden, Noticias, que saca compromisos de la prensa; Reflexionar, que saca conclusiones de lo ocurrido, y Olvidar, que borra lo poco importante que lleva 15 días sin usarse.">
</p>

<sub>El gráfico sale de las llamadas que hacen hoy los escenarios en Make.</sub>

## Los 16 escenarios

| Vista | Escenario |
|:---:|---|
| <a href="escenarios/01-telegram"><img src="assets/escenarios/01-telegram.png" width="340" alt="Telegram"></a> | <sub>01 · ENTRADA</sub><br>**[Telegram](escenarios/01-telegram)**<br>Puerta de entrada: deja pasar solo al usuario autorizado, limita a 10 mensajes cada 10 minutos y se lo pasa al Loop<br><sub><code>01-telegram</code></sub> |
| <a href="escenarios/02-loop"><img src="assets/escenarios/02-loop.png" width="340" alt="Loop principal"></a> | <sub>02 · NÚCLEO</sub><br>**[Loop principal](escenarios/02-loop)**<br>Pide a Recuperar lo que hace falta para entender el mensaje, pregunta a Clasificar qué hay que hacer, se lo pasa a Comprometer si pides algo y te contesta por medio de Enviar; después guarda la conversación<br><sub><code>02-loop</code></sub> |
| <a href="escenarios/03-memorizar"><img src="assets/escenarios/03-memorizar.png" width="340" alt="Memorizar"></a> | <sub>03 · MEMORIA</sub><br>**[Memorizar](escenarios/03-memorizar)**<br>Única puerta de escritura en la memoria: puntúa la importancia del recuerdo, calcula su embedding y lo guarda. Los avisos de fallo los aparta en otra tabla<br><sub><code>03-memorizar</code></sub> |
| <a href="escenarios/04-reflexionar"><img src="assets/escenarios/04-reflexionar.png" width="340" alt="Reflexionar"></a> | <sub>04 · MEMORIA</sub><br>**[Reflexionar](escenarios/04-reflexionar)**<br>Cuando la importancia sin reflejar llega a 30, se hace preguntas, recupera lo que viene al caso y guarda conclusiones con sus evidencias<br><sub><code>04-reflexionar</code></sub> |
| <a href="escenarios/05-recuperar"><img src="assets/escenarios/05-recuperar.png" width="340" alt="Recuperar"></a> | <sub>05 · MEMORIA</sub><br>**[Recuperar](escenarios/05-recuperar)**<br>Puntúa los recuerdos por recencia, importancia y relevancia, y devuelve los mejores con los últimos mensajes del chat y el perfil del agente<br><sub><code>05-recuperar</code></sub> |
| <a href="escenarios/06-olvidar"><img src="assets/escenarios/06-olvidar.png" width="340" alt="Olvidar"></a> | <sub>06 · MEMORIA</sub><br>**[Olvidar](escenarios/06-olvidar)**<br>Borra las observaciones ya reflejadas, poco importantes y sin citar que llevan más de 15 días sin usarse<br><sub><code>06-olvidar</code></sub> |
| <a href="escenarios/07-resumen"><img src="assets/escenarios/07-resumen.png" width="340" alt="Resumen del agente"></a> | <sub>07 · MEMORIA</sub><br>**[Resumen del agente](escenarios/07-resumen)**<br>Guarda lo que el agente aprende sobre cómo tratar a su interlocutor, sin tocar la descripción original del personaje<br><sub><code>07-resumen</code></sub> |
| <a href="escenarios/08-comprometer"><img src="assets/escenarios/08-comprometer.png" width="340" alt="Comprometer"></a> | <sub>08 · PLANIFICACIÓN</sub><br>**[Comprometer](escenarios/08-comprometer)**<br>Hace el objetivo y el plan de lo que le piden, mira si tiene las herramientas, acepta solo lo que sabe hacer y lo recuerda<br><sub><code>08-comprometer</code></sub> |
| <a href="escenarios/09-clasificar"><img src="assets/escenarios/09-clasificar.png" width="340" alt="Clasificar"></a> | <sub>09 · PLANIFICACIÓN</sub><br>**[Clasificar](escenarios/09-clasificar)**<br>Dice si cada mensaje pide, anula o cuenta algo, y convierte las peticiones en compromisos que se entienden solos, con sus fechas y lo que falta por definir a la vista<br><sub><code>09-clasificar</code></sub> |
| <a href="escenarios/10-cumplir"><img src="assets/escenarios/10-cumplir.png" width="340" alt="Cumplir"></a> | <sub>10 · PLANIFICACIÓN</sub><br>**[Cumplir](escenarios/10-cumplir)**<br>Cada 30 minutos lleva a la ejecución los compromisos cuya hora ha llegado y cierra los que han terminado; si algo se repite, apunta la vez siguiente<br><sub><code>10-cumplir</code></sub> |
| <a href="escenarios/11-despertador"><img src="assets/escenarios/11-despertador.png" width="340" alt="Despertador"></a> | <sub>11 · PLANIFICACIÓN</sub><br>**[Despertador](escenarios/11-despertador)**<br>Cada mañana lanza las tareas diarias del agente: las noticias, las reflexiones pendientes y el olvido<br><sub><code>11-despertador</code></sub> |
| <a href="escenarios/12-noticias"><img src="assets/escenarios/12-noticias.png" width="340" alt="Noticias"></a> | <sub>12 · HABILIDADES</sub><br>**[Noticias](escenarios/12-noticias)**<br>Lee los titulares económicos del día y genera compromisos: escribirte, adquirir conocimiento o actuar más adelante<br><sub><code>12-noticias</code></sub> |
| <a href="escenarios/13-actuar"><img src="assets/escenarios/13-actuar.png" width="340" alt="Actuar"></a> | <sub>13 · EJECUCIÓN</sub><br>**[Actuar](escenarios/13-actuar)**<br>Mira la condición, hace el plan con las skills que hay y da sus pasos de uno en uno<br><sub><code>13-actuar</code></sub> |
| <a href="escenarios/14-observar"><img src="assets/escenarios/14-observar.png" width="340" alt="Observar"></a> | <sub>14 · EJECUCIÓN</sub><br>**[Observar](escenarios/14-observar)**<br>Comprueba los criterios del compromiso con la prueba que deja cada paso y decide cómo seguir o si está cumplido<br><sub><code>14-observar</code></sub> |
| <a href="escenarios/15-refinar"><img src="assets/escenarios/15-refinar.png" width="340" alt="Refinar"></a> | <sub>15 · EJECUCIÓN</sub><br>**[Refinar](escenarios/15-refinar)**<br>Si algo falla, reintenta el paso, pide otro plan a Actuar o cierra el compromiso con su motivo<br><sub><code>15-refinar</code></sub> |
| <a href="escenarios/17-enviar"><img src="assets/escenarios/17-enviar.png" width="340" alt="Enviar"></a> | <sub>17 · HABILIDADES</sub><br>**[Enviar](escenarios/17-enviar)**<br>La voz de Borja: pone su personalidad a lo que se ha decidido, comprueba que dice lo mismo y lo manda por Telegram<br><sub><code>17-enviar</code></sub> |

<sub>Las imágenes son el flujo que tiene hoy cada escenario en Make, dibujado por <code>herramientas/vistas.py</code>. Cada número es el del módulo en Make y en la documentación del escenario.</sub>

> [!NOTE]
> Lo que Borja sabe hacer son sus skills, y de momento solo tiene una: escribirte. Se compromete a lo que consiste en decirte o preguntarte algo, como un recordatorio, y rechaza lo demás diciendo qué no sabe hacer todavía: consultar un precio, buscar, calcular. Y de momento solo lo apunta: la parte que cumple los compromisos todavía no lee los que se apuntan con la versión nueva. El recorrido de un compromiso, y lo que falta por probar, está en [ciclo-de-vida-del-compromiso.md](docs/ciclo-de-vida-del-compromiso.md).

## Despliégalo con un prompt

> [!WARNING]
> Los blueprints publicados todavía no encajan entre sí: los de la memoria, Loop, Clasificar y Comprometer son nuevos; Cumplir, Actuar, Observar y Refinar, anteriores, y el de Enviar no está publicado. Hasta que estén todos, despliega la versión anterior, que está completa en el commit [`d7d2100`](https://github.com/aguscort/generative-agent/tree/d7d2100).

**Claude Code.** Copia este mensaje y Claude prepara los blueprints con tus datos y te guía, paso a paso, por lo que hay que hacer en Make, Supabase y Telegram:

```text
Despliega el agente de este repositorio: https://github.com/aguscort/generative-agent
Sigue las instrucciones de INSTALAR.md.
```

**Claude en la app o en la web.** Descarga el repositorio (**Code › Download ZIP**) y adjúntalo con el mismo mensaje: Claude te devolverá los blueprints preparados para importar.

**A mano.**
1. Descarga el repositorio (**Code › Download ZIP**) y descomprímelo.
2. Prepara la base de datos de Supabase, los almacenes de datos de Make y las conexiones como indica [INSTALAR.md](INSTALAR.md).
3. Importa cada blueprint en un escenario nuevo de Make (**⋯ › Import blueprint**), en el orden de INSTALAR.md, y sustituye sus marcadores como explica la sección *Configuración al importar* de cada escenario.

## Requisitos

- **Make.com con un plan de pago.** El gratuito solo permite 2 escenarios activos y no incluye Make Code, que usan varios escenarios.
- **Supabase**, para la memoria. El plan gratuito da 500 MB, que llegan para unos 95.000 recuerdos, y pausa el proyecto tras una semana de poca actividad.
- **Una clave de la API de Gemini y otra de la de Claude.** Clasificar y Comprometer usan `claude-haiku-5-5`. Los demás, `gemini-3.8-flash` para el lenguaje y `gemini-embedding-2` para los vectores.
- **Un bot de Telegram**, creado con `@BotFather`, y tu ID numérico de Telegram.
- **Claude Code, o Claude en la app con la ejecución de código activada**, solo si quieres que te lo prepare Claude.

## Ejemplos de lo que puedes decirle

No hay comandos: se le escribe con naturalidad, y cada conversación tiene su propia memoria. Clasificar decide qué acto de habla es cada mensaje. Si para contestar basta con lo que ya sabe, contesta; si hay que hacer, averiguar o calcular algo, es una petición:

| Acto | Mensaje | Qué hace Borja |
|---|---|---|
| INFORM | *"Tengo 200 acciones de Iberdrola compradas a 11,80."* | Te contesta y lo guarda en su memoria, puntuado por su importancia. |
| INFORM | *"¿Qué sabes de mi cartera?"* | Responde con lo que recuerda, sin inventarse recuerdos ni cotizaciones. |
| INFORM | *"¿Qué te he pedido esta semana?"* | Recuerda cada petición, qué decidió y cómo pensaba hacerlo. |
| REQUEST | *"Mañana a las 10 recuérdame que llame al banco."* | Hace un plan, ve que sabe hacerlo y lo apunta con su fecha. |
| REQUEST | *"Avísame si Santander baja de 6 euros."* | Lo rechaza: todavía no sabe mirar un precio, y te lo dice. |
| UNREQUEST | *"Olvida lo del banco."* | Anula los compromisos que correspondan. |

Acepte o no lo que le pides, te dice por qué. Y si tu mensaje no pide respuesta, como un «👍», no contesta.

Borja te contesta primero y lo guarda después en la memoria, para no hacerte esperar. Si falla algún paso, te dice cuál en el mismo chat.

<details>
<summary><b>Quién llama a quién</b></summary>
<br>
<img src="assets/mapa.png" alt="Mapa de las llamadas entre los escenarios">
</details>

## En qué se basa

| Parte | Pregunta que resuelve | Se basa en |
| --- | --- | --- |
| [Memoria](docs/como-funciona.md#2-memoria) | ¿Qué sabe Borja y qué recuerda en cada momento? | Park *et al.* (2023), *Generative Agents* |
| [Planificación](docs/como-funciona.md#3-planificación) | ¿A qué se compromete y cuándo? | Shoham (1993), *Agent-oriented programming* |
| [Ejecución](docs/como-funciona.md#4-ejecución) | ¿Cómo cumple lo que ha prometido? | Shinn *et al.* (2023), *Reflexion* |

Más a fondo: [cómo funciona y Borja frente al estado del arte](docs/como-funciona.md), [documentación técnica](docs/DOCUMENTACION.md), [ciclo de vida de un compromiso](docs/ciclo-de-vida-del-compromiso.md), [base de datos de la memoria](docs/base-de-datos.md), [migración de la memoria a Supabase](docs/migracion-supabase.md), [comparación de modelos](docs/comparacion-modelos.md), [arquitectura y diseño de la ejecución](docs/ARQUITECTURA.md) y [hoja de ruta](docs/hoja-de-ruta.md).

## Qué trae cada escenario

```text
escenarios/<escenario>/
├── README.md                     documentación técnica del escenario
└── <escenario>.blueprint.json    el escenario, listo para importar en Make
```

Falta el blueprint de Enviar, que todavía no está publicado.

## Importante

> **Borja es un personaje de ficción.** Lo que dice no es asesoramiento financiero: es un MVP para experimentar con arquitecturas de agentes.

> [!CAUTION]
> No publiques las URL de tus webhooks ni la clave API con la que se llaman entre sí. Si se filtra alguna, regenera el webhook o cambia la clave en todos los escenarios a la vez.

- **Datos.** Supabase guarda literalmente lo que cada usuario dice y pide al bot, y el almacén Compromisos, lo que el agente le ha prometido. Si el bot lo usan otras personas, deben saberlo.
- **Créditos.** Si Make se queda sin créditos, todos los escenarios se paran hasta que se renuevan o se compran más. Lo que se escriba al bot mientras tanto queda en cola y se procesa después.

## Licencia

MIT: úsalo, modifícalo y compártelo.
