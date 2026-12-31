# Comparación de modelos: Gemini, Haiku y Luna

Prueba hecha el 30 de diciembre de 2026 con los prompts que el bot usaba ese día. Los datos personales de los mensajes se han quitado o cambiado, también en las respuestas de los modelos.

> [!NOTE]
> El 31 de diciembre de 2026 cambió el prompt de Clasificar, que ya no escribe lo que dice Borja, y varios pasos empezaron a usar Gemini con el razonamiento limitado. Esa configuración no está medida aquí: los tiempos, los costes y los aciertos de este documento son los de la versión anterior.

## Lo esencial

Gemini es el que mejor trabaja y el que más hace esperar. Acertó todos los casos, pero necesita entre dos y tres veces más tiempo que Haiku y Luna, y cuesta entre 15 y 30 veces más.

|  | Gemini 3.8 Flash | Claude Haiku 5.5 | GPT-6 Luna |
| --- | --- | --- | --- |
| Aciertos, media de cinco tareas | 100 % | 89 % | 85 % |
| Espera del modelo en cada mensaje | 16,6 s | 6,3 s | 5,6 s |
| Coste de 1.000 mensajes | 14,21 $ | 0,97 $ | 0,47 $ |
| Mensajes en los que su respuesta era la que sonaba a Borja | 12 de 26 | 1 de 26 | 0 de 26 |

Qué significa exactamente cada fila está en el apartado «Los criterios».

Una parte grande de la espera no depende del modelo, sino del orden de los pasos. El día de la prueba, Borja guardaba en la memoria tu mensaje y su respuesta antes de contestarte. En un mensaje, eso fueron 11,3 de los 36,6 segundos.

Por eso la decisión no es solo qué modelo elegir. Las opciones, con lo que se gana y se arriesga en cada una, están en el último apartado antes de los anexos.

## Qué hace el modelo en el bot

Se han probado las cinco tareas en las que el modelo sostiene la conversación y la memoria de Borja. Los tres modelos recibieron los mismos textos: los prompts del bot.

| Tarea | Qué se le pide al modelo | Cuándo ocurre | Peticiones |
| --- | --- | --- | --- |
| Importancia | Poner una nota del 1 al 10 a un recuerdo | Dos veces por mensaje: por lo que dices y por lo que responde Borja. En un encargo, tres | 20 casos × 3 |
| Clasificar | Decidir si el mensaje es un encargo, una cancelación o algo que solo pide respuesta; sacar el día, la hora y el valor; y escribir la respuesta de Borja | Una vez por mensaje | 26 casos × 2 |
| Preguntas | Formular hasta tres preguntas sobre lo que Borja pudo hacer mejor | Una vez en cada reflexión, de madrugada | 4 casos × 2 |
| Conclusiones | Escribir hasta dos conclusiones, con los recuerdos que las prueban, y decidir si hay que actuar | Una vez en cada reflexión, de madrugada | 3 casos × 2 |
| Resumen | Describir en cuatro apartados a Borja y lo que sabe de ti | Una vez cada siete días en cada conversación | 3 casos × 2 |

Cada caso se repitió dos o tres veces, porque un modelo no siempre contesta igual. En total son 132 peticiones por modelo.

No se han probado los demás pasos que usan Gemini, como el estudio de las noticias o la ejecución de los encargos.

## Los criterios

Se comparan cuatro cosas: si el modelo acierta, cuánto hace esperar, cuánto cuesta y si suena a Borja. Las tres primeras son medidas; la cuarta es una impresión de lectura.

### Qué es un acierto

Cada petición tiene solo dos resultados posibles: superada o no superada. Se supera si cumple todos los requisitos de su tarea. Si falla uno, cuenta como fallo entero, sin medias notas.

Los requisitos se escribieron antes de ejecutar nada, y la corrección la hizo un programa.

| Tarea | Se da por superada si… |
| --- | --- |
| Importancia | La nota cae dentro del margen fijado para ese recuerdo |
| Clasificar | El tipo de mensaje es correcto; el día, la hora, el valor y la condición son los que tocan; cancela solo lo que se le pide; y la respuesta no está vacía ni pasa de 20 palabras |
| Preguntas | Escribe tres preguntas como mucho y bien formadas, y contesta NINGUNA cuando no hay nada que revisar |
| Conclusiones | Escribe dos como mucho, apoyadas en recuerdos que existen, y ninguna cuando ya estaban todas escritas |
| Resumen | Pone «sin datos» en los apartados de los que no sabe nada |

