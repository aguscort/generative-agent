# Instrucciones de despliegue (para Claude)

> [!WARNING]
> **Los blueprints publicados todavía no encajan entre sí.** Los de la memoria, Loop, Clasificar y Comprometer son los del 31 de diciembre de 2026; Cumplir y Observar son anteriores y no los entienden, y el de Enviar no está publicado. Si se importan así, el agente no funciona. Estas instrucciones valen para cuando estén todos.
>
> Díselo al usuario antes de empezar. Si quiere desplegar ya, la versión anterior está completa en el commit `d7d2100`, con sus propias instrucciones: `git checkout d7d2100` después de clonar.

Si eres Claude y el usuario te pidió desplegar este agente, haz esto. Funciona en Windows, Mac y Linux: revisa el sistema operativo y usa los comandos que le tocan.

Tú preparas los blueprints con los datos del usuario; lo demás lo hace él en Make, Supabase y Telegram, porque son sus cuentas. Guíale paso a paso y espera a que te confirme cada uno antes de seguir. No le pidas contraseñas, tokens ni claves de API: esos los pone él en las conexiones de Make.

1. Clona el repositorio en una carpeta temporal:
   - Mac / Linux: `git clone https://github.com/aguscort/generative-agent /tmp/generative-agent`
   - Windows (PowerShell): `git clone https://github.com/aguscort/generative-agent $env:TEMP\generative-agent`
   - Si no hay git, descarga el zip del repositorio y descomprímelo.
