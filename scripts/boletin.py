#!/usr/bin/env python3
"""Arma el boletín «IA para pymes» y los artículos semanales: una página por edición, la portada con el
formulario de suscripción, el feed RSS y el cuerpo JSON para la API de Kit.

Uso:
  python3 scripts/boletin.py construir            # boletin/ediciones/*.md -> boletin/ y articulos/textos/*.md -> articulos/
  python3 scripts/boletin.py kit-json ARCHIVO.md [--send-at ISO8601]

Sólo biblioteca estándar: corre igual en el Mac y en GitHub Actions.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from email.utils import format_datetime
from datetime import datetime, timezone
from pathlib import Path

SITIO = "https://coloro1985.github.io"
BASE = f"{SITIO}/boletin"
FORM_ACTION = "https://app.kit.com/forms/10344629/subscriptions"
NOMBRE = "IA para pymes"
BAJADA = "Tres casos reales de IA en negocios pequeños, cada lunes, miércoles y viernes. En español y con la fuente a la vista."
RAIZ = Path(__file__).resolve().parents[1]

CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; img-src 'self' data:; base-uri 'none'; form-action {fa}"
)

FUENTES = "https://fonts.googleapis.com/css2?family=Figtree:wght@300..900&display=swap"

PIE_SERVICIO = (
    "Hago apps y programas a medida para negocios pequeños. "
    f'Si algo de esto te sirve y no sabes por dónde partir, <a href="{SITIO}/#t-final">escríbeme</a>.'
)

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def fecha_larga(f: str) -> str:
    a, m, d = f.split("-")
    return f"{int(d)} de {MESES[int(m) - 1]} de {a}"


_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


# ---------- lectura ----------

def leer_texto(texto: str, nombre_archivo: str) -> dict:
    """Separa el encabezado (--- clave: valor ---) del cuerpo y valida la fecha."""
    if not texto.startswith("---\n"):
        raise ValueError(f"{nombre_archivo}: falta el encabezado ---")
    cabeza, _, cuerpo = texto[4:].partition("\n---\n")
    campos = {}
    for linea in cabeza.splitlines():
        if ":" in linea:
            k, v = linea.split(":", 1)
            campos[k.strip()] = v.strip()
    for k in ("fecha", "asunto", "resumen"):
        if not campos.get(k):
            raise ValueError(f"{nombre_archivo}: falta «{k}» en el encabezado")
    if not _FECHA.match(campos["fecha"]) or Path(nombre_archivo).stem != campos["fecha"]:
        raise ValueError(f"{nombre_archivo}: la fecha {campos['fecha']} no calza con el nombre del archivo")
    cuerpo = cuerpo.strip("\n")
    titulo = campos["asunto"]
    lineas = cuerpo.splitlines()
    if lineas and lineas[0].startswith("# "):
        titulo = lineas[0][2:].strip()
        cuerpo = "\n".join(lineas[1:]).strip("\n")
    return {**campos, "titulo": titulo, "cuerpo_md": cuerpo}


def leer_edicion(ruta: Path) -> dict:
    return leer_texto(Path(ruta).read_text(encoding="utf-8"), Path(ruta).name)


# ---------- markdown mínimo ----------

_ENLACE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_NEGRITA = re.compile(r"\*\*(.+?)\*\*")


def _en_linea(texto: str) -> str:
    partes, ultimo = [], 0
    for m in _ENLACE.finditer(texto):
        partes.append(html.escape(texto[ultimo:m.start()], quote=False))
        etiqueta, url = m.group(1), m.group(2)
        if url.startswith(("https://", "http://")):
            partes.append(f'<a href="{html.escape(url)}">{html.escape(etiqueta, quote=False)}</a>')
        else:
            partes.append(html.escape(m.group(0), quote=False))
        ultimo = m.end()
    partes.append(html.escape(texto[ultimo:], quote=False))
    return _NEGRITA.sub(r"<strong>\1</strong>", "".join(partes))


def md_a_html(md: str) -> str:
    """Párrafos, ## subtítulos, listas con «- », **negrita** y [texto](https://...)."""
    salida = []
    for bloque in re.split(r"\n\s*\n", md.strip()):
        lineas = [l.rstrip() for l in bloque.splitlines() if l.strip()]
        if not lineas:
            continue
        if all(l.startswith("- ") for l in lineas):
            salida.append("<ul>" + "".join(f"<li>{_en_linea(l[2:])}</li>" for l in lineas) + "</ul>")
            continue
        if all(re.match(r"\d+\. ", l) for l in lineas):
            salida.append("<ol>" + "".join(f"<li>{_en_linea(l.split('. ', 1)[1])}</li>" for l in lineas) + "</ol>")
            continue
        parrafo = []
        for l in lineas:
            if l.startswith("## "):
                if parrafo:
                    salida.append(f"<p>{_en_linea(' '.join(parrafo))}</p>")
                    parrafo = []
                salida.append(f"<h2>{_en_linea(l[3:])}</h2>")
            elif l.startswith("- "):
                if parrafo:
                    salida.append(f"<p>{_en_linea(' '.join(parrafo))}</p>")
                    parrafo = []
                salida.append(f"<ul><li>{_en_linea(l[2:])}</li></ul>")
            elif re.match(r"\d+\. ", l):
                if parrafo:
                    salida.append(f"<p>{_en_linea(' '.join(parrafo))}</p>")
                    parrafo = []
                salida.append(f"<ol><li>{_en_linea(l.split('. ', 1)[1])}</li></ol>")
            else:
                parrafo.append(l.strip())
        if parrafo:
            salida.append(f"<p>{_en_linea(' '.join(parrafo))}</p>")
    return "\n".join(salida).replace("</ul>\n<ul>", "").replace("</ol>\n<ol>", "")


