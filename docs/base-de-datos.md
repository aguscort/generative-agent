# Base de datos de la memoria

La memoria de Borja es una base de datos PostgreSQL 17 alojada en Supabase, en el proyecto `human_proxy`. Tiene una tabla de recuerdos, `memory_stream`, otra para los fallos técnicos, `errores`, y tres funciones que hacen dentro de la base de datos lo que antes hacían los escenarios de Make: buscar, marcar y olvidar.

En la misma base de datos están las tres tablas de la ejecución: `skills`, `planes` y `carencias`. Su diseño se explica en la [sección 4.5 de ARQUITECTURA.md](ARQUITECTURA.md#45-qué-se-guarda); aquí está el SQL para crearlas, en el último bloque de la [implementación](#7-implementación).

Este documento describe el diseño, las razones de cada decisión y cómo está implementado. Cómo se llegó a él está en [migracion-supabase.md](migracion-supabase.md).

## 1. Qué guarda

Guarda el *memory stream* de Park *et al.* (2023): una lista de recuerdos en lenguaje natural, cada uno con su fecha, su importancia y su vector. En la misma tabla conviven lo que se dice en cada chat, lo que se le pide al agente y cómo acaba, y sus reflexiones. Los fallos de los escenarios van aparte, en la [tabla `errores`](#la-tabla-errores).

No guarda los compromisos vigentes, el perfil del agente ni la ventana de mensajes. Están en los almacenes de datos de Make. Lo que sí guarda es el recuerdo de cada petición, con lo que se decidió.

```mermaid
erDiagram
    memory_stream {
        text id PK
        text agente
        text chat_id
        text tipo
        text autor
        text memoria
        smallint importancia
        vector embedding "768 dimensiones"
        text_array evidencias "id de otros recuerdos"
        boolean reflejada
        timestamptz creado
        timestamptz ultimo_acceso
        text plan_ubicacion
        timestamptz plan_inicio
        integer plan_duracion_min
    }
    memory_stream }o--o{ memory_stream : "evidencias"
```

## 2. La tabla `memory_stream`

| Columna | Tipo | Obligatoria | Por defecto | Contenido |
|---|---|---|---|---|
| `id` | text, clave primaria | sí | `rec` y 14 caracteres al azar | Identificador del recuerdo |
| `agente` | text | sí | vacío | Nombre del agente. Queda vacío en los avisos de fallo que se escriben aquí directamente, cuando no se sabe de qué agente son |
| `chat_id` | text | sí | | Conversación a la que pertenece, o `GLOBAL` si vale para todas |
| `tipo` | text | sí | | Clase de recuerdo |
| `autor` | text | no | | `usuario`, `agente` o `sistema` |
| `memoria` | text | sí | | El recuerdo en lenguaje natural |
| `importancia` | smallint | no | | Importancia para la economía o para la relación con el interlocutor, de 1 a 10. La pone Gemini en Memorizar |
| `embedding` | vector(768) | no | | Vector semántico, de `gemini-embedding-2` |
| `evidencias` | text[] | sí | lista vacía | Identificadores de los recuerdos en los que se apoya una reflexión |
| `reflejada` | boolean | sí | `false` | Si la observación ya ha pasado por una reflexión |
| `creado` | timestamptz | sí | ahora | Cuándo se guardó |
| `ultimo_acceso` | timestamptz | sí | ahora | Última vez que Recuperar la devolvió. De aquí sale la recencia |
| `plan_ubicacion`, `plan_inicio`, `plan_duracion_min` | text, timestamptz, integer | no | | Datos de un plan. Hoy no las escribe ningún escenario; conservan lo que tenían 174 recuerdos |

**Tipos de recuerdo.** Los escenarios escriben tres:

| `tipo` | Qué es | Quién lo escribe |
|---|---|---|
| `observacion` | Lo que se dice en un chat | El Loop |
| `compromiso` | Una petición, con lo que se decidió y cómo se pensaba hacer; o cómo acabó un compromiso | Comprometer y Cumplir |
| `reflexion` | Las conclusiones del agente | Reflexionar |

En los datos hay además recuerdos de versiones anteriores, de tipo `conocimiento`, `plan` y `evento`.

Los de tipo `compromiso` se tratan casi como una observación: cuentan para el límite de mensajes de Telegram, si son del usuario, y pasan por la reflexión. La diferencia es que Olvidar no los borra, para que el agente pueda decir siempre qué se le ha pedido. A cambio, se acumulan.

**Recuerdos sin importancia o sin vector.** Son los que Memorizar guarda cuando Gemini falla, y los que no pasan por él: los recuerdos de un compromiso que Comprometer o Cumplir guardan por su cuenta cuando Memorizar no responde, y ocho avisos de fallo que se escriben aquí directamente. Compiten en la búsqueda con importancia o relevancia cero, y Olvidar nunca borra los que no tienen importancia.

### La tabla `errores`

Guarda los fallos técnicos de los escenarios. No forman parte de la memoria: un fallo de Make no es algo que el agente haya vivido, y si estuviera entre los recuerdos saldría en las búsquedas y entraría en las reflexiones.

| Columna | Tipo | Obligatoria | Por defecto | Contenido |
|---|---|---|---|---|
| `id` | bigint, clave primaria | sí | número correlativo | Número del error |
| `creado` | timestamptz | sí | ahora | Cuándo se apuntó |
| `agente` | text | sí | vacío | Agente para el que trabajaba el escenario |
| `chat_id` | text | sí | | Conversación, o `GLOBAL` |
| `error` | text | sí | | `Error en <Escenario> › <paso> (<servicio>)`, con el compromiso o el recuerdo que se estaba tratando |

La escribe Memorizar, con lo que le llega de tipo `error` y con sus propios fallos de Gemini. Ningún escenario la lee: es para quien mantiene el agente.

## 3. Decisiones de diseño

**Una sola tabla.** Todos los recuerdos se buscan juntos y se puntúan con la misma fórmula. Separarlos por tipo o por agente obligaría a unirlos en cada búsqueda.

**Los identificadores son cortos y empiezan por `rec`.** El prompt de Reflexionar pide copiar los que empiezan así, y cuanto más cortos son, menos riesgo hay de que Gemini los copie mal. Es además el formato que ya tenían los recuerdos anteriores a esta base de datos, de modo que las citas de las reflexiones antiguas siguen valiendo.

**`tipo` y `autor` son texto libre.** La base de datos no rechaza un valor nuevo, así que añadir un tipo no exige cambiarla. A cambio, una errata tampoco se detecta.

**`importancia` se comprueba y puede faltar.** Un valor fuera del 1 al 10 se rechaza. La ausencia de valor significa «no puntuado», que no es lo mismo que poco importante: por eso Olvidar no toca esos recuerdos.

**Las evidencias son una lista, no una tabla de relaciones.** Una reflexión cita pocos recuerdos, cuatro como máximo hasta ahora, y siempre se leen con ella. El coste es que PostgreSQL no comprueba que los identificadores existan. La función `olvidar` cubre el caso que importa, porque nunca borra un recuerdo citado. En la copia inicial, las 85 citas apuntaban a recuerdos que existen.

**No se guarda quién cita a cada recuerdo.** Se calcula al olvidar. Guardarlo sería tener el mismo dato en dos sitios.

**La distancia entre vectores se calcula de forma exacta, sin índice vectorial.** Un índice aproximado sirve para buscar entre cientos de miles de vectores y puede dejarse alguno. Aquí la fórmula necesita la relevancia de todos los candidatos para normalizarla, y nunca son más de 1.300 por búsqueda.

**Un índice por agente, chat y fecha.** Es el orden en que se seleccionan los candidatos: los de un agente, en un chat y en `GLOBAL`, del más reciente al más antiguo.

**Los cálculos van en funciones de la base de datos.** Así los datos no viajan a Make para ser procesados, y cada tarea es una sola operación. El inconveniente es que parte de la lógica del agente ya no se ve en el escenario, y para cambiarla hay que tocar SQL.

## 4. Las funciones

### 4.1. `recuperar`

Devuelve los recuerdos que mejor responden a una o varias consultas.

| Parámetro | Por defecto | Contenido |
|---|---|---|
| `p_agente`, `p_chat_id` | | De quién y de qué chat. Siempre se añaden los recuerdos de `GLOBAL` |
| `p_consultas` | | Lista de vectores, uno por consulta: `[[768 números], …]` |
| `p_k` | 10 | Cuántos recuerdos devolver por consulta |
| `p_marcar` | `true` | Si anota el acceso de los recuerdos devueltos. Hoy ningún escenario pide que no |
| `p_ahora` | ahora | Momento desde el que se mide la recencia. Sirve para las pruebas |
| `p_recientes`, `p_importantes` | 300 y 1.000 | Cuántos candidatos se consideran de cada grupo |

Funciona en cuatro pasos:

1. **Elige los candidatos.** Son los 300 recuerdos más recientes y, además, hasta 1.000 que sean reflexiones o tengan importancia 6 o más. Un recuerdo que esté en los dos grupos cuenta una vez.
2. **Calcula tres valores** para cada candidato y consulta:
   - recencia: 0,995 elevado a las horas que han pasado desde el último acceso;
   - importancia: la que tenga, o 0 si no tiene;
   - relevancia: la similitud coseno entre su vector y el de la consulta, o 0 si no tiene vector.
3. **Normaliza cada valor entre 0 y 1** con el mínimo y el máximo de los candidatos, y los suma. La puntuación va de 0 a 3. Si todos los candidatos tienen el mismo valor, ese componente vale 0.
4. **Ordena, recorta y marca.** Se queda con los `p_k` mejores de cada consulta y actualiza su `ultimo_acceso`. Los empates se resuelven a favor del más reciente.

Responde con un JSON:

```json
{
  "memorias": [{"id": "rec…", "memoria": "…", "tipo": "observacion", "creado": "…",
                "score": 2.2218, "recencia": 0.9994, "importancia": 0.375, "relevancia": 0.8474}],
  "texto": "1. …\n2. …",
  "texto_ids": "(rec…) …\n(rec…) …",
  "total_evaluadas": 312,
  "resultados": [{"memorias": [], "texto": "", "texto_ids": ""}]
}
```

`resultados` tiene un bloque por consulta, en el mismo orden. `memorias`, `texto` y `texto_ids` repiten el primero, para quien solo hace una.

### 4.2. `marcar_reflejadas`

Recibe `p_ids`, los identificadores separados por comas, y pone `reflejada` en `true`. Devuelve `{"marcadas": n}`. Marca exactamente lo que Reflexionar ha leído, de modo que una observación que llegue mientras reflexiona queda para la siguiente.

### 4.3. `olvidar`

Recibe `p_agente` y borra, hasta 1.000 por llamada, los recuerdos que cumplen todas estas condiciones:

- son observaciones y ya se han reflejado;
- tienen importancia, y es menor que 4;
- ninguna reflexión los cita como evidencia;
- no se usan desde antes de las 00:00 (UTC) de hace 15 días, según `ultimo_acceso`.

Devuelve `{"borrados": n}` y no escribe nada en la memoria.

El plazo cuenta desde el último uso, y no desde que se creó, para no borrar algo que el agente sigue recordando. Es el mismo dato con el que `recuperar` mide la recencia.

`p_ahora` permite probarla con otra fecha.

## 5. Seguridad

- **Las tablas están cerradas por defecto.** Tienen activada la seguridad por filas (RLS) sin ninguna política, y los roles públicos de Supabase, `anon` y `authenticated`, no tienen permisos. Con la clave publicable no se puede leer nada.
- **Las funciones solo las ejecuta `service_role`**, el rol de la clave secreta. Se ejecutan con los permisos de quien las llama.
- **La clave secreta solo está en la conexión de Make.** Quien la tenga puede leer y borrar toda la memoria. Si se filtra, hay que revocarla en Supabase y crear otra.
- **`search_path` vacío.** Las funciones nombran siempre el esquema de lo que usan, para que nadie pueda sustituir una tabla o un operador por otro con el mismo nombre.

El revisor de seguridad de Supabase da un solo tipo de aviso, informativo: que las tablas tienen RLS sin políticas. Es lo que se busca.

## 6. Cómo la usa cada escenario

Make se conecta con el módulo oficial de Supabase. Para escribir una fila nueva se usa *Create a Row*; para lo demás, *Make an API Call*.

| Escenario | Módulo | Llamada |
|---|---|---|
| Telegram | 981 | `GET /rest/v1/memory_stream`: mensajes y peticiones del usuario en los últimos 10 minutos, 10 como máximo |
| Memorizar | 912 | *Create a Row* en `memory_stream` con el recuerdo, su importancia y su vector |
| Memorizar | 920, 914 y 915 | *Create a Row* en `errores` |
| Recuperar | 917 | `POST /rest/v1/rpc/recuperar` |
| Reflexionar | 972 | `GET /rest/v1/memory_stream`: observaciones y recuerdos de compromisos del chat sin reflejar, 500 como máximo |
| Reflexionar | 974, 975 | `POST /rest/v1/rpc/marcar_reflejadas` |
| Olvidar | 1007 | `POST /rest/v1/rpc/olvidar` |
| Despertador | 1120 | `GET /rest/v1/memory_stream`: chats con observaciones sin reflejar |
| Clasificar | 956 | `GET /rest/v1/memory_stream`: peticiones anteriores del chat, con lo que se decidió, y mensajes del usuario; 40 como máximo |
| Comprometer | 1081 | `POST /rest/v1/rpc/catalogo_leer` |
| Comprometer | 1101 | *Create a Row* con el recuerdo de la petición, si falla Memorizar |
| Cumplir | 1221, 1222 y 1239 | *Create a Row* con el recuerdo de cómo acabó un compromiso, si falla Memorizar |
| Actuar, Observar y Refinar | 1143, 1019 y 1017 | `POST /rest/v1/rpc/ejecucion_leer` |
| Actuar, Observar y Refinar | 1145, 1147, 1150 y 1154; 1021; 1018 y 1019 | `POST /rest/v1/rpc/plan_guardar` |
| Despertador, Noticias, Cumplir | 1118 y 1119; 1113 y 1114; 1205 | *Create a Row* en `memory_stream` con un aviso de fallo |
| Actuar, Observar y Refinar | 1141, 1017 y 1015 | *Create a Row* en `memory_stream` con un aviso de fallo |

El cuerpo de la llamada a `recuperar`:

```
{"p_agente": "{{escapeJSON(1.agente)}}", "p_chat_id": "{{escapeJSON(1.chat_id)}}",
 "p_consultas": [{{10.text}}], "p_k": {{ifempty(1.k; 10)}},
 "p_marcar": {{if(1.marcar = "no"; "false"; "true")}}}
```

### Reglas para no tropezar

- **Los vectores se unen con `join`:** `[{{join(2.embedding.values; ",")}}]`. Si se mapea la lista directamente, Make la separa con un espacio de no separación y PostgreSQL la rechaza.
- **Un vector que puede faltar** lleva los corchetes dentro de la fórmula: `{{if(3.embedding.values; replace("[x]"; "x"; join(3.embedding.values; ",")); null)}}`. Así el campo queda vacío de verdad. Con los corchetes sueltos llegaría `[]`, y PostgreSQL lo rechaza.
- **Las evidencias se escriben con la sintaxis de listas de PostgreSQL:** `{ {{join(1.evidencias; ",")}} }`. Funciona también con la lista vacía, pero no con un texto: `join` lo deja vacío.
- **En `map`, el nombre del campo va entre comillas:** `map(972.body; "importancia")`.
- **Las fechas de los filtros van en UTC y con la Z al final:** `formatDate(addMinutes(now; -10); "YYYY-MM-DDTHH:mm:ss[Z]"; "UTC")`.
- **Una lectura devuelve una sola lista en `body`,** vacía si no hay nada. No hace falta agregador: basta `length(972.body)`.
- **Los recuerdos nuevos se guardan a través de Memorizar.** Es quien pone la importancia y el vector. *Create a Row* directo queda para cuando Memorizar no responde.

## 7. Implementación

La memoria se ha construido con seis migraciones, que Supabase conserva en su historial:

| Migración | Qué hace |
|---|---|
| `crear_memory_stream` | Extensión `vector`, tabla, índice y permisos |
| `crear_recuperar` | Función `recuperar` |
| `crear_marcar_reflejadas_y_olvidar` | Extensión `pgcrypto`, formato de los identificadores nuevos, `agente` vacío por defecto y las otras dos funciones |
| `olvidar_sin_registro_si_no_borra` | `olvidar` deja de escribir cuando no borra nada |
| `crear_errores` | Tabla `errores` y sus permisos |
| `olvidar_desde_ultimo_uso_y_sin_nota` | `olvidar` cuenta desde el último uso y no escribe nada |

Después de la primera se cargaron los 471 recuerdos que ya existían y se compararon las huellas de todos los campos y vectores.

El SQL siguiente reúne el resultado de todas y sirve para recrear la base de datos en un proyecto vacío, ejecutado en este orden. El de las funciones es copia literal del aplicado. La tabla se recreó aparte para comprobarlo, y coincidieron las columnas, los valores por defecto, las restricciones, el índice y los permisos.

<details>
<summary><b>Tablas, índice y permisos</b></summary>

```sql
create extension if not exists vector with schema extensions;
create extension if not exists pgcrypto with schema extensions;

create table public.memory_stream (
  id                text primary key
                    default ('rec' || substr(translate(encode(extensions.gen_random_bytes(24), 'base64'), '+/=', ''), 1, 14)),
  agente            text not null default '',
  chat_id           text not null,
  tipo              text not null,
  autor             text,
  memoria           text not null,
  importancia       smallint check (importancia between 1 and 10),
  embedding         extensions.vector(768),
  evidencias        text[] not null default '{}',
  reflejada         boolean not null default false,
  creado            timestamptz not null default now(),
  ultimo_acceso     timestamptz not null default now(),
  plan_ubicacion    text,
  plan_inicio       timestamptz,
  plan_duracion_min integer
);

create index memory_stream_agente_chat_creado on public.memory_stream (agente, chat_id, creado desc);

alter table public.memory_stream enable row level security;
revoke all on public.memory_stream from anon, authenticated;
grant all on public.memory_stream to service_role;

-- Fallos técnicos de los escenarios. No forman parte de la memoria del agente
create table public.errores (
  id      bigint generated always as identity primary key,
  creado  timestamptz not null default now(),
  agente  text not null default '',
  chat_id text not null,
  error   text not null
);

alter table public.errores enable row level security;
revoke all on public.errores from public, anon, authenticated;
grant select, insert, update, delete on public.errores to service_role;
```

</details>

<details>
<summary><b>Función <code>recuperar</code></b></summary>

```sql
create or replace function public.recuperar(
  p_agente       text,
  p_chat_id      text,
  p_consultas    jsonb,                        -- lista de vectores: [[768 números], ...]
  p_k            integer     default 10,
  p_marcar       boolean     default true,     -- anota el último acceso de los recuerdos devueltos
  p_ahora        timestamptz default now(),
  p_recientes    integer     default 300,
  p_importantes  integer     default 1000
) returns jsonb
language plpgsql
set search_path = ''
as $$
declare
  v_total      integer;
  v_resultados jsonb;
  v_ids        text[];
begin
  -- Park et al. (2023, §4.1): puntuación = recencia + importancia + relevancia, cada una normalizada min-max a [0,1]
  with candidatos as materialized (
    select m.id, m.memoria, m.tipo, m.creado, m.embedding,
           coalesce(m.importancia, 0)::float8 as imp,
           power(0.995::float8, greatest(0, extract(epoch from (p_ahora - m.ultimo_acceso))::float8 / 3600)) as rec
    from public.memory_stream m
    where m.id in (
      (select a.id from public.memory_stream a
        where a.agente = p_agente and a.chat_id in (p_chat_id, 'GLOBAL')
        order by a.creado desc, a.id limit p_recientes)
      union
      (select b.id from public.memory_stream b
        where b.agente = p_agente and b.chat_id in (p_chat_id, 'GLOBAL')
          and (b.tipo = 'reflexion' or b.importancia >= 6)
        order by b.creado desc, b.id limit p_importantes))
  ),
  consultas as (
    select t.n, (t.v::text)::extensions.vector(768) as q
    from jsonb_array_elements(p_consultas) with ordinality as t(v, n)
  ),
  crudos as (
    select c.n, k.*, coalesce(1 - (k.embedding operator(extensions.<=>) c.q), 0) as rel
    from consultas c cross join candidatos k
  ),
  limites as (
    select crudos.*,
           min(rec) over w as rec0, max(rec) over w as rec1,
           min(imp) over w as imp0, max(imp) over w as imp1,
           min(rel) over w as rel0, max(rel) over w as rel1
    from crudos window w as (partition by n)
  ),
  normales as (
    select n, id, memoria, tipo, creado,
           case when rec1 > rec0 then (rec - rec0) / (rec1 - rec0) else 0 end as s_rec,
           case when imp1 > imp0 then (imp - imp0) / (imp1 - imp0) else 0 end as s_imp,
           case when rel1 > rel0 then (rel - rel0) / (rel1 - rel0) else 0 end as s_rel
    from limites
  ),
  puestos as (
    select normales.*, s_rec + s_imp + s_rel as score,
           row_number() over (partition by n order by s_rec + s_imp + s_rel desc, creado desc, id) as puesto
    from normales
  ),
  mejores as (
    select * from puestos where puesto <= greatest(p_k, 0)
  ),
  bloques as (
    select c.n,
           jsonb_build_object(
             'memorias', coalesce(jsonb_agg(jsonb_build_object(
                'id', m.id, 'memoria', m.memoria, 'tipo', m.tipo, 'creado', m.creado,
                'score', round(m.score::numeric, 4), 'recencia', round(m.s_rec::numeric, 4),
                'importancia', round(m.s_imp::numeric, 4), 'relevancia', round(m.s_rel::numeric, 4)
              ) order by m.puesto) filter (where m.id is not null), '[]'::jsonb),
             'texto',     coalesce(string_agg(m.puesto || '. ' || m.memoria, E'\n' order by m.puesto), ''),
             'texto_ids', coalesce(string_agg('(' || m.id || ') ' || m.memoria, E'\n' order by m.puesto), '')
           ) as bloque
    from consultas c left join mejores m on m.n = c.n
    group by c.n
  )
  select (select count(*) from candidatos),
         (select jsonb_agg(bloque order by n) from bloques),
         (select array_agg(distinct id) from mejores)
    into v_total, v_resultados, v_ids;

  if p_marcar and v_ids is not null then
    update public.memory_stream set ultimo_acceso = p_ahora where id = any(v_ids);
  end if;

  return coalesce(v_resultados -> 0, '{"memorias": [], "texto": "", "texto_ids": ""}'::jsonb)
         || jsonb_build_object('total_evaluadas', v_total, 'resultados', coalesce(v_resultados, '[]'::jsonb));
end
$$;

comment on function public.recuperar is 'Recuperación de memorias de Human_proxy. Misma fórmula que el módulo 5 del escenario Recuperar de Make.';
revoke execute on function public.recuperar(text, text, jsonb, integer, boolean, timestamptz, integer, integer) from public, anon, authenticated;
grant execute on function public.recuperar(text, text, jsonb, integer, boolean, timestamptz, integer, integer) to service_role;
```

</details>

<details>
<summary><b>Funciones <code>marcar_reflejadas</code> y <code>olvidar</code></b></summary>

```sql
-- Reflexionar: marca como reflejadas las observaciones que ha leído (identificadores separados por comas)
create or replace function public.marcar_reflejadas(p_ids text)
returns jsonb language sql set search_path to '' as $$
  with marcadas as (
    update public.memory_stream set reflejada = true
     where id = any (string_to_array(replace(p_ids, ' ', ''), ','))
    returning 1)
  select jsonb_build_object('marcadas', count(*)) from marcadas;
$$;

create or replace function public.olvidar(p_agente text, p_ahora timestamptz default now())
returns jsonb language plpgsql set search_path to '' as $$
declare v_n integer;
begin
  -- Se olvidan las observaciones reflejadas, de importancia menor que 4, sin citar y sin usar desde hace más de 15 días
  with olvidables as (
    select m.id from public.memory_stream m
     where m.agente = p_agente and m.tipo = 'observacion' and m.reflejada and m.importancia < 4
       and m.ultimo_acceso < (date_trunc('day', p_ahora at time zone 'UTC') - interval '15 days') at time zone 'UTC'
       and not exists (select 1 from public.memory_stream r where m.id = any (r.evidencias))
     order by m.ultimo_acceso limit 1000),
  borradas as (
    delete from public.memory_stream m using olvidables o where m.id = o.id returning 1)
  select count(*) into v_n from borradas;

  return jsonb_build_object('borrados', v_n);
end $$;

revoke all on function public.marcar_reflejadas(text) from public, anon, authenticated;
revoke all on function public.olvidar(text, timestamptz) from public, anon, authenticated;
grant execute on function public.marcar_reflejadas(text) to service_role;
grant execute on function public.olvidar(text, timestamptz) to service_role;
```

</details>

<details>
<summary><b>Tablas y funciones de la ejecución</b></summary>

Reúne el resultado de las migraciones de la ejecución. Se ha ensayado entero en un esquema aparte y coincide con lo aplicado, salvo dos columnas de `skills`, `creado` y `actualizado`, que ya no se usan y aquí no se crean. Los comentarios del SQL dicen quién usa hoy cada función.

La tabla `skills` se crea vacía. La fila de la única skill que hay, `enviar`, está en [su ficha](../escenarios/17-enviar#configuración-al-importar), porque lleva la URL de su webhook, que es distinta en cada instalación.

```sql
-- Lo que el agente sabe hacer: una fila por skill
create table public.skills (
  nombre     text primary key check (nombre ~ '^[a-z_]+$'),
  sirve_para text not null check (sirve_para <> ''),
  necesita   jsonb not null default '{}' check (jsonb_typeof(necesita) = 'object'),                       -- {dato: descripción}
  devuelve   jsonb not null check (jsonb_typeof(devuelve) = 'object' and devuelve <> '{}'),               -- {dato: descripción}
  efecto     text not null check (efecto in ('lee', 'escribe')),
  estado     text not null default 'averiada' check (estado in ('activa', 'averiada', 'retirada')),
  webhook    text check (webhook ~ '^https://'),
  constraint activa_con_webhook check (estado <> 'activa' or webhook is not null)
);

-- Un plan por fila. No se borran al terminar: son el histórico de la ejecución
create table public.planes (
  id         uuid primary key default gen_random_uuid(),
  compromiso text not null check (compromiso <> ''),
  agente     text not null,
  chat_id    text not null,
  objetivo   text not null default '',
  numero     smallint not null check (numero > 0),
  pasos      jsonb not null default '[]' check (jsonb_typeof(pasos) = 'array'),
  estado     text not null default 'en_curso' check (estado in ('en_curso', 'cumplido', 'sustituido', 'fallido')),
  motivo     text not null default '',
  creado     timestamptz not null default now(),
  cerrado    timestamptz,
  unique (compromiso, numero)
);
create unique index planes_uno_en_curso on public.planes (compromiso) where estado = 'en_curso';

-- Lo que el agente ha echado en falta para cumplir un encargo
create table public.carencias (
  dato       text primary key check (dato ~ '^[a-z0-9_]+$'),
  para_que   text not null,
  encargo    text not null,
  compromiso text not null,
  veces      integer not null default 1 check (veces > 0),
  desde      timestamptz not null default now(),
  ultima     timestamptz not null default now()
);

alter table public.skills enable row level security;
alter table public.planes enable row level security;
alter table public.carencias enable row level security;
revoke all on public.skills, public.planes, public.carencias from anon, authenticated;
grant all on public.skills, public.planes, public.carencias to service_role;

-- Actuar, Observar y Refinar: el último plan, los anteriores, las skills y las carencias, de una vez
create or replace function public.ejecucion_leer(p_compromiso text)
returns jsonb language sql stable set search_path to '' as $$
  select jsonb_build_object(
    'plan', (select to_jsonb(p) - 'id' - 'creado' - 'cerrado' from public.planes p
             where p.compromiso = p_compromiso order by p.numero desc limit 1),
    'anteriores', coalesce((select jsonb_agg(jsonb_build_object('numero', p.numero, 'estado', p.estado, 'motivo', p.motivo, 'pasos', p.pasos) order by p.numero)
                            from public.planes p where p.compromiso = p_compromiso
                              and p.numero < (select max(q.numero) from public.planes q where q.compromiso = p_compromiso)), '[]'::jsonb),
    'skills', coalesce((select jsonb_agg(to_jsonb(s) order by s.nombre) from public.skills s where s.estado <> 'retirada'), '[]'::jsonb),
    'carencias', coalesce((select jsonb_agg(jsonb_build_object('dato', c.dato, 'para_que', c.para_que) order by c.dato) from public.carencias c), '[]'::jsonb)
  );
$$;

-- Comprometer: las skills y las carencias, escritas para el prompt
create or replace function public.catalogo_leer()
returns jsonb language sql stable set search_path to '' as $$
  with fichas as (
    select s.estado, s.nombre,
      format('%s: %s. Necesita: %s. Devuelve: %s.', s.nombre, s.sirve_para,
        coalesce((select string_agg(format('%s (%s)', e.key, e.value), ', ' order by e.key) from jsonb_each_text(s.necesita) e), 'nada'),
        (select string_agg(format('%s (%s)', e.key, e.value), ', ' order by e.key) from jsonb_each_text(s.devuelve) e)) as ficha
    from public.skills s
  )
  select jsonb_build_object(
    'activas', coalesce((select string_agg(ficha, E'\n' order by nombre) from fichas where estado = 'activa'), 'Ninguna.'),
    'averiadas', coalesce((select string_agg(ficha, E'\n' order by nombre) from fichas where estado = 'averiada'), 'Ninguna.'),
    'carencias', coalesce((select string_agg(format('%s: %s', c.dato, c.para_que), E'\n' order by c.dato) from public.carencias c), 'Ninguna.')
  );
$$;

-- La usan las dos funciones siguientes: apunta lo que ha faltado. Un mismo compromiso no cuenta dos veces; un encargo rechazado cuenta siempre
create or replace function public.carencias_apuntar(p_faltan jsonb, p_encargo text, p_compromiso text default null)
returns integer language plpgsql set search_path to '' as $$
declare
  f jsonb;
  n integer := 0;
  clave text := coalesce(nullif(p_compromiso, ''), 'rechazado ' || gen_random_uuid());
begin
  for f in select * from jsonb_array_elements(coalesce(p_faltan, '[]'::jsonb)) loop
    insert into public.carencias as c (dato, para_que, encargo, compromiso)
    values (f->>'dato', f->>'para_que', coalesce(p_encargo, ''), clave)
    on conflict (dato) do update
      set veces = c.veces + case when c.compromiso = excluded.compromiso then 0 else 1 end,
          encargo = excluded.encargo, compromiso = excluded.compromiso, ultima = now();
    n := n + 1;
  end loop;
  return n;
end;
$$;

-- Ya no la llama ningún escenario. Apuntaba lo que faltaba para un encargo que Clasificar decía no saber hacer
create or replace function public.carencias_de_mensaje(p_clasificacion jsonb, p_encargo text)
returns integer language sql set search_path to '' as $$
  select public.carencias_apuntar(coalesce(jsonb_agg(jsonb_build_object('dato', n.dato, 'para_que', n.para_que)), '[]'::jsonb), p_encargo)
  from (
    select distinct on (d.dato) d.dato, d.para_que
    from jsonb_array_elements(case when jsonb_typeof(p_clasificacion->'necesita') = 'array' then p_clasificacion->'necesita' else '[]'::jsonb end) e
    cross join lateral (select
      left(trim(both '_' from regexp_replace(translate(lower(e->>'dato'), 'áéíóúüñ', 'aeiouun'), '[^a-z0-9]+', '_', 'g')), 60) as dato,
      coalesce(e->>'para_que', '') as para_que) d
    where d.dato <> '' and d.para_que <> ''
      and not exists (select 1 from public.skills s where s.estado <> 'retirada' and (s.nombre = e->>'skill' or s.devuelve ? d.dato))
    order by d.dato
  ) n;
$$;

-- Actuar, Observar y Refinar: guarda un plan y apunta lo que ha faltado
create or replace function public.plan_guardar(p_plan jsonb)
returns jsonb language plpgsql set search_path to '' as $$
declare
  fila public.planes;
begin
  insert into public.planes as p (compromiso, agente, chat_id, objetivo, numero, pasos, estado, motivo, cerrado)
  values (p_plan->>'compromiso', p_plan->>'agente', p_plan->>'chat_id', coalesce(p_plan->>'objetivo', ''), (p_plan->>'numero')::smallint,
          coalesce(p_plan->'pasos', '[]'::jsonb), p_plan->>'estado', coalesce(p_plan->>'motivo', ''),
          case when p_plan->>'estado' = 'en_curso' then null else now() end)
  on conflict (compromiso, numero) do update
    set pasos = excluded.pasos, estado = excluded.estado, motivo = excluded.motivo, cerrado = excluded.cerrado
  returning p.* into fila;
  perform public.carencias_apuntar(p_plan->'faltan', p_plan->>'encargo', fila.compromiso);
  return jsonb_build_object('numero', fila.numero, 'estado', fila.estado);
end;
$$;

revoke all on function public.ejecucion_leer(text), public.catalogo_leer(), public.carencias_apuntar(jsonb, text, text),
  public.carencias_de_mensaje(jsonb, text), public.plan_guardar(jsonb) from public, anon, authenticated;
grant execute on function public.ejecucion_leer(text), public.catalogo_leer(), public.carencias_apuntar(jsonb, text, text),
  public.carencias_de_mensaje(jsonb, text), public.plan_guardar(jsonb) to service_role;
```

</details>

## 8. Rendimiento y capacidad

Medido el 30 de diciembre de 2026 con 471 recuerdos:

| Medida | Valor |
|---|---|
| Búsqueda con una consulta, 312 candidatos | 9 ms |
| Búsqueda con tres consultas, 312 candidatos | 22 ms |
| Tamaño de un vector | 3 KB |
| Tamaño medio de un recuerdo, con vector e índices | 5 KB |
| Tamaño de la tabla | 2,3 MB |
| Tamaño de la base de datos | 13 MB |

Los tiempos son los de la base de datos, sin contar la red ni Make. Son la mediana de diez búsquedas.

Con 500 MB en el plan gratuito caben unos 95.000 recuerdos. El tiempo de búsqueda depende sobre todo de los candidatos, que tienen un tope de 1.300. Con el tope lleno cabe esperar unas cuatro veces más que ahora, aunque no se ha medido.

## 9. Mantenimiento

**Copias de seguridad.** El plan gratuito no las hace. Hay que exportar la tabla a mano, desde el panel de Supabase o con `pg_dump`.

**Pausa.** El plan gratuito pausa el proyecto tras una semana de poca actividad. Se puede [reactivar desde el panel durante un año](https://supabase.com/docs/guides/platform/upgrading); después solo queda descargar la copia.

**Cambios de estructura.** Se hacen con una migración nueva, no a mano en el editor, para que quede registro.

**Cambio del modelo de vectores.** Dos modelos distintos no producen vectores comparables. Si se cambia `gemini-embedding-2`, hay que recalcular todos los vectores y, si varía el número de dimensiones, modificar la columna.

Consultas útiles para el editor SQL de Supabase:

```sql
-- Recuerdos por agente, chat y tipo
select agente, chat_id, tipo, count(*), max(creado) as ultimo
from memory_stream group by 1, 2, 3 order by 1, 2, 3;

-- Importancia pendiente de reflejar en cada chat (Reflexionar actúa a partir de 30)
select agente, chat_id, count(*) as observaciones, sum(importancia) as importancia
from memory_stream where tipo in ('observacion', 'compromiso') and not reflejada group by 1, 2 order by 4 desc nulls last;

-- Qué se le ha pedido al agente, qué decidió y cómo acabó
select creado, agente, chat_id, memoria
from memory_stream where tipo = 'compromiso' order by creado desc;

-- Errores registrados en los últimos 7 días
select creado, agente, chat_id, error
from errores where creado > now() - interval '7 days'
order by creado desc;

-- Recuerdos que se guardaron sin importancia o sin vector porque Gemini falló
select id, creado, agente, chat_id, tipo, memoria
from memory_stream where (importancia is null or embedding is null) and autor is distinct from 'sistema'
order by creado desc;

-- Una reflexión con las evidencias que cita
select r.memoria as reflexion, e.id, e.memoria as evidencia
from memory_stream r join memory_stream e on e.id = any (r.evidencias)
where r.id = 'rec…';

-- Qué borraría Olvidar hoy, sin borrar nada
select id, creado, ultimo_acceso, importancia, memoria from memory_stream m
where agente = 'Borja' and tipo = 'observacion' and reflejada and importancia < 4
  and ultimo_acceso < (date_trunc('day', now() at time zone 'UTC') - interval '15 days') at time zone 'UTC'
  and not exists (select 1 from memory_stream r where m.id = any (r.evidencias));
```

## 10. Límites conocidos

- **Ocho avisos de fallo entran todavía en la memoria.** Son los que se escriben directamente en `memory_stream`. Solo uno de ellos, el 1114 de Noticias, lleva agente, y es el único que puede salir en una búsqueda.
- **Nadie completa los recuerdos guardados sin importancia o sin vector.** Se quedan así aunque Gemini vuelva a funcionar.
- **La tabla `errores` crece sin límite.** Hay que vaciarla a mano.
- **Los recuerdos de compromisos no se olvidan.** Es a propósito, pero crecen sin límite: uno por petición y otro por final.
- **Lo que está en `GLOBAL` no se olvida.** Reflexionar trabaja por chat, así que esas observaciones nunca quedan marcadas como reflejadas.
- **Nada impide borrar a mano un recuerdo citado.** La protección está en `olvidar`, no en la tabla.
- **Un chat con más de 500 observaciones pendientes** se refleja en varias veces, empezando por las más recientes.

## Referencias

- Park, J. S. *et al.* (2023). *Generative Agents: Interactive Simulacra of Human Behavior*. [arXiv:2304.03442](https://arxiv.org/abs/2304.03442)
- [Extensión `pgvector`](https://github.com/pgvector/pgvector)
- [Límites del plan gratuito de Supabase](https://supabase.com/kb/faqs/platform/database-only-cost)
