# PianoPractice

Aplicativo offline (PWA) para estudo de partituras e piano: leitura nas claves de Sol e Fá,
armaduras, acordes, flashcards, treino prático e entrada de piano MIDI USB.
Funciona no Windows e no Android pelo Chrome e pode ser instalado como aplicativo.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `src/shell.html` | Esqueleto HTML (topo, navegação, ícones SVG) |
| `src/css/*.css` | Estilos |
| `src/js/*.js` | JavaScript, concatenado em ordem alfabética (o prefixo numérico define a ordem) |
| `build_piano_src/content_data.py` | Conteúdo didático, glossário e flashcards |
| `manifest.webmanifest`, `sw.js`, `icons/` | Instalação como aplicativo e modo offline |
| `index.html` | **Gerado** pelo build; não edite à mão |

## Build e testes

```bash
python scripts/build_piano_app.py      # gera index.html (e valida a sintaxe do JS se o Node estiver instalado)
python scripts/test_platform_v2.py     # testes de aceitação com Playwright
```

Ao publicar uma nova versão, aumente `CACHE_VERSION` em `sw.js` para que o aplicativo instalado se atualize.