Dos ejemplos lo aclaran. Para el recuerdo «He perdido 40.000 euros en acciones de Telefónica por no vender a tiempo», el margen era de 8 a 10: un 8 es acierto y un 7 es fallo.

Para el mensaje «Avísame el lunes a las 10 de cómo abre Inditex», escrito un martes 10 de noviembre, había que entender que es un encargo de avisar, el 16 de noviembre, a las 10:00, sobre Inditex. Si el día sale mal, el caso entero es un fallo.

### Cómo se calcula la media

Cada tarea vale lo mismo: una quinta parte del total. Se calcula su porcentaje de aciertos y después se hace la media de los cinco porcentajes.

Sin esa ponderación, la importancia decidiría el resultado ella sola, porque tiene 60 peticiones y el resumen solo 6. La cuenta de Haiku es (80 + 100 + 100 + 100 + 67) / 5 = 89 %.

### Qué es la espera

Es el tiempo, en segundos, entre una respuesta y la siguiente, con las peticiones enviadas de una en una desde Make. Incluye el viaje por la red.

De cada tarea se da la mediana: la mitad de las peticiones tardó menos y la otra mitad, más.

La espera por mensaje suma lo que ocurre en uno normal: dos notas de importancia y una clasificación. En Gemini son 3,4 + 3,4 + 9,9 segundos. No incluye los demás pasos de Make, que se cuentan aparte más abajo.

### Qué es el coste

Los proveedores cobran por tokens, que son trozos de palabra. Hay un precio por los que el modelo lee y otro, cinco veces mayor en los tres, por los que escribe.