# ---------- páginas ----------

def _pagina(titulo: str, descripcion: str, cuerpo: str, form_action: str = "'none'", seccion: str = "boletin") -> str:
    aqui = {s: ' aria-current="page"' if s == seccion else "" for s in ("boletin", "articulos")}
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta http-equiv="Content-Security-Policy" content="{CSP.format(fa=form_action)}">
<title>{html.escape(titulo)}</title>
<meta name="description" content="{html.escape(descripcion)}">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="{NOMBRE}" href="{BASE}/feed.xml">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{FUENTES}" rel="stylesheet">
<link rel="stylesheet" href="/assets/portada.css">
<link rel="stylesheet" href="/assets/boletin.css">
<script src="/assets/tema.js"></script>
<script src="/assets/portada-menu.js" defer></script>
<script src="/assets/cierre.js" defer></script>
</head>
<body class="bol">
<header class="barra">
  <nav data-ts-menu="Menú" aria-label="Principal">
    <a rel="home" href="/"><i class="cara" aria-hidden="true"></i>Claudio Esteffan</a>
    <a href="/#apps">Apps</a>
    <a href="/boletin/"{aqui["boletin"]}>Boletín</a>
    <a href="/articulos/"{aqui["articulos"]}>Artículos</a>
    <a href="/videos/">Videos</a>
    <a href="/#contacto">Escríbeme</a>
  </nav>
  <button class="tema" type="button" aria-label="Cambiar a modo oscuro">☾</button>
</header>
<main>
{cuerpo}
</main>
<footer><i class="festejo" aria-hidden="true"></i><p>{PIE_SERVICIO} <a href="/creditos.html">Créditos del pixel art</a></p></footer>
</body>
</html>
"""


def _hoja(cabeza: str, cuerpo: str) -> str:
    """Una página de lectura: el título de noche y el texto sobre papel."""
    return f'<div class="titular">{cabeza}</div>\n<article class="hoja">\n{cuerpo}\n</article>'


def _marcar_consejos(h: str) -> str:
    return h.replace("<p><strong>Qué harías tú:</strong>", '<p class="tu"><strong>Qué harías tú:</strong>')


def formulario(titulo: str = "¿Lo quieres en tu correo?", sufijo: str = "a") -> str:
    return f"""<div class="suscribir">
