"""Dibuja las vistas del README a partir de los blueprints de Make.

Uso:  python3 herramientas/vistas.py [raíz del repositorio]

Genera:
  assets/escenarios/<escenario>.png   el flujo de cada escenario (módulos, rutas, filtros y manejadores de error)
  assets/mapa.png                     qué escenario llama a cuál, sacado de los módulos HTTP y de los que lanzan escenarios

Solo usa la biblioteca estándar de Python para escribir los SVG; para pasarlos a PNG necesita
rsvg-convert (librsvg: `brew install librsvg` en Mac, `apt install librsvg2-bin` en Linux).
Si no lo encuentra, deja los .svg en su lugar.
"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from xml.sax.saxutils import escape

FUENTE = "Inter, 'Helvetica Neue', Helvetica, Arial, sans-serif"
TINTA, GRIS, LINEA, ACENTO = "#1B1B1F", "#6B6F76", "#A3A7AE", "#EE4A30"

# familia: (etiqueta de la leyenda, color)
FAMILIAS = {
    "webhook":  ("Webhook", "#E5484D"),
    "http":     ("HTTP → otro escenario", "#3E63DD"),
    "telegram": ("Telegram", "#229ED9"),
    "make":     ("Make → otro escenario", "#6D28D9"),
    "supabase": ("Supabase", "#3ECF8E"),
    "gemini":   ("Gemini", "#8E4EC6"),
    "claude":   ("Claude", "#D97757"),
    "almacen":  ("Almacén de datos", "#12A594"),
    "flujo":    ("Control de flujo", "#5B8C2A"),
    "util":     ("Herramientas", "#687076"),
    "codigo":   ("Código", "#1B1B1F"),
    "json":     ("JSON", "#8D8D86"),
    "rss":      ("RSS", "#F76B15"),
}
GRUPOS = {"Gateway": "Entrada", "Core": "Núcleo", "Memoria": "Memoria", "Planning": "Planificación", "Skills": "Habilidades", "Ejecución": "Ejecución"}
COLOR_GRUPO = {"Entrada": "#229ED9", "Núcleo": "#1B1B1F", "Memoria": "#8E4EC6", "Planificación": "#30A46C", "Habilidades": "#D98E04", "Ejecución": "#EE4A30"}


def familia(tipo):
    app, _, accion = tipo.partition(":")
    if app == "gateway": return "webhook"
    if app == "http": return "http"
    if app in ("telegram", "supabase", "make", "json", "rss"): return app
    if app.startswith("gemini"): return "gemini"
    if app.startswith("anthropic"): return "claude"
    if app == "datastore": return "almacen"
    if app == "builtin": return "flujo"
    if app == "util": return "util" if accion in ("SetVariables", "GetVariables") else "flujo"
    if app == "code": return "codigo"
    return "util"


def etiqueta(m):
    tipo = m["module"]; app, _, accion = tipo.partition(":")
    if app in ("http", "make"):
        destino = webhook_de(m)
        return f"→ {destino}" if destino else {"http": "HTTP", "make": "Make"}[app]
    return {
        "gateway:CustomWebHook": "Webhook", "gateway:WebhookRespond": "Respuesta",
        "builtin:BasicRouter": "Router", "builtin:BasicFeeder": "Iterador", "builtin:BasicAggregator": "Agregador",
        "builtin:Commit": "Commit", "util:TextAggregator": "Agregador", "util:FunctionAggregator2": "Agregador",
        "util:SetVariables": "Variables", "util:GetVariables": "Variables", "code:ExecuteCode": "Código", "json:ParseJSON": "JSON",
        "gemini-ai:generateEmbeddings": "Embedding",
    }.get(tipo, {"telegram": "Telegram", "supabase": "Supabase", "datastore": "Almacén", "gemini-ai": "Gemini", "anthropic-claude": "Claude", "rss": "RSS"}.get(app, app))


def webhook_de(m):
    t = re.search(r"__(?:WEBHOOK|ID_ESCENARIO)_([A-Z0-9_]+)__", json.dumps(m.get("mapper", {}), ensure_ascii=False))
    return t.group(1).replace("_", " ").title() if t else None


def llamadas(flujo):
    """A qué escenarios llama este, sin contar los avisos de error que los manejadores guardan con Memorizar."""
    destinos = set()
    for m in flujo:
        destinos |= set(re.findall(r"__(?:WEBHOOK|ID_ESCENARIO)_([A-Z0-9_]+)__", json.dumps(m.get("mapper") or {}, ensure_ascii=False)))
        for r in m.get("routes") or []:
            destinos |= llamadas(r.get("flow") or [])
    return destinos


def color_texto(fondo):
    r, g, b = (int(fondo[i:i + 2], 16) for i in (1, 3, 5))
    return TINTA if 0.299 * r + 0.587 * g + 0.114 * b > 160 else "#FFFFFF"


def leer(raiz):
    """Lee cada escenario: blueprint, nombre del README y metadatos."""
    escenarios = []
    for bp_path in sorted((raiz / "escenarios").glob("*/*.blueprint.json")):
        carpeta = bp_path.parent
        bp = json.loads(bp_path.read_text(encoding="utf-8"))
        titulo = carpeta.name
        readme = carpeta / "README.md"
        if readme.exists():
            h1 = readme.read_text(encoding="utf-8").splitlines()[0]
            titulo = h1.lstrip("# ").strip()
        num, _, nombre = titulo.partition(" · ")
        tag = re.search(r"\]:\[(?:\d+-)?([^\]]+)\]", bp.get("name", ""))
        grupo = GRUPOS.get(tag.group(1), tag.group(1)) if tag else ""
        crudo = bp_path.read_text(encoding="utf-8")
        hook = re.search(r"__HOOK_([A-Z0-9_]+)__", crudo)
        primero = bp["flow"][0]["module"]
        disparo = "Telegram" if primero.startswith("telegram") else "Webhook" if primero == "gateway:CustomWebHook" else "Programado"
        cuando = None
        if readme.exists():
            ficha = readme.read_text(encoding="utf-8")
            hay = re.search(r"\*\*Disparador:\*\* programado\. (?:Según su nota, )?(.+?)[,.:]?(?:\s*$|(?<=[,.:])\s)", ficha, re.M)
            cuando = hay.group(1).strip().capitalize() if hay else None
            lanza = re.search(r"\*\*Lo lanza:\*\* (?:el |la )?\[?([^\],.]+)", ficha)
            if lanza:
                disparo = lanza.group(1).strip()
                cuando = f"Lo lanza el {disparo}"
        escenarios.append(dict(carpeta=carpeta.name, cuando=cuando, num=num.strip(), nombre=re.sub(r"\s*\(.*\)$", "", nombre).strip(),
                               grupo=grupo, bp=bp, hook=hook.group(1) if hook else None, disparo=disparo,
                               llama=sorted(llamadas(bp["flow"]))))
    return escenarios


# ---------------------------------------------------------------- vista de un escenario

def altura(flujo):
    rutas = [r["flow"] for r in flujo[-1].get("routes") or [] if r.get("flow")]
    return max(1, sum(altura(r) for r in rutas)) if rutas else 1


def colocar(flujo, col, carril, pos, enlaces, origen=None):
    """Árbol ordenado de izquierda a derecha: las rutas de un router se apilan en carriles."""
    yc = carril + (altura(flujo) - 1) / 2
    previo = origen
    for i, m in enumerate(flujo):
        pos[m["id"]] = (col + i, yc, m)
        if previo is not None:
            enlaces.append((previo, m["id"], (m.get("filter") or {}).get("name")))
        previo = m["id"]
    rutas = [r["flow"] for r in flujo[-1].get("routes") or [] if r.get("flow")]
    c = carril
    for r in rutas:
        colocar(r, col + len(flujo), c, pos, enlaces, origen=flujo[-1]["id"])
        c += altura(r)


def manejadores(flujo):
    n = 0
    for m in flujo:
        n += bool(m.get("onerror"))
        for r in m.get("routes") or []:
            n += manejadores(r.get("flow") or [])
    return n


def svg_escenario(e):
    W, H, M = 1200, 750, 36
    banda = 96
    pos, enlaces = {}, []
    colocar(e["bp"]["flow"], 0, 0, pos, enlaces)
    ncol = max(c for c, _, _ in pos.values()) + 1
    nfil = max(f for _, f, _ in pos.values()) + 1
    ax0, ay0, ax1, ay1 = M + 34, M + 30, W - M - 34, H - M - banda - 26
    cw = min((ax1 - ax0) / ncol, 190)
    ch = min((ay1 - ay0) / nfil, 170)
    r = max(12, min(cw * 0.27, ch * 0.30, 34))
    ox = ax0 + ((ax1 - ax0) - cw * ncol) / 2 + cw / 2
    oy = ay0 + ((ay1 - ay0) - ch * nfil) / 2 + ch / 2 - r * 0.25
    xy = {k: (ox + c * cw, oy + f * ch) for k, (c, f, _) in pos.items()}
    fe = max(8.5, min(r * 0.42, 13))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FUENTE}">',
           f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
           f'<rect x="{M}" y="{M}" width="{W - 2 * M}" height="{H - 2 * M}" fill="none" stroke="{TINTA}" stroke-width="1.4"/>']
    # enlaces
    for a, b, filtro in enlaces:
        (x0, y0), (x1, y1) = xy[a], xy[b]
        if abs(y0 - y1) < 0.5:
            d = f"M{x0 + r:.1f},{y0:.1f} L{x1 - r:.1f},{y1:.1f}"
            fx, fy = x1 - r - min(14, (x1 - x0 - 2 * r) * 0.35), y1
        else:
            rr0 = r * (0.72 if pos[a][2]["module"] == "builtin:BasicRouter" else 1)
            sx, sy, tx, ty = x0 + rr0, y0, x1 - r, y1
            k = (tx - sx) * 0.62
            d = f"M{sx:.1f},{sy:.1f} C{sx + k:.1f},{sy:.1f} {tx - k:.1f},{ty:.1f} {tx:.1f},{ty:.1f}"
            fx, fy = tx - min(14, (tx - sx) * 0.3), ty
        out.append(f'<path d="{d}" fill="none" stroke="{LINEA}" stroke-width="{max(1.6, r * 0.09):.2f}" stroke-dasharray="{max(1.5, r * 0.08):.1f} {max(3, r * 0.17):.1f}" stroke-linecap="round"/>')
        if filtro:
            s = max(3.6, r * 0.2)
            out.append(f'<path d="M{fx:.1f},{fy - s:.1f} L{fx + s:.1f},{fy:.1f} L{fx:.1f},{fy + s:.1f} L{fx - s:.1f},{fy:.1f} Z" fill="#F5A524" stroke="#FFFFFF" stroke-width="1"/>')
    # módulos
    for k, (c, f, m) in pos.items():
        x, y = xy[k]
        fam = familia(m["module"]); col = FAMILIAS[fam][1]
        rr = r * (0.72 if m["module"] == "builtin:BasicRouter" else 1)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr:.1f}" fill="{col}"/>')
        num = str(m["id"])
        fn = rr * (0.62 if len(num) <= 2 else 0.5 if len(num) == 3 else 0.42)
        out.append(f'<text x="{x:.1f}" y="{y + fn * 0.36:.1f}" font-size="{fn:.1f}" font-weight="700" fill="{color_texto(col)}" text-anchor="middle">{num}</text>')
        if m.get("onerror"):
            ex, ey, er = x + rr * 0.74, y - rr * 0.74, max(3.2, rr * 0.2)
            out.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{er:.1f}" fill="#FFFFFF"/><circle cx="{ex:.1f}" cy="{ey:.1f}" r="{er * 0.72:.1f}" fill="{ACENTO}"/>')
        out.append(f'<text x="{x:.1f}" y="{y + r + fe * 1.25:.1f}" font-size="{fe:.1f}" font-weight="600" fill="{TINTA}" text-anchor="middle">{escape(etiqueta(m))}</text>')
    # banda inferior: leyenda y membrete
    yb = H - M - banda
    out.append(f'<line x1="{M}" y1="{yb}" x2="{W - M}" y2="{yb}" stroke="{TINTA}" stroke-width="1"/>')
    usadas = []
    for _, _, m in pos.values():
        f_ = familia(m["module"])
        if f_ not in usadas: usadas.append(f_)
    usadas.sort(key=list(FAMILIAS).index)
    items = [(FAMILIAS[f_][0], "punto", FAMILIAS[f_][1]) for f_ in usadas]
    if any(fl for _, _, fl in enlaces): items.append(("filtro", "rombo", "#F5A524"))
    if any(m.get("onerror") for _, _, m in pos.values()): items.append(("con manejador de errores", "error", ACENTO))
    lx, ly, col_w = M + 18, yb + 24, 176 if len(items) <= 9 else 146
    for i, (txt, forma, colr) in enumerate(items):
        cx, cy = lx + (i // 3) * col_w, ly + (i % 3) * 24
        if forma == "punto": out.append(f'<circle cx="{cx + 6}" cy="{cy}" r="6" fill="{colr}"/>')
        elif forma == "rombo": out.append(f'<path d="M{cx + 6},{cy - 5} L{cx + 11},{cy} L{cx + 6},{cy + 5} L{cx + 1},{cy} Z" fill="{colr}"/>')
        else: out.append(f'<circle cx="{cx + 6}" cy="{cy}" r="4.3" fill="{colr}"/>')
        out.append(f'<text x="{cx + 18}" y="{cy + 4.2}" font-size="12" fill="{GRIS}">{escape(txt)}</text>')
    # membrete
    mx1 = W - M; mx0 = mx1 - 516; c1, c2 = mx0 + 196, mx0 + 396
    out.append(f'<line x1="{mx0}" y1="{yb}" x2="{mx0}" y2="{H - M}" stroke="{TINTA}" stroke-width="1"/>')
    for cx_ in (c1, c2):
        out.append(f'<line x1="{cx_}" y1="{yb}" x2="{cx_}" y2="{H - M}" stroke="{TINTA}" stroke-width="0.8"/>')
    rotulo = lambda x, y, t: f'<text x="{x}" y="{y}" font-size="9.5" letter-spacing="0.6" fill="{GRIS}">{t}</text>'
    out.append(rotulo(mx0 + 12, yb + 20, "ESCENARIO"))
    nombre = e["nombre"]; fs = 22 if len(nombre) <= 13 else 17
    out.append(f'<text x="{mx0 + 12}" y="{yb + 50}" font-size="{fs}" font-weight="700" fill="{TINTA}">{escape(nombre)}</text>')
    out.append(f'<text x="{mx0 + 12}" y="{yb + 76}" font-size="11.5" fill="{GRIS}">{escape("Human_proxy · Make.com")}</text>')
    filas = [("GRUPO", e["grupo"]), ("DISPARADOR", e["disparo"]),
             ("MÓDULOS", f'{len(pos)} · {manejadores(e["bp"]["flow"])} con manejador de errores')]
    for i, (k, v) in enumerate(filas):
        y = yb + i * banda / 3
        if i: out.append(f'<line x1="{c1}" y1="{y}" x2="{c2}" y2="{y}" stroke="{TINTA}" stroke-width="0.5"/>')
        out.append(rotulo(c1 + 10, y + 12, k))
        out.append(f'<text x="{c1 + 10}" y="{y + 27}" font-size="11.5" font-weight="600" fill="{TINTA}">{escape(v)}</text>')
    out.append(rotulo(c2 + 12, yb + 20, "CLAVE"))
    out.append(f'<text x="{c2 + 12}" y="{yb + 76}" font-size="44" font-weight="700" fill="{ACENTO}">{escape(e["num"])}</text>')
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------------- mapa de llamadas

def cruces(orden_a, orden_b, aristas):
    """Cruces entre dos capas contiguas: pares de aristas cuyos extremos se invierten."""
    pa = {k: i for i, k in enumerate(orden_a)}; pb = {k: i for i, k in enumerate(orden_b)}
    ar = [(pa[u], pb[v]) for u, v in aristas if u in pa and v in pb]
    return sum(1 for i in range(len(ar)) for j in range(i + 1, len(ar))
               if (ar[i][0] - ar[j][0]) * (ar[i][1] - ar[j][1]) < 0)


def svg_mapa(escenarios):
    from itertools import permutations
    por_hook = {e["hook"] or e["carpeta"].partition("-")[2].upper(): e for e in escenarios}
    nodos = {e["carpeta"]: dict(e, externo=False) for e in escenarios}
    aristas = []
    for e in escenarios:
        for w in e["llama"]:
            destino = por_hook.get(w)
            if destino is None:
                clave = f"falta:{w}"
                nodos.setdefault(clave, dict(carpeta=clave, num="", nombre=w.title(), grupo="", disparo="", externo=True))
                aristas.append((e["carpeta"], clave))
            else:
                aristas.append((e["carpeta"], destino["carpeta"]))
    # Las llamadas que vuelven atrás (la ejecución es un ciclo) no se dibujan: se dicen en una nota
    def alcanza(x, y):
        visto, cola = set(), [x]
        while cola:
            n = cola.pop()
            if n == y: return True
            if n not in visto:
                visto.add(n); cola += [b for a, b in aristas if a == n]
        return False
    aristas = list(dict.fromkeys(aristas))
    vuelven = [(a, b) for a, b in aristas if not nodos[b]["externo"] and int(nodos[b]["num"]) <= int(nodos[a]["num"]) and alcanza(b, a)]
    aristas = [x for x in aristas if x not in vuelven]
    # 1. capas por el camino más largo desde los escenarios a los que no llama nadie
    capa = {k: 0 for k in nodos}
    for _ in nodos:
        for a, b in aristas:
            capa[b] = max(capa[b], capa[a] + 1)
    # 2. nodos ficticios para que cada arista una capas contiguas
    cadenas, simples = {}, []
    for a, b in aristas:
        paso = [a] + [f"·{a}>{b}>{c}" for c in range(capa[a] + 1, capa[b])] + [b]
        for x in paso[1:-1]: capa[x] = capa[a] + paso.index(x)
        cadenas[(a, b)] = paso
        simples += list(zip(paso, paso[1:]))
    orden = {}
    for k, c in sorted(capa.items(), key=lambda kv: (nodos.get(kv[0], {}).get("num") or "99", kv[0])):
        orden.setdefault(c, []).append(k)
    # 3. orden dentro de cada capa: barridos con búsqueda exhaustiva por capa (son pequeñas)
    #    desde varios órdenes iniciales; gana el de menos cruces y, a igualdad, el de aristas más rectas
    import random
    azar = random.Random(7)
    def total(o):
        return sum(cruces(o[c], o[c + 1], simples) for c in o if c + 1 in o)
    def largo(o):
        p = {k: i for ks in o.values() for i, k in enumerate(ks)}
        return sum(abs(p[u] - p[v]) for u, v in simples)
    base = orden
    mejor_o, mejor_v = None, None
    for intento in range(12):
        o = {c: (list(ks) if intento == 0 else azar.sample(ks, len(ks))) for c, ks in base.items()}
        previo = None
        for _ in range(6):
            for c in sorted(o):
                if len(o[c]) > 7: continue
                vecinas = [x for x in (c - 1, c + 1) if x in o]
                def coste(perm):
                    s = sum(cruces(perm, o[v], simples) if v > c else cruces(o[v], perm, simples) for v in vecinas)
                    pp = {k: i for i, k in enumerate(perm)}
                    q = {k: i for v in vecinas for i, k in enumerate(o[v])}
                    return (s, sum(abs(pp[u] - q[w]) if u in pp else abs(q[u] - pp[w]) for u, w in simples
                                   if (u in pp and w in q) or (u in q and w in pp)))
                o[c] = list(min(permutations(o[c]), key=coste))
            v = (total(o), largo(o))
            if v == previo: break
            previo = v
        if mejor_v is None or v < mejor_v:
            mejor_o, mejor_v = o, v
    orden = mejor_o

    bw, bh, hueco, fic, M = 214, 66, 34, 14, 36
    W = max(1600, M + 370 + (len(orden) - 1) * (bw + 70) + M + 150)
    H = max(1000, 300 + max(sum(fic if k.startswith("·") else bh for k in ks) + hueco * (len(ks) - 1) for ks in orden.values()))
    x0, x1, y0, y1 = M + 370, W - M - 150, M + 140, H - M - 60
    dx = (x1 - x0) / max(1, len(orden) - 1)
    pos = {}
    for c, ks in orden.items():
        alto = sum(fic if k.startswith("·") else bh for k in ks) + hueco * (len(ks) - 1)
        y = (y0 + y1) / 2 - alto / 2
        for k in ks:
            h = fic if k.startswith("·") else bh
            pos[k] = (x0 + c * dx, y + h / 2); y += h + hueco
    frases = [f"{nodos[a]['nombre']} se llama a sí mismo" if a == b else f"{nodos[a]['nombre']} vuelve a llamar a {nodos[b]['nombre']}" for a, b in vuelven]
    nota = f'<text x="{M + 34}" y="{M + 108}" font-size="15" fill="{GRIS}">Sin dibujar: {escape(", ".join(frases))}.</text>' if frases else ""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FUENTE}">',
           f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
           f'<rect x="{M}" y="{M}" width="{W - 2 * M}" height="{H - 2 * M}" fill="none" stroke="{TINTA}" stroke-width="1.4"/>',
           f'<text x="{M + 34}" y="{M + 58}" font-size="30" font-weight="700" fill="{TINTA}">Quién llama a quién</text>',
           f'<text x="{M + 34}" y="{M + 86}" font-size="15" fill="{GRIS}">Cada flecha es una llamada de un escenario a otro, sacada de los blueprints. No se dibujan las que solo apuntan un error con Memorizar.</text>',
           nota,
           '<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
           f'<path d="M0,0 L10,5 L0,10 z" fill="{TINTA}"/></marker></defs>']
    for (a, b), paso in cadenas.items():
        pts = [pos[k] for k in paso]
        d = f"M{pts[0][0] + bw / 2:.0f},{pts[0][1]:.0f}"
        for i in range(1, len(pts)):
            (xa, ya), (xb, yb) = pts[i - 1], pts[i]
            xa_ = xa + bw / 2 if i > 1 or True else xa
            xb_ = xb - bw / 2 - (4 if i == len(pts) - 1 else 0)
            k = (xb_ - xa_) * 0.5
            d += f" C{xa_ + k:.0f},{ya:.0f} {xb_ - k:.0f},{yb:.0f} {xb_:.0f},{yb:.0f}"
            if i < len(pts) - 1:
                d += f" L{xb + bw / 2:.0f},{yb:.0f}"
        externo = nodos[b]["externo"]
        estilo = 'stroke-dasharray="5 5" ' if externo else ""
        out.append(f'<path d="{d}" fill="none" stroke="{GRIS if externo else TINTA}" stroke-width="1.6" {estilo}'
                   f'stroke-opacity="0.8" marker-end="url(#f)"/>')
    for k, n in nodos.items():
        if n["externo"] or n["disparo"] == "Webhook": continue
        x, y = pos[k]
        if any(b == k for _, b in aristas):
            if n["disparo"] == "Programado" and n.get("cuando"):  # además de que lo llamen, tiene su propio horario
                out.append(f'<text x="{x}" y="{y - bh / 2 - 12}" font-size="14" fill="{GRIS}" text-anchor="middle">también, {escape(n["cuando"][0].lower() + n["cuando"][1:])}</text>')
            continue
        texto = "Usuario de Telegram" if n["disparo"] == "Telegram" else (n.get("cuando") or "Programado")
        out.append(f'<path d="M{x - bw / 2 - 74},{y} L{x - bw / 2 - 6},{y}" stroke="{TINTA}" stroke-width="1.6" marker-end="url(#f)"/>')
        out.append(f'<text x="{x - bw / 2 - 84}" y="{y + 5}" font-size="14" fill="{GRIS}" text-anchor="end">{texto}</text>')
    for k, (x, y) in pos.items():
        if k.startswith("·"): continue
        n = nodos[k]
        if n["externo"]:
            out.append(f'<rect x="{x - bw / 2}" y="{y - bh / 2}" width="{bw}" height="{bh}" rx="12" fill="#FFFFFF" stroke="{GRIS}" stroke-width="1.5" stroke-dasharray="6 5"/>')
            out.append(f'<text x="{x}" y="{y - 4}" font-size="19" font-weight="700" fill="{GRIS}" text-anchor="middle">{escape(n["nombre"])}</text>')
            out.append(f'<text x="{x}" y="{y + 18}" font-size="12.5" fill="{GRIS}" text-anchor="middle">aún no publicado</text>')
            continue
        col = COLOR_GRUPO.get(n["grupo"], TINTA)
        fs = 19 if len(n["nombre"]) <= 16 else 16.5
        out.append(f'<rect x="{x - bw / 2}" y="{y - bh / 2}" width="{bw}" height="{bh}" rx="12" fill="#FFFFFF" stroke="{TINTA}" stroke-width="1.5"/>')
        out.append(f'<rect x="{x - bw / 2}" y="{y - bh / 2}" width="8" height="{bh}" rx="3" fill="{col}"/>')
        out.append(f'<text x="{x - bw / 2 + 24}" y="{y - 3}" font-size="{fs}" font-weight="700" fill="{TINTA}">{escape(n["nombre"])}</text>')
        out.append(f'<text x="{x - bw / 2 + 24}" y="{y + 19}" font-size="12.5" fill="{GRIS}">{escape(n["num"] + " · " + n["grupo"])}</text>')
    lx = W - M - 34
    for g, c in reversed(list(COLOR_GRUPO.items())):
        lx -= 9 * len(g) + 30
        out.append(f'<rect x="{lx}" y="{M + 44}" width="8" height="18" rx="2" fill="{c}"/>')
        out.append(f'<text x="{lx + 15}" y="{M + 58}" font-size="14" fill="{GRIS}">{g}</text>')
    out.append("</svg>")
    return "\n".join(out)


def guardar(svg, destino, rsvg):
    destino.parent.mkdir(parents=True, exist_ok=True)
    if rsvg:
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as t:
            t.write(svg)
        subprocess.run([rsvg, "-o", str(destino), t.name], check=True)
        Path(t.name).unlink()
        return destino
    s = destino.with_suffix(".svg"); s.write_text(svg, encoding="utf-8")
    return s


def main():
    raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    rsvg = shutil.which("rsvg-convert")
    escenarios = leer(raiz)
    for e in escenarios:
        print("vista:", guardar(svg_escenario(e), raiz / "assets" / "escenarios" / f'{e["carpeta"]}.png', rsvg))
    print("mapa:", guardar(svg_mapa(escenarios), raiz / "assets" / "mapa.png", rsvg))
    if not rsvg:
        print("No encuentro rsvg-convert: he dejado los SVG. Instala librsvg para obtener los PNG.")


if __name__ == "__main__":
    main()