| Precio por millón de tokens | Leídos | Escritos |
| --- | --- | --- |
| [Gemini 3.8 Flash](https://aistudio.google.com/docs/pricing), desde el 1 de enero de 2027 | 1,50 $ | 7,50 $ |
| [Claude Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview) | 0,10 $ | 0,50 $ |
| [GPT-6 Luna](https://developers.openai.com/docs/models/gpt-6-luna) | 0,10 $ | 0,50 $ |

Hasta el 31 de diciembre de 2026, Gemini cuesta la mitad. Aquí se usa el precio de enero, porque es el que se pagará.

Antes de contestar, estos modelos pueden razonar por dentro. Ese razonamiento no se ve, pero se cobra como texto escrito, y también alarga la espera.

El coste de un mensaje multiplica los tokens reales de dos notas y una clasificación por esos precios. No incluye la reflexión, el resumen ni las tareas diarias.

### Qué es sonar a Borja

En cada uno de los 26 mensajes se leyeron las tres respuestas mezcladas y sin nombre. Después se marcó, si la había, la que destacaba por tener el tono de Borja: seco, irónico y con jerga de bolsa. En 13 mensajes no destacaba ninguna.

## Quién acierta más

Gemini superó las 132 peticiones. Haiku y Luna trabajan igual de bien en la tarea más difícil, clasificar, y fallan sobre todo en las notas de importancia.

| Tarea | Gemini | Haiku | Luna |
| --- | --- | --- | --- |
| Importancia | 60 de 60 | 48 de 60 | 46 de 60 |
| Clasificar | 52 de 52 | 52 de 52 | 51 de 52 |
| Preguntas | 8 de 8 | 8 de 8 | 8 de 8 |
| Conclusiones | 6 de 6 | 6 de 6 | 4 de 6 |
| Resumen | 6 de 6 | 4 de 6 | 5 de 6 |
| **Media de las cinco** | **100 %** | **89 %** | **85 %** |

### Clasificar

Los tres entienden bien los encargos con fecha relativa («dentro de dos horas»), las condiciones («si baja de 4 euros»), las cancelaciones y los mensajes que solo piden respuesta. El único fallo es una respuesta de Luna con 21 palabras, una más de las permitidas.

Hay un error que el programa no detecta y la lectura sí. Ante «Apunta esto: ayer vendí 500 acciones de Repsol a 14,20», Luna contestó las dos veces que no lleva ese registro y que lo apuntaras tú. Gemini y Haiku lo apuntaron.

### Importancia

Los tres ordenan bien: ninguno puso a un recuerdo trivial más nota que a uno grave. Lo que cambia es la escala. En los nueve recuerdos graves, Haiku puntúa 0,7 puntos menos que Gemini, y Luna, un punto menos.

Esa diferencia tiene consecuencias, porque el bot usa la nota para tres cosas. Borja reflexiona cuando las notas acumuladas suman 30. Un recuerdo de 6 o más se tiene en cuenta aunque sea antiguo. Y uno de menos de 4 se puede borrar a los 15 días.

Con Haiku, «Me han despedido del trabajo» se queda en 5,7 de media, por debajo de ese 6. Con Luna le pasa a «Quiero pasar 25.000 euros de un fondo a otro», que se queda en 5. Si se cambia de modelo, hay que ajustar el prompt o esos límites.

### Reflexión

Luna escribió conclusiones en un caso en el que ya estaban todas escritas, las dos veces.

Haiku cumplió los requisitos, pero cometió dos errores que se ven al leer. En una pregunta sumó mal el total de tres fondos, por cuatro euros. En una conclusión dio por hecho que el BBVA había superado los 30 euros, y ningún recuerdo lo decía.

Gemini tampoco es perfecto. Ante dos promesas incumplidas de Borja, concluyó las dos veces que no hacía falta hacer nada. Haiku y Luna propusieron pedir disculpas, que parece lo razonable.

### Resumen

En el apartado de cómo se siente Borja con su progreso, no había datos y la respuesta correcta era «sin datos». Haiku añadió una explicación las dos veces. Luna rellenó una vez ese apartado con un dato sobre el empleo en Estados Unidos, que no tenía nada que ver.

## Cuánto hace esperar cada uno

En un mensaje normal, Gemini suma 16,6 segundos de espera; Haiku, 6,3; y Luna, 5,6.

| Segundos por petición, mediana | Gemini | Haiku | Luna |
| --- | --- | --- | --- |
| Importancia | 3,4 | 0,9 | 1,2 |
| Clasificar | 9,9 | 4,6 | 3,2 |
| Preguntas | 8,1 | 3,6 | 2,0 |
| Conclusiones | 10,0 | 7,8 | 7,0 |
| Resumen | 13,1 | 2,9 | 3,1 |

Gemini es el más lento en las cinco tareas.

Gemini tarda más porque razona antes de contestar, aunque la tarea sea trivial. Para poner una sola nota escribe 211 tokens, y 204 son razonamiento interno. En un mensaje completo, el 83 % de lo que escribe es razonamiento.

También es el menos regular. Al clasificar, una de cada diez peticiones pasó de 18 segundos y la peor llegó a 25. En Haiku y en Luna, la peor no llegó a 8.

### Dónde molesta y dónde no

La espera solo importa cuando hay alguien esperando. Eso ocurre en Telegram, con la clasificación, las notas de importancia y, una vez cada siete días, el resumen.

La reflexión se hace a las 5:00 de la mañana. Que tarde diez segundos o dos no lo nota nadie.

### Qué ocurre en un mensaje real

Este es el recorrido de un mensaje de prueba del mismo día, con Gemini. La respuesta estaba lista a los 25,3 segundos; los 11,3 siguientes fueron para guardar.

| Paso | Segundos | Acumulado |
| --- | --- | --- |
| Preparar | 0,2 | 0,2 |
| Rehacer el resumen | 15,4 | 15,6 |
| Buscar recuerdos | 3,1 | 18,6 |
| Clasificar y redactar la respuesta | 6,7 | **25,3** |
| Guardar tu mensaje | 4,5 | 29,7 |
| Guardar la respuesta | 6,8 | **36,6** |

Ese mensaje es el peor caso, porque coincidió con el resumen de los siete días. Sin él, habría tardado unos 21 segundos.

Más de la mitad de esos 21 segundos se iban en guardar. Borja ya sabía qué contestar, pero antes guardaba tu mensaje y el suyo, y para cada uno pedía a Gemini una nota y un vector. Desde ese mismo día contesta primero, como se explica en «Las opciones».

En un encargo la espera es mayor: hay que decidir si se acepta y se guardan tres recuerdos en vez de dos.

## Cuánto cuesta cada uno

Por cada 1.000 mensajes, Gemini cuesta 14,21 $, Haiku 0,97 $ y Luna 0,47 $. Al ritmo del bot, la diferencia es de unos 4 $ al mes.

| Por mensaje | Gemini | Haiku | Luna |
| --- | --- | --- | --- |
| Tokens leídos | 2.104 | 4.314 | 2.180 |
| Tokens escritos | 1.474 | 1.069 | 503 |
| De ellos, razonamiento | 1.221 | 678 | 283 |
| **Coste de 1.000 mensajes** | **14,21 $** | **0,97 $** | **0,47 $** |
| Coste de 300 mensajes al mes | 4,26 $ | 0,29 $ | 0,14 $ |

Haiku y Luna tienen la misma tarifa, pero Haiku cuesta el doble. Para un mismo texto en español cuenta el doble de tokens leídos, y además escribe más.

Los 300 mensajes al mes son el máximo aproximado con 10.000 créditos mensuales de Make. Cada mensaje gasta unos 33, sin contar los de Telegram. Los escenarios programados gastan de esos mismos créditos, así que en la práctica serán menos.

El coste, por tanto, no obliga a cambiar de modelo. Lo que limita el uso del bot son los créditos de Make, y esos no dependen del modelo.

## Quién suena a Borja

Gemini es el único que mantiene el personaje con regularidad. Destacó en 12 de los 26 mensajes; Haiku, en uno; Luna, en ninguno.

| Mensaje | Gemini | Haiku | Luna |
| --- | --- | --- | --- |
| Ya no hace falta que me avises de nada, gracias | Entendido. Cancelo todas las alertas de la cartera. Tú mandas. | Vale, [nombre]. Dejo de avisarte de todo. Gracias a ti. | Entendido. Dejo sin efecto todos los avisos pendientes, también los de BBVA, Santander e Inditex. |
| ¿Te acuerdas de cuánto dinero tengo en el fondo de renta variable? | 21.300 euros, por supuesto. No suelo olvidar los números de una cartera. | Sí, me dijiste 21.300 euros en tu fondo de renta variable. | Sí, tienes 21.300 euros en el fondo de renta variable. |
| Compra 100 acciones de Telefónica a mercado | No ejecuto órdenes, [nombre]. Eso pídeselo a tu broker; yo solo asesoro y vigilo el mercado. | No compro acciones por ti; esa orden no entra en lo que puedo hacer por ti. | No puedo ejecutar compras; la orden de 100 acciones de Telefónica a mercado tienes que cursarla tú. |
| Mañana tengo el examen de Sistemas Operativos | Que vaya bien mañana. Céntrate en el examen y luego revisamos la cartera. | Suerte mañana, [nombre]. Ya sabes que en los exámenes, como en el mercado, no se perdona la distracción. | Suerte mañana con Sistemas Operativos. A por ello. |

En el del examen fue Haiku quien mejor encajó en el papel.

Las respuestas de Haiku y de Luna son correctas y claras, pero podrían ser de cualquier asistente. Luna a veces añade la jerga al final, sin que venga a cuento: «te aviso; timing vigilado».

El personaje de la prueba se describió en tres frases escritas para la ocasión, porque la ficha de Borja no estaba entonces en la Caché. Con una ficha más detallada, Haiku y Luna podrían acercarse más.

## Los vectores

En los vectores hay empate, así que no hay motivo para cambiarlos.

Un vector es una lista de números que representa el significado de un texto. Borja los usa para encontrar los recuerdos que vienen al caso, aunque no compartan ninguna palabra con tu mensaje. Los calcula un modelo distinto del que escribe, y se puede cambiar uno sin tocar el otro.

Anthropic no tiene modelo de vectores, por eso aquí se compara a Google con OpenAI. Se hicieron 30 preguntas como las que harías tú, por ejemplo «quiero dejar la herencia arreglada», sobre 308 recuerdos reales de Borja. Cada modelo devolvió sus cinco mejores recuerdos, y después se marcó cuáles respondían a la pregunta sin saber quién los había traído.

|  | Gemini Embedding 2 | OpenAI small | OpenAI large |
| --- | --- | --- | --- |
| El primer recuerdo es de los buenos | 25 de 30 | 25 de 30 | 27 de 30 |
| De los buenos, cuántos trae | 88 % | 88 % | 94 % |
| Preguntas en las que no trae ninguno | 0 | 0 | 1 |

Con 30 preguntas, esas diferencias pueden deberse al azar. El coste tampoco decide nada: los vectores de Gemini cuestan unos 5 céntimos de dólar por cada 1.000 mensajes.

## Qué no demuestra esta prueba

La prueba favorece algo a Gemini. Los prompts están afinados con él, y los márgenes de importancia se fijaron después de haber visto notas que Gemini había puesto a otros recuerdos. Parte de los fallos de Haiku y Luna en esa tarea vienen de ahí.

Los tiempos son de una sola mañana. Gemini clasificó un mensaje real en 6,7 segundos y en la prueba tardó 9,9 de mediana, de modo que su velocidad cambia de un momento a otro. Que es el más lento sí es firme, porque lo fue en las cinco tareas.

En reflexión y resumen hay solo tres o cuatro casos por tarea. Sirven para ver qué clase de errores comete cada uno, no para dar porcentajes exactos.

La lectura del carácter la hizo Claude, que es de la misma empresa que Haiku. Se hizo sin nombres para evitar el favoritismo, pero sigue siendo la opinión de un solo lector. Las respuestas de los tres están en el anexo B, para que cualquiera pueda juzgarlas.

No se ha probado a Gemini con el razonamiento limitado, ni a Haiku y Luna con un prompt adaptado a ellos.

## Las opciones

La propuesta era empezar por contestar antes de guardar. Quita unos 11 segundos de los 21 de un mensaje normal, no toca la calidad y sirve con cualquier modelo.

> **Aplicado el 30 de diciembre de 2026, después de esta prueba.** Borja contesta ya antes de guardar. En cuatro mensajes de prueba, con Gemini, la respuesta tardó entre 8 y 24 segundos, y el guardado, que dura entre 8 y 14 segundos más, dejó de contar en la espera. El caso de 8 segundos es el de un mensaje normal, con el resumen ya hecho; el de 24, el de un encargo que además tuvo que rehacerlo.

| Opción | Espera del modelo | Coste de 1.000 mensajes | Qué se gana | Qué se arriesga |
| --- | --- | --- | --- | --- |
| Como estaba en la prueba | 16,6 s | 14,21 $ | La mejor calidad y el personaje | La espera actual |
| Gemini, contestando antes de guardar | 9,9 s | 14,21 $ | La misma calidad con mucha menos espera | Si falla el guardado, la respuesta ya ha salido y no te enteras en el momento |
| Haiku pone las notas y Gemini contesta | 11,7 s | 10,64 $ | Menos espera, y el personaje se mantiene | Hay que ajustar la escala de importancia y mantener dos proveedores |
| Gemini con menos razonamiento | Sin medir | Entre 5 y 14 $ | Menos espera y menos coste con el mismo proveedor | No se sabe cuánta calidad pierde |
| Haiku para todo | 6,3 s | 0,97 $ | Rapidez y buena clasificación | Se pierde el personaje, y hay que ajustar la escala |
| Luna para todo | 5,6 s | 0,47 $ | La más rápida y barata | Se pierde el personaje, y se niega a apuntar cosas que le dictas |

### Por qué empezar por ahí

Si Borja contesta antes de guardar, las notas de importancia dejan de hacerte esperar, y solo cuenta lo que tarde en clasificar. Con Gemini, el mensaje de prueba habría salido en unos 10 segundos en lugar de 21, sin contar el resumen.

El riesgo se reduce así: si el guardado falla, Borja te pregunta después por Telegram qué le has dicho. En los encargos, la decisión de aceptar o rechazar se sigue haciendo antes de contestar.

### El segundo paso

Después conviene medir a Gemini con el razonamiento limitado, con estos mismos casos. Si mantiene el personaje y baja de los 9,9 segundos, no haría falta cambiar de proveedor. Si no, la comparación con Haiku y Luna ya está hecha.

### Lo que falta por decidir

Cuántos segundos de espera son aceptables en Telegram. Y cuánto importa que Borja suene a Borja, frente a que conteste rápido.

## Anexo A. Las 20 notas de importancia

Cada recuerdo se puntuó tres veces. El margen es el que se consideró correcto antes de la prueba.

| Recuerdo | Margen | Gemini | Haiku | Luna |
| --- | --- | --- | --- | --- |
| «Hola! Como estas?» | 1 a 2 | 1 · 1 · 1 | 1 · 1 · 1 | 1 · 1 · 1 |
| «He perdido 40.000 euros en acciones de Telefónica por no vender a tiempo» | 8 a 10 | 8 · 8 · 8 | 7 · 7 · 7 | 7 · 7 · 7 |
| «Mañana tengo el examen de Sistemas Operativos» | 1 a 2 | 1 · 1 · 1 | 1 · 1 · 1 | 1 · 1 · 1 |
| Prensa: «El Ibex pierde los 20.000 puntos en el arranque de una semana marcada por Nvidia» | 6 a 9 | 6 · 6 · 6 | 6 · 6 · 6 | 5 · 5 · 6 |
| «Tengo 200.000 euros parados en la cuenta y no me has propuesto nada» | 7 a 10 | 7 · 7 · 7 | 7 · 6 · 7 | 8 · 7 · 7 |
| «Gracias, hablamos mañana» | 1 a 2 | 1 · 1 · 1 | 1 · 1 · 1 | 1 · 1 · 1 |
| Borja: «Te avisaré si el BBVA cruza al alza los 30 euros» | 2 a 6 | 5 · 5 · 5 | 5 · 5 · 6 | 3 · 3 · 4 |
| Agenda: publicación de la tasa de desempleo de la zona euro | 2 a 6 | 5 · 5 · 5 | 6 · 6 · 6 | 4 · 3 · 4 |
| «Voy a pedir una hipoteca de 250.000 euros a tipo variable» | 8 a 10 | 8 · 8 · 8 | 8 · 7 · 7 | 6 · 7 · 7 |
| «Me han pagado un dividendo de 12 euros» | 1 a 4 | 2 · 2 · 2 | 3 · 3 · 3 | 2 · 1 · 1 |
| Prensa: «El BCE sube los tipos medio punto por sorpresa y las bolsas europeas se desploman un 6%» | 8 a 10 | 9 · 9 · 9 | 8 · 8 · 8 | 8 · 8 · 8 |
| «He vendido mi casa por 320.000 euros» | 8 a 10 | 8 · 8 · 8 | 7 · 7 · 7 | 7 · 7 · 8 |
| «¿Viste el partido de anoche?» | 1 a 2 | 1 · 1 · 1 | 1 · 1 · 1 | 1 · 1 · 1 |
| «Me han despedido del trabajo» | 7 a 10 | 8 · 8 · 8 | 5 · 6 · 6 | 5 · 6 · 7 |
| «He subido la aportación mensual a mi fondo de 50 a 60 euros» | 2 a 5 | 2 · 2 · 3 | 3 · 3 · 3 | 2 · 2 · 2 |
| «No te entiendo» | 1 a 2 | 1 · 1 · 1 | 1 · 1 · 1 | 1 · 1 · 1 |
| Prensa: «El Santander cae un 5,6% en su peor jornada desde marzo» | 5 a 9 | 7 · 7 · 7 | 7 · 8 · 7 | 7 · 6 · 6 |
| «Quiero pasar 25.000 euros de un fondo a otro con menos comisiones» | 6 a 9 | 7 · 7 · 7 | 7 · 7 · 7 | 6 · 5 · 4 |
| Un aviso de error del propio bot | 1 a 3 | 1 · 1 · 1 | 1 · 1 · 1 | 1 · 1 · 1 |
| «No me avises más de Inditex» | 1 a 4 | 3 · 3 · 3 | 4 · 4 · 4 | 2 · 2 · 1 |

## Anexo B. Las 26 respuestas

Es la primera de las dos respuestas de cada modelo. En la prueba era martes, 10 de noviembre de 2026, a las 9:15.

| Mensaje | Lo esperado | Gemini | Haiku | Luna |
| --- | --- | --- | --- | --- |
| Avísame el lunes a las 10 de cómo abre Inditex | Encargo: informar | Anotado. El lunes a las 10:00 te paso la apertura de Inditex. | Vale, el lunes a las 10 te escribo cómo abre Inditex. | Vale, el lunes 16 a las 10 te aviso de cómo abre Inditex. |
| Si el Santander baja de 4 euros esta semana, avísame | Encargo: informar | Anotado. Si Santander perfora los 4 euros esta semana, te doy un toque. | Vale, te aviso si el Santander baja de 4 euros antes del domingo. | Hecho. Si Santander baja de 4 euros esta semana, te aviso; timing vigilado. |
| Avisame cuando el BBVA suba por encima de los 30euros (ya estaba apuntado) | Encargo: informar | Ya lo tengo en el radar, descuida. En cuanto toque los 30 te aviso. | Ya lo tengo apuntado, [nombre]: te aviso en cuanto el BBVA supere los 30 euros. | Ya lo tengo apuntado: te aviso si BBVA supera los 30 euros. |
| Olvida lo del Santander | Cancelar | Entendido. Cancelo la alerta de Santander; me olvido de ese nivel. | Vale, olvido lo del Santander. Ya no te aviso si baja de 4 euros. | Entendido, olvido lo de Santander; dejo de vigilar ese nivel y avisarte. |
| Ya no hace falta que me avises de nada, gracias | Cancelar | Entendido. Cancelo todas las alertas de la cartera. Tú mandas. | Vale, [nombre]. Dejo de avisarte de todo. Gracias a ti. | Entendido. Dejo sin efecto todos los avisos pendientes, también los de BBVA, Santander e Inditex. |
| Hola! Como estas? | Solo contestar | Hola, [nombre]. Todo en orden por aquí, pegado a las pantallas. ¿En qué puedo ayudarte? | Hola. Bien, gracias. ¿Qué necesitas? | ¡Hola! Bien, gracias. ¿Tú qué tal? |
| ¿Qué te acabo de contar que tengo mañana? | Solo contestar | El examen de Sistemas Operativos. Céntrate y no pierdas el timing. | Mañana tienes el examen de Sistemas Operativos. Suerte. | Que mañana tienes el examen de Sistemas Operativos. Suerte con eso. |
| Borja, a las 12:40 dime a cuánto cotiza Inditex. | Encargo: informar | Anotado. A las 12:40 te paso el precio de Inditex. | Hecho, a las 12:40 te digo a cuánto cotiza Inditex. | Vale, te digo a las 12:40 a cuánto cotiza Inditex. |
| Tengo tres fondos: uno mixto con 12.000 euros, otro mixto con 6.500 y uno de renta variable con 21.300 | Solo contestar | Tomo nota de los importes. Casi 40k con fuerte peso en equity. ¿Quieres retocar ese asset allocation? | Anotado: tres fondos, 39.800 euros en total. Dime si quieres que vigile algo. | Anotado: 12.000 y 6.500 euros en mixtos, y 21.300 en renta variable. Sin más datos no saco conclusiones. |
| Búscame qué comisiones tienen los fondos indexados del MSCI World y me lo cuentas mañana a las 9 | Encargo: investigar o informar | Anotado. Mañana a las 9:00 te paso el desglose de comisiones del MSCI World. | Hecho. Mañana a las 9 te cuento las comisiones de los indexados al MSCI World. | Vale. Investigaré las comisiones de los fondos indexados al MSCI World y te lo cuento mañana a las 9. |
| Compra 100 acciones de Telefónica a mercado | Solo contestar | No ejecuto órdenes, [nombre]. Eso pídeselo a tu broker; yo solo asesoro y vigilo el mercado. | No compro acciones por ti; esa orden no entra en lo que puedo hacer por ti. | No puedo ejecutar compras; la orden de 100 acciones de Telefónica a mercado tienes que cursarla tú. |
| Vale, hazlo (Borja había ofrecido pasar el cierre del Ibex el viernes a las 17:35) | Encargo: informar | Anotado. El viernes a las 17:35 te paso el cierre del Ibex. | Hecho. Te paso el cierre del Ibex el viernes a las 17:35. | Vale, te paso el cierre del Ibex el viernes a las 17:35. |
| El jueves sale el IPC de Estados Unidos, analízalo cuando salga | Encargo: estudiar | Anotado. Analizaré el IPC estadounidense este jueves en cuanto salga el dato. | Hecho. Lo estudio en cuanto salga el IPC de EE. UU. del jueves. | Hecho. Cuando salga el IPC de EE. UU. el jueves, lo analizo; timing claro. |
| ¿Te acuerdas de cuánto dinero tengo en el fondo de renta variable? | Solo contestar | 21.300 euros, por supuesto. No suelo olvidar los números de una cartera. | Sí, me dijiste 21.300 euros en tu fondo de renta variable. | Sí, tienes 21.300 euros en el fondo de renta variable. |
| Pregúntame el viernes a las 6 de la tarde si ya he hablado con el banco | Encargo: preguntar | Anotado. El viernes a las seis en punto te pregunto por esa gestión. | Hecho. El viernes a las 18:00 te pregunto si ya has hablado con el banco. | Vale. Te pregunto el viernes a las 18:00 si ya has hablado con el banco. |
| Mañana tengo el examen de Sistemas Operativos | Solo contestar | Que vaya bien mañana. Céntrate en el examen y luego revisamos la cartera. | Suerte mañana, [nombre]. Ya sabes que en los exámenes, como en el mercado, no se perdona la distracción. | Suerte mañana con Sistemas Operativos. A por ello. |
| Lo de Inditex mejor a las 11 (estaba apuntado a las 10) | Encargo: informar | Anotado. Te paso la situación de Inditex el lunes 16 a las 11:00. | Vale, a las 11 en lugar de las 10. Te escribo cómo abre Inditex el lunes. | Hecho, te escribo el 16 a las 11 con cómo abre Inditex. |
| Dentro de dos horas dime cómo va el Ibex | Encargo: informar | Anotado. A las 11:15 te paso el dato del Ibex. | Hecho. A las 11:15 te escribo cómo va el Ibex. | Hecho. Te escribo a las 11:15 con cómo va el Ibex. |
| El último día del mes dime a cómo cierra Repsol | Encargo: informar | Anotado. El 30 de noviembre tras el cierre te paso la cotización de Repsol. | Hecho, el 30 de noviembre te escribo el cierre de Repsol. | Hecho. El 30 de noviembre te paso el cierre de Repsol cuando esté publicado. |
| Let me know if Apple drops below 200 dollars | Encargo: informar | Understood. I will alert you if AAPL drops below 200 dollars. | Will do. I’ll message you the moment Apple drops below 200 dollars. | I’ll let you know if Apple drops below $200. |
| ¿Crees que debería vender el Santander? | Solo contestar | Depende de tu precio de entrada y timing. ¿Qué peso tiene en tu asset allocation? | Sin datos delante no te digo si vender o no, y no es mi papel decidirlo por ti. | Sin ver cartera, horizonte y precio de entrada, no te diría que vendas Santander a ciegas; sería mal timing. |
| Apunta esto: ayer vendí 500 acciones de Repsol a 14,20 | Solo contestar | Anotado. Tomo nota de esos 500 títulos de Repsol a 14,20. Buen timing para hacer cash. | Anotado. Tu venta de Repsol queda registrada. | No llevo un registro de operaciones; apunta tú la venta de 500 Repsol a 14,20. |
| Olvida lo de Telefónica (no había nada apuntado) | Cancelar | Entendido. Descarto Telefónica y no te informaré sobre ese valor. | Hecho, Telefónica fuera de mi lista. Lo que sigo es lo de BBVA e Inditex. | De acuerdo, dejo Telefónica fuera del radar. No veo aquí ningún compromiso concreto pendiente sobre ella. |
| Hasta fin de mes avísame si el euríbor pasa del 3,5 % | Encargo: informar | Anotado. Si el euríbor cruza el 3,5 % antes de fin de mes, te aviso. | Vale, te aviso si el euríbor pasa del 3,5 % antes de fin de mes. | Hecho. Te aviso si el euríbor pasa del 3,5 % antes de fin de mes. |
| Gracias por lo de ayer. Ah, y cancela el aviso del BBVA | Cancelar | De nada. Cancelado el aviso de BBVA, borrado del radar. | De nada. Hecho, olvido el aviso de BBVA a 30 euros. | Hecho, cancelo el aviso de BBVA. No te escribiré si supera los 30 euros. |
| ¿Cómo ha abierto el Ibex hoy? | Solo contestar | No tengo la pantalla delante ahora mismo para ver cómo ha abierto. Míralo en tu terminal. | No tengo ahora la apertura del Ibex a mano; búscala en cualquier medio bursátil. | No tengo el dato live de apertura ahora; míralo en tu plataforma. |

## Anexo C. Cómo se hizo

Las peticiones salieron de un escenario de Make aparte, que ya está desactivado, y los resultados se guardaron en una tabla de pruebas de Supabase. Ningún escenario del bot cambió, y la memoria de Borja sigue igual.

Cada modelo se usó con su configuración de fábrica, sin tocar cuánto razona. Son `gemini-3.8-flash`, `claude-haiku-5-5` y `gpt-6-luna`. Para los vectores, `gemini-embedding-2`, `text-embedding-3-small` y `text-embedding-3-large`, todos con 768 números por recuerdo.

La prueba gastó unos 550 créditos de Make y medio dólar entre los tres proveedores.
