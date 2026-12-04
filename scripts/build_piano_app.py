"""Build script for index.html (PianoPractice — Modalidade Completa + Treino Prático + Web MIDI + PWA).
Assembles templates, styles, didactic content, music theory engine, shell, and piano modules
from build_piano_src/ into a single self-contained offline HTML deliverable using repo-relative paths.
"""
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from build_piano_src.content_data import APP_DATA
from build_piano_src.engine_shell import JS_ENGINE_SHELL
from build_piano_src.piano_modules import JS_PIANO_MODULES
from build_piano_src.styles import CSS_STYLES
from build_piano_src.templates import render_template
from build_piano_src.theory_data import JS_THEORY_DATA


def build() -> Path:
    meta = APP_DATA.get("meta", {})
    titulo = meta.get("titulo", "Guia de Partituras e Teclado para Piano")
    chave = meta.get("chaveArmazenamento", "guia_piano_partituras_v2")

    dados_json = json.dumps(APP_DATA, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    combined_js = "\n".join([JS_THEORY_DATA, JS_ENGINE_SHELL, JS_PIANO_MODULES])

    html_output = render_template(
        titulo=titulo,
        chave=chave,
        css=CSS_STYLES,
        dados_json=dados_json,
        js=combined_js,
    )

    output_path = BASE_DIR / "index.html"
    output_path.write_text(html_output, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    out = build()
    print(f"Generated {out} successfully. File size: {out.stat().st_size} bytes.")
