# Instrucciones de despliegue (para Claude)

Si eres Claude y el usuario te pidió desplegar este agente, haz esto. Funciona en Windows, Mac y Linux: revisa el sistema operativo y usa los comandos que le tocan.

Tú preparas los blueprints con los datos del usuario; lo demás lo hace él en Make, Supabase y Telegram, porque son sus cuentas. Guíale paso a paso y espera a que te confirme cada uno antes de seguir. No le pidas contraseñas, tokens ni claves de API: esos los pone él en las conexiones de Make.

> [!WARNING]
> Los blueprints publicados, y las imágenes que se dibujan a partir de ellos, son todavía anteriores al cambio de la memoria a Supabase, menos el de Noticias, que ya es el nuevo. La documentación ya describe la versión nueva. Hasta que se actualicen, los módulos de Telegram, el Loop, Escribir, Reflexionar, Recuperar, Olvidar, Cumplir y Despertador no coinciden con su ficha, y con estos blueprints no se puede desplegar la versión con Supabase. Díselo al usuario antes de empezar.

1. Clona el repositorio en una carpeta temporal:
   - Mac / Linux: `git clone --depth 1 https://github.com/aguscort/generative-agent /tmp/generative-agent`
   - Windows (PowerShell): `git clone --depth 1 https://github.com/aguscort/generative-agent $env:TEMP\generative-agent`
   - Si no hay git, descarga el zip del repositorio y descomprímelo.
