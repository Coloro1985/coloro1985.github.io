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
BAJADA = "Tres casos reales de IA en negocios pequeños, cada mañana. En español y con la fuente a la vista."
RAIZ = Path(__file__).resolve().parents[1]

CSP = (
    "default-src 'none'; style-src 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; img-src 'self' data:; base-uri 'none'; form-action {fa}"
)

ESTILO = """
:root{--noche:#0b0b0f;--papel:#e9ebee;--tinta:#121216;--suave:#4d4d58;--amarillo:#f5c84c;--linea:#c9ccd2}
*{box-sizing:border-box}
body{margin:0;background:var(--papel);color:var(--tinta);font:400 1.125rem/1.65 "Atkinson Hyperlegible",system-ui,sans-serif}
header{background:var(--noche);color:#f4f4f6;padding:20px 0}
header a{color:inherit;text-decoration:none;font:700 1.05rem/1 "Bricolage Grotesque",system-ui,sans-serif}
.ancho{max-width:720px;margin:0 auto;padding:0 18px}
main{padding:40px 0 64px}
h1,h2{font-family:"Bricolage Grotesque",system-ui,sans-serif;line-height:1.1;letter-spacing:-.02em}
h1{font-size:clamp(2rem,5vw,2.9rem);margin:0 0 .4em}
h2{font-size:1.45rem;margin:1.8em 0 .4em}
a{color:inherit}
:focus-visible{outline:3px solid var(--tinta);outline-offset:3px}
.fecha{color:var(--suave);font-size:.95rem}
.suscribir{background:#fff;border:1px solid var(--linea);padding:22px;margin:28px 0}
.suscribir form{display:flex;gap:10px;flex-wrap:wrap}
.suscribir input{flex:1 1 240px;font:inherit;padding:12px;border:1px solid var(--linea)}
.suscribir button{font:700 1rem/1 "Bricolage Grotesque",system-ui,sans-serif;padding:14px 20px;border:0;background:var(--noche);color:var(--amarillo);cursor:pointer}
.lista{list-style:none;padding:0}
.lista li{padding:12px 0;border-bottom:1px solid var(--linea)}
footer{border-top:1px solid var(--linea);padding:24px 0;color:var(--suave);font-size:.95rem}
"""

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
<meta http-equiv="Content-Security-Policy" content="{CSP.format(fa=form_action)}">
<title>{html.escape(titulo)}</title>
<meta name="description" content="{html.escape(descripcion)}">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="alternate" type="application/rss+xml" title="{NOMBRE}" href="{BASE}/feed.xml">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Atkinson+Hyperlegible:wght@400;700&display=swap" rel="stylesheet">
<style>{ESTILO}</style>
</head>
<body>
<header><div class="ancho"><a href="/boletin/">Boletín · {NOMBRE}</a></div></header>
<main><div class="ancho">
{cuerpo}
</div></main>
<footer><div class="ancho">{PIE_SERVICIO} · <a href="/">Claudio Esteffan</a></div></footer>
</body>
</html>
"""


def formulario() -> str:
    return f"""<div class="suscribir">
<p><strong>Recíbelo en tu correo.</strong> Una edición corta cada mañana. Te puedes dar de baja cuando quieras.</p>
<form action="{FORM_ACTION}" method="post">
<label for="correo" class="fecha">Tu correo</label>
<input id="correo" name="email_address" type="email" required autocomplete="email" placeholder="nombre@tunegocio.cl">
<button type="submit">Suscribirme</button>
</form>
</div>"""


def pagina_edicion(e: dict) -> str:
    cuerpo = (
        f'<p class="fecha">{e["fecha"]}</p>\n<h1>{html.escape(e["titulo"])}</h1>\n'
        f'{md_a_html(e["cuerpo_md"])}\n{formulario()}'
    )
    return _pagina(f'{e["titulo"]} · {NOMBRE}', e["resumen"], cuerpo, "https://app.kit.com")


def portada(ediciones: list[dict]) -> str:
    items = "\n".join(
        f'<li><span class="fecha">{e["fecha"]}</span><br><a href="{e["fecha"]}.html">{html.escape(e["titulo"])}</a></li>'
        for e in ediciones
    )
    lista = f'<ul class="lista">\n{items}\n</ul>' if items else "<p>La primera edición sale pronto.</p>"
    cuerpo = f"<h1>{NOMBRE}</h1>\n<p>{BAJADA}</p>\n{formulario()}\n<h2>Ediciones</h2>\n{lista}"
    return _pagina(f"Boletín {NOMBRE}", BAJADA, cuerpo, "https://app.kit.com")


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
            "<h1>Listo, estás dentro</h1>\n<p>Desde mañana te llega una edición corta cada mañana. "
            'Mientras, puedes leer las <a href="/boletin/">ediciones anteriores</a>.</p>',
        ),
        encoding="utf-8",
    )
    (salida_dir / "feed.xml").write_text(feed(ediciones), encoding="utf-8")
    return ediciones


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