<p><strong>{titulo}</strong> El envío por correo todavía no parte: deja el tuyo y serás de los primeros. Mientras, cada edición sale aquí.</p>
<form action="{FORM_ACTION}" method="post">
<label for="correo-{sufijo}">Tu correo</label>
<input id="correo-{sufijo}" name="email_address" type="email" required autocomplete="email" placeholder="nombre@tunegocio.cl">
<button class="ts-button" type="submit">Suscribirme</button>
</form>
<small>Gratis. Te das de baja cuando quieras.</small>
</div>"""


def pagina_edicion(e: dict) -> str:
    cuerpo = _hoja(
        f'<p class="fecha">{NOMBRE} · {fecha_larga(e["fecha"])}</p>\n<h1>{html.escape(e["titulo"])}</h1>',
        f'{_marcar_consejos(md_a_html(e["cuerpo_md"]))}\n<p class="mas"><a href="/boletin/">Ver todas las ediciones</a></p>',
    ) + f'\n<div class="pide">{formulario("¿Te sirvió?")}</div>'
    return _pagina(f'{e["titulo"]} · {NOMBRE}', e["resumen"], cuerpo, "https://app.kit.com")


_CASO = re.compile(r"^## (.+)$", re.M)


def casos(e: dict) -> list[tuple[str, str]]:
    """(título, extracto) de cada caso «## » de una edición, en texto plano."""
    md = e["cuerpo_md"]
    marcas = list(_CASO.finditer(md))
    salida = []
    for n, m in enumerate(marcas):
        fin = marcas[n + 1].start() if n + 1 < len(marcas) else len(md)
        parrafo = md[m.end():fin].strip().split("\n\n")[0]
        plano = re.sub(r"\*\*|\[([^\]]+)\]\([^)]+\)", lambda x: x.group(1) or "", parrafo).strip()
        if len(plano) > 170:
            plano = plano[:170].rsplit(" ", 1)[0].rstrip(".,;: ") + "…"
        titulo = re.sub(r"^\d+\.\s*", "", m.group(1)).strip()
        salida.append((titulo, plano))
    return salida


QUIEN = """<section class="autor">
<img src="/assets/yo.jpg" alt="Claudio Esteffan" width="240" height="240" loading="lazy">
<div><h2>Quién lo hace</h2>
<p>Soy Claudio Esteffan, de Copiapó. Hago <a href="/#apps">apps</a> y programas a medida para negocios pequeños,
y cuento lo que aprendo en <a href="/videos/">mis videos</a>. Si un caso te da una idea para tu negocio,
<a href="/#contacto">escríbeme</a>.</p></div>
</section>"""

PASOS = """<section class="oficio">
<h2>Cómo se hace</h2>
<ol>
<li><img class="pix" src="/assets/pix/lupa.png" alt="" loading="lazy"><h3>Un agente busca</h3><p>Recorre medios de Chile, Latinoamérica y el mundo, y escribe tres casos de negocios pequeños.</p></li>
<li><img class="pix" src="/assets/pix/expediente.png" alt="" loading="lazy"><h3>Otro lo revisa</h3><p>Un programa abre cada fuente y comprueba que estén el negocio, las cifras y las frases que respaldan el caso.</p></li>
<li><img class="pix" src="/assets/pix/sello-aprobado.png" alt="" loading="lazy"><h3>Se publica si calza</h3><p>Lo que no está en la fuente, no sale. Si ves un error, <a href="/#contacto">escríbeme</a> y lo corrijo.</p></li>
</ol>
</section>"""


def portada(ediciones: list[dict]) -> str:
    partes = [f"""<section class="calle">
<div class="saludo"><h1>{NOMBRE}, con la fuente a la vista</h1>
<p>{BAJADA}</p></div>
{formulario("¿Lo quieres en tu correo?", "arriba")}
<canvas id="reparto" role="img" aria-label="Calle de Copiapó al amanecer, en pixel art. Claudio reparte el boletín en tres locales, lunes, miércoles y viernes, y cada uno se enciende. El cuarto local es el tuyo."></canvas>
</section>"""]
    if ediciones and casos(ediciones[0]):
        u = ediciones[0]
        tarjetas = "\n".join(
            f'<li><h3><a href="{u["fecha"]}.html">{html.escape(t)}</a></h3><p>{html.escape(x)}</p></li>'
            for t, x in casos(u)
        )
        partes.append(f"""<section class="portada-diario">
<div class="plana"><div class="cabecera"><h2>La última edición</h2><p>{fecha_larga(u["fecha"])}</p></div>
<ul class="casos">
{tarjetas}
</ul>
<p class="mas"><a class="ts-button" href="{u["fecha"]}.html">Leer la edición completa</a></p></div>
</section>""")
    partes.append(PASOS)
    items = "\n".join(
        f'<li><a href="{e["fecha"]}.html">{html.escape(e["titulo"])}</a><span class="fecha">{fecha_larga(e["fecha"])}</span></li>'
        for e in ediciones
    )
    lista = f'<ul class="lista">\n{items}\n</ul>' if items else "<p>La primera edición sale pronto.</p>"
    partes += [f'<section class="archivo"><h2>Ediciones</h2>\n{lista}</section>', QUIEN]
    return _pagina(f"Boletín {NOMBRE}", BAJADA, "\n".join(partes), "https://app.kit.com")


