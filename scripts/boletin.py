#!/usr/bin/env python3
"""Arma el boletín «IA para pymes»: una página por edición, la portada con el
formulario de suscripción, el feed RSS y el cuerpo JSON para la API de Kit.

Uso:
  python3 scripts/boletin.py construir            # boletin/ediciones/*.md -> boletin/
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

ESTILO_URL = "/assets/sitio.css"
FUENTES = (
    "https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400;1,6..72,500"
    "&family=Atkinson+Hyperlegible:wght@400;700&display=swap"
)

PIE_SERVICIO = (
    "Hago apps y programas a medida para negocios pequeños. "
    f'Si algo de esto te sirve y no sabes por dónde partir, <a href="{SITIO}/#t-final">escríbeme</a>.'
)

_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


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
            else:
                parrafo.append(l.strip())
        if parrafo:
            salida.append(f"<p>{_en_linea(' '.join(parrafo))}</p>")
    return "\n".join(salida).replace("</ul>\n<ul>", "")


# ---------- páginas ----------

def _pagina(titulo: str, descripcion: str, cuerpo: str, form_action: str = "'none'") -> str:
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
<link rel="alternate" type="application/rss+xml" title="{NOMBRE}" href="{BASE}/feed.xml">
<link href="{FUENTES}" rel="stylesheet">
<link rel="stylesheet" href="{ESTILO_URL}">
<script src="/assets/tema.js"></script>
</head>
<body>
<header class="cab"><div class="ancho"><a class="marca" href="/"><i></i>Claudio Esteffan</a>
<nav aria-label="Sitio"><a href="/boletin/" aria-current="page">Boletín</a><a href="/videos/">Videos</a><a href="/#apps">Apps</a><a href="/#contacto">Escríbeme</a><button class="tema" type="button" aria-label="Cambiar a modo oscuro">☾</button></nav></div></header>
<main class="texto">
{cuerpo}
</main>
<footer class="pie-sitio"><div class="ancho">{PIE_SERVICIO}</div></footer>
</body>
</html>
"""


def formulario(titulo: str = "Recíbelo en tu correo.", sufijo: str = "a") -> str:
    return f"""<div class="suscribir">
<p><strong>{titulo}</strong> Tres casos cortos los lunes, miércoles y viernes.</p>
<form action="{FORM_ACTION}" method="post">
<label for="correo-{sufijo}">Tu correo</label>
<input id="correo-{sufijo}" name="email_address" type="email" required autocomplete="email" placeholder="nombre@tunegocio.cl">
<button type="submit">Suscribirme</button>
</form>
<small>Gratis. Te das de baja cuando quieras.</small>
</div>"""


def pagina_edicion(e: dict) -> str:
    cuerpo = (
        f'<p class="fecha">{e["fecha"]}</p>\n<h1>{html.escape(e["titulo"])}</h1>\n'
        f'{md_a_html(e["cuerpo_md"])}\n{formulario("¿Te sirvió? Recibe el próximo en tu correo.")}'
    )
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
            plano = plano[:170].rsplit(" ", 1)[0] + "…"
        titulo = re.sub(r"^\d+\.\s*", "", m.group(1)).strip()
        salida.append((titulo, plano))
    return salida


QUIEN = f"""<h2>Quién lo hace</h2>
<div class="quien"><img src="/assets/yo.jpg" alt="Claudio Esteffan" width="120" height="120">
<p>Soy Claudio Esteffan, de Copiapó. Hago <a href="/#apps">apps</a> y programas a medida para negocios pequeños,
y cuento lo que aprendo en <a href="/videos/">mis videos</a>. Si un caso te da una idea para tu negocio,
<a href="/#contacto">escríbeme</a>.</p></div>"""


def portada(ediciones: list[dict]) -> str:
    partes = [
        '<p class="eyebrow">Boletín gratis</p>',
        f'<h1>{NOMBRE}, <em>con la fuente a la vista</em></h1>',
        f"<p>{BAJADA}</p>",
        formulario("Recíbelo en tu correo.", "arriba"),
    ]
    if ediciones and casos(ediciones[0]):
        u = ediciones[0]
        tarjetas = "\n".join(
            f'<li><h3><a href="{u["fecha"]}.html">{html.escape(t)}</a></h3><p>{html.escape(x)}</p></li>'
            for t, x in casos(u)
        )
        partes += [
            f'<h2>La última edición</h2>\n<p class="fecha">{u["fecha"]} · <a href="{u["fecha"]}.html">{html.escape(u["titulo"])}</a></p>',
            f'<ul class="casos">\n{tarjetas}\n</ul>',
        ]
    partes.append(
        "<h2>Cómo se hace</h2>\n<ol class=\"pasos\">"
        "<li><p>Un agente de IA busca casos de negocios pequeños en medios de Chile, Latinoamérica y el mundo.</p></li>"
        "<li><p>Reviso cada nombre y cada cifra contra su fuente. Lo que no está en la fuente, no sale.</p></li>"
        "<li><p>Te llega al correo: tres casos, una idea para probar esta semana y el enlace para leer más.</p></li></ol>"
    )
    items = "\n".join(
        f'<li><span class="fecha">{e["fecha"]}</span><br><a href="{e["fecha"]}.html">{html.escape(e["titulo"])}</a></li>'
        for e in ediciones
    )
    lista = f'<ul class="lista">\n{items}\n</ul>' if items else "<p>La primera edición sale pronto.</p>"
    partes += [f"<h2>Ediciones</h2>\n{lista}", QUIEN, formulario("¿Te lo mando?", "abajo")]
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
            "<h1>Falta un paso</h1>\n<p>Te mandé un correo con el asunto «Confirma tu suscripción al boletín IA para pymes». "
            "Toca el botón que trae y quedas dentro. Si no aparece en unos minutos, mira en spam o en Promociones.</p>",
        ),
        encoding="utf-8",
    )
    (salida_dir / "confirmado.html").write_text(
        _pagina(
            f"Listo · {NOMBRE}",
            "Suscripción confirmada.",
            "<h1>Listo, estás dentro</h1>\n<p>Te llega una edición corta cada lunes, miércoles y viernes. "
            'Mientras, puedes leer las <a href="/boletin/">ediciones anteriores</a>.</p>',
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
        print(f"{len(eds)} ediciones -> boletin/")
    else:
        print(cuerpo_kit(Path(a.archivo), a.send_at))
    return 0


if __name__ == "__main__":
    sys.exit(main())
