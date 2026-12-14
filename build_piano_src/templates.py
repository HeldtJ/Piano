"""Preenche o shell HTML (src/shell.html) com CSS, dados e JavaScript."""
import html
import re
from pathlib import Path

HTML_TEMPLATE = (Path(__file__).resolve().parent.parent / "src" / "shell.html").read_text(encoding="utf-8")


def render_template(titulo, chave, css, dados_json, js):
    """Preenche o template HTML em uma unica passada segura."""
    if "</script" in js.lower():
        raise ValueError("O JavaScript contem '</script', o que quebraria o documento HTML.")
    if "</style" in css.lower():
        raise ValueError("O CSS contem '</style', o que quebraria o documento HTML.")
    valores = {
        "TITULO": html.escape(str(titulo or "Guia de Partituras e Teclado para Piano"), quote=False),
        "CHAVE": html.escape(str(chave or "guia_piano_partituras_v2"), quote=True),
        "CSS": css,
        "DADOS": dados_json,
        "JS": js,
    }
    return re.sub(r"\{\{(TITULO|CHAVE|CSS|DADOS|JS)\}\}", lambda m: valores[m.group(1)], HTML_TEMPLATE)

