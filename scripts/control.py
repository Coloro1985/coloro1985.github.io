#!/usr/bin/env python3
"""Control sin IA antes de publicar una edición del boletín o un artículo.

  python3 scripts/control.py boletin  boletin/ediciones/AAAA-MM-DD.md  --sin-revision
  python3 scripts/control.py boletin  EDICION.md  --revision REVISION.json
  python3 scripts/control.py articulo articulos/textos/AAAA-MM-DD.md --revision REVISION.json

Abre cada fuente y comprueba que el negocio, las cifras y las frases citadas por el revisor estén ahí.
Sale con 0 si todo pasa y con 1 si algo falla, con una línea por falla. Sólo biblioteca estándar.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boletin  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
LARGO = {"boletin": (300, 750), "articulo": (600, 1400)}
PROHIBIDAS = re.compile(r"\b(?:revolucionar|potenciar|en la era de|sin duda)\b|—")
_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
_NUM = re.compile(r"\d+(?:[.,]\d+)*")
_PALABRAS = {
    1: "un uno una one", 2: "dos two", 3: "tres three", 4: "cuatro four", 5: "cinco five", 6: "seis six", 7: "siete seven",
    8: "ocho eight", 9: "nueve nine", 10: "diez ten", 11: "once eleven", 12: "doce twelve", 15: "quince fifteen",
    20: "veinte twenty", 30: "treinta thirty", 40: "cuarenta forty", 50: "cincuenta fifty", 60: "sesenta sixty",
    100: "cien hundred", 1000: "mil thousand",
}


def normal(texto: str) -> str:
    """Minúsculas, sin tildes ni signos: así se comparan nombres y frases."""
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def numeros(texto: str) -> set[str]:
    # «20 mil» y «20.000» son la misma cifra
    texto = re.sub(r"\b(\d{1,3}) mil\b", lambda m: m.group(1) + "000", texto, flags=re.I)
    salida = set()
    for n in _NUM.findall(texto):
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", n):
            salida.add(re.sub(r"[.,]", "", n))
        else:
            salida.add(n.replace(",", "."))
    return salida


def numeros_de_pagina(texto: str) -> set[str]:
    palabras = set(normal(texto).split())
    return numeros(texto) | {str(n) for n, ps in _PALABRAS.items() if palabras & set(ps.split())}


class _Texto(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes, self.callar, self.datos = [], 0, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and a.get("type") == "application/ld+json":
            self.datos = True
        elif tag in ("script", "style", "noscript"):
            self.callar += 1
        elif tag == "meta" and a.get("content") and "description" in (a.get("name") or a.get("property") or ""):
            self.partes.append(a["content"])

    def handle_endtag(self, tag):
        if tag == "script" and self.datos:
            self.datos = False
        elif tag in ("script", "style", "noscript") and self.callar:
            self.callar -= 1

    def handle_data(self, data):
        if self.datos:
            try:
                data = json.dumps(json.loads(data), ensure_ascii=False)
            except ValueError:
                pass
            self.partes.append(data)
        elif not self.callar:
            self.partes.append(data)


def abrir(url: str) -> str:
    """Texto de la página. Lanza OSError si no se puede leer."""
    pedido = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; control-boletin/1.0)", "Accept": "text/html,*/*", "Accept-Language": "es,en"})
    with urllib.request.urlopen(pedido, timeout=25) as r:
        crudo = r.read(6_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    p = _Texto()
    p.feed(crudo)
    return " ".join(p.partes)


def secciones(cuerpo: str) -> tuple[str, list[str]]:
    trozos = re.split(r"^## ", cuerpo, flags=re.M)
    return trozos[0], trozos[1:]


def _parrafos(texto: str) -> tuple[str, str, str]:
    """(lo que afirma, lo que aconseja, las guías). Se quita el número del subtítulo y de las listas."""
    texto = re.sub(r"^\d{1,2}\.\s+", "", texto, flags=re.M)
    hechos, consejos, guias = [], [], []
    for p in re.split(r"\n\s*\n", texto):
        inicio = p.lstrip()
        (consejos if inicio.startswith("**Qué harías tú:**") else guias if inicio.startswith("**Para profundizar") else hechos).append(p)
    return "\n\n".join(hechos), "\n\n".join(consejos), "\n\n".join(guias)


_FECHA_MEDIO = re.compile(
    r"(?:\b\d{1,2} de )?\b(?:" + "|".join(boletin.MESES) + r")(?: de)? 20\d\d$|\(20\d\d\)$", re.I)


def _sin_fechas(texto: str) -> str:
    """Deja el texto visible de los enlaces; sólo perdona la fecha del medio: «mes de AAAA» o «(AAAA)» al final."""
    return _LINK.sub(lambda m: _FECHA_MEDIO.sub("", m.group(1).strip()), texto)


def _sin_conteo(texto: str) -> str:
    """«Hoy, 3 negocios» cuenta los casos de la edición, no afirma nada de la fuente."""
    return re.sub(r"\b[123] (?:negocios?|casos?|pymes?|tareas?|empresas?)\b", "", texto, flags=re.I)


_SUELTO = re.compile(
    r"\s(?:minutos?|días?|semanas?|versiones|ideas|preguntas|productos|fotos|opciones|ejemplos|pasos|líneas|palabras|filas|"
    r"columnas|mensajes|correos|frases|títulos|pruebas|veces al (?:día|mes|año))\b", re.I)


def _serias(texto: str) -> set[str]:
    """En consejos y pasos sólo se permite un número chico delante de algo que la persona va a hacer («10 minutos», «5 versiones»)."""
    salida = set()
    for m in re.finditer(r"\d+(?:[.,]\d+)*(?: mil\b)?", texto, re.I):
        chico = re.fullmatch(r"\d{1,2}", m.group())
        plata = re.search(r"[$€]\s?$", texto[:m.start()])
        if not chico or plata or not _SUELTO.match(texto[m.end():]):
            salida |= numeros(m.group())
    return salida


def _magnitudes(texto: str, fuente: str) -> list[str]:
    """Cifras escritas con palabras: si el texto habla de millones o de porcentajes, la fuente también."""
    grupos = {"millones": r"mill[oó]n(?:es)?\b|\bmillions?\b|\bMM\b", "por ciento": r"por ?ciento|%|per ?cent"}
    return [n for n, rx in grupos.items() if re.search(rx, texto, re.I) and not re.search(rx, fuente, re.I)]


def _clave_url(u: str) -> str:
    x = urllib.parse.urlsplit(u.lower())
    host = re.sub(r"^(?:www|m|amp)\.", "", x.hostname or "")
    util = sorted((k, v) for k, v in urllib.parse.parse_qsl(x.query)
                  if not k.startswith("utm") and k not in ("fbclid", "gclid", "ref", "amp", "output"))
    return f"{host}{x.path.rstrip('/')}?{urllib.parse.urlencode(util)}"


def _clave_negocio(n: str) -> frozenset[str]:
    vacias = {"spa", "ltda", "limitada", "sa", "eirl", "inc", "llc", "la", "el", "los", "las", "the", "de", "del", "y", "and"}
    palabras = {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in normal(n).split()} - vacias
    return frozenset(re.sub(r"(?<=[^aeiou])e$", "", w) for w in palabras) or frozenset(normal(n).split())


def _mismo(a: str, b: str) -> bool:
    x, y = _clave_negocio(a), _clave_negocio(b)
    if x == y or "".join(sorted(x)) == "".join(sorted(y)) or normal(a).replace(" ", "") == normal(b).replace(" ", ""):
        return True
    return min(len(x), len(y)) >= 2 and (x <= y or y <= x)


def negocios_de(e: dict) -> list[str]:
    return [n.strip() for n in e.get("negocios", "").split(";") if n.strip()]


def controlar(tipo: str, ruta: Path, revision: dict | None, publicados: Path, hoy: date,
              con_revision: bool = True, leer=abrir) -> list[str]:
    fallas: list[str] = []
    try:
        e = boletin.leer_edicion(ruta)
    except (ValueError, OSError) as x:
        return [str(x)]
    cuerpo, negocios = e["cuerpo_md"], negocios_de(e)
    dias = (hoy - datetime.strptime(e["fecha"], "%Y-%m-%d").date()).days
    if not 0 <= dias <= 3:
        fallas.append(f"la fecha {e['fecha']} no es de los últimos 3 días")
    if (publicados / ruta.name).exists() and (publicados / ruta.name).resolve() != ruta.resolve():
        fallas.append(f"ya hay una publicación del {e['fecha']}")

    entrada, partes = secciones(cuerpo)
    minimo, maximo = LARGO[tipo]
    largo = len(_LINK.sub(r"\1", cuerpo).split())
    if not minimo <= largo <= maximo:
        fallas.append(f"tiene {largo} palabras y van entre {minimo} y {maximo}")
    fallas += [f"usa «{p}»" for p in sorted(set(PROHIBIDAS.findall(" ".join((cuerpo, e["titulo"], e["asunto"], e["resumen"])).lower())))]

    if tipo == "boletin":
        if len(partes) != 3:
            fallas.append(f"tiene {len(partes)} casos y van 3")
        if len(negocios) != 3 or len({normal(n) for n in negocios}) != 3:
            fallas.append("«negocios:» debe nombrar 3 negocios distintos, separados por ;")
    else:
        if len(partes) < 3:
            fallas.append("el artículo necesita al menos 3 subtítulos «## »")
        if len(negocios) != 1:
            fallas.append("«negocios:» debe nombrar el negocio del caso")
        if not boletin.SLUG.match(e.get("slug", "")):
            fallas.append("falta «slug:» en minúsculas, con guiones y sin tildes")
        if len({u for _, u in _LINK.findall(cuerpo)}) < 2:
            fallas.append("el artículo necesita al menos 2 fuentes enlazadas")

    # Nada repetido entre publicaciones del mismo tipo
    for otra in sorted(publicados.glob("????-??-??.md")):
        if otra.name == ruta.name:
            continue
        o = boletin.leer_edicion(otra)
        fallas += [f"«{n}» ya salió el {o['fecha']}" for n in negocios if any(_mismo(n, x) for x in negocios_de(o))]
        if tipo == "boletin":
            urls = {_clave_url(u) for _, u in _LINK.findall(o["cuerpo_md"])}
            fallas += [f"la fuente {u} ya se usó el {o['fecha']}" for u in sorted({u for _, u in _LINK.findall(cuerpo)}) if _clave_url(u) in urls]
        elif o.get("slug") == e.get("slug"):
            fallas.append(f"el slug «{e.get('slug')}» ya existe")

    # Fuentes: se abren todas
    paginas: dict[str, str] = {}
    for _, url in _LINK.findall(cuerpo):
        if url in paginas:
            continue
        try:
            paginas[url] = leer(url)
        except (OSError, ValueError, urllib.error.URLError) as x:
            paginas[url] = ""
            fallas.append(f"no pude leer {url} ({x})")

    union = " ".join(paginas.values())
    todas = numeros_de_pagina(union)

    def contra(donde: str, texto: str, fuente: str, cifras: set[str]) -> None:
        cifras_fuente = todas if fuente is union else numeros_de_pagina(fuente)
        fallas.extend(f"{donde}: la cifra {x} no está en la fuente" for x in sorted(cifras - cifras_fuente))
        fallas.extend(f"{donde}: habla de {x} y la fuente no" for x in _magnitudes(texto, fuente))

    # Lo que más se ve: título, asunto y resumen
    for campo in ("titulo", "asunto", "resumen"):
        contra(campo, e[campo], union, numeros(_sin_conteo(e[campo])))
    if tipo == "boletin":
        inicio = _sin_conteo(_sin_fechas(entrada))
        contra("entrada", inicio, union, numeros(inicio))
        for n, parte in enumerate(partes, 1):
            propias = [u for _, u in _LINK.findall("\n\n".join(
                p for p in re.split(r"\n\s*\n", parte) if not p.lstrip().startswith("**Para profundizar")))]
            if not propias:
                fallas.append(f"caso {n}: no tiene fuente")
                continue
            texto = " ".join(paginas[u] for u in propias)
            nombre = negocios[n - 1] if n <= len(negocios) else ""
            hechos, consejos, guias = _parrafos(_sin_fechas(parte))
            contra(f"caso {n}, para profundizar", guias, union, numeros(guias))
            if nombre and normal(nombre) not in normal(hechos):
                fallas.append(f"caso {n}: el texto no nombra a «{nombre}»")
            if any(normal(x) in normal(consejos) for x in negocios):
                fallas.append(f"caso {n}: el consejo habla de un negocio; eso va en el caso, con su fuente")
            if not texto:
                continue
            if nombre and normal(nombre) not in normal(texto):
                fallas.append(f"caso {n}: la fuente no nombra a «{nombre}»")
            contra(f"caso {n}", hechos, texto, numeros(hechos))
            contra(f"caso {n}, consejo", consejos, texto, _serias(consejos))
    else:
        if negocios and not any(normal(negocios[0]) in normal(t) for t in paginas.values()):
            fallas.append(f"ninguna fuente nombra a «{negocios[0]}»")
        contra("entrada", _sin_fechas(entrada), union, numeros(_sin_fechas(entrada)))
        for parte in partes:
            nombre_sec = parte.splitlines()[0].strip()
            limpio = "\n\n".join(_parrafos(_sin_fechas(parte)))
            # Los pasos pueden llevar números sueltos; donde se habla del negocio, todo se comprueba
            estricto = not re.match(r"(paso a paso|lo que necesitas|qué revisar|para empezar)", nombre_sec.lower()) \
                or any(normal(n) in normal(limpio) for n in negocios)
            contra(f"«{nombre_sec}»", limpio, union, numeros(limpio) if estricto else _serias(limpio))

    if con_revision:
        fallas += _revision(revision, ruta, paginas, partes if tipo == "boletin" else None)
    return fallas


def _revision(r, ruta: Path, paginas: dict[str, str], casos: list[str] | None) -> list[str]:
    if not isinstance(r, dict):
        return ["falta la segunda revisión"]
    if r.get("sha256") != hashlib.sha256(ruta.read_bytes()).hexdigest():
        return ["el texto cambió después de la segunda revisión"]
    if r.get("veredicto") != "aprobado":
        motivos = r.get("motivos") if isinstance(r.get("motivos"), list) else []
        return [f"el revisor lo rechazó: {m}" for m in motivos] or ["el revisor lo rechazó"]
    datos = [d for d in r.get("datos", []) if isinstance(d, dict)] if isinstance(r.get("datos"), list) else []
    fallas, buenas = [], set()
    for d in datos:
        url, cita = str(d.get("url", "")), normal(str(d.get("cita", "")))
        if url not in paginas:
            fallas.append(f"la revisión cita una fuente que no está en el texto: {url}")
        elif len(cita) < 20:
            fallas.append(f"cita muy corta para «{d.get('dato')}»")
        elif paginas[url] and cita not in normal(paginas[url]):
            fallas.append(f"la frase que respalda «{d.get('dato')}» no está en {url}")
        else:
            buenas.add(url)
    if len({normal(str(d.get("cita", ""))) for d in datos}) < 3:
        fallas.append("la revisión trae menos de 3 citas distintas")
    for n, parte in enumerate(casos or [], 1):
        if not {u for _, u in _LINK.findall(parte)} & buenas:
            fallas.append(f"caso {n}: el revisor no citó su fuente")
    return fallas


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tipo", choices=("boletin", "articulo"))
    p.add_argument("archivo", type=Path)
    p.add_argument("--revision", type=Path)
    p.add_argument("--sin-revision", action="store_true", help="para quien escribe: todo menos la segunda revisión")
    a = p.parse_args(argv)
    revision = None
    if a.revision and a.revision.exists():
        try:
            revision = json.loads(a.revision.read_text(encoding="utf-8"))
        except ValueError:
            print("- la revisión no es un JSON válido")
            return 1
    publicados = RAIZ / ("boletin/ediciones" if a.tipo == "boletin" else "articulos/textos")
    hoy = datetime.now(ZoneInfo("America/Santiago")).date()
    fallas = controlar(a.tipo, a.archivo, revision, publicados, hoy, not a.sin_revision)
    print("\n".join(f"- {f}" for f in fallas) or "Pasa el control.")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
