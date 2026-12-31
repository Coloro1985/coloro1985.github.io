"""Tests de scripts/control.py: qué sale solo y qué se queda afuera."""
import hashlib
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import boletin  # noqa: E402
import control  # noqa: E402

HOY = date(2027, 1, 4)
RELLENO = "Esta frase sólo hace bulto para llegar al largo que pide el control de cada edición publicada. " * 7
PAGINAS = {
    "https://a.cl/uno": "La Panadería Ñuñoa atiende pedidos con ChatGPT y ahorra 2 horas al día, cuenta su dueña Ana Pérez.",
    "https://b.cl/dos": "Taller Rojas ordenó 1,200 repuestos con una planilla y Gemini durante twenty days.",
    "https://c.cl/tres": "Contadora Sur usa Claude para leer facturas. Paga 21 dólares al mes por la herramienta.",
}
CASOS = [
    ("Panadería Ñuñoa", "Panadería Ñuñoa contesta pedidos y cuenta que ahorra 2 horas.", "https://a.cl/uno", "atiende pedidos con ChatGPT y ahorra 2 horas"),
    ("Taller Rojas", "Taller Rojas ordenó 1.200 repuestos en 20 días.", "https://b.cl/dos", "ordenó 1,200 repuestos con una planilla"),
    ("Contadora Sur", "Contadora Sur paga 21 dólares al mes.", "https://c.cl/tres", "Paga 21 dólares al mes por la herramienta"),
]


def edicion(casos=CASOS, fecha="2027-01-04"):
    cuerpo = "\n\n".join(
        f"## {n}. Caso {t}\n{x} {RELLENO}[Medio, enero de 2027]({u})\n\n**Qué harías tú:** prueba con 9 productos durante 10 minutos."
        for n, (t, x, u, _) in enumerate(casos, 1))
    return (f"---\nfecha: {fecha}\nnegocios: {'; '.join(c[0] for c in casos)}\nasunto: Tres casos\nresumen: Tres.\n---\n"
            f"# Tres casos\n\nHoy, tres negocios.\n\n{cuerpo}\n")


def leer(url):
    if url not in PAGINAS:
        raise OSError("404")
    return PAGINAS[url]


def correr(tmp_path, texto=None, cambio=None, previas=(), tipo="boletin", hoy=HOY, casos=CASOS, **kw):
    pub = tmp_path / "publicados"
    pub.mkdir()
    for nombre, t in previas:
        (pub / nombre).write_text(t, encoding="utf-8")
    ruta = tmp_path / "2027-01-04.md"
    ruta.write_text(texto or edicion(casos), encoding="utf-8")
    rev = {"sha256": hashlib.sha256(ruta.read_bytes()).hexdigest(), "veredicto": "aprobado", "motivos": [],
           "datos": [{"dato": c[0], "cita": c[3], "url": c[2]} for c in casos]}
    if cambio:
        cambio(rev)
    return control.controlar(tipo, ruta, rev, pub, hoy, leer=leer, **kw)


def test_edicion_buena_pasa(tmp_path):
    assert correr(tmp_path) == []


@pytest.mark.parametrize("cambio,motivo", [
    (lambda r: r.update(veredicto="rechazado", motivos=["dato inflado"]), "dato inflado"),
    (lambda r: r.update(sha256="0"), "cambió después"),
    (lambda r: r["datos"][0].update(cita="una frase inventada que nadie dijo"), "no está en https://a.cl/uno"),
    (lambda r: r["datos"][0].update(url="https://otra.cl/x"), "no está en el texto"),
    (lambda r: r.update(datos=r["datos"][:2]), "menos de 3 citas"),
    (lambda r: r.update(datos="todo bien"), "menos de 3 citas"),
])
def test_revision_mala_no_sale(tmp_path, cambio, motivo):
    assert any(motivo in f for f in correr(tmp_path, cambio=cambio))


def test_sin_revision_no_sale(tmp_path):
    ruta = tmp_path / "2027-01-04.md"
    ruta.write_text(edicion(), encoding="utf-8")
    assert control.controlar("boletin", ruta, None, tmp_path / "p", HOY, leer=leer) == ["falta la segunda revisión"]
    assert control.controlar("boletin", ruta, None, tmp_path / "p", HOY, False, leer=leer) == []


