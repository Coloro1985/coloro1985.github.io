"""Tests de scripts/boletin.py: arma las páginas, el feed y el cuerpo del correo del boletín."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import boletin  # noqa: E402

EDICION_A = """---
fecha: 2026-12-17
asunto: Tres pymes que ya usan IA
resumen: Una panadería, un taller y una contadora.
---
# Tres pymes que ya usan IA

Hoy, tres casos <reales>.

## 1. La panadería que responde sola
Contesta pedidos por WhatsApp. **Ahorro:** 2 horas al día. [Fuente](https://ejemplo.cl/a?x=1&y=2)

- punto uno
- punto dos
"""

EDICION_B = """---
fecha: 2026-12-18
asunto: Segunda edición
resumen: Otra más.
---
# Segunda edición

Texto.
"""


def _armar(tmp_path):
    ed = tmp_path / "ediciones"
    ed.mkdir()
    (ed / "2026-12-17.md").write_text(EDICION_A, encoding="utf-8")
    (ed / "2026-12-18.md").write_text(EDICION_B, encoding="utf-8")
    salida = tmp_path / "boletin"
    boletin.construir(ed, salida)
    return salida


def test_leer_edicion_toma_los_campos():
    e = boletin.leer_texto(EDICION_A, "2026-12-17.md")
    assert e["fecha"] == "2026-12-17"
    assert e["asunto"] == "Tres pymes que ya usan IA"
    assert e["resumen"] == "Una panadería, un taller y una contadora."
    assert e["titulo"] == "Tres pymes que ya usan IA"


def test_fecha_distinta_al_nombre_del_archivo_falla():
    try:
        boletin.leer_texto(EDICION_A, "2026-12-20.md")
    except ValueError:
        return
    raise AssertionError("debió rechazar la fecha que no calza con el archivo")


def test_markdown_escapa_y_convierte():
    html = boletin.md_a_html("Hola <b>x</b> **negrita** [enlace](https://a.cl/?q=1&r=2)\n\n- uno\n- dos")
    assert "&lt;b&gt;" in html
    assert "<strong>negrita</strong>" in html
    assert '<a href="https://a.cl/?q=1&amp;r=2">enlace</a>' in html
    assert "<ul><li>uno</li><li>dos</li></ul>" in html


def test_enlace_que_no_es_http_no_se_convierte():
    html = boletin.md_a_html("[malo](javascript:alert(1))")
    assert "<a " not in html


def test_pagina_de_cada_edicion(tmp_path):
    salida = _armar(tmp_path)
    pagina = (salida / "2026-12-17.html").read_text(encoding="utf-8")
    assert "<title>Tres pymes que ya usan IA" in pagina
    assert "La panadería que responde sola" in pagina
    assert "Content-Security-Policy" in pagina


def test_portada_tiene_formulario_y_lista_ordenada(tmp_path):
    salida = _armar(tmp_path)
    portada = (salida / "index.html").read_text(encoding="utf-8")
    assert 'action="https://app.kit.com/forms/10344629/subscriptions"' in portada
    assert 'name="email_address"' in portada
    assert "form-action https://app.kit.com" in portada
    assert portada.index("2026-12-18.html") < portada.index("2026-12-17.html")


def test_paginas_de_vuelta_de_kit(tmp_path):
    salida = _armar(tmp_path)
    assert "Falta un paso" in (salida / "gracias.html").read_text(encoding="utf-8")
    assert "estás dentro" in (salida / "confirmado.html").read_text(encoding="utf-8")


def test_feed_es_xml_valido_y_mas_nueva_primero(tmp_path):
    salida = _armar(tmp_path)
    raiz = ET.parse(salida / "feed.xml").getroot()
    items = raiz.findall("./channel/item")
    assert [i.findtext("link") for i in items] == [
        "https://coloro1985.github.io/boletin/2026-12-18.html",
        "https://coloro1985.github.io/boletin/2026-12-17.html",
    ]


def test_cuerpo_para_kit(tmp_path):
    ed = tmp_path / "2026-12-17.md"
    ed.write_text(EDICION_A, encoding="utf-8")
    cuerpo = json.loads(boletin.cuerpo_kit(ed, send_at="2026-12-17T10:05:00Z"))
    assert cuerpo["subject"] == "Tres pymes que ya usan IA"
    assert cuerpo["preview_text"] == "Una panadería, un taller y una contadora."
    assert cuerpo["send_at"] == "2026-12-17T10:05:00Z"
    assert cuerpo["public"] is False
    assert "https://coloro1985.github.io/boletin/2026-12-17.html" in cuerpo["content"]
    assert "La panadería que responde sola" in cuerpo["content"]


def test_cuerpo_para_kit_sin_send_at_es_borrador(tmp_path):
    ed = tmp_path / "2026-12-17.md"
    ed.write_text(EDICION_A, encoding="utf-8")
    cuerpo = json.loads(boletin.cuerpo_kit(ed, send_at=None))
    assert cuerpo["send_at"] is None


def test_portada_trae_tarjetas_de_la_ultima_edicion_y_frecuencia_real(tmp_path):
    ed = tmp_path / "ediciones"
    ed.mkdir()
    (ed / "2026-12-17.md").write_text(EDICION_A, encoding="utf-8")
    salida = tmp_path / "boletin"
    boletin.construir(ed, salida)
    portada = (salida / "index.html").read_text(encoding="utf-8")
    assert portada.count('<ul class="casos">') == 1
    assert "La panadería que responde sola" in portada
    assert "Contesta pedidos por WhatsApp. Ahorro: 2 horas al día. Fuente" in portada
    assert "cada mañana" not in portada
    assert 'href="/assets/boletin.css"' in portada


def test_construir_actualiza_el_bloque_de_la_portada_del_sitio(tmp_path):
    (tmp_path / "index.html").write_text("a<!--ultima-edicion-->viejo<!--/ultima-edicion-->b", encoding="utf-8")
    _armar(tmp_path)
    sitio = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "viejo" not in sitio and 'href="boletin/2026-12-18.html"' in sitio


def test_edicion_sin_casos_no_deja_tarjetas_vacias(tmp_path):
    portada = (_armar(tmp_path) / "index.html").read_text(encoding="utf-8")
    assert '<ul class="casos">' not in portada
