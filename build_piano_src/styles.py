"""CSS Styles for Guia de Partituras e Teclado para Piano.
Adota integralmente os tokens, tipografia, espacamentos, componentes e breakpoints
de engine.css (plataforma-estudos-medicina), adicionando estilos adaptativos ao tema
claro/escuro para partituras SVG, teclado rolavel/arrastavel, treino pratico, MIDI e ferramentas.
"""

CSS_STYLES = r'''
/* ============================================================
   engine.css — visual único da plataforma de estudo
   Mobile primeiro. Tema claro/escuro por [data-theme]. Acento por [data-acento].
   ============================================================ */

:root {
  --bg: #f7f6f2; --surf: #ffffff; --surf2: #f1efe9; --tx: #1b1f27; --mu: #5b6472; --bd: #e3e0d8; --bd2: #edeae3;
  --ok: #1b7a43; --no: #b4322b; --warn: #9a5b00;
  --h-azul: #2457c5; --h-verde: #1f7a4d; --h-violeta: #6a3fc2; --h-vinho: #9b2447; --h-ambar: #a65f00; --h-teal: #0f766e;
  --on-ac: #ffffff; --sombra: 0 1px 2px rgba(20, 24, 32, .06), 0 4px 16px rgba(20, 24, 32, .06);
  --serif: 'Iowan Old Style', 'Palatino Linotype', Palatino, Georgia, 'Times New Roman', serif;
  --sans: system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  --topo-h: 56px; --lat-w: 280px; --raio: 14px;
  --paper: #fffefa; --paper-bd: #e0dccf; --paper-sombra: inset 0 0 0 1px rgba(255,255,255,.7), 0 1px 2px rgba(20,24,32,.05), 0 6px 18px rgba(20,24,32,.05);
  color-scheme: light;
}
[data-theme='dark'] {
  --bg: #0f1218; --surf: #171b23; --surf2: #1e232d; --tx: #e8eaee; --mu: #a2abba; --bd: #2a303b; --bd2: #232933;
  --ok: #5fd08f; --no: #ff8d86; --warn: #f2b24a;
  --h-azul: #7aa2ff; --h-verde: #5fcf98; --h-violeta: #b79aff; --h-vinho: #f08aa8; --h-ambar: #f2b24a; --h-teal: #4fd1c5;
  --on-ac: #0b0e14; --sombra: 0 1px 2px rgba(0, 0, 0, .4), 0 4px 16px rgba(0, 0, 0, .3);
  --paper: #1b2029; --paper-bd: #2f3644; --paper-sombra: inset 0 0 0 1px rgba(255,255,255,.03), 0 4px 16px rgba(0,0,0,.28);
  color-scheme: dark;
}
:root, [data-acento='azul'] { --ac: var(--h-azul); }
[data-acento='verde'] { --ac: var(--h-verde); }
[data-acento='violeta'] { --ac: var(--h-violeta); }
[data-acento='vinho'] { --ac: var(--h-vinho); }
[data-acento='ambar'] { --ac: var(--h-ambar); }
[data-acento='teal'] { --ac: var(--h-teal); }
:root {
  --ac-soft: color-mix(in srgb, var(--ac) 11%, var(--surf));
  --ok-soft: color-mix(in srgb, var(--ok) 11%, var(--surf));
  --no-soft: color-mix(in srgb, var(--no) 10%, var(--surf));
  --warn-soft: color-mix(in srgb, var(--warn) 12%, var(--surf));
}
[data-theme='dark'] { --ac-soft: color-mix(in srgb, var(--ac) 14%, var(--surf)); --ok-soft: color-mix(in srgb, var(--ok) 14%, var(--surf)); --no-soft: color-mix(in srgb, var(--no) 14%, var(--surf)); --warn-soft: color-mix(in srgb, var(--warn) 14%, var(--surf)); }
.cor-0 { --tc: var(--h-azul); } .cor-1 { --tc: var(--h-verde); } .cor-2 { --tc: var(--h-violeta); }
.cor-3 { --tc: var(--h-vinho); } .cor-4 { --tc: var(--h-ambar); } .cor-5 { --tc: var(--h-teal); }

/* ---------- Base ---------- */
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; scroll-padding-top: calc(var(--topo-h) + 12px); }
body { margin: 0; background: var(--bg); color: var(--tx); font: 1rem/1.65 var(--sans); overflow-wrap: break-word; overflow-x: hidden; -webkit-tap-highlight-color: transparent; }
body.sem-rolagem { overflow: hidden; }
h1, h2, h3 { font-family: var(--sans); font-weight: 700; line-height: 1.22; margin: 0; letter-spacing: -.02em; text-wrap: balance; }
h1 { font-size: clamp(1.35rem, 4.2vw, 1.85rem); }
h2 { font-size: clamp(1.1rem, 3.2vw, 1.35rem); }
h3 { font-size: 1.02rem; margin: 1.1rem 0 .45rem; }
p { margin: 0 0 .9rem; }
a { color: var(--ac); }
code { font: .9em var(--mono); background: var(--surf2); padding: .1em .35em; border-radius: 5px; }
strong { font-weight: 650; }
mark { background: color-mix(in srgb, var(--warn) 30%, transparent); color: inherit; border-radius: 3px; padding: 0 1px; }
:focus-visible { outline: 3px solid var(--ac); outline-offset: 2px; border-radius: 6px; }
.sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
[hidden] { display: none !important; }
.ic { width: 1.25em; height: 1.25em; flex: none; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.pular { position: absolute; left: .5rem; top: -4rem; background: var(--ac); color: var(--on-ac); padding: .6rem 1rem; border-radius: 8px; z-index: 100; }
.pular:focus { top: .5rem; }

/* ---------- Botões e campos ---------- */
.btn { display: inline-flex; align-items: center; justify-content: center; gap: .5rem; min-height: 44px; padding: .55rem 1.1rem; border-radius: 12px; border: 1.5px solid var(--ac); background: var(--surf); color: var(--ac); font: 600 .95rem/1.2 var(--sans); text-decoration: none; cursor: pointer; transition: background .15s, transform .05s; }
.btn:hover { background: var(--ac-soft); }
.btn:active { transform: translateY(1px); }
.btn.primario { background: var(--ac); color: var(--on-ac); }
.btn.primario:hover { background: color-mix(in srgb, var(--ac) 88%, #000); }
.btn.fantasma { border-color: var(--bd); color: var(--tx); background: var(--surf); }
.btn.fantasma:hover { background: var(--surf2); border-color: var(--mu); }
.btn.perigo { border-color: var(--no); color: var(--no); }
.btn.perigo:hover { background: var(--no-soft); }
.btn.pequeno { min-height: 44px; padding: .45rem .85rem; font-size: .88rem; border-radius: 10px; }
.btn.grande { min-height: 52px; padding: .75rem 1.4rem; font-size: 1.02rem; }
.btn[aria-pressed='true'].fantasma,
.btn[aria-pressed='true']:not(.primario):not(.perigo) { border-color: var(--ac); color: var(--ac); background: var(--ac-soft); }
.btn:disabled { opacity: .5; cursor: not-allowed; }
.link { background: none; border: 0; padding: .4rem .2rem; color: var(--ac); font: inherit; font-size: .9rem; text-decoration: underline; cursor: pointer; min-height: 44px; }
.campo { width: 100%; min-height: 44px; padding: .55rem .8rem; border: 1.5px solid var(--bd); border-radius: 12px; background: var(--surf); color: var(--tx); font: inherit; font-size: 1rem; }
.campo:focus { border-color: var(--ac); }
textarea.campo { resize: vertical; line-height: 1.5; }
.linha-botoes { display: flex; flex-wrap: wrap; gap: .6rem; margin: 1rem 0; }
.linha-botoes.coluna { flex-direction: column; }
.linha-botoes.coluna .btn { width: 100%; }
.chip { display: inline-block; padding: .15rem .6rem; border-radius: 99px; background: var(--surf2); color: var(--mu); font-size: .78rem; font-weight: 600; line-height: 1.5; border: 1px solid var(--bd); }
.chip-origem { background: var(--ac-soft); color: var(--ac); border-color: transparent; }
.chip-inedita { background: var(--warn-soft); color: var(--warn); border-color: transparent; }
.chip-erro { background: var(--no-soft); color: var(--no); border-color: transparent; flex: none; }
.chip-ok { background: var(--ok-soft); color: var(--ok); border-color: transparent; }
.erro-form { color: var(--no); font-weight: 600; margin: .5rem 0; }
.nota { color: var(--mu); font-size: .92rem; }

/* ---------- Estrutura ---------- */
.topo { position: sticky; top: 0; z-index: 30; display: flex; flex-wrap: wrap; align-items: center; gap: .25rem; min-height: var(--topo-h); padding: 0 .5rem; background: var(--surf); border-bottom: 1px solid var(--bd); }
.ib { display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; border: 0; border-radius: 12px; background: none; color: var(--tx); cursor: pointer; flex: none; }
.ib:hover { background: var(--surf2); }
.ib .ic { width: 1.4rem; height: 1.4rem; }
.marca { flex: 1; min-width: 0; min-height: 44px; display: flex; flex-direction: column; justify-content: center; line-height: 1.2; padding: 0 .25rem; }
.marca b { display: block; font: 700 .98rem/1.2 var(--sans); letter-spacing: -.015em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.marca span { display: block; font-size: .76rem; color: var(--mu); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.marca span:empty { display: none; }
.ic-sol { display: none; } [data-theme='dark'] .ic-sol { display: block; } [data-theme='dark'] .ic-lua { display: none; }
.busca { position: relative; display: none; flex: 1 1 100%; order: 9; padding: 0 .25rem .5rem; }
.com-busca .busca { display: block; }
.busca input { padding-left: 2.5rem; }
.busca > .ic { position: absolute; left: 1rem; top: 12px; color: var(--mu); pointer-events: none; width: 1.15rem; height: 1.15rem; }
#busca-res { position: absolute; left: .25rem; right: .25rem; top: calc(100% - .4rem); max-height: min(68vh, 520px); overflow: auto; background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); box-shadow: var(--sombra); padding: .4rem; z-index: 40; }
.busca-grupo { margin: .5rem .6rem .15rem; font-size: .72rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--mu); }
.busca-item { display: block; padding: .55rem .6rem; border-radius: 10px; color: var(--tx); text-decoration: none; min-height: 44px; }
.busca-item:hover, .busca-item:focus-visible { background: var(--ac-soft); }
.busca-t { display: block; font-weight: 600; font-size: .95rem; line-height: 1.35; }
.busca-s { display: block; font-size: .85rem; color: var(--mu); line-height: 1.4; margin-top: .1rem; }
.busca-vazio { margin: .6rem; color: var(--mu); }

#lateral { position: fixed; z-index: 50; top: 0; bottom: 0; left: 0; width: min(86vw, 320px); padding: 1rem .75rem 2rem; overflow-y: auto; background: var(--surf); border-right: 1px solid var(--bd); transform: translateX(-104%); visibility: hidden; transition: transform .22s ease, visibility 0s .22s; }
#lateral.aberta { transform: none; visibility: visible; transition-delay: 0s; box-shadow: var(--sombra); }
#veu { position: fixed; inset: 0; z-index: 45; background: rgba(8, 10, 14, .5); }
.nav-grupo { margin-bottom: 1.1rem; }
.nav-titulo { margin: 0 .6rem .3rem; font-size: .72rem; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: var(--mu); }
.nav-item, .nav-top { display: flex; align-items: center; gap: .7rem; min-height: 44px; padding: .45rem .65rem; border-radius: 12px; color: var(--tx); text-decoration: none; font-size: .96rem; line-height: 1.3; }
.nav-item:hover, .nav-top:hover { background: var(--surf2); }
.nav-item.ativo, .nav-top.ativo { background: var(--ac-soft); color: var(--ac); font-weight: 650; }
.nav-rot { flex: 1; min-width: 0; }
.nav-num { flex: none; width: 1.7rem; height: 1.7rem; border-radius: 8px; display: grid; place-items: center; font-size: .8rem; font-weight: 700; background: color-mix(in srgb, var(--tc) 16%, var(--surf)); color: var(--tc); }
.nav-pct { font-size: .76rem; color: var(--mu); font-variant-numeric: tabular-nums; }
.nav-badge { min-width: 1.35rem; padding: 0 .4rem; border-radius: 99px; background: var(--ac); color: var(--on-ac); font-size: .72rem; font-weight: 700; line-height: 1.35rem; text-align: center; }
#inferior { position: fixed; z-index: 30; left: 0; right: 0; bottom: 0; display: flex; background: var(--surf); border-top: 1px solid var(--bd); padding-bottom: env(safe-area-inset-bottom); }
.inf-item { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; min-height: 58px; padding: .35rem .15rem; color: var(--mu); text-decoration: none; font-size: .72rem; font-weight: 600; }
.inf-item.ativo { color: var(--ac); }
.inf-ic { position: relative; display: inline-flex; }
.inf-ic .ic { width: 1.45rem; height: 1.45rem; }
.inf-ic .nav-badge { position: absolute; top: -6px; left: 55%; min-width: 1.1rem; font-size: .64rem; line-height: 1.1rem; padding: 0 .3rem; }
#principal { display: block; padding: 1rem .9rem calc(88px + env(safe-area-inset-bottom)); outline: none; min-height: calc(100vh - var(--topo-h)); max-width: 100%; overflow-x: clip; }
.pagina { max-width: 880px; margin: 0 auto; min-width: 0; }
.pagina > * + h2, .pagina > * + .titulo-secao { margin-top: 2rem; }
#toast { position: fixed; z-index: 90; left: 50%; bottom: calc(76px + env(safe-area-inset-bottom)); transform: translate(-50%, 12px); max-width: min(92vw, 420px); padding: .7rem 1.1rem; border-radius: 12px; background: var(--tx); color: var(--bg); font-size: .92rem; box-shadow: var(--sombra); opacity: 0; pointer-events: none; transition: opacity .2s, transform .2s; }
#toast.visivel { opacity: 1; transform: translate(-50%, 0); }
dialog { border: 0; padding: 0; border-radius: 18px; background: var(--surf); color: var(--tx); width: min(92vw, 460px); max-height: 88vh; box-shadow: 0 20px 60px rgba(0, 0, 0, .35); }
dialog::backdrop { background: rgba(8, 10, 14, .55); }
.dlg { padding: 1.25rem 1.25rem 1rem; }
.dlg h2 { font-size: 1.3rem; margin-bottom: .75rem; }

@media (min-width: 720px) {
  #principal { padding: 1.5rem 1.5rem calc(88px + env(safe-area-inset-bottom)); }
  .busca { display: block; order: 0; flex: 0 1 380px; padding: 0; margin-left: auto; }
  #btn-busca { display: none; }
  #busca-res { left: 0; right: 0; top: calc(100% + 6px); }
  .marca { flex: 0 1 auto; max-width: 40%; }
  .topo { flex-wrap: nowrap; padding: 0 .75rem; gap: .5rem; }
  .busca > .ic { top: 12px; }
}
@media (min-width: 1024px) {
  #btn-menu, #inferior, #veu { display: none !important; }
  #lateral { top: var(--topo-h); width: var(--lat-w); transform: none; visibility: visible; z-index: 20; box-shadow: none; }
  #principal { margin-left: var(--lat-w); padding: 2rem 2.5rem 3rem; }
  #toast { bottom: 1.5rem; }
  .marca { max-width: 46%; }
}

/* ---------- Início ---------- */
.hero { padding: 1.4rem 1.25rem; border-radius: 20px; background: linear-gradient(140deg, var(--ac-soft), var(--surf) 70%); border: 1px solid var(--bd); margin-bottom: 1rem; }
.hero h1 { margin-bottom: .4rem; }
.sobre { margin: 0 0 .35rem; font-size: .78rem; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: var(--ac); }
.resumo { color: var(--mu); font-size: 1.02rem; margin-bottom: .6rem; }
.contagem-prova { display: inline-block; padding: .3rem .8rem; border-radius: 99px; background: var(--surf); border: 1px solid var(--bd); font-size: .88rem; font-weight: 600; margin: .3rem 0 0; }
.hero .linha-botoes { margin-bottom: 0; }
.estatisticas { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .75rem; margin: 1rem 0; }
.estat { display: flex; flex-direction: column; gap: .1rem; padding: .9rem 1rem; border-radius: var(--raio); background: var(--surf); border: 1px solid var(--bd); text-decoration: none; color: var(--tx); min-height: 44px; }
.estat:hover { border-color: var(--ac); }
.estat-r { font-size: .8rem; color: var(--mu); font-weight: 600; }
.estat-n { font: 700 1.9rem/1.15 var(--serif); font-variant-numeric: tabular-nums; }
.estat-s { font-size: .8rem; color: var(--mu); }
.sugestao { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .5rem 1rem; padding: .75rem 1rem; border-radius: var(--raio); background: var(--warn-soft); border: 1px solid color-mix(in srgb, var(--warn) 30%, var(--bd)); }
.sugestao p { margin: 0; }
.titulo-secao { font-size: 1.25rem; margin: 1.8rem 0 .8rem; }
.grade-topicos { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 290px), 1fr)); gap: .75rem; }
.topico-cartao { display: flex; gap: .85rem; padding: 1rem; border-radius: var(--raio); background: var(--surf); border: 1px solid var(--bd); color: var(--tx); text-decoration: none; border-top: 3px solid var(--tc); }
.topico-cartao:hover { box-shadow: var(--sombra); border-color: var(--tc); }
.tc-num { flex: none; width: 2.3rem; height: 2.3rem; border-radius: 10px; display: grid; place-items: center; font: 700 1rem var(--serif); background: color-mix(in srgb, var(--tc) 15%, var(--surf)); color: var(--tc); }
.tc-corpo { display: flex; flex-direction: column; gap: .25rem; min-width: 0; flex: 1; }
.tc-tit { font: 650 1.05rem/1.3 var(--serif); }
.tc-res { font-size: .88rem; color: var(--mu); line-height: 1.45; }
.tc-info { font-size: .78rem; color: var(--mu); }
.tc-prog { display: flex; align-items: center; gap: .6rem; margin-top: .3rem; }
.tc-pct { font-size: .78rem; font-weight: 700; color: var(--tc); font-variant-numeric: tabular-nums; min-width: 2.4rem; text-align: right; }
.nota-rodape { margin-top: 2rem; font-size: .85rem; color: var(--mu); }
.medidor { display: flex; align-items: center; gap: .75rem; font-size: .88rem; color: var(--mu); margin-bottom: .75rem; flex-wrap: nowrap; }
.medidor > span:first-child { white-space: nowrap; font-weight: 600; }
.medidor-barra { flex: 1; display: block; height: 8px; border-radius: 99px; background: var(--bd); overflow: hidden; min-width: 40px; }
.medidor-barra i { display: block; height: 100%; border-radius: 99px; background: var(--tc, var(--ac)); transition: width .3s; }
.cronometro { font-variant-numeric: tabular-nums; font-weight: 700; color: var(--tx); }

.grade-ferramentas { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 260px), 1fr)); gap: .75rem; }
.ferramenta-cartao { display: flex; align-items: flex-start; gap: .75rem; padding: .95rem 1rem; border-radius: var(--raio); background: var(--surf); border: 1px solid var(--bd); color: var(--tx); text-decoration: none; min-height: 44px; }
.ferramenta-cartao:hover { border-color: var(--ac); box-shadow: var(--sombra); }
.fc-ic { flex: none; width: 2.2rem; height: 2.2rem; border-radius: 10px; display: grid; place-items: center; background: var(--ac-soft); color: var(--ac); }

/* ---------- Página de tópico ---------- */
.cabeca { display: flex; gap: .9rem; align-items: flex-start; margin-bottom: 1rem; }
.cabeca-num { flex: none; width: 3rem; height: 3rem; border-radius: 14px; display: grid; place-items: center; font: 700 1.4rem var(--serif); background: color-mix(in srgb, var(--tc) 15%, var(--surf)); color: var(--tc); }
.cabeca .resumo { margin: .4rem 0 0; }
.cabeca-simples { margin-bottom: 1rem; }
.cabeca-simples .resumo { margin-top: .4rem; }
.cabeca-simples.compacta { margin-bottom: .5rem; }
.abas { display: flex; gap: .25rem; margin: 0 -.9rem 1.25rem; padding: 0 .9rem; overflow-x: auto; border-bottom: 1px solid var(--bd); position: sticky; top: var(--topo-h); z-index: 10; background: var(--bg); scrollbar-width: none; }
.abas::-webkit-scrollbar { display: none; }
.abas a { flex: 1 0 auto; justify-content: center; display: inline-flex; align-items: center; gap: .4rem; min-height: 48px; padding: 0 .75rem; color: var(--mu); text-decoration: none; font-weight: 600; border-bottom: 3px solid transparent; margin-bottom: -1px; white-space: nowrap; }
.abas a[aria-current='page'] { color: var(--tc, var(--ac)); border-bottom-color: var(--tc, var(--ac)); }
.aba-n { font-size: .72rem; padding: .05rem .45rem; border-radius: 99px; background: var(--surf2); color: var(--mu); }
.abas a[aria-current='page'] .aba-n { background: color-mix(in srgb, var(--tc, var(--ac)) 16%, var(--surf)); color: var(--tc, var(--ac)); }
@media (min-width: 720px) { .abas { margin: 0 0 1.25rem; padding: 0; } }
.enfases { padding: 1rem 1.1rem; border-radius: var(--raio); background: var(--warn-soft); border: 1px solid color-mix(in srgb, var(--warn) 28%, var(--bd)); margin-bottom: 1.25rem; }
.enfases h2 { font-size: 1.1rem; margin-bottom: .5rem; }
.enfases .lista { margin: 0; }
.indice { display: flex; flex-wrap: wrap; gap: .45rem; margin-bottom: 1.5rem; }
.indice a { padding: .35rem .8rem; border-radius: 99px; background: var(--surf); border: 1px solid var(--bd); color: var(--tx); text-decoration: none; font-size: .86rem; font-weight: 600; min-height: 44px; display: inline-flex; align-items: center; }
.indice a:hover { border-color: var(--tc, var(--ac)); color: var(--tc, var(--ac)); }
.secao { margin-bottom: 2.25rem; padding-top: .25rem; }
.secao > h2 { margin-bottom: .8rem; padding-bottom: .4rem; border-bottom: 2px solid color-mix(in srgb, var(--tc, var(--ac)) 35%, var(--bd)); }
.secao-rodape { margin-top: 1rem; display: flex; align-items: center; flex-wrap: wrap; gap: .75rem; }
.estudei { gap: .4rem; }
.lista { margin: 0 0 1rem; padding-left: 1.3rem; }
.lista li { margin-bottom: .4rem; padding-left: .15rem; }
.lista li::marker { color: var(--tc, var(--ac)); }
.rodape-topico { margin-top: 2.5rem; padding-top: 1.25rem; border-top: 1px solid var(--bd); }
.destaque { margin: 1.1rem 0; padding: .85rem 1rem; border-radius: 12px; border-left: 4px solid var(--ac); background: var(--ac-soft); }
.destaque > :last-child { margin-bottom: 0; }
.destaque-rot { margin: 0 0 .25rem; font-size: .74rem; font-weight: 800; letter-spacing: .07em; text-transform: uppercase; color: var(--ac); }
.d-atencao { border-left-color: var(--warn); background: var(--warn-soft); } .d-atencao .destaque-rot { color: var(--warn); }
.d-pegadinha { border-left-color: var(--no); background: var(--no-soft); } .d-pegadinha .destaque-rot { color: var(--no); }
.d-macete { border-left-color: var(--ok); background: var(--ok-soft); } .d-macete .destaque-rot { color: var(--ok); }
.tabela-fig { margin: 1.25rem 0; }
.tab-tit { font-weight: 700; font-size: .95rem; margin-bottom: .5rem; }
.tabela-wrap { overflow-x: auto; border: 1px solid var(--bd); border-radius: 12px; background: var(--surf); }
.tab { width: 100%; border-collapse: collapse; font-size: .94rem; line-height: 1.5; }
.tab th, .tab td { padding: .65rem .8rem; text-align: left; vertical-align: top; overflow-wrap: normal; word-break: normal; hyphens: none; border-bottom: 1px solid var(--bd2); }
.tab th { background: var(--surf2); font-weight: 700; font-size: .84rem; position: sticky; top: 0; }
.tab tr:last-child td { border-bottom: 0; }
.tab td:first-child { font-weight: 600; }
@media (max-width: 640px) {
  .tabela-wrap:has(.empilhar) { border: 0; background: none; overflow: visible; }
  .tab.empilhar, .tab.empilhar tbody, .tab.empilhar tr, .tab.empilhar td { display: block; width: 100%; }
  .tab.empilhar thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); }
  .tab.empilhar tr { margin-bottom: .75rem; padding: .35rem .95rem; border: 1px solid var(--bd); border-radius: 12px; background: var(--surf); }
  .tab.empilhar td { padding: .55rem 0; border-bottom: 1px solid var(--bd2); }
  .tab.empilhar td:last-child { border-bottom: 0; }
  .tab.empilhar td::before { content: attr(data-l); display: block; margin-bottom: .1rem; font-size: .7rem; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: var(--mu); }
  .tab.empilhar td:first-child { font-size: 1.02rem; color: var(--tc, var(--ac)); }
  .tab.empilhar td:first-child::before { display: none; }
}
.figura { margin: 1.25rem 0; }
.svg-caixa { padding: .75rem; border: 1px solid var(--bd); border-radius: 12px; background: var(--surf); overflow-x: auto; }
.svg-caixa svg { max-width: 100%; height: auto; display: block; margin: 0 auto; color: var(--tx); }
.figura figcaption { margin-top: .5rem; font-size: .88rem; color: var(--mu); }
.tl { list-style: none; margin: 1.25rem 0; padding: 0 0 0 1.1rem; border-left: 3px solid color-mix(in srgb, var(--tc, var(--ac)) 40%, var(--bd)); }
.tl li { position: relative; padding: 0 0 1.1rem .9rem; }
.tl li::before { content: ''; position: absolute; left: -1.62rem; top: .5rem; width: .8rem; height: .8rem; border-radius: 50%; background: var(--tc, var(--ac)); border: 3px solid var(--bg); }
.tl-q { display: block; font: 700 .95rem var(--serif); color: var(--tc, var(--ac)); }
.tl-x { display: block; }
.pegadinha { padding: .85rem 1rem; margin-bottom: .75rem; border-radius: 12px; background: var(--surf); border: 1px solid var(--bd); }
.pegadinha p:last-child { margin-bottom: 0; }
.rot-erro { color: var(--no); } .rot-ok { color: var(--ok); }
.glossario { margin: 1rem 0 0; }
.gl-item { padding: .8rem 0; border-bottom: 1px solid var(--bd2); }
.gl-item dt { font-weight: 700; font-family: var(--serif); font-size: 1.05rem; color: var(--ac); }
.gl-item dd { margin: .2rem 0 0; }
.vazio { color: var(--mu); text-align: center; padding: 1.5rem 0; }
.vazio-caixa { text-align: center; padding: 2rem 1rem; border: 1.5px dashed var(--bd); border-radius: var(--raio); background: var(--surf); }
.vazio-caixa p { color: var(--mu); }

/* ---------- Flashcards ---------- */
.barra-filtros { display: flex; flex-wrap: wrap; gap: .6rem; margin-bottom: 1rem; align-items: center; }
.barra-filtros .campo { flex: 1 1 160px; width: auto; min-width: 0; }
.seg { display: inline-flex; flex: 1 1 auto; padding: 3px; border-radius: 12px; background: var(--surf2); border: 1px solid var(--bd); max-width: 100%; overflow-x: auto; }
.seg-b { flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: .4rem; min-height: 44px; padding: 0 .75rem; border-radius: 9px; color: var(--mu); text-decoration: none; font-weight: 600; font-size: .9rem; white-space: nowrap; }
.seg-b[aria-current='true'] { background: var(--surf); color: var(--ac); box-shadow: var(--sombra); }
.seg-n { font-size: .72rem; padding: 0 .4rem; border-radius: 99px; background: var(--bd); color: var(--mu); }
.carta { display: flex; flex-direction: column; gap: .7rem; width: 100%; min-height: min(52vh, 360px); padding: 1.25rem; text-align: left; font: inherit; color: var(--tx); background: var(--surf); border: 1px solid var(--bd); border-top: 5px solid var(--tc, var(--ac)); border-radius: 18px; box-shadow: var(--sombra); cursor: pointer; }
.carta-meta { display: flex; flex-wrap: wrap; align-items: center; gap: .45rem; }
.carta-topico { font-size: .74rem; font-weight: 700; color: var(--mu); letter-spacing: .04em; text-transform: uppercase; }
.carta-cat { font-size: .72rem; font-weight: 700; padding: .12rem .55rem; border-radius: 99px; background: var(--ac-soft); color: var(--ac); }
.carta-rot { font-size: .72rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: var(--ac); }
.carta-rot.resp { color: var(--ok); }
.carta-frente { font: 600 clamp(1.15rem, 4.2vw, 1.45rem)/1.45 var(--serif); }
.fc-staff-wrap { width: 100%; max-width: 420px; margin: .25rem auto; padding: .55rem .6rem; border-radius: 14px; background: var(--paper); border: 1px solid var(--paper-bd); box-shadow: var(--paper-sombra); }
.fc-staff-wrap svg { width: 100%; height: auto; display: block; color: var(--tx); }
.carta-verso { display: flex; flex-direction: column; gap: .5rem; margin-top: .3rem; padding-top: .9rem; border-top: 1.5px dashed var(--bd); }
.carta-txt { font-size: 1.05rem; line-height: 1.6; white-space: pre-line; }
.carta-dica { padding: .6rem .8rem; border-radius: 10px; background: var(--ok-soft); font-size: .92rem; }
.carta-aviso { margin-top: auto; align-self: center; font-size: .84rem; color: var(--mu); padding-top: 1rem; }
.acoes-cartas { display: flex; gap: .6rem; margin: 1rem 0 .5rem; }
.acoes-cartas > .btn { flex: 1; }
.acoes-cartas.avaliar { display: grid; grid-template-columns: repeat(4, 1fr); }
.acoes-cartas.avaliar .btn { flex-direction: column; gap: .15rem; padding: .55rem .25rem; }
.av-t { font-weight: 700; } .av-d { font-size: .72rem; font-weight: 500; opacity: .8; }
.dica-teclado { display: none; text-align: center; font-size: .8rem; color: var(--mu); }
@media (hover: hover) and (min-width: 1024px) { .dica-teclado { display: block; } }
.fim { text-align: center; padding: 1.5rem 1rem; border-radius: 18px; background: var(--surf); border: 1px solid var(--bd); }
.fim-num { font: 700 3.2rem/1.1 var(--serif); margin: 0; color: var(--ac); }
.fim-num span { font-size: 1.6rem; color: var(--mu); }
.fim .linha-botoes { justify-content: center; }
.placar { display: grid; grid-template-columns: repeat(4, 1fr); gap: .5rem; margin: 1rem 0; }
.placar div { padding: .6rem .2rem; border-radius: 10px; background: var(--surf2); display: flex; flex-direction: column; }
.placar strong { font: 700 1.4rem var(--serif); } .placar span { font-size: .78rem; color: var(--mu); }
@media (min-width: 720px) {
  .carta { padding: 2rem 2.2rem; }
  .acoes-cartas { max-width: 560px; margin-left: auto; margin-right: auto; }
}
@media (max-width: 380px) { .av-d { display: none; } .placar { grid-template-columns: repeat(2, 1fr); } }

/* ---------- Marcadores de estudo e painéis de progresso ---------- */
.bloco-m { margin: 1rem 0; padding-left: .8rem; border-left: 3px solid var(--bd); }
.bloco-m.estudado { border-left-color: var(--ok); }
.bloco-m > :first-child { margin-top: 0; }
.bloco-m > :nth-last-child(2) { margin-bottom: 0; }
.bloco-m-rodape { display: flex; justify-content: flex-end; margin-top: .35rem; }
.sec-cont { font-size: .85rem; color: var(--mu); }
.painel-prog { margin: 1rem 0 1.25rem; padding: .9rem 1rem 1rem; border: 1px solid var(--bd); border-radius: var(--raio); background: var(--surf); }
.painel-prog .recursos-tit { margin-bottom: .2rem; }
.pp-linha { display: grid; grid-template-columns: minmax(120px, 160px) 1fr; gap: .15rem .85rem; align-items: center; padding: .6rem 0; color: var(--tx); text-decoration: none; min-height: 44px; }
a.pp-linha:hover .pp-rot { color: var(--ac); }
.pp-linha + .pp-linha { border-top: 1px solid var(--bd2); }
.pp-rot { font-weight: 700; font-size: .92rem; }
.pp-barra { display: flex; align-items: center; gap: .6rem; }
.pp-pct { min-width: 3.2ch; text-align: right; font-weight: 800; font-variant-numeric: tabular-nums; }
.pp-txt { grid-column: 2; font-size: .85rem; color: var(--mu); }
.pp-chips { grid-column: 2; display: flex; flex-wrap: wrap; gap: .4rem; }
.pp-chip { padding: .15rem .65rem; border-radius: 999px; font-size: .8rem; font-weight: 700; background: var(--surf2); color: var(--mu); }
.pp-chip.ok { background: var(--ok-soft); color: var(--ok); }
.pp-chip.no { background: var(--no-soft); color: var(--no); }
@media (max-width: 640px) { .pp-linha { grid-template-columns: 1fr; } .pp-txt, .pp-chips { grid-column: 1; } }

/* ---------- Caderno de Erros ---------- */
.erros-grupo { margin-top: 1.5rem; }
.erros-grupo h2 { font-size: 1.15rem; margin-bottom: .65rem; color: var(--tc, var(--ac)); }
.erro-treino-lista { display: flex; flex-direction: column; gap: .6rem; }
.erro-treino-card { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .65rem; padding: .85rem 1rem; border-radius: var(--raio); background: var(--surf); border: 1px solid var(--bd); }
.erro-treino-info { display: flex; flex-direction: column; gap: .2rem; min-width: 0; }
.erro-treino-titulo { font: 700 1.05rem/1.3 var(--serif); color: var(--tx); }
.erro-treino-stats { display: flex; flex-wrap: wrap; gap: .4rem; font-size: .84rem; color: var(--mu); }
.erro-card-lista { display: flex; flex-direction: column; gap: .55rem; }
.erro-card-item { padding: .8rem 1rem; border-radius: 12px; background: var(--surf); border: 1px solid var(--bd); }
.erro-card-item strong { display: block; margin-bottom: .25rem; }
.backup-bar { display: flex; flex-wrap: wrap; gap: .55rem; padding: .85rem 1rem; border-radius: var(--raio); background: var(--surf2); border: 1px solid var(--bd); margin: .75rem 0 1.25rem; align-items: center; }
.backup-bar-tit { font-size: .84rem; font-weight: 700; color: var(--mu); margin-right: auto; }
.recursos { margin: 1.25rem 0; padding: .9rem 1rem 1rem; border: 1px solid var(--bd); border-radius: var(--raio); background: var(--surf); }
.recursos-tit { margin: 0 0 .6rem; font-size: .76rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; color: var(--mu); }
.marcador { display: flex; align-items: center; gap: .65rem; min-height: 44px; padding: .35rem 0; cursor: pointer; font-size: .94rem; }
.marcador input[type='checkbox'] { width: 1.25rem; height: 1.25rem; accent-color: var(--ac); flex: none; }

@media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition: none !important; animation: none !important; scroll-behavior: auto !important; } }

/* ==========================================================================
   MÓDULOS MUSICAIS, PARTITURAS SVG, TECLADO E TREINO PRÁTICO (TEMA ADAPTATIVO)
   ========================================================================== */
.tool-shell, .treino-wrap { display: flex; flex-direction: column; gap: 1rem; min-width: 0; }
.card { background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); padding: 1rem 1.1rem; box-shadow: var(--sombra); min-width: 0; }

/* Barra única e compacta de áudio + MIDI dentro das ferramentas e treino (nunca em .topo) */
.device-strip {
  display: flex; flex-wrap: wrap; align-items: center; gap: .4rem 1.1rem;
  padding: .45rem .8rem; border-radius: var(--raio); background: var(--surf); border: 1px solid var(--bd); box-shadow: var(--sombra);
}
.device-strip .tool-audio-bar, .device-strip .midi-bar { padding: 0; border: 0; background: transparent; box-shadow: none; border-radius: 0; }
.device-strip .midi-bar { flex: 1 1 360px; min-width: 0; justify-content: flex-start; gap: .5rem .9rem; }
.device-strip .midi-controls { flex-wrap: nowrap; margin-left: auto; }
.device-strip .tool-audio-bar { flex: 0 0 auto; gap: .6rem; }
.device-strip .tool-audio-bar + .midi-bar { border-left: 1px solid var(--bd); padding-left: 1.1rem; }
.device-label { font-size: .82rem; font-weight: 700; color: var(--mu); white-space: nowrap; }
.midi-more { position: relative; }
.midi-more > summary { cursor: pointer; font-size: .82rem; font-weight: 700; color: var(--mu); list-style: none; padding: .35rem .65rem; border-radius: 10px; border: 1.5px solid var(--bd); display: inline-flex; align-items: center; min-height: 44px; background: var(--surf); }
.midi-more > summary::-webkit-details-marker { display: none; }
.midi-more > summary::after { content: '▾'; margin-left: .35rem; }
.midi-more[open] > summary { border-color: var(--ac); color: var(--ac); }
.midi-more[open] > summary::after { content: '▴'; }
.midi-more-body {
  position: absolute; right: 0; top: calc(100% + 6px); z-index: 30; min-width: 260px;
  display: flex; flex-direction: column; align-items: stretch; gap: .6rem; padding: .8rem;
  background: var(--surf); border: 1px solid var(--bd); border-radius: 12px; box-shadow: 0 8px 28px rgba(20,24,32,.18);
}
.tool-audio-bar, .midi-bar {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .6rem;
  padding: .65rem .9rem; border-radius: var(--raio); background: var(--surf); border: 1px solid var(--bd);
}
.tool-audio-controls, .midi-controls { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; }
.volume-control { display: inline-flex; align-items: center; gap: .5rem; padding: .15rem .7rem; border-radius: 99px; background: var(--surf2); border: 1px solid var(--bd); min-height: 40px; }
.volume-control input[type="range"] { width: 88px; min-height: 32px; accent-color: var(--ac); cursor: pointer; }
@media (max-width: 640px) {
  .device-strip { gap: .35rem .6rem; padding: .4rem .6rem; }
  .device-strip .tool-audio-bar { width: 100%; justify-content: space-between; }
  .device-strip .tool-audio-bar + .midi-bar { border-left: 0; padding-left: 0; border-top: 1px solid var(--bd2); padding-top: .4rem; width: 100%; justify-content: space-between; }
  .device-strip .tool-audio-controls { flex-wrap: nowrap; }
  .device-strip .midi-controls { flex-wrap: wrap; justify-content: flex-end; }
  .volume-control input[type="range"] { width: 76px; }
  .midi-more-body { min-width: 240px; }
}
.midi-status { display: inline-flex; align-items: center; gap: .45rem; font-size: .88rem; font-weight: 600; color: var(--tx); }
.midi-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--mu); flex: none; }
.midi-dot.connected { background: var(--ok); }
.midi-dot.unavailable { background: var(--warn); }

/* Reflection Dual Banner */
.reflection-banner {
  display: grid; grid-template-columns: 1fr auto 1fr; gap: .75rem; align-items: center;
  background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); padding: .9rem 1rem; box-shadow: var(--sombra);
}
.banner-col { display: flex; flex-direction: column; gap: .15rem; min-width: 0; }
.banner-label { font-size: .72rem; text-transform: uppercase; font-weight: 800; letter-spacing: .05em; display: flex; align-items: center; gap: .35rem; color: var(--mu); }
.banner-written { border-left: 4px solid var(--ac); padding-left: .7rem; }
.banner-written .banner-label { color: var(--ac); }
.banner-sounding { text-align: right; border-right: 4px solid var(--warn); padding-right: .7rem; }
.banner-sounding .banner-label { color: var(--warn); justify-content: flex-end; }
.banner-note-title { font-family: var(--serif); font-size: 1.3rem; font-weight: 700; line-height: 1.2; color: var(--tx); }
.banner-sounding .banner-note-title { color: var(--warn); }
.banner-sub { font-size: .8rem; color: var(--mu); }
.banner-bridge { display: flex; flex-direction: column; align-items: center; gap: .25rem; padding: 0 .4rem; }
.trans-badge-active { font-size: .74rem; font-weight: 800; padding: .25rem .65rem; border-radius: 99px; white-space: nowrap; }
.trans-badge-loco { background: var(--ok-soft); color: var(--ok); border: 1px solid color-mix(in srgb, var(--ok) 30%, var(--bd)); }
.trans-badge-shift { background: var(--warn-soft); color: var(--warn); border: 1px solid color-mix(in srgb, var(--warn) 35%, var(--bd)); }
.banner-arrow { font-size: .88rem; color: var(--mu); font-weight: 600; text-align: center; }
@media (max-width: 640px) {
  .reflection-banner { grid-template-columns: 1fr; text-align: left; }
  .banner-sounding { text-align: left; border-right: 0; border-left: 4px solid var(--warn); padding-right: 0; padding-left: .7rem; }
  .banner-sounding .banner-label { justify-content: flex-start; }
  .banner-bridge { flex-direction: row; justify-content: flex-start; padding: .2rem 0; }
}

/* Grand Staff & Staff SVGs */
.staff-card, .compasso-explorer-card {
  background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); padding: .95rem 1rem;
  display: flex; flex-direction: column; gap: .75rem; box-shadow: var(--sombra); min-width: 0;
}
.staff-card-header, .compasso-header { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; }
.staff-title-group { display: flex; align-items: center; flex-wrap: wrap; gap: .5rem; }
.staff-title-group h2, .compasso-header h3 { font-size: 1.05rem; margin: 0; color: var(--tx); }
.middle-c-pill { background: var(--warn-soft); border: 1px solid color-mix(in srgb, var(--warn) 35%, var(--bd)); color: var(--warn); font-size: .76rem; font-weight: 700; padding: .2rem .6rem; border-radius: 99px; }
.staff-tools, .staff-steppers, .trans-buttons-group, .compasso-btn-group { display: flex; align-items: center; flex-wrap: wrap; gap: .45rem; }

.btn-accidental, .fast-note-pill, .btn-step, .trans-btn, .btn-comp,
.btn-root-pill, .btn-type-pill, .btn-inversion, .btn-octave-preset,
.btn-chord-audio, .key-type-btn, .btn-test-octave, .btn-dock, .oct-jump-btn,
.btn-acc-opt, .armadura-choice-btn, .quiz-mode-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: .35rem;
  min-height: 44px; padding: .45rem .8rem; border-radius: 10px;
  border: 1.5px solid var(--bd); background: var(--surf); color: var(--tx);
  font: 600 .86rem/1.2 var(--sans); cursor: pointer; transition: background .15s, border-color .15s;
  white-space: nowrap; user-select: none;
}
.btn-accidental:hover, .fast-note-pill:hover, .btn-step:hover, .trans-btn:hover,
.btn-comp:hover, .btn-root-pill:hover, .btn-type-pill:hover, .btn-inversion:hover,
.btn-octave-preset:hover, .btn-chord-audio:hover, .key-type-btn:hover, .btn-test-octave:hover,
.btn-dock:hover, .oct-jump-btn:hover, .btn-acc-opt:hover, .armadura-choice-btn:hover, .quiz-mode-btn:hover {
  background: var(--surf2); border-color: var(--mu);
}
.btn-accidental.active, .fast-note-pill.active, .trans-btn.active,
.btn-root-pill.active, .btn-type-pill.active, .btn-inversion.active,
.btn-octave-preset.active, .key-type-btn.active, .btn-dock.active,
.btn-acc-opt.active, .btn-acc-opt[aria-pressed='true'], .quiz-mode-btn.active,
.btn-play-chord-main, .btn-play-comp {
  background: var(--ac); color: var(--on-ac); border-color: var(--ac);
}
.btn-step.btn-play-note { background: var(--ok-soft); border-color: color-mix(in srgb, var(--ok) 40%, var(--bd)); color: var(--ok); }
.fast-note-pill.is-middle-c, .btn-dock.btn-center-c4, .oct-jump-btn.is-c4 {
  background: var(--warn-soft); border-color: color-mix(in srgb, var(--warn) 45%, var(--bd)); color: var(--warn); font-weight: 700;
}
.fast-note-pill.is-middle-c.active, .fast-note-pill.active.is-middle-c {
  background: var(--warn) !important; color: #ffffff !important; border-color: var(--warn) !important;
}
[data-theme='dark'] .fast-note-pill.is-middle-c.active, [data-theme='dark'] .fast-note-pill.active.is-middle-c {
  color: #0b0e14 !important;
}

.diatonic-fast-bar { display: flex; align-items: center; gap: .35rem; overflow-x: auto; padding: .25rem 0; scrollbar-width: thin; }
.svg-staff-container, .compasso-svg-wrapper, .key-sig-staff-wrapper {
  width: 100%; background: var(--paper); border: 1px solid var(--paper-bd); border-radius: 14px; overflow-x: auto; padding: .5rem .6rem;
  box-shadow: var(--paper-sombra);
}
.svg-staff-container svg, .compasso-svg-wrapper svg, .key-sig-staff-wrapper svg {
  width: 100%; height: auto; display: block; user-select: none; color: var(--tx);
}
.staff-footer-controls, .compasso-controls { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; }
.staff-tip, .compasso-step-status { font-size: .84rem; color: var(--mu); }
.trans-selector-bar { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; background: var(--surf2); border: 1px solid var(--bd); border-radius: 12px; padding: .7rem .9rem; }
.trans-selector-label { font-size: .86rem; font-weight: 700; color: var(--tx); }
.repertoire-select, .dock-select {
  min-height: 44px; padding: .45rem .75rem; border: 1.5px solid var(--bd); border-radius: 10px;
  background: var(--surf); color: var(--tx); font: 600 .88rem/1.2 var(--sans); max-width: 100%;
}
.compasso-description { font-size: .88rem; color: var(--mu); background: var(--ac-soft); padding: .6rem .85rem; border-radius: 10px; border-left: 4px solid var(--ac); }

/* Dicionário de Acordes */
.chord-dictionary-container { display: flex; flex-direction: column; gap: 1rem; }
.chord-selector-card, .chord-staff-card, .chord-theory-card { background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); padding: 1rem; box-shadow: var(--sombra); display: flex; flex-direction: column; gap: .85rem; }
.chord-selector-header { display: flex; align-items: flex-start; justify-content: space-between; flex-wrap: wrap; gap: .75rem; border-bottom: 1px solid var(--bd2); padding-bottom: .75rem; }
.chord-quick-selects { display: flex; flex-wrap: wrap; gap: .5rem; }
.chord-step-section { display: flex; flex-direction: column; gap: .45rem; }
.step-title-row { display: flex; align-items: center; flex-wrap: wrap; gap: .45rem; }
.step-num-badge { width: 1.5rem; height: 1.5rem; border-radius: 50%; background: var(--ac); color: var(--on-ac); font-size: .78rem; font-weight: 800; display: grid; place-items: center; flex: none; }
.step-title { font-size: .92rem; font-weight: 700; color: var(--tx); }
.step-hint { font-size: .82rem; color: var(--mu); }
.roots-button-matrix, .chord-types-matrix, .inversion-controls-row { display: flex; flex-direction: column; gap: .5rem; background: var(--surf2); padding: .7rem; border-radius: 12px; border: 1px solid var(--bd); }
.roots-category-group, .chord-type-category-group { display: flex; align-items: center; flex-wrap: wrap; gap: .45rem; }
.roots-category-label, .type-category-label { min-width: 110px; font-size: .82rem; font-weight: 700; color: var(--mu); }
.roots-pills-row, .chord-types-pills, .inversion-btn-group, .octave-toggle-group, .chord-audio-bar { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; }
.chord-display-grid { display: grid; grid-template-columns: 1fr; gap: 1rem; }
@media (min-width: 860px) { .chord-display-grid { grid-template-columns: 1.25fr 1fr; } }
.chord-staff-header { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; }
.chord-main-title-box { display: flex; align-items: center; gap: .85rem; }
.chord-huge-symbol { font: 800 2rem/1 var(--mono); color: var(--ac); }
.chord-spelling-line { font-size: .85rem; font-weight: 600; color: var(--ok); background: var(--ok-soft); padding: .2rem .6rem; border-radius: 8px; display: inline-block; margin-top: .25rem; }
.chord-badge-pill { background: var(--surf2); color: var(--mu); font-size: .8rem; font-weight: 700; padding: .25rem .65rem; border-radius: 99px; border: 1px solid var(--bd); }
.chord-info-item { display: flex; flex-direction: column; gap: .3rem; }
.chord-info-label { font-size: .74rem; font-weight: 800; text-transform: uppercase; letter-spacing: .05em; color: var(--mu); }
.chord-formula-badge { background: var(--surf2); border: 1px solid var(--bd); border-radius: 10px; padding: .5rem .75rem; font: 700 .88rem/1.4 var(--mono); color: var(--tx); }
.chord-voices-table { display: flex; flex-direction: column; gap: .35rem; }
.chord-voice-row { display: flex; align-items: center; justify-content: space-between; background: var(--surf2); border: 1px solid var(--bd); border-radius: 10px; padding: .45rem .75rem; font-size: .88rem; }
.voice-degree-badge { font-size: .74rem; font-weight: 800; padding: .15rem .5rem; border-radius: 6px; color: var(--on-ac); background: var(--ac); }
.voice-degree-3 { background: var(--ok); }
.voice-degree-5 { background: var(--warn); }
.voice-degree-7 { background: var(--h-teal); }
.fingering-tip-box, .chord-keys-context-box { background: var(--surf2); border: 1px solid var(--bd); border-left: 4px solid var(--ac); border-radius: 10px; padding: .6rem .8rem; font-size: .88rem; color: var(--tx); }
.fingering-tip-box { border-left-color: var(--warn); }

/* Círculo de Quintas & 24 Tonalidades */
.tonalities-grid { display: grid; grid-template-columns: 1fr; gap: 1rem; }
@media (min-width: 860px) { .tonalities-grid { grid-template-columns: 380px 1fr; } }
.circle-card, .key-details-card { background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); padding: 1rem; box-shadow: var(--sombra); display: flex; flex-direction: column; gap: .8rem; }
.circle-header, .key-details-header { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .6rem; }
.key-type-selector { display: inline-flex; gap: .25rem; background: var(--surf2); border-radius: 12px; padding: 3px; border: 1px solid var(--bd); }
.circle-svg-container { width: 100%; max-width: 360px; aspect-ratio: 1 / 1; margin: 0 auto; }
.circle-svg-container svg { width: 100%; height: 100%; display: block; color: var(--tx); }
.circle-sector { cursor: pointer; transition: opacity .15s; }
.circle-sector:hover { opacity: .88; }
.circle-legend { font-size: .82rem; color: var(--mu); text-align: center; }
.key-rule-box { background: var(--ok-soft); border-left: 4px solid var(--ok); padding: .65rem .85rem; border-radius: 10px; font-size: .9rem; color: var(--tx); }
.scale-notes-row { display: flex; flex-wrap: wrap; gap: .45rem; }
.scale-note-pill { background: var(--surf2); border: 1px solid var(--bd); padding: .4rem .7rem; border-radius: 10px; display: flex; flex-direction: column; align-items: center; min-width: 48px; }
.scale-note-pill span { font-size: .92rem; font-weight: 700; color: var(--tx); }
.scale-note-pill small { font-size: .72rem; color: var(--mu); }
.scale-note-pill.is-tonic { background: var(--ac-soft); border-color: var(--ac); }
.scale-note-pill.is-tonic span { color: var(--ac); }
.harmonic-table-wrapper { overflow-x: auto; border: 1px solid var(--bd); border-radius: 10px; }
.harmonic-table { width: 100%; border-collapse: collapse; font-size: .88rem; text-align: left; }
.harmonic-table th, .harmonic-table td { padding: .55rem .75rem; border-bottom: 1px solid var(--bd2); vertical-align: top; }
.harmonic-table th { background: var(--surf2); color: var(--mu); font-weight: 700; }
.fn-badge { font-size: .72rem; font-weight: 700; padding: .15rem .5rem; border-radius: 6px; display: inline-block; }
.fn-tonic { background: var(--ac-soft); color: var(--ac); }
.fn-sub { background: var(--ok-soft); color: var(--ok); }
.fn-dom { background: var(--warn-soft); color: var(--warn); }

/* Laboratório de Transposição */
.octaves-lab-container { display: flex; flex-direction: column; gap: 1rem; }
.why-8va-card, .octave-card, .semitone-transposer-card { background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); padding: 1rem; box-shadow: var(--sombra); display: flex; flex-direction: column; gap: .65rem; }
.why-8va-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: .75rem; }
.why-comparison-col { background: var(--surf2); padding: .75rem .9rem; border-radius: 10px; border: 1px solid var(--bd); }
.octaves-cards-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: .75rem; }
.octave-card-header { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .4rem; }
.octave-badge { font-size: .8rem; font-weight: 800; padding: .2rem .65rem; border-radius: 99px; }
.badge-8va, .badge-15ma { background: var(--ac-soft); color: var(--ac); }
.badge-8vb, .badge-15mb { background: var(--warn-soft); color: var(--warn); }
.octave-card-example { background: var(--surf2); padding: .55rem .75rem; border-radius: 10px; font-size: .86rem; color: var(--mu); display: flex; flex-direction: column; gap: .2rem; }
.semi-controls { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; }
.semi-display { background: var(--surf2); border: 1px solid var(--bd); padding: .5rem .85rem; border-radius: 10px; font-weight: 700; min-height: 44px; display: inline-flex; align-items: center; }

/* Treino Prático */
.treino-config-card, .treino-prompt-card, .treino-summary {
  background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); padding: 1rem 1.1rem; box-shadow: var(--sombra);
  display: flex; flex-direction: column; gap: .85rem;
}
.treino-mode-tabs { display: flex; flex-wrap: wrap; gap: .45rem; }
.treino-adv { border-top: 1px dashed var(--bd); margin-top: .75rem; padding-top: .6rem; }
.treino-adv > summary { cursor: pointer; font-weight: 700; font-size: .9rem; color: var(--tx); list-style: none; display: flex; align-items: center; gap: .45rem; min-height: 40px; }
.treino-adv > summary::-webkit-details-marker { display: none; }
.treino-adv > summary::after { content: '▾'; margin-left: auto; color: var(--mu); }
.treino-adv[open] > summary::after { content: '▴'; }
.treino-adv-hint { font-weight: 500; font-size: .78rem; color: var(--mu); }
.treino-adv-body { display: flex; flex-direction: column; gap: .8rem; margin-top: .6rem; }
@media (max-width: 640px) {
  .treino-mode-tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: .35rem; }
  .treino-mode-tabs .quiz-mode-btn { width: 100%; justify-content: center; text-align: center; white-space: normal; font-size: .78rem; line-height: 1.2; padding: .5rem .3rem; min-height: 56px; }
  .treino-adv-hint { display: none; }
}
.treino-controls-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: .75rem; align-items: end; }
.rotulo-campo { display: flex; flex-direction: column; gap: .3rem; font-weight: 600; font-size: .88rem; color: var(--tx); }
.treino-hud {
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .6rem;
  padding: .75rem .95rem; border-radius: var(--raio); background: var(--surf2); border: 1px solid var(--bd);
}
.treino-hud-stats { display: flex; flex-wrap: wrap; gap: .9rem; align-items: center; }
.treino-hud-stat { display: flex; flex-direction: column; }
.treino-hud-stat small { font-size: .72rem; text-transform: uppercase; font-weight: 700; color: var(--mu); }
.treino-hud-stat strong { font-family: var(--serif); font-size: 1.15rem; font-variant-numeric: tabular-nums; }
.treino-target-note {
  font-family: var(--serif); font-size: clamp(1.8rem, 6vw, 2.5rem); font-weight: 700; color: var(--ac); text-align: center;
}
.treino-staff-box { width: 100%; max-width: 460px; margin: 0 auto; background: var(--paper); border: 1px solid var(--paper-bd); border-radius: 14px; padding: .55rem .6rem; box-shadow: var(--paper-sombra); }
.treino-staff-box svg { width: 100%; height: auto; display: block; color: var(--tx); }
.treino-feedback { padding: .85rem 1rem; border-radius: 12px; border-left: 4px solid var(--ac); background: var(--ac-soft); font-size: .95rem; }
.treino-feedback.ok { border-left-color: var(--ok); background: var(--ok-soft); color: var(--tx); }
.treino-feedback.erro { border-left-color: var(--no); background: var(--no-soft); color: var(--tx); }
.armadura-builder { display: flex; flex-wrap: wrap; gap: .6rem; align-items: center; justify-content: center; }
.armadura-choices { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: .55rem; width: 100%; }
.armadura-choice-btn { width: 100%; justify-content: center; text-align: center; white-space: normal; }
.armadura-choice-btn.certa { background: var(--ok-soft); border-color: var(--ok); color: var(--ok); }
.armadura-choice-btn.errada { background: var(--no-soft); border-color: var(--no); color: var(--no); }

/* Piano Scrollable / Draggable Keyboard */
.piano-panel {
  background: var(--surf); border: 1px solid var(--bd); border-radius: var(--raio); padding: .85rem; box-shadow: var(--sombra);
  display: flex; flex-direction: column; gap: .6rem; min-width: 0;
}
.piano-toolbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .5rem; }
.dock-left-controls, .dock-right-controls { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem; }
.octave-jumps-strip { display: flex; flex-wrap: wrap; align-items: center; gap: .3rem; }
.piano-scroll-container {
  width: 100%; overflow-x: auto; overflow-y: hidden; position: relative;
  border-radius: 12px; border: 1px solid var(--bd); background: var(--surf2);
  padding: 6px 4px 4px; touch-action: pan-x; scrollbar-width: thin;
}
.piano-keys-track { position: relative; display: inline-flex; user-select: none; -webkit-user-select: none; touch-action: pan-x; }
.piano-key { flex-shrink: 0; cursor: pointer; position: relative; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; transition: background .08s, transform .05s; }
.key-white {
  width: 42px; height: 148px; background: #ffffff; color: #1b1f27;
  border: 1px solid var(--bd); border-bottom: 4px solid #b8b3a8; border-radius: 0 0 7px 7px; padding-bottom: 7px;
}
[data-theme='dark'] .key-white { background: #eef0f4; border-color: #3d4454; border-bottom-color: #9aa3b2; }
.key-white.active-press, .key-white:active { background: var(--ac-soft); transform: translateY(2px); }
.key-black {
  width: 26px; height: 92px; background: #1e232d; color: #e8eaee;
  border: 1px solid #0f1218; border-bottom: 4px solid #0b0e14; border-radius: 0 0 5px 5px;
  position: absolute; top: 0; z-index: 5; padding-bottom: 6px; box-shadow: 0 2px 5px rgba(0,0,0,.32);
}
.key-black.active-press, .key-black:active { background: #313949; transform: translateY(2px); }
.is-middle-c { background: color-mix(in srgb, var(--warn) 18%, #ffffff) !important; border-color: var(--warn) !important; }
.middle-c-marker { position: absolute; top: 8px; width: 9px; height: 9px; border-radius: 50%; background: var(--warn); pointer-events: none; }
.middle-c-tag { position: absolute; top: 22px; font-size: .62rem; font-weight: 800; color: #1b1f27; background: color-mix(in srgb, var(--warn) 28%, #ffffff); border: 1px solid var(--warn); padding: 1px 4px; border-radius: 4px; pointer-events: none; white-space: nowrap; }
.key-label { font-size: .7rem; font-weight: 700; pointer-events: none; display: flex; flex-direction: column; align-items: center; line-height: 1.1; }
.key-black .key-label { font-size: .62rem; color: #e8eaee; }
.key-label-octave { font-size: .58rem; opacity: .75; }
.labels-hidden .key-label { display: none; }
.key-role-badge { position: absolute; top: 42px; font-size: .58rem; font-weight: 800; padding: 1px 4px; border-radius: 4px; color: #ffffff; background: var(--ac); pointer-events: none; z-index: 6; }
.key-black .key-role-badge { top: 28px; font-size: .52rem; }
.sounding-badge { background: var(--warn); color: #1b1f27; }
.written-badge, .exact-badge { background: var(--ac); color: #ffffff; }
.chord-badge-3 { background: var(--ok); }
.chord-badge-5 { background: var(--warn); color: #1b1f27; }
.chord-badge-7 { background: var(--h-teal); }
.highlight-written { background: color-mix(in srgb, var(--ac) 20%, #ffffff) !important; border: 2px solid var(--ac) !important; }
.highlight-sounding { background: color-mix(in srgb, var(--warn) 24%, #ffffff) !important; border: 2px solid var(--warn) !important; }
.highlight-scale { border-bottom: 5px solid var(--ok) !important; }
.highlight-chord { background: color-mix(in srgb, var(--ok) 18%, #ffffff) !important; border: 2px solid var(--ok) !important; }
.highlight-chord.chord-root { background: color-mix(in srgb, var(--ac) 22%, #ffffff) !important; border-color: var(--ac) !important; }
.highlight-chord.chord-fifth { background: color-mix(in srgb, var(--warn) 22%, #ffffff) !important; border-color: var(--warn) !important; }
.highlight-chord.chord-seventh { background: color-mix(in srgb, var(--h-teal) 22%, #ffffff) !important; border-color: var(--h-teal) !important; }
.key-black.highlight-written,
.key-black.highlight-sounding,
.key-black.highlight-chord,
.key-black.highlight-written .key-label,
.key-black.highlight-sounding .key-label,
.key-black.highlight-chord .key-label,
.key-black.highlight-written .key-note-label,
.key-black.highlight-sounding .key-note-label,
.key-black.highlight-chord .key-note-label { color: #1b1f27 !important; }
.key-correct-flash { background: var(--ok) !important; color: #ffffff !important; }
.key-wrong-flash { background: var(--no) !important; color: #ffffff !important; }
.dock-legend { display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: .6rem 1rem; font-size: .78rem; color: var(--mu); }
.legend-item { display: inline-flex; align-items: center; gap: .35rem; }
.legend-dot { width: 9px; height: 9px; border-radius: 3px; flex: none; }

@media (max-width: 600px) {
  .key-white { width: 34px; height: 118px; }
  .key-black { width: 22px; height: 70px; }
  .middle-c-tag { top: auto; bottom: 22px; font-size: .56rem; }
}

/* ============================================================
   APP-FIRST REDESIGN: GEAR SETTINGS, PRACTICE STAGE & COMPACT UI
   ============================================================ */
.ib-config { position: relative; }
.cfg-midi-dot {
  position: absolute; top: 8px; right: 8px; width: 8px; height: 8px;
  border-radius: 50%; background: transparent; pointer-events: none;
  transition: background .2s, box-shadow .2s;
}
.cfg-midi-dot.connected {
  background: var(--ok);
  box-shadow: 0 0 0 2px var(--surf);
}

.cfg-modal { display: flex; flex-direction: column; gap: .85rem; max-height: 82vh; overflow-y: auto; }
.cfg-modal-head { display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--bd2); padding-bottom: .45rem; }
.cfg-modal-head h2 { margin: 0; font-size: 1.15rem; }
.cfg-sec { display: flex; flex-direction: column; gap: .45rem; padding-bottom: .65rem; border-bottom: 1px solid var(--bd2); }
.cfg-sec:last-of-type { border-bottom: 0; padding-bottom: 0; }
.cfg-sec-tit { margin: 0; font-size: .76rem; font-weight: 700; text-transform: uppercase; letter-spacing: .06em; color: var(--mu); }
.cfg-grid { display: grid; grid-template-columns: 1fr; gap: .55rem; }
@media (min-width: 520px) { .cfg-grid { grid-template-columns: 1fr 1fr; } }

/* Cabeçalhos compactos de app */
.cabeca-compacta { display: flex; align-items: center; justify-content: space-between; margin: 0 0 .65rem; }
.cabeca-compacta h1 { font-size: clamp(1.2rem, 3.6vw, 1.5rem); margin: 0; }

/* Home App-First */
.hero-app { padding: 1.05rem 1.15rem; border-radius: 16px; margin-bottom: .85rem; }
.hero-app h1 { font-size: clamp(1.3rem, 4vw, 1.75rem); margin-bottom: .25rem; }
.hero-app .resumo { font-size: .92rem; margin-bottom: .7rem; color: var(--mu); }
.hero-app .linha-botoes { margin: 0; gap: .45rem; }
.hero-app .btn.grande { min-height: 44px; padding: .5rem 1rem; font-size: .92rem; }
.inicio .painel-prog { padding: .8rem 1rem; margin-bottom: .75rem; }
@media (min-width: 720px) {
  .inicio .painel-prog .medidores { display: grid; grid-template-columns: repeat(3, 1fr); gap: .85rem; }
}

/* Flashcards compacto (carta inteira acima da dobra no mobile) */
.pagina-cards .painel-prog { padding: .6rem .85rem; margin-bottom: .55rem; }
.pagina-cards .painel-prog h2, .pagina-cards .painel-prog .painel-tit { display: none; }
.pagina-cards .barra-filtros { gap: .4rem; margin-bottom: .55rem; }
.pagina-cards .barra-filtros .campo { min-height: 38px; padding: .35rem .65rem; font-size: .88rem; }
.pagina-cards .carta { padding: .9rem 1rem; gap: .45rem; }
.pagina-cards .fc-staff-wrap { padding: .25rem; }

/* Dicionário de Acordes compacto */
.chord-selector-compact { padding: .75rem .9rem; gap: .55rem; }
.chord-compact-bar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .55rem; }
.chord-compact-controls { display: flex; flex-wrap: wrap; align-items: center; gap: .4rem; }
.chord-selector-compact .repertoire-select { min-height: 38px; padding: .35rem .65rem; font-size: .88rem; }
.chord-selector-compact .btn-inversion,
.chord-selector-compact .btn-octave-preset { min-height: 36px; padding: .3rem .6rem; font-size: .8rem; }
.chord-matrix-details { border-top: 1px solid var(--bd2); padding-top: .45rem; }
.chord-matrix-details > summary { cursor: pointer; font-size: .82rem; font-weight: 600; color: var(--mu); user-select: none; }
.chord-matrix-body { display: flex; flex-direction: column; gap: .55rem; margin-top: .55rem; }

/* Palco de Prática (#/treino) — App-native sem rolagem */
.pagina-treino { max-width: 980px; }
.treino-app-stage { display: flex; flex-direction: column; gap: .55rem; }
.treino-top-bar {
  background: var(--surf); border: 1px solid var(--bd); border-radius: 14px;
  padding: .45rem .55rem; display: flex; flex-direction: column; gap: .55rem;
}
.treino-top-row { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .45rem; }
.treino-top-bar .treino-mode-tabs {
  display: inline-flex; background: var(--surf2); padding: 3px; border-radius: 10px;
  border: 1px solid var(--bd); gap: 2px;
}
.treino-top-bar .quiz-mode-btn {
  min-height: 34px; padding: .3rem .7rem; font-size: .82rem; font-weight: 650;
  border: 0; border-radius: 8px; background: transparent; color: var(--mu);
}
.treino-top-bar .quiz-mode-btn.active {
  background: var(--surf); color: var(--ac); box-shadow: 0 1px 3px rgba(0, 0, 0, .08);
}
.treino-top-actions { display: flex; align-items: center; gap: .35rem; margin-left: auto; }
.treino-settings-drawer {
  border-top: 1px solid var(--bd2); padding-top: .65rem;
}

/* Mini botões e pílula MIDI */
.btn-mini {
  display: inline-flex; align-items: center; justify-content: center; gap: .35rem;
  min-height: 34px; padding: .28rem .65rem; border-radius: 9px;
  border: 1px solid var(--bd); background: var(--surf); color: var(--tx);
  font: 600 .8rem/1.1 var(--sans); cursor: pointer; white-space: nowrap;
  transition: background .14s, border-color .14s, color .14s;
}
.btn-mini:hover { background: var(--surf2); }
.btn-mini.active { background: var(--ac-soft); border-color: var(--ac); color: var(--ac); }
.btn-mini-c4 { background: var(--warn-soft); border-color: color-mix(in srgb, var(--warn) 45%, var(--bd)); color: var(--warn); }
.btn-mini-danger { border-color: color-mix(in srgb, var(--no) 45%, var(--bd)); color: var(--no); }
.btn-mini-danger:hover { background: var(--no-soft); }
.btn-mini-icon { padding: .28rem .48rem; }
.btn-mini .ic { width: 1rem; height: 1rem; }

.midi-pill-btn {
  display: inline-flex; align-items: center; gap: .38rem;
  min-height: 34px; padding: .28rem .65rem; border-radius: 99px;
  border: 1px solid var(--bd); background: var(--surf2); color: var(--tx);
  font: 600 .78rem/1.1 var(--sans); cursor: pointer; max-width: 170px;
}
.midi-pill-btn.connected { background: var(--ok-soft); border-color: var(--ok); color: var(--ok); }
.midi-pill-txt { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* HUD Integrado com barra de progresso */
.treino-stage-body { display: flex; flex-direction: column; gap: .5rem; }
.treino-hud-strip {
  padding: 0; overflow: hidden; background: var(--surf);
  border: 1px solid var(--bd); border-radius: 12px; gap: 0;
}
.treino-progress-track { width: 100%; height: 4px; background: var(--surf2); overflow: hidden; }
.treino-progress-track > span {
  display: block; height: 100%; background: var(--ac);
  transition: width .25s ease;
}
.treino-hud-row {
  display: flex; align-items: center; justify-content: space-between; gap: .5rem;
  padding: .42rem .65rem; width: 100%;
}
.treino-hud-strip .treino-hud-stats { gap: .45rem .75rem; font-size: .82rem; }
.hud-pill {
  display: inline-flex; align-items: center; gap: .22rem;
  font-size: .82rem; color: var(--mu); font-variant-numeric: tabular-nums;
}
.hud-pill strong { color: var(--tx); font-family: var(--sans); font-size: .86rem; font-weight: 700; }
.hud-ok strong { color: var(--ok); }
.hud-err strong { color: var(--no); }
.hud-streak strong { color: var(--warn); }

/* Palco da Pauta limpa (sem caixas dentro de caixas) */
.treino-stage-card {
  padding: .55rem .75rem .65rem; gap: .35rem;
  background: var(--paper); border: 1px solid var(--paper-bd); box-shadow: none;
}
.treino-stage-head { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .3rem; }
.treino-stage-caption { font-size: .78rem; font-weight: 700; color: var(--mu); text-transform: uppercase; letter-spacing: .04em; }
.treino-sub-note { font-size: .76rem; margin: 0; }
.treino-staff-open {
  max-width: 680px; width: 100%; margin: 0 auto;
  background: transparent; border: 0; box-shadow: none; padding: .15rem 0;
  border-radius: 10px;
}
.treino-stage-card .treino-feedback { padding: .48rem .75rem; font-size: .84rem; border-radius: 9px; }

@keyframes staffHitOk {
  0% { background: color-mix(in srgb, var(--ok) 14%, transparent); }
  100% { background: transparent; }
}
@keyframes staffShake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-5px); }
  75% { transform: translateX(5px); }
}
.staff-hit-ok { animation: staffHitOk .38s ease-out; }
.staff-hit-err { animation: staffShake .28s ease-in-out; }

/* Piano Mini Bar (1 única linha compacta acima das teclas) */
.piano-panel-stage { padding: .5rem .55rem; gap: .4rem; box-shadow: none; }
.piano-mini-bar { display: flex; align-items: center; justify-content: space-between; gap: .4rem; flex-wrap: wrap; }
.piano-mini-group { display: flex; align-items: center; gap: .35rem; }

@media (max-width: 640px) {
  #principal { padding: .6rem .65rem calc(74px + env(safe-area-inset-bottom)); }
  .treino-top-bar { padding: .38rem .42rem; }
  .treino-top-bar .treino-mode-tabs { width: 100%; display: grid; grid-template-columns: repeat(3, 1fr); }
  .treino-top-bar .quiz-mode-btn { min-height: 32px; font-size: .74rem; padding: .25rem .25rem; }
  .treino-top-actions { width: 100%; justify-content: space-between; margin-left: 0; }
  .treino-hud-row { padding: .35rem .5rem; }
  .hud-pace { display: none; }
  .treino-stage-card { padding: .4rem .5rem .45rem; }
  .piano-panel-stage { padding: .4rem .42rem; }
  .btn-mini { min-height: 32px; padding: .22rem .5rem; font-size: .74rem; }
  .key-white { width: 34px; height: 112px; }
  .key-black { width: 22px; height: 66px; }
}
'''