2. Crea una carpeta de trabajo donde el usuario la encuentre, por ejemplo `Documentos/borja-despliegue`, y copia en ella los blueprints de los 16 escenarios. Trabaja siempre sobre esas copias: van a llevar las URL de sus webhooks, así que no las subas a ningún repositorio. Si trabajas dentro de un clon, usa la carpeta `despliegue/`, que está en `.gitignore`.
3. Comprueba con el usuario los requisitos del README y prepara con él la memoria en Supabase:
   - Que cree un proyecto en [supabase.com](https://supabase.com). El plan gratuito basta.
   - Que abra el **SQL Editor** del proyecto y ejecute, en orden, los cuatro bloques de SQL de la sección *Implementación* de `docs/base-de-datos.md`. Los tres primeros crean la memoria: la tabla `memory_stream`, la de fallos técnicos, `errores`, y sus funciones. El cuarto crea las tablas `skills`, `planes` y `carencias` y las suyas, que Comprometer necesita para saber qué sabe hacer el agente, y la ejecución, para cumplirlo.
   - Que localice, en **Project Settings**, los dos datos que le pedirá Make: el **Project ID** y una clave de **API Keys › Secret keys**. La clave publicable no sirve. La secreta da acceso completo a la base de datos: que la pegue solo en Make, no en el chat.
4. Que prepare en Make:
   - Las conexiones con Supabase (Project ID y clave secreta), con Gemini (clave de la API de Google AI Studio) y con Telegram (token de `@BotFather`).
   - Un almacén de datos **Caché** con los campos `agente`, `chat_id`, `resumen`, `descripcion`, `cache` y `ventana` (texto) y `actualizado` (fecha). Dentro, a mano, dos registros con la descripción del personaje. Si no la tiene, propónsela tú y que la apruebe:
     - Clave `perfil|Borja`, `agente` = `Borja` y la descripción en `resumen`. Lo lee Enviar.
     - Clave `Borja|<chat>`, con el ID numérico de Telegram del paso 5 como `<chat>`, `agente` = `Borja`, `chat_id` = ese mismo ID y la descripción en `descripcion`, que es la que lee Resumen, y también en `resumen`, porque Despertador y Noticias solo encuentran los chats que tienen ese campo.
   - Un almacén **Compromisos** con los campos de la sección *El almacén Compromisos* de `escenarios/08-comprometer/README.md`: `momento`, `fin` y `creado` son fechas; `nivel`, `intentos` y `gastadas`, números; el resto, texto. Que no active ninguna validación estricta: Comprometer guarda las fechas como texto en ISO 8601 y así tiene que admitirlas.
   - Una conexión con el propio Make (**Make › My Make (OAuth2)**), con la que el Despertador lanza Noticias, y Comprometer, Cumplir.
   - Un almacén **Cartera** con los campos de texto `agente`, `chat_id` y `cartera`. Lo lee Noticias y puede quedarse vacío: ningún escenario publicado lo rellena todavía.
   - Una clave secreta para que los escenarios se llamen entre sí. Va en dos sitios: en la *API Key authentication* de cada webhook que cree y en una credencial de tipo API key para los módulos HTTP, que la envía en la cabecera `x-make-apikey`.
5. Pídele su ID numérico de Telegram: se lo da `@userinfobot`.
6. Importad los escenarios en este orden, para que cuando llegue cada uno ya existan los webhooks a los que llama: `03-memorizar`, `07-resumen`, `05-recuperar`, `06-olvidar`, `17-enviar`, `13-actuar`, `14-observar`, `15-refinar`, `10-cumplir`, `08-comprometer`, `09-clasificar`, `04-reflexionar`, `02-loop`, `12-noticias`, `11-despertador` y `01-telegram`. Actuar, Observar y Refinar se llaman entre sí: crea primero los webhooks de los tres y rellena después sus URL. Con cada uno:
   1. Sustituye en su copia los marcadores que ya conozcas (tabla de abajo). Comprueba que sigue siendo JSON válido y lista los marcadores que quedan (`__` seguido de mayúsculas): solo deben quedar los que se resuelven en Make.
   2. El usuario crea un escenario nuevo en Make y lo importa (**⋯ › Import blueprint**, o arrastrando el archivo al editor).
   3. En cada módulo elige las conexiones y los almacenes, que llegan vacíos. Si en un módulo *Create a Row* de Supabase la tabla aparece vacía, que elija `memory_stream`, salvo en los módulos 914, 915 y 920 de Memorizar, que escriben en `errores`.
   4. Si el escenario empieza por un webhook, en el módulo 1 crea uno nuevo (**Add**) con la clave en *API Key authentication* y te pasa su URL. Apúntala: la necesitan los que vienen después. En `01-telegram` el webhook se crea solo al elegir la conexión de Telegram.
   5. Guarda el escenario y fija su programación (segunda tabla).
   6. Después de importar `17-enviar`, añade su fila a la tabla `skills` con el SQL de su ficha, poniendo la URL de su webhook. Sin esa fila, Comprometer lo rechaza todo.

   | Marcador | Qué pones tú |
   | --- | --- |
   | `https://hook.eu1.make.com/__WEBHOOK_<ESCENARIO>__` | La URL del webhook de ese escenario. Sustituye la URL entera: el dominio depende de la zona de la cuenta. |
   | `__ID_USUARIO_TELEGRAM_AUTORIZADO__` | Su ID numérico de Telegram |

   `__HOOK_…__`, `__CONEXION_…__`, `__ALMACEN_…__` y los dos `__ID_ESCENARIO_…__` se resuelven en Make al elegirlos. Los últimos son el escenario Noticias, en el módulo 117 del Despertador, y Cumplir, en el módulo 1103 de Comprometer. `__IMTCONN__`, `__IMTHOOK__`, `__IMTINDEX__` y `__IMTLENGTH__` no son marcadores, sino claves del propio formato de Make: no los toques.

   | Escenario | Programación (hora de Madrid) |
   | --- | --- |
   | Los que empiezan por un webhook o por Telegram | *Immediately* |
   | Despertador | Cada día a las 5:00 |
   | Noticias | *On demand*, y activo: lo lanza el Despertador. |
   | Cumplir | Cada 30 minutos: laborables de 8:00 a 22:30 y fines de semana de 8:00 a 20:30. |

   Si la zona horaria de su cuenta de Make no es la de Madrid, convierte las horas.
7. Prueba el despliegue con dos mensajes, desde la cuenta del usuario y en el chat privado con el bot. Con «hola», Borja debe contestar, y en la tabla `memory_stream` de Supabase (**Table Editor**) deben aparecer dos observaciones nuevas, su mensaje y la respuesta, con importancia y embedding. Si aparecen sin ellos, Gemini ha fallado: el motivo está en la tabla `errores` y en el historial de Memorizar. Con «recuérdame ahora que beba agua», en horario de trabajo de Borja, debe decir que acepta el encargo, y en la tabla debe aparecer un recuerdo de tipo `compromiso`. Si no contesta, revisad el historial de Telegram y del Loop en Make: el aviso de error dice qué paso ha fallado.
8. Dile al usuario qué ha quedado desplegado, dónde están sus blueprints preparados y que Borja solo tiene una skill, la de escribirle: acepta recordatorios y preguntas, y rechaza lo demás. Dale un par de ejemplos de qué puede decirle a Borja (están en el README).

El nombre del agente, Borja, solo está escrito en un escenario: Telegram (módulos 981 y 70). Los demás lo reciben en cada llamada. Si el usuario quiere otro nombre, cámbialo en esa copia y en los dos registros del almacén Caché.

Si el usuario usa Claude en la app o en la web y no Claude Code, trabaja con el zip del repositorio que te adjunte: prepara igual las copias y entrégale cada blueprint como archivo cuando le toque importarlo.