def _con(n, **k):
    casos = list(CASOS)
    t, x, u, c = casos[n]
    casos[n] = (k.get("t", t), k.get("x", x), k.get("u", u), c)
    return casos


@pytest.mark.parametrize("casos,motivo", [
    (_con(0, x="Panadería Ñuñoa ahorra 14 horas."), "la cifra 14 no está"),
    (_con(1, t="Taller Inventado", x="Taller Inventado ordenó repuestos."), "no nombra a «Taller Inventado»"),
    (_con(2, u="https://d.cl/caida"), "no pude leer https://d.cl/caida"),
    (CASOS[:2], "tiene 2 casos"),
])
def test_texto_malo_no_sale(tmp_path, casos, motivo):
    assert any(motivo in f for f in correr(tmp_path, casos=casos))


def test_negocio_y_fuente_repetidos_no_salen(tmp_path):
    fallas = correr(tmp_path, previas=[("2027-01-01.md", edicion(fecha="2027-01-01"))])
    assert any("«Taller Rojas» ya salió" in f for f in fallas) and any("https://a.cl/uno ya se usó" in f for f in fallas)


@pytest.mark.parametrize("de,a,motivo", [
    ("# Tres casos", "# Vende 900% más y gana $50.000.000", "titulo: la cifra 900"),
    ("asunto: Tres casos", "asunto: Gana 700 clientes", "asunto: la cifra 700"),
    ("resumen: Tres.", "resumen: Ahorra 40 horas.", "resumen: la cifra 40"),
    ("[Medio, enero de 2027](https://a.cl/uno)", "[vende 500% más](https://a.cl/uno)", "caso 1: la cifra 500"),
    ("prueba con 9 productos durante 10 minutos.", "Taller Rojas facturó 80.000.000 y despidió a 7 personas.", "el consejo habla de un negocio"),
    ("prueba con 9 productos durante 10 minutos.", "vas a vender 80% más.", "consejo: la cifra 80"),
    ("prueba con 9 productos durante 10 minutos.", "ahorrarás 40 horas.", "consejo: la cifra 40"),
    ("prueba con 9 productos durante 10 minutos.", "ganarás 90 pacientes.", "consejo: la cifra 90"),
    ("prueba con 9 productos durante 10 minutos.", "harás 30 Mil ventas.", "consejo: la cifra 30000"),
    ("[Medio, enero de 2027](https://a.cl/uno)", "[clientes llegaron a 2090](https://a.cl/uno)", "caso 1: la cifra 2090"),
    ("ahorra 2 horas.", "gana\n5000000. pesos.", "la cifra 5000000"),
    ("ahorra 2 horas.", "gana noventa millones.", "habla de millones"),
])
def test_ataques_del_verificador_no_salen(tmp_path, de, a, motivo):
    assert de in edicion()
    assert any(motivo in f for f in correr(tmp_path, texto=edicion().replace(de, a)))


def test_repetidos_disfrazados_no_salen(tmp_path):
    previa = (edicion(fecha="2027-01-01").replace("Taller Rojas", "Talleres Rojas").replace("Contadora Sur", "La Contadora Sur SpA")
              .replace("https://a.cl/uno", "http://www.a.cl/uno/?utm=x#p"))
    fallas = correr(tmp_path, previas=[("2027-01-01.md", previa)])
    assert any("«Taller Rojas» ya" in f for f in fallas) and any("«Contadora Sur» ya" in f for f in fallas)
    assert any("https://a.cl/uno ya se usó" in f for f in fallas)


def test_no_rechaza_lo_normal():
    assert control.numeros("20 mil") == control.numeros("20.000") == {"20000"}
    assert not control.PROHIBIDAS.search("hazlo sin dudar")
    assert not control._mismo("Panadería Ñuñoa", "Panadería Sur")
    assert not control._mismo("Café Central", "Central")
    assert control._mismo("Taller Rojas", "TallerRojas")
    yt = "https://www.youtube.com/watch?v="
    assert control._clave_url(yt + "aaa") != control._clave_url(yt + "bbb")
    assert control._clave_url("https://m.a.cl:443/x/?utm_source=z") == control._clave_url("http://a.cl/x")