def feed(ediciones: list[dict]) -> str:
    def fecha_rss(f: str) -> str:
        return format_datetime(datetime.strptime(f, "%Y-%m-%d").replace(hour=10, tzinfo=timezone.utc))

    items = "\n".join(
        f"""<item><title>{html.escape(e["titulo"])}</title><link>{BASE}/{e["fecha"]}.html</link>
<guid isPermaLink="true">{BASE}/{e["fecha"]}.html</guid><pubDate>{fecha_rss(e["fecha"])}</pubDate>
<description>{html.escape(e["resumen"])}</description></item>"""
        for e in ediciones
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0"><channel>
<title>{NOMBRE}</title><link>{BASE}/</link><description>{html.escape(BAJADA)}</description><language>es-cl</language>
{items}
</channel></rss>
"""


def construir(ediciones_dir: Path, salida_dir: Path) -> list[dict]:
    ediciones_dir, salida_dir = Path(ediciones_dir), Path(salida_dir)
    salida_dir.mkdir(parents=True, exist_ok=True)
    ediciones = [leer_edicion(p) for p in sorted(ediciones_dir.glob("????-??-??.md"))]
    ediciones.sort(key=lambda e: e["fecha"], reverse=True)
    for e in ediciones:
        (salida_dir / f'{e["fecha"]}.html').write_text(pagina_edicion(e), encoding="utf-8")
    (salida_dir / "index.html").write_text(portada(ediciones), encoding="utf-8")
    (salida_dir / "gracias.html").write_text(
        _pagina(
            f"Revisa tu correo · {NOMBRE}",
            "Falta un paso para recibir el boletín.",
            '<div class="titular"><h1>Falta un paso</h1></div>\n<article class="hoja">'
            "<p>Te mandé un correo con el asunto «Confirma tu suscripción al boletín IA para pymes». "
            "Toca el botón que trae y quedas dentro. Si no aparece en unos minutos, mira en spam o en Promociones.</p></article>",
        ),
        encoding="utf-8",
    )
    (salida_dir / "confirmado.html").write_text(
        _pagina(
            f"Listo · {NOMBRE}",
            "Suscripción confirmada.",
            '<div class="titular"><h1>Listo, estás dentro</h1></div>\n<article class="hoja">'
            "<p>Te escribo cuando parta el envío por correo. "
            'Mientras, puedes leer las <a href="/boletin/">ediciones publicadas</a>.</p></article>',
        ),
        encoding="utf-8",
    )
    (salida_dir / "feed.xml").write_text(feed(ediciones), encoding="utf-8")
    raiz = salida_dir.resolve().parent / "index.html"
    if ediciones and raiz.exists():
        actualizar_portada_sitio(raiz, ediciones[0])
    return ediciones


_ULTIMA = re.compile(r"<!--ultima-edicion-->.*?<!--/ultima-edicion-->", re.S)


def actualizar_portada_sitio(ruta: Path, e: dict) -> None:
    """Pone la edición más nueva en el bloque marcado de la portada del sitio, si existe."""
    texto = ruta.read_text(encoding="utf-8")
    nuevo = (f'<!--ultima-edicion--><p><a href="boletin/{e["fecha"]}.html">'
             f'{html.escape(e["titulo"])}</a></p><!--/ultima-edicion-->')
    if _ULTIMA.search(texto):
        ruta.write_text(_ULTIMA.sub(lambda _: nuevo, texto, count=1), encoding="utf-8")


# ---------- artículos ----------

BAJADA_ARTICULOS = "Un caso real por semana, explicado paso a paso para que lo pruebes en tu negocio."
_ARTICULO = re.compile(r"<!--ultimo-articulo-->.*?<!--/ultimo-articulo-->", re.S)


def construir_articulos(textos_dir: Path, salida_dir: Path) -> list[dict]:
    """articulos/textos/AAAA-MM-DD.md -> articulos/<slug>.html, el índice y el enlace en la portada del sitio."""
    textos_dir, salida_dir = Path(textos_dir), Path(salida_dir)
    salida_dir.mkdir(parents=True, exist_ok=True)
    arts = [leer_edicion(p) for p in sorted(textos_dir.glob("????-??-??.md"), reverse=True)]
    for a in arts:
        if not SLUG.match(a.get("slug", "")) or a["slug"] == "index":
            raise ValueError(f'{a["fecha"]}: slug no válido')
        cuerpo = _hoja(
            f'<p class="fecha">Artículo · {fecha_larga(a["fecha"])}</p>\n<h1>{html.escape(a["titulo"])}</h1>',
            f'{md_a_html(a["cuerpo_md"])}\n<p class="nota">Lo escribió un agente de IA y otro lo revisó contra sus fuentes. '
            'Si ves un error, <a href="/#contacto">escríbeme</a>.</p>\n'
            '<p class="mas"><a href="/articulos/">Ver todos los artículos</a></p>')
        (salida_dir / f'{a["slug"]}.html').write_text(
            _pagina(f'{a["titulo"]} · Claudio Esteffan', a["resumen"], cuerpo, seccion="articulos"), encoding="utf-8")
    items = "\n".join(
        f'<li><a href="{a["slug"]}.html">{html.escape(a["titulo"])}</a><span class="fecha">{fecha_larga(a["fecha"])}</span><p>{html.escape(a["resumen"])}</p></li>'
        for a in arts)
    lista = f'<ul class="lista">\n{items}\n</ul>' if arts else "<p>El primero sale pronto.</p>"
    (salida_dir / "index.html").write_text(
        _pagina("Artículos · Claudio Esteffan", BAJADA_ARTICULOS,
                f'<div class="titular ancho"><h1>Artículos</h1><p>{BAJADA_ARTICULOS}</p></div>\n<section class="archivo">{lista}</section>\n{QUIEN}', seccion="articulos"), encoding="utf-8")
    raiz = salida_dir.resolve().parent / "index.html"
    if arts and raiz.exists():
        nuevo = (f'<!--ultimo-articulo--><p class="mas">Artículo de la semana: <a href="articulos/{arts[0]["slug"]}.html">'
                 f'{html.escape(arts[0]["titulo"])}</a></p><!--/ultimo-articulo-->')
        raiz.write_text(_ARTICULO.sub(lambda _: nuevo, raiz.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    return arts


# ---------- correo ----------

def correo_html(e: dict) -> str:
    url = f'{BASE}/{e["fecha"]}.html'
    return (
        f'{md_a_html(e["cuerpo_md"])}\n'
        f'<p><a href="{url}">Leer esta edición en la web</a></p>\n'
        f"<p>{PIE_SERVICIO}</p>"
    )


def cuerpo_kit(ruta: Path, send_at: str | None) -> str:
    """JSON para POST https://api.kit.com/v4/broadcasts. send_at=None deja un borrador."""
    e = leer_edicion(ruta)
    return json.dumps(
        {
            "subject": e["asunto"],
            "preview_text": e["resumen"],
            "description": f'Boletín {e["fecha"]}',
            "content": correo_html(e),
            "public": False,
            "published_at": f'{e["fecha"]}T10:00:00Z',
            "send_at": send_at,
            "subscriber_filter": [{"all": []}],
        },
        ensure_ascii=False,
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="orden", required=True)
    sub.add_parser("construir")
    k = sub.add_parser("kit-json")
    k.add_argument("archivo")
    k.add_argument("--send-at", default=None)
    a = p.parse_args(argv)
    if a.orden == "construir":
        eds = construir(RAIZ / "boletin" / "ediciones", RAIZ / "boletin")
        arts = construir_articulos(RAIZ / "articulos" / "textos", RAIZ / "articulos")
        print(f"{len(eds)} ediciones -> boletin/ · {len(arts)} artículos -> articulos/")
    else:
        print(cuerpo_kit(Path(a.archivo), a.send_at))
    return 0


if __name__ == "__main__":
    sys.exit(main())