2. Crea una carpeta de trabajo donde el usuario la encuentre, por ejemplo `Documentos/borja-despliegue`, y copia en ella los doce `escenarios/*/*.blueprint.json`. Trabaja siempre sobre esas copias: van a llevar las URL de sus webhooks, así que no las subas a ningún repositorio. Si trabajas dentro de un clon, usa la carpeta `despliegue/`, que está en `.gitignore`.
3. Comprueba con el usuario los requisitos del README y prepara con él la memoria en Supabase:
   - Que cree un proyecto en [supabase.com](https://supabase.com). El plan gratuito basta.
   - Que abra el **SQL Editor** del proyecto y ejecute, en orden, los tres bloques de SQL de la sección *Implementación* de `docs/base-de-datos.md`. Crean la tabla `memory_stream` y las funciones `recuperar`, `marcar_reflejadas` y `olvidar`.
   - Que localice, en **Project Settings**, los dos datos que le pedirá Make: el **Project ID** y una clave de **API Keys › Secret keys**. La clave publicable no sirve. La secreta da acceso completo a la base de datos: que la pegue solo en Make, no en el chat.
4. Que prepare en Make:
   - Las conexiones con Supabase (Project ID y clave secreta), con Gemini (clave de la API de Google AI Studio) y con Telegram (token de `@BotFather`).
   - Un almacén de datos **Caché** con los campos `agente`, `chat_id`, `resumen` y `ventana` (texto) y `actualizado` (fecha). Dentro, a mano, un registro con clave `perfil|Borja`, `agente` = `Borja` y en `resumen` la descripción del personaje. Si no la tiene, propónsela tú y que la apruebe.
   - Un almacén **Compromisos** con los campos de la sección *El almacén Compromisos* de `escenarios/08-comprometer/README.md`: `momento`, `fin` y `creado` son fechas; `nivel` e `intentos`, números; el resto, texto.
   - Un almacén **Cartera** con los campos de texto `agente`, `chat_id` y `cartera`. Lo lee Noticias y puede quedarse vacío: ningún escenario publicado lo rellena todavía.
   - Una clave secreta para que los escenarios se llamen entre sí. Va en dos sitios: en la *API Key authentication* de cada webhook que cree y en una credencial de tipo API key para los módulos HTTP, que la envía en la cabecera `x-make-apikey`.
5. Pídele su ID numérico de Telegram: se lo da `@userinfobot`.
6. Importad los escenarios en este orden, para que cuando llegue cada uno ya existan los webhooks a los que llama: `03-escribir`, `05-recuperar`, `06-olvidar`, `08-comprometer`, `09-clasificar`, `07-resumen`, `04-reflexionar`, `02-loop`, `12-noticias`, `11-despertador`, `10-cumplir` y `01-telegram`. Con cada uno:
   1. Sustituye en su copia los marcadores que ya conozcas (tabla de abajo). Comprueba que sigue siendo JSON válido y lista los marcadores que quedan (`__` seguido de mayúsculas): solo deben quedar los que se resuelven en Make.
   2. El usuario crea un escenario nuevo en Make y lo importa (**⋯ › Import blueprint**, o arrastrando el archivo al editor).
   3. En cada módulo elige las conexiones y los almacenes, que llegan vacíos. Si en un módulo *Create a Row* de Supabase la tabla aparece vacía, que elija `memory_stream`.
   4. Si el escenario empieza por un webhook, en el módulo 1 crea uno nuevo (**Add**) con la clave en *API Key authentication* y te pasa su URL. Apúntala: la necesitan los que vienen después. En `01-telegram` el webhook se crea solo al elegir la conexión de Telegram.
   5. Guarda el escenario y fija su programación (segunda tabla).

   | Marcador | Qué pones tú |
   | --- | --- |
   | `https://hook.eu1.make.com/__WEBHOOK_<ESCENARIO>__` | La URL del webhook de ese escenario. Sustituye la URL entera: el dominio depende de la zona de la cuenta. |
   | `__ID_USUARIO_TELEGRAM_AUTORIZADO__` | Su ID numérico de Telegram |

   `__HOOK_…__`, `__CONEXION_…__` y `__ALMACEN_…__` se resuelven en Make al elegirlos. `__WEBHOOK_ACTUAR__`, en Cumplir, se queda como está: Actuar aún no está publicado. `__IMTCONN__`, `__IMTHOOK__`, `__IMTINDEX__` y `__IMTLENGTH__` no son marcadores, sino claves del propio formato de Make: no los toques.

   | Escenario | Programación (hora de Madrid) |
   | --- | --- |
   | Los que empiezan por un webhook o por Telegram | *Immediately* |
   | Despertador | Cada día a las 5:00 |
   | Noticias | Los días laborables a las 5:00. Lo lanzará el Despertador (*On demand*) cuando se actualice su blueprint: el publicado es anterior y no lo lanza. Déjalo desactivado hasta que se publique Actuar: si no, sus compromisos se acumulan sin cumplirse y, al llegar a 10 pendientes en un chat, Borja rechaza también lo que le pida el usuario. |
   | Cumplir | Cada 30 minutos: laborables de 8:00 a 22:30 y fines de semana de 8:00 a 20:30. Déjalo desactivado hasta que se publique Actuar: si no, cada compromiso vencido acabará en error. |

   Si la zona horaria de su cuenta de Make no es la de Madrid, convierte las horas.
7. Prueba el despliegue: que el usuario escriba «hola» al bot desde su cuenta. Borja debe contestar, y en la tabla `memory_stream` de Supabase (**Table Editor**) deben aparecer dos observaciones nuevas, su mensaje y la respuesta, con importancia y embedding. Si no contesta, revisad el historial de Telegram y del Loop en Make: el aviso de error dice qué paso ha fallado.
8. Dile al usuario qué ha quedado desplegado, dónde están sus blueprints preparados y que Cumplir y Noticias quedan desactivados hasta que se publique Actuar. Dale un par de ejemplos de qué puede decirle a Borja (están en el README).

El nombre del agente, Borja, está escrito literalmente en dos escenarios: Telegram (módulos 981 y 70) y Comprometer (los textos de sus respuestas). En el blueprint publicado del Despertador, que es anterior, aparece también en la clave `perfil|Borja`. Si el usuario quiere otro nombre, cámbialo en esas copias y en el registro del perfil.

Si el usuario usa Claude en la app o en la web y no Claude Code, trabaja con el zip del repositorio que te adjunte: prepara igual las copias y entrégale cada blueprint como archivo cuando le toque importarlo.
