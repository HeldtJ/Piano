"""Gera index.html (PianoPractice) a partir das fontes em src/ e build_piano_src/.

Fontes:
  src/shell.html          esqueleto HTML com marcadores {{TITULO}}, {{CHAVE}}, {{CSS}}, {{DADOS}}, {{JS}}
  src/css/*.css           folhas de estilo, concatenadas em ordem alfabética
  src/js/*.js             scripts, concatenados em ordem alfabética (prefixo numérico define a ordem)
  build_piano_src/content_data.py   conteúdo didático (APP_DATA), embutido como JSON

O resultado é um único index.html autocontido, que funciona offline e como PWA.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = BASE_DIR / "src"
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from build_piano_src.content_data import APP_DATA
from build_piano_src.templates import render_template


def _concat(pasta: Path, padrao: str) -> str:
    arquivos = sorted(pasta.glob(padrao))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo {padrao} em {pasta}")
    return "\n".join(a.read_text(encoding="utf-8") for a in arquivos)


def _checar_sintaxe_js(js: str) -> None:
    """Valida a sintaxe do JavaScript combinado com `node --check`, se o Node estiver instalado."""
    node = shutil.which("node")
    if not node:
        return
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tmp:
        tmp.write(js)
    try:
        r = subprocess.run([node, "--check", tmp.name], capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("Erro de sintaxe no JavaScript combinado de src/js:\n" + r.stderr)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def build() -> Path:
    meta = APP_DATA.get("meta", {})
    titulo = meta.get("titulo", "Guia de Partituras e Teclado para Piano")
    chave = meta.get("chaveArmazenamento", "guia_piano_partituras_v2")

    dados_json = json.dumps(APP_DATA, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    js = _concat(SRC_DIR / "js", "*.js")
    _checar_sintaxe_js(js)

    html_output = render_template(
        titulo=titulo,
        chave=chave,
        css=_concat(SRC_DIR / "css", "*.css"),
        dados_json=dados_json,
        js=js,
    )

    output_path = BASE_DIR / "index.html"
    output_path.write_text(html_output, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    out = build()
    print(f"Generated {out} successfully. File size: {out.stat().st_size} bytes.")
