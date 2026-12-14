"""HTML Shell Template (Modalidade Completa) para Guia de Partituras e Teclado para Piano.
Replica fielmente shell.html da skill de referencia com script pre-paint sem flash de tema,
sincronizacao de theme-color, sprite SVG inline e estrutura acessivel.
"""
import html
import re

HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="pt-BR" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#f7f6f2">
<meta name="color-scheme" content="light dark">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="PianoPractice">
<meta name="description" content="Guia interativo offline para estudo de partituras de piano: leitura nas claves de Sol e Fá, Dó central (C4), transposição de oitavas, armaduras de clave, acordes, treino prático e Web MIDI.">
<link rel="manifest" href="./manifest.webmanifest">
<link rel="icon" href="./favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="./icons/favicon-32.png">
<link rel="apple-touch-icon" sizes="180x180" href="./icons/apple-touch-icon.png">
<title>{{TITULO}}</title>
<script>
/* Captura beforeinstallprompt o mais cedo possível (antes do parse completo da página). */
(function () {
  window.__pwaCaptureReady = true;
  window.__pwaInstallPrompt = null;
  window.__pwaInstalled = false;
  window.addEventListener('beforeinstallprompt', function (ev) {
    ev.preventDefault();
    window.__pwaInstallPrompt = ev;
    window.__pwaInstalled = false;
    if (typeof window.__onPwaInstallChange === 'function') window.__onPwaInstallChange(false);
  });
  window.addEventListener('appinstalled', function () {
    window.__pwaInstallPrompt = null;
    window.__pwaInstalled = true;
    if (typeof window.__onPwaInstallChange === 'function') window.__onPwaInstallChange(true);
  });
})();
</script>
<script>
/* Aplica o tema antes de desenhar a página, para não piscar. */
(function () {
  var t = null;
  try {
    var s = JSON.parse(localStorage.getItem('{{CHAVE}}') || 'null');
    if (s && (s.tema === 'dark' || s.tema === 'light')) t = s.tema;
  } catch (e) { }
  if (!t) {
    try { t = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'; } catch (e) { t = 'light'; }
  }
  document.documentElement.setAttribute('data-theme', t);
  var mt = document.querySelector('meta[name="theme-color"]');
  if (mt) mt.setAttribute('content', t === 'dark' ? '#0f1218' : '#f7f6f2');
})();
</script>
<style>
{{CSS}}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">
  <symbol id="i-casa" viewBox="0 0 24 24"><path d="M3 11l9-8 9 8"/><path d="M5 10v10h5v-6h4v6h5V10"/></symbol>
  <symbol id="i-livro" viewBox="0 0 24 24"><path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H20v17H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M4 21.5v-17"/><path d="M9 7h7"/></symbol>
  <symbol id="i-cartas" viewBox="0 0 24 24"><rect x="3" y="8" width="14" height="13" rx="2"/><path d="M7 8V6a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-2"/></symbol>
  <symbol id="i-checar" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/></symbol>
  <symbol id="i-cronometro" viewBox="0 0 24 24"><circle cx="12" cy="13.5" r="7.5"/><path d="M12 9.5v4l2.5 2M9.5 2.5h5"/></symbol>
  <symbol id="i-caderno" viewBox="0 0 24 24"><path d="M5 3h12a2 2 0 0 1 2 2v16H7a2 2 0 0 1-2-2z"/><path d="M9 8h6M9 12h6"/></symbol>
  <symbol id="i-lista" viewBox="0 0 24 24"><path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/></symbol>
  <symbol id="i-seta" viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></symbol>
  <symbol id="i-baixar" viewBox="0 0 24 24"><path d="M12 3v12M7 10l5 5 5-5M4 21h16"/></symbol>
  <symbol id="i-subir" viewBox="0 0 24 24"><path d="M12 15V3M7 8l5-5 5 5M4 21h16"/></symbol>
  <symbol id="i-lixeira" viewBox="0 0 24 24"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></symbol>
  <symbol id="i-bandeira" viewBox="0 0 24 24"><path d="M5 21V4M5 4h11l-2 4 2 4H5"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/></symbol>
  <symbol id="i-circulo" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/></symbol>
  <symbol id="i-menu" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16"/></symbol>
  <symbol id="i-busca" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></symbol>
  <symbol id="i-sol" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></symbol>
  <symbol id="i-lua" viewBox="0 0 24 24"><path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z"/></symbol>
  <symbol id="i-progresso" viewBox="0 0 24 24"><path d="M5 20V11M12 20V4M19 20v-6M3 20h18"/></symbol>
  <symbol id="i-video" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="3"/><path d="M10 9.5v5l4.5-2.5z"/></symbol>
  <symbol id="i-link" viewBox="0 0 24 24"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></symbol>
  <symbol id="i-doc" viewBox="0 0 24 24"><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5"/><path d="M9 13h6M9 17h6"/></symbol>
  <symbol id="i-externo" viewBox="0 0 24 24"><path d="M14 4h6v6"/><path d="M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></symbol>
  <symbol id="i-ampliar" viewBox="0 0 24 24"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></symbol>
  <symbol id="i-fechar" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></symbol>
  <symbol id="i-imagem" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-8 8"/></symbol>
  <symbol id="i-som" viewBox="0 0 24 24"><path d="M4 10v4h4l5 4V6L8 10z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/></symbol>
  <symbol id="i-musica" viewBox="0 0 24 24"><path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/></symbol>
  <symbol id="i-oitava" viewBox="0 0 24 24"><path d="M7 17V7l-3 3M17 7v10l3-3M10 12h4"/></symbol>
  <symbol id="i-circulo-quintas" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/></symbol>
  <symbol id="i-acorde" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M8 5v9M12 5v9M16 5v9M3 14h18"/></symbol>
  <symbol id="i-midi" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="8" cy="12" r="1"/><circle cx="12" cy="8.5" r="1"/><circle cx="16" cy="12" r="1"/><path d="M10 16h4"/></symbol>
  <symbol id="i-config" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.08a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.08a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></symbol>
</svg>

<a class="pular" href="#principal" onclick="document.getElementById('principal').focus();return false;">Pular para o conteúdo</a>

<header class="topo">
  <button id="btn-menu" class="ib" type="button" aria-label="Abrir o menu" aria-controls="lateral" aria-expanded="false"><svg class="ic" aria-hidden="true"><use href="#i-menu"/></svg></button>
  <a class="marca" href="#/" style="text-decoration:none;color:inherit"><b id="marca-t"></b><span id="marca-s"></span></a>
  <button id="btn-busca" class="ib" type="button" aria-label="Buscar"><svg class="ic" aria-hidden="true"><use href="#i-busca"/></svg></button>
  <div class="busca" role="search">
    <svg class="ic" aria-hidden="true"><use href="#i-busca"/></svg>
    <input id="busca-q" class="campo" type="search" placeholder="Buscar em tudo" aria-label="Buscar" autocomplete="off">
    <div id="busca-res" hidden></div>
  </div>
  <button id="btn-instalar" class="ib" type="button" aria-label="Instalar aplicativo" title="Instalar aplicativo" hidden><svg class="ic" aria-hidden="true"><use href="#i-baixar"/></svg></button>
  <button id="btn-progresso" class="ib" type="button" aria-label="Progresso e backup" title="Progresso e backup"><svg class="ic" aria-hidden="true"><use href="#i-progresso"/></svg></button>
  <button id="btn-tema" class="ib" type="button" aria-label="Alternar entre tema claro e escuro" title="Alternar tema"><svg class="ic ic-lua" aria-hidden="true"><use href="#i-lua"/></svg><svg class="ic ic-sol" aria-hidden="true"><use href="#i-sol"/></svg></button>
  <button id="btn-config" class="ib ib-config" type="button" aria-label="Configurações de áudio, MIDI e teclado" title="Configurações"><svg class="ic" aria-hidden="true"><use href="#i-config"/></svg><span class="cfg-midi-dot" id="cfg-midi-dot" aria-hidden="true"></span></button>
</header>

<div id="veu" hidden></div>
<nav id="lateral" aria-label="Navegação principal"></nav>
<main id="principal" tabindex="-1"></main>
<nav id="inferior" aria-label="Atalhos"></nav>

<div id="toast" role="status"></div>
<div id="anuncio" class="sr-only" aria-live="polite"></div>
<dialog id="dialogo" aria-label="Janela"></dialog>

<script id="app-data" type="application/json">{{DADOS}}</script>
<script>
(function () {
'use strict';
{{JS}}
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')) {
  navigator.serviceWorker.register('./sw.js', {
    scope: './',
    updateViaCache: 'none'
  }).then(function (reg) {
    if (reg && typeof reg.update === 'function') reg.update().catch(function () {});
  }).catch(function () {});
}
})();
</script>
</body>
</html>
'''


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