@pytest.mark.parametrize("de,a", [
    ("[Medio, enero de 2027]", "[Medio, 3 de marzo de 2026]"), ("[Medio, enero de 2027]", "[Medio (2026)]"),
    ("Hoy, tres negocios.", "Hoy, 3 negocios."), ("# Tres casos", "# 3 casos"),
])
def test_edicion_normal_no_se_rechaza(tmp_path, de, a):
    assert correr(tmp_path, texto=edicion().replace(de, a)) == []


def test_edicion_vieja_no_sale(tmp_path):
    assert any("últimos 3 días" in f for f in correr(tmp_path, hoy=date(2027, 1, 20)))


ARTICULO = f"""---
fecha: 2027-01-04
slug: contesta-pedidos-con-ia
negocios: Panadería Ñuñoa
asunto: Contesta pedidos con IA
resumen: Paso a paso.
---
# Contesta pedidos con IA

{RELLENO}

## El caso
Panadería Ñuñoa ahorra 2 horas al día. [Medio](https://a.cl/uno)

## Paso a paso
1. Abre la herramienta. {RELLENO}
2. Pega tu lista. {RELLENO}

## Qué revisar
{RELLENO * 3}[Precios](https://c.cl/tres)
"""


def _citas(r):
    r["datos"] = [{"dato": "x", "cita": CASOS[i][3], "url": CASOS[i][2]} for i in (0, 2)]
    r["datos"].append({"dato": "x", "cita": "cuenta su dueña Ana Pérez", "url": CASOS[0][2]})


def test_articulo_bueno_pasa(tmp_path):
    assert correr(tmp_path, texto=ARTICULO, tipo="articulo", cambio=_citas) == []


@pytest.mark.parametrize("de,a,motivo", [
    ("ahorra 2 horas", "ahorra 45% del tiempo", "la cifra 45"),
    ("ahorra 2 horas", "sumó 80 clientes en 14 días", "la cifra 14"),
    ("# Contesta pedidos con IA", "# Gana $9.000.000 al mes", "titulo: la cifra 9000000"),
    ("## El caso", "**Qué harías tú:** ganar 900 clientes y $800.\n\n## El caso", "entrada: la cifra 900"),
    ("1. Abre la herramienta.", "1. Ahorrarás 40 horas.", "la cifra 40"),
    ("1. Abre la herramienta.", "1. Panadería Ñuñoa creció 10 veces.", "la cifra 10"),
    ("slug: contesta-pedidos-con-ia", "slug: ../index", "falta «slug:»"),
    ("[Precios](https://c.cl/tres)", "", "al menos 2 fuentes"),
])
def test_articulo_malo_no_sale(tmp_path, de, a, motivo):
    assert any(motivo in f for f in correr(tmp_path, texto=ARTICULO.replace(de, a), tipo="articulo", cambio=_citas))


def test_construir_articulos(tmp_path):
    (tmp_path / "textos").mkdir()
    (tmp_path / "index.html").write_text("a<!--ultimo-articulo--><!--/ultimo-articulo-->b", encoding="utf-8")
    (tmp_path / "textos" / "2027-01-04.md").write_text(ARTICULO, encoding="utf-8")
    boletin.construir_articulos(tmp_path / "textos", tmp_path / "articulos")
    pagina = (tmp_path / "articulos" / "contesta-pedidos-con-ia.html").read_text(encoding="utf-8")
    assert "<ol><li>Abre la herramienta." in pagina and "form-action 'none'" in pagina
    assert "contesta-pedidos-con-ia.html" in (tmp_path / "articulos" / "index.html").read_text(encoding="utf-8")
    assert 'href="articulos/contesta-pedidos-con-ia.html"' in (tmp_path / "index.html").read_text(encoding="utf-8")


def test_publicaciones_del_repo_declaran_sus_negocios():
    raiz = Path(__file__).resolve().parents[1]
    for ruta in (raiz / "boletin" / "ediciones").glob("*.md"):
        e = boletin.leer_edicion(ruta)
        assert len(control.negocios_de(e)) == 3, ruta.name
        assert all(control.normal(n) in control.normal(e["cuerpo_md"]) for n in control.negocios_de(e)), ruta.name
