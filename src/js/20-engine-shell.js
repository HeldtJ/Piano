
/* ==========================================================================
   ENGINE SHELL — MODALIDADE COMPLETA (BASE, CONTEUDO, PROGRESSO, CARDS, SHELL)
   ========================================================================== */
var D = JSON.parse(document.getElementById('app-data').textContent);
var META = D.meta || {};
var TOP = D.topicos || [];
var CARDS = D.flashcards || [];
var GLOS = D.glossario || [];
var KEY = META.chaveArmazenamento || 'guia_piano_partituras_v2';

var TOPO = {}, C_POR_TOPICO = {}, C_POR_ID = {};
TOP.forEach(function (t, i) { TOPO[t.id] = t; t._i = i; });
CARDS.forEach(function (c) {
  C_POR_ID[c.id] = c;
  (C_POR_TOPICO[c.topico] = C_POR_TOPICO[c.topico] || []).push(c);
});

var CARD_CATEGORIAS = [
  ['nota-na-clave', 'Nota na Clave'],
  ['claves-referencias', 'Claves e Dó Central'],
  ['oitavas-transposicao', 'Transposição de Oitava'],
  ['armaduras-clave', 'Armaduras de Clave'],
  ['acordes-harmonia', 'Acordes e Harmonia']
];
var CAT_ROTULO = {};
CARD_CATEGORIAS.forEach(function (x) { CAT_ROTULO[x[0]] = x[1]; });

var FERRAMENTAS = [
  {
    id: 'partitura',
    curto: 'Partitura e teclado',
    rotulo: 'Partitura & Teclado',
    icone: 'musica',
    topico: 'leitura-claves',
    desc: 'Reflexão pauta dupla e teclado + decifrador de compassos com oitavas.'
  },
  {
    id: 'transposicao',
    curto: 'Transposição',
    rotulo: 'Laboratório de Transposição',
    icone: 'oitava',
    topico: 'oitavas-transposicao',
    desc: 'Comparativo 8va, 8vb, 15ma, 15mb e transpositor por semitons.'
  },
  {
    id: 'tonalidades',
    curto: 'Círculo de quintas',
    rotulo: 'Círculo de Quintas & 24 Tonalidades',
    icone: 'circulo-quintas',
    topico: 'tonalidades-armaduras',
    desc: 'Anel duplo interativo, armaduras de clave, escalas e campo harmônico.'
  },
  {
    id: 'acordes',
    curto: 'Acordes',
    rotulo: 'Dicionário de Acordes',
    icone: 'acorde',
    topico: 'acordes-harmonia',
    desc: '21 fundamentais enarmônicas, 16 qualidades, inversões e vozes no piano.'
  }
];
var FERRAMENTA_POR_ID = {};
FERRAMENTAS.forEach(function (f) { FERRAMENTA_POR_ID[f.id] = f; });

var TEM = {
  conteudo: TOP.some(function (t) { return (t.secoes || []).length > 0; }),
  cards: CARDS.length > 0,
  treino: true,
  glossario: GLOS.length > 0,
  erros: true
};

var EXTRAS = [];
function registrarModulo(m) {
  if (m && /^[a-z0-9-]+$/.test(m.id || '') && typeof m.render === 'function') {
    for (var i = 0; i < EXTRAS.length; i++) {
      if (EXTRAS[i].id === m.id) { EXTRAS[i] = m; return; }
    }
    EXTRAS.push(m);
  }
}

/* ---------- DOM Helpers ---------- */
var NS = 'http://www.w3.org/2000/svg';
function $(s, el) { return (el || document).querySelector(s); }
function $$(s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); }
function add(el, c) {
  if (c === null || c === undefined || c === false) return;
  if (Array.isArray(c)) { c.forEach(function (x) { add(el, x); }); return; }
  el.appendChild(c.nodeType ? c : document.createTextNode(String(c)));
}
function h(tag, attrs) {
  var el = document.createElement(tag), k, v;
  if (attrs) for (k in attrs) {
    v = attrs[k];
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k.indexOf('on') === 0 && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (var i = 2; i < arguments.length; i++) add(el, arguments[i]);
  return el;
}
function ic(nome, cls) {
  var s = document.createElementNS(NS, 'svg');
  s.setAttribute('class', 'ic' + (cls ? ' ' + cls : ''));
  s.setAttribute('aria-hidden', 'true');
  var u = document.createElementNS(NS, 'use');
  u.setAttribute('href', '#i-' + nome);
  s.appendChild(u);
  return s;
}
function fmt(txt) {
  var frag = document.createDocumentFragment();
  if (txt === null || txt === undefined) return frag;
  String(txt).split(/(\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)/).forEach(function (p) {
    if (!p) return;
    if (p.slice(0, 3) === '***' && p.length > 6) frag.appendChild(h('strong', null, h('em', { text: p.slice(3, -3) })));
    else if (p.slice(0, 2) === '**' && p.length > 4) frag.appendChild(h('strong', { text: p.slice(2, -2) }));
    else if (p.charAt(0) === '`' && p.length > 2) frag.appendChild(h('code', { text: p.slice(1, -1) }));
    else if (p.charAt(0) === '*' && p.length > 2) frag.appendChild(h('em', { text: p.slice(1, -1) }));
    else frag.appendChild(document.createTextNode(p));
  });
  return frag;
}
function limpo(s) { return String(s === null || s === undefined ? '' : s).replace(/[*`]/g, ''); }
function norm(s) { return String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
function embaralhar(a) {
  a = a.slice();
  for (var i = a.length - 1; i > 0; i--) {
    var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t;
  }
  return a;
}
function plural(n, um, varios) { return n + ' ' + (n === 1 ? um : varios); }
function p2(n) { return (n < 10 ? '0' : '') + n; }
function hoje() { var d = new Date(); return d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate()); }
function addDias(iso, n) {
  var a = iso.split('-'), d = new Date(+a[0], +a[1] - 1, +a[2] + n);
  return d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate());
}

function svgSeguro(src) {
  try {
    var doc = new DOMParser().parseFromString(src, 'image/svg+xml');
    var raiz = doc.documentElement;
    if (!raiz || raiz.nodeName.toLowerCase() !== 'svg' || doc.getElementsByTagName('parsererror').length) return null;
    Array.prototype.slice.call(raiz.querySelectorAll('script,foreignObject,iframe,object,embed')).forEach(function (n) { n.parentNode.removeChild(n); });
    [raiz].concat(Array.prototype.slice.call(raiz.querySelectorAll('*'))).forEach(function (el) {
      Array.prototype.slice.call(el.attributes).forEach(function (a) {
        var n = a.name.toLowerCase(), v = String(a.value).replace(/\s/g, '').toLowerCase();
        if (n.indexOf('on') === 0 || ((n === 'href' || n === 'xlink:href') && v.indexOf('javascript:') === 0)) el.removeAttribute(a.name);
      });
    });
    raiz.setAttribute('role', 'img');
    return document.importNode(raiz, true);
  } catch (e) { return null; }
}

/* ---------- Estado Persistente (Schema v2 + Prototype-Pollution Guard) ---------- */
function estadoVazio() {
  return {
    v: 2,
    tema: null,
    blocos: {},
    cards: {},
    treino: {
      totalRespondidas: 0,
      totalAcertos: 0,
      sessoesConcluidas: 0,
      erros: {},
      historico: []
    },
    cfg: {
      ultimoTopico: TOP[0] ? TOP[0].id : 'leitura-claves',
      showKeyLabels: false,
      showMiddleCMarker: false,
      midiEchoAudio: true
    }
  };
}
var S = estadoVazio();
var SEM_ARMAZENAMENTO = false;

function chaveProibida(k) {
  return k === '__proto__' || k === 'constructor' || k === 'prototype';
}

function limparEstado(o) {
  var s = estadoVazio();
  if (!o || typeof o !== 'object' || Array.isArray(o)) return s;
  if (o.tema === 'dark' || o.tema === 'light') s.tema = o.tema;

  if (o.blocos && typeof o.blocos === 'object' && !Array.isArray(o.blocos)) {
    Object.keys(o.blocos).forEach(function (k) {
      if (!chaveProibida(k) && o.blocos[k]) s.blocos[k] = 1;
    });
  }
  if (o.cards && typeof o.cards === 'object' && !Array.isArray(o.cards)) {
    Object.keys(o.cards).forEach(function (k) {
      if (chaveProibida(k)) return;
      var c = o.cards[k];
      if (!c || typeof c !== 'object') return;
      s.cards[k] = {
        b: typeof c.b === 'number' ? Math.max(0, Math.min(6, Math.floor(c.b))) : 0,
        due: typeof c.due === 'string' ? c.due : hoje(),
        n: typeof c.n === 'number' ? Math.max(0, Math.floor(c.n)) : 0,
        l: (c.l === 0 || c.l === 1 || c.l === 2 || c.l === 3) ? c.l : null
      };
    });
  }
  if (o.treino && typeof o.treino === 'object' && !Array.isArray(o.treino)) {
    var tr = o.treino;
    s.treino.totalRespondidas = typeof tr.totalRespondidas === 'number' ? Math.max(0, Math.floor(tr.totalRespondidas)) : 0;
    s.treino.totalAcertos = typeof tr.totalAcertos === 'number' ? Math.max(0, Math.floor(tr.totalAcertos)) : 0;
    s.treino.sessoesConcluidas = typeof tr.sessoesConcluidas === 'number' ? Math.max(0, Math.floor(tr.sessoesConcluidas)) : 0;
    if (tr.erros && typeof tr.erros === 'object' && !Array.isArray(tr.erros)) {
      Object.keys(tr.erros).forEach(function (ek) {
        if (chaveProibida(ek)) return;
        var item = tr.erros[ek];
        if (!item || typeof item !== 'object') return;
        s.treino.erros[ek] = {
          label: typeof item.label === 'string' ? item.label : ek,
          tipo: item.tipo === 'armadura' ? 'armadura' : 'nota',
          hits: typeof item.hits === 'number' ? Math.max(0, Math.floor(item.hits)) : 0,
          misses: typeof item.misses === 'number' ? Math.max(0, Math.floor(item.misses)) : 0,
          lastMiss: typeof item.lastMiss === 'string' ? item.lastMiss : null
        };
        var reg = s.treino.erros[ek];
        if (typeof item.recent === 'string' && /^[01]{0,10}$/.test(item.recent)) reg.recent = item.recent;
        if (typeof item.streak === 'number' && isFinite(item.streak)) reg.streak = Math.max(0, Math.floor(item.streak));
        if (typeof item.fastStreak === 'number' && isFinite(item.fastStreak)) reg.fastStreak = Math.max(0, Math.floor(item.fastStreak));
        if (typeof item.slow === 'boolean') reg.slow = item.slow;
        if (typeof item.avgMs === 'number' && isFinite(item.avgMs) && item.avgMs > 0) reg.avgMs = Math.round(Math.min(20000, item.avgMs));
        if (typeof item.msN === 'number' && isFinite(item.msN)) reg.msN = Math.max(0, Math.floor(item.msN));
        if (item.clef === 'treble' || item.clef === 'bass') reg.clef = item.clef;
      });
    }
    if (Array.isArray(tr.historico)) {
      s.treino.historico = tr.historico.slice(-100).filter(function (x) {
        return x && typeof x === 'object' && !Array.isArray(x);
      }).map(function (x) {
        return {
          data: typeof x.data === 'string' ? x.data : new Date().toISOString(),
          modo: typeof x.modo === 'string' ? x.modo : 'teclado',
          acertos: typeof x.acertos === 'number' ? Math.max(0, Math.floor(x.acertos)) : 0,
          respondidas: typeof x.respondidas === 'number' ? Math.max(0, Math.floor(x.respondidas)) : 0,
          pct: typeof x.pct === 'number' ? Math.max(0, Math.min(100, Math.round(x.pct))) : 0
        };
      });
    }
  }
  if (o.cfg && typeof o.cfg === 'object' && !Array.isArray(o.cfg)) {
    Object.keys(o.cfg).forEach(function (ck) {
      if (chaveProibida(ck)) return;
      if (ck === 'showKeyLabels' || ck === 'showMiddleCMarker') {
        s.cfg[ck] = o.cfg[ck] === true;
        return;
      }
      if (o.cfg[ck] !== undefined) s.cfg[ck] = o.cfg[ck];
    });
  }
  return s;
}

function carregar() {
  try {
    var r = localStorage.getItem(KEY);
    if (r) S = limparEstado(JSON.parse(r));
  } catch (e) {
    SEM_ARMAZENAMENTO = true;
  }
}

function salvar() {
  try {
    localStorage.setItem(KEY, JSON.stringify(S));
  } catch (e) {
    SEM_ARMAZENAMENTO = true;
  }
}

/* ---------- Repetição Espaçada (SRS) ---------- */
var INTERVALOS = [0, 1, 3, 7, 16, 35, 80];
function proximaCaixa(e, nota) {
  var b = e ? e.b : 0;
  if (nota === 0) return 0;
  if (nota === 1) return Math.max(b, 1);
  return Math.min(INTERVALOS.length - 1, b + (nota === 3 ? 2 : 1));
}
function rotuloIntervalo(dias) {
  if (dias <= 0) return 'agora';
  if (dias === 1) return '1 dia';
  if (dias < 30) return dias + ' dias';
  var m = Math.round(dias / 30);
  return m === 1 ? '1 mês' : m + ' meses';
}
function dicaIntervalo(id, nota) { return rotuloIntervalo(INTERVALOS[proximaCaixa(S.cards[id], nota)]); }
function avaliarCard(id, nota) {
  var e = S.cards[id] || { b: 0, due: hoje(), n: 0, l: null };
  e.b = proximaCaixa(S.cards[id], nota);
  e.due = addDias(hoje(), INTERVALOS[e.b]);
  e.n = (e.n || 0) + 1;
  e.l = nota;
  S.cards[id] = e;
  salvar();
}
function cardDevido(id) { var e = S.cards[id]; return !e || e.due <= hoje(); }
function cardsDevidos(lista) { return (lista || CARDS).filter(function (c) { return cardDevido(c.id); }); }
function cardsErrados(lista) { return (lista || CARDS).filter(function (c) { return S.cards[c.id] && S.cards[c.id].l === 0; }); }
function cardDominado(id) { return !!(S.cards[id] && S.cards[id].b >= 3); }

/* ---------- Estatísticas de Treino Prático (Contrato Seção 11) ---------- */
var _treinoPersistTimer = null;
var _treinoPersistDirty = false;

function cancelTreinoPersist() {
  if (_treinoPersistTimer !== null) {
    clearTimeout(_treinoPersistTimer);
    _treinoPersistTimer = null;
  }
  _treinoPersistDirty = false;
}

function flushTreinoPersist() {
  if (_treinoPersistTimer !== null) {
    clearTimeout(_treinoPersistTimer);
    _treinoPersistTimer = null;
  }
  if (!_treinoPersistDirty) return;
  _treinoPersistDirty = false;
  salvar();
  atualizarNav();
  atualizarPaineis();
}

function scheduleTreinoPersist() {
  _treinoPersistDirty = true;
  if (_treinoPersistTimer !== null) return;
  _treinoPersistTimer = setTimeout(function () {
    _treinoPersistTimer = null;
    flushTreinoPersist();
  }, 32);
}

function registrarTreinoResultado(ev) {
  if (!ev || !ev.itemKey) return;
  var key = String(ev.itemKey);
  if (chaveProibida(key)) return;
  if (!S.treino || typeof S.treino !== 'object') S.treino = estadoVazio().treino;
  if (!S.treino.erros || typeof S.treino.erros !== 'object') S.treino.erros = {};

  S.treino.totalRespondidas = (S.treino.totalRespondidas || 0) + 1;
  if (ev.ok) S.treino.totalAcertos = (S.treino.totalAcertos || 0) + 1;

  var reg = S.treino.erros[key] || {
    label: ev.label || key,
    tipo: ev.tipo === 'armadura' ? 'armadura' : 'nota',
    hits: 0,
    misses: 0,
    lastMiss: null
  };
  if (ev.label) reg.label = ev.label;
  if (ev.clef === 'treble' || ev.clef === 'bass') reg.clef = ev.clef;
  if (ev.ok) {
    reg.hits = (reg.hits || 0) + 1;
    reg.streak = (reg.streak || 0) + 1;
    if ((typeof ev.ms === 'number' && isFinite(ev.ms) && ev.ms >= TREINO_LENTO_MS) || ev.slow === true || ev.timedOut === true) {
      reg.fastStreak = 0;
    } else {
      reg.fastStreak = (reg.fastStreak || 0) + 1;
    }
  } else {
    reg.misses = (reg.misses || 0) + 1;
    reg.streak = 0;
    reg.fastStreak = 0;
    reg.lastMiss = new Date().toISOString();
  }
  if (ev.slow === true || ev.timedOut === true) reg.slow = true;
  reg.recent = ((reg.recent || '') + (ev.ok ? '1' : '0')).slice(-TREINO_RECENTES);
  if (typeof ev.ms === 'number' && isFinite(ev.ms) && ev.ms > 0) {
    // Média móvel do tempo de resposta: mostra quais notas ainda exigem esforço
    reg.avgMs = reg.avgMs ? Math.round(reg.avgMs * 0.7 + ev.ms * 0.3) : Math.round(ev.ms);
    reg.msN = (reg.msN || 0) + 1;
  }
  if (reg.streak >= TREINO_DOMINIO && reg.fastStreak >= TREINO_DOMINIO) {
    reg.slow = false;
    reg.avgMs = Math.min(reg.avgMs || 0, typeof ev.ms === 'number' && isFinite(ev.ms) && ev.ms > 0 ? Math.round(ev.ms) : Math.round(TREINO_LENTO_MS * 0.6));
  }
  S.treino.erros[key] = reg;
  scheduleTreinoPersist();
}

function registrarSessaoTreino(ev) {
  if (!ev) return;
  if (!S.treino || typeof S.treino !== 'object') S.treino = estadoVazio().treino;
  if (!Array.isArray(S.treino.historico)) S.treino.historico = [];
  S.treino.sessoesConcluidas = (S.treino.sessoesConcluidas || 0) + 1;
  var resp = Math.max(0, Math.floor(ev.respondidas || 0));
  var ac = Math.max(0, Math.floor(ev.acertos || 0));
  var pct = typeof ev.pct === 'number' ? ev.pct : (resp > 0 ? Math.round((ac / resp) * 100) : 0);
  S.treino.historico.push({
    data: new Date().toISOString(),
    modo: ev.modo || 'teclado',
    acertos: ac,
    respondidas: resp,
    pct: pct
  });
  if (S.treino.historico.length > 100) S.treino.historico = S.treino.historico.slice(-100);
  _treinoPersistDirty = true;
  flushTreinoPersist();
}

var TREINO_RECENTES = 10;   // tentativas consideradas na precisão recente
var TREINO_DOMINIO = 3;     // acertos seguidos para um item sair do caderno
var TREINO_LENTO_MS = 3000; // acima disso a nota conta como lenta

/**
 * Itens fracos do treino, do mais fraco ao menos fraco.
 * Um item entra no caderno quando erra e sai depois de TREINO_DOMINIO acertos seguidos;
 * notas lentas (média acima de TREINO_LENTO_MS) também contam como fraqueza.
 */
function treinoErrosOrdenados() {
  var erros = (S.treino && S.treino.erros) || {};
  return Object.keys(erros).map(function (k) {
    var it = erros[k];
    var hits = it.hits || 0, misses = it.misses || 0;
    var recent = typeof it.recent === 'string' ? it.recent : '';
    var errRate = recent.length
      ? recent.split('').filter(function (c) { return c === '0'; }).length / recent.length
      : (hits + misses > 0 ? misses / (hits + misses) : 0);
    var streak = typeof it.streak === 'number' ? it.streak : 0;
    var avgMs = it.avgMs || 0;
    var fastMastered = (it.fastStreak || 0) >= TREINO_DOMINIO && streak >= TREINO_DOMINIO;
    var slow = !fastMastered && (it.slow === true || (avgMs >= TREINO_LENTO_MS && (it.msN || 0) >= 2));
    var pendente = (misses > 0 && streak < TREINO_DOMINIO) || slow;
    var score = errRate + (slow ? 0.25 + Math.min(1, Math.max(0, (avgMs - TREINO_LENTO_MS) / 4000)) * 0.5 : 0);
    return {
      itemKey: k,
      label: it.label || k,
      tipo: it.tipo || 'nota',
      hits: hits,
      misses: misses,
      lastMiss: it.lastMiss || '',
      clef: it.clef || null,
      recentPct: Math.round((1 - errRate) * 100),
      recentN: recent.length,
      streak: streak,
      avgMs: avgMs,
      slow: slow,
      pendente: pendente,
      score: score
    };
  }).filter(function (it) { return it.pendente; }).sort(function (a, b) {
    if (b.score !== a.score) return b.score - a.score;
    if (b.misses !== a.misses) return b.misses - a.misses;
    return String(b.lastMiss).localeCompare(String(a.lastMiss));
  });
}

function estatTreino() {
  var tr = S.treino || {};
  var resp = tr.totalRespondidas || 0;
  var ac = tr.totalAcertos || 0;
  var pct = resp > 0 ? Math.round((ac / resp) * 100) : 0;
  var sessoes = tr.sessoesConcluidas || 0;
  var erros = treinoErrosOrdenados().length;
  return { respondidas: resp, acertos: ac, pct: pct, sessoes: sessoes, erros: erros };
}

function corTopico(t) {
  var n = t && typeof t._i === 'number' ? t._i : 0;
  return 'cor-' + (n % 6);
}

/* ---------- Avisos e Anúncios ---------- */
var _toast = null;
function aviso(msg) {
  var el = $('#toast'); if (!el) return;
  el.textContent = msg; el.classList.add('visivel');
  clearTimeout(_toast);
  _toast = setTimeout(function () { el.classList.remove('visivel'); }, 3200);
}
function anunciar(msg) {
  var el = $('#anuncio');
  if (el) { el.textContent = ''; setTimeout(function () { el.textContent = msg; }, 30); }
}

/* ==========================================================================
   15-PROGRESSO — UNIDADES DE CONTEÚDO E PAINÉIS DE PROGRESSO
   ========================================================================== */
var MARCAVEIS = { p: 1, lista: 1, tabela: 1, destaque: 1, linha_tempo: 1, svg: 1 };
function blocoMarcavel(b) {
  if (!b) return false;
  if (b.marcar === false) return false;
  if (b.marcar === true) return true;
  return !!MARCAVEIS[b.t];
}
function chaveBloco(t, s, i) { var b = s.blocos[i]; return t.id + '/' + s.id + '#' + ((b && b.id) ? b.id : i); }
function chaveEnfases(t) { return t.id + '/#enfases'; }
function chavePegadinha(t, i) { return t.id + '/#pegadinha-' + i; }

var UNID = {};
var UNID_SECAO = {};
TOP.forEach(function (t) {
  var lista = [], secs = t.secoes || [];
  if (secs.length) {
    if (t.enfases && t.enfases.length) lista.push(chaveEnfases(t));
    secs.forEach(function (s) {
      var ks = [];
      (s.blocos || []).forEach(function (b, i) { if (blocoMarcavel(b)) ks.push(chaveBloco(t, s, i)); });
      UNID_SECAO[t.id + '/' + s.id] = ks;
      lista = lista.concat(ks);
    });
    (t.pegadinhas || []).forEach(function (p, i) { lista.push(chavePegadinha(t, i)); });
  }
  UNID[t.id] = lista;
});

function pctDe(n, total) {
  if (!total) return 0;
  if (n >= total) return 100;
  return Math.max(n > 0 ? 1 : 0, Math.min(99, Math.round(100 * n / total)));
}
function estatConteudo(topicos) {
  var total = 0, feitos = 0;
  (topicos || TOP).forEach(function (t) {
    (UNID[t.id] || []).forEach(function (k) { total++; if (S.blocos[k]) feitos++; });
  });
  var pct = pctDe(feitos, total);
  return { total: total, feitos: feitos, pct: pct, falta: total ? 100 - pct : 0 };
}
function estatCards(lista) {
  lista = lista || CARDS;
  var feitos = 0, dominados = 0;
  lista.forEach(function (c) {
    var e = S.cards[c.id];
    if (e && e.n > 0) feitos++;
    if (cardDominado(c.id)) dominados++;
  });
  return { total: lista.length, feitos: feitos, dominados: dominados, pct: pctDe(feitos, lista.length) };
}
function progressoTopico(t) {
  if ((UNID[t.id] || []).length) return estatConteudo([t]).pct;
  var c = estatCards(C_POR_TOPICO[t.id] || []);
  return pctDe(c.feitos, c.total);
}

function txtBlocos(feitos, total) { return feitos + ' de ' + total + (total === 1 ? ' bloco estudado' : ' blocos estudados'); }

function linhaProg(rot, pct, texto, chips, href) {
  var corpo = [
    h('span', { class: 'pp-rot', text: rot }),
    h('span', { class: 'pp-barra' },
      h('span', { class: 'medidor-barra', role: 'progressbar', 'aria-label': rot, 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(pct) },
        h('i', { style: 'width:' + pct + '%' })),
      h('span', { class: 'pp-pct', text: pct + '%' })),
    texto ? h('span', { class: 'pp-txt', text: texto }) : null,
    chips && chips.length ? h('span', { class: 'pp-chips' }, chips.map(function (c) { return h('span', { class: 'pp-chip ' + (c[2] || ''), text: c[0] + ' ' + c[1] }); })) : null
  ];
  return href ? h('a', { class: 'pp-linha', href: href }, corpo) : h('div', { class: 'pp-linha' }, corpo);
}

function painelProg(titulo, calcular) {
  var el = h('section', { class: 'painel-prog', 'aria-label': titulo });
  el._atualizar = function () {
    el.textContent = '';
    el.appendChild(h('p', { class: 'recursos-tit', text: titulo }));
    calcular().forEach(function (l) { if (l) el.appendChild(l); });
  };
  el._atualizar();
  return el;
}
function atualizarPaineis() { $$('.painel-prog').forEach(function (el) { if (el._atualizar) el._atualizar(); }); }

function linhaConteudoGeral(href) {
  var g = estatConteudo();
  return linhaProg('Conteúdo geral', g.pct, g.falta ? 'Faltam ' + g.falta + '% do conteúdo. ' + txtBlocos(g.feitos, g.total) + '.' : 'Todo o conteúdo estudado. ' + txtBlocos(g.feitos, g.total) + '.', null, href);
}
function linhaCards(lista, href) {
  var c = estatCards(lista);
  return linhaProg('Flashcards feitos', c.pct, c.feitos + ' de ' + c.total + (c.total === 1 ? ' carta avaliada' : ' cartas avaliadas'), [['Dominadas', c.dominados, 'ok']], href);
}
function linhaTreino(href) {
  var tr = estatTreino();
  var txt = tr.respondidas > 0
    ? tr.acertos + ' de ' + tr.respondidas + ' acertos · ' + plural(tr.sessoes, 'sessão concluída', 'sessões concluídas')
    : 'Nenhuma nota ou armadura avaliada ainda.';
  var chips = [['Acertos', tr.acertos, 'ok']];
  if (tr.erros > 0) chips.push(['Itens no caderno', tr.erros, 'no']);
  return linhaProg('Treino prático', tr.pct, txt, chips, href);
}

function painelGeral() {
  var ult = TOPO[S.cfg.ultimoTopico] || TOP[0];
  return painelProg('Seu progresso', function () {
    return [
      TEM.conteudo ? linhaConteudoGeral(ult ? hrefTopico(ult) : null) : null,
      TEM.cards ? linhaCards(CARDS, '#/cards') : null,
      TEM.treino ? linhaTreino('#/treino') : null
    ];
  });
}
function painelConteudoTopico(t) {
  var comConteudo = TOP.filter(function (x) { return (UNID[x.id] || []).length; }).length;
  return painelProg('Progresso do conteúdo', function () {
    var a = estatConteudo([t]);
    var linhas = [linhaProg('Este tópico', a.pct, txtBlocos(a.feitos, a.total) + '.')];
    if (comConteudo > 1) linhas.push(linhaConteudoGeral(null));
    return linhas;
  });
}
function painelCards(lista) { return painelProg('Progresso nos flashcards', function () { return [linhaCards(lista, null)]; }); }

/* ==========================================================================
   10-CONTEUDO — BLOCOS DIDÁTICOS, PÁGINA DE TÓPICO COM 4 ABAS E GLOSSÁRIO
   ========================================================================== */
var ROTULO_DESTAQUE = { info: 'Importante', atencao: 'Atenção', macete: 'Para lembrar', pegadinha: 'Pegadinha' };

function destaque(b) {
  var tipo = ROTULO_DESTAQUE[b.tipo] ? b.tipo : 'info';
  var corpo = b.itens && b.itens.length
    ? h('ul', { class: 'lista' }, b.itens.map(function (i) { return h('li', null, fmt(i)); }))
    : h('p', null, fmt(b.x));
  return h('aside', { class: 'destaque d-' + tipo },
    h('p', { class: 'destaque-rot' }, b.rotulo || ROTULO_DESTAQUE[tipo]), corpo);
}

function tabela(b) {
  var cols = b.colunas || [], linhas = b.linhas || [];
  var tb = h('table', { class: 'tab' + (cols.length >= 3 ? ' empilhar' : '') });
  tb.appendChild(h('thead', null, h('tr', null, cols.map(function (c) { return h('th', { scope: 'col' }, fmt(c)); }))));
  var corpo = h('tbody');
  linhas.forEach(function (r) {
    var tr = h('tr');
    r.forEach(function (c, i) { tr.appendChild(h('td', { 'data-l': limpo(cols[i]) }, fmt(c))); });
    corpo.appendChild(tr);
  });
  tb.appendChild(corpo);
  return h('figure', { class: 'tabela-fig' },
    b.titulo ? h('figcaption', { class: 'tab-tit' }, fmt(b.titulo)) : null,
    h('div', { class: 'tabela-wrap', tabindex: '0', role: 'region', 'aria-label': limpo(b.titulo) || 'Tabela' }, tb));
}

function figura(b) {
  if (b.pauta && window.PianoModules && typeof window.PianoModules.renderStaffFigure === 'function') {
    var fig = window.PianoModules.renderStaffFigure(b.pauta);
    return h('figure', { class: 'figura' },
      h('div', { class: 'svg-caixa svg-caixa-pauta', role: 'group', 'aria-label': b.titulo ? limpo(b.titulo) : 'Figura' }, fig),
      (b.titulo || b.legenda) ? h('figcaption', null, b.titulo ? h('strong', { text: b.titulo + (b.legenda ? '. ' : '') }) : null, b.legenda ? fmt(b.legenda) : null) : null);
  }
  var svg = svgSeguro(b.svg || '');
  if (!svg) return null;
  if (b.titulo) svg.setAttribute('aria-label', limpo(b.titulo));
  var vb = (svg.getAttribute('viewBox') || '').split(/[\s,]+/).map(Number);
  if (vb.length === 4 && vb[2] > 420) svg.style.minWidth = Math.min(vb[2], 600) + 'px';
  if (vb.length === 4 && vb[2] > 0) svg.style.maxWidth = Math.max(Math.round(vb[2] * 1.5), 320) + 'px';
  return h('figure', { class: 'figura' },
    h('div', { class: 'svg-caixa', tabindex: '0', role: 'group', 'aria-label': b.titulo ? limpo(b.titulo) : 'Figura' }, svg),
    (b.titulo || b.legenda) ? h('figcaption', null, b.titulo ? h('strong', { text: b.titulo + (b.legenda ? '. ' : '') }) : null, b.legenda ? fmt(b.legenda) : null) : null);
}

function bloco(b) {
  switch (b.t) {
    case 'p': return h('p', null, fmt(b.x));
    case 'h3': return h('h3', null, fmt(b.x));
    case 'lista': return h(b.ordenada ? 'ol' : 'ul', { class: 'lista' }, (b.itens || []).map(function (i) { return h('li', null, fmt(i)); }));
    case 'tabela': return tabela(b);
    case 'destaque': return destaque(b);
    case 'svg': return figura(b);
  }
  return null;
}

function abasDoTopico(t) {
  var abas = [];
  if ((t.secoes || []).length) abas.push(['conteudo', 'Conteúdo']);
  var nc = (C_POR_TOPICO[t.id] || []).length;
  if (TEM.cards && nc) abas.push(['cards', 'Flashcards', nc]);
  abas.push(['treino', 'Treino Prático']);
  if (t.ferramenta && FERRAMENTA_POR_ID[t.ferramenta]) abas.push(['ferramenta', 'Ferramenta Interativa']);
  return abas;
}

function montarFerramentaEmContainer(container, toolId) {
  if (window.PianoModules && typeof window.PianoModules.renderTool === 'function') {
    window.PianoModules.renderTool(container, toolId);
  } else {
    container.appendChild(h('div', { class: 'vazio-caixa' },
      h('p', { text: 'Módulo interativo em carregamento. Tente atualizar a rota.' })));
  }
}

function montarTreinoEmContainer(container, options) {
  if (window.PianoModules && typeof window.PianoModules.renderTraining === 'function') {
    window.PianoModules.renderTraining(container, options || {});
  } else {
    container.appendChild(h('div', { class: 'vazio-caixa' },
      h('p', { text: 'Módulo de treino prático em carregamento.' })));
  }
}

function vTopico(m, r) {
  var t = TOPO[r.p[1]];
  if (!t) {
    m.appendChild(h('div', { class: 'pagina' }, h('h1', { text: 'Tópico não encontrado' }), h('a', { class: 'btn', href: '#/' }, 'Voltar ao início')));
    return;
  }
  S.cfg.ultimoTopico = t.id; salvar();
  var abas = abasDoTopico(t);
  var aba = r.p[2];
  if (!abas.some(function (a) { return a[0] === aba; })) aba = abas.length ? abas[0][0] : 'conteudo';
  var base = '#/topico/' + encodeURIComponent(t.id) + '/';

  var pagina = h('div', { class: 'pagina topico ' + corTopico(t) });
  pagina.appendChild(h('header', { class: 'cabeca' },
    h('span', { class: 'cabeca-num', 'aria-hidden': 'true', text: t.numero || (t._i + 1) }),
    h('div', null,
      h('p', { class: 'sobre', text: 'Tópico ' + (t.numero || (t._i + 1)) + ' de ' + TOP.length }),
      h('h1', { text: t.titulo }),
      t.resumo ? h('p', { class: 'resumo' }, fmt(t.resumo)) : null)));

  if (abas.length > 1) {
    pagina.appendChild(h('nav', { class: 'abas', 'aria-label': 'Seções do tópico' }, abas.map(function (a) {
      return h('a', { href: base + a[0], 'aria-current': a[0] === aba ? 'page' : null },
        a[1], a[2] ? h('span', { class: 'aba-n', text: a[2] }) : null);
    })));
  }
  var corpo = h('div', { class: 'aba-corpo' });
  pagina.appendChild(corpo);
  m.appendChild(pagina);

  if (aba === 'conteudo') {
    conteudoTopico(corpo, t, r);
  } else if (aba === 'cards') {
    cardsUI(corpo, { topico: t.id, categoria: r.q.cat || null, chave: 'cards|' + t.id, modo: r.q.m || 'devidos', base: base + 'cards' });
  } else if (aba === 'treino') {
    var ini = t.treinoInicial || {};
    montarTreinoEmContainer(corpo, {
      initialMode: r.q.mode || ini.mode || 'teclado',
      initialClef: r.q.clef || ini.clef || 'grand',
      focusErrors: r.q.focus === 'errors',
      drillItem: r.q.item || null,
      topicId: t.id
    });
  } else if (aba === 'ferramenta' && t.ferramenta) {
    montarFerramentaEmContainer(corpo, t.ferramenta);
  }

  var prox = TOP[t._i + 1];
  if (prox) {
    pagina.appendChild(h('div', { class: 'rodape-topico' },
      h('a', { class: 'btn primario', href: '#/topico/' + encodeURIComponent(prox.id) + '/' + aba },
        'Próximo tópico: ' + limpo(prox.titulo), ic('seta'))));
  }
}

function unidade(conteudo, chave, grupo) {
  var caixa = h('div', { class: 'bloco-m' });
  var botao = h('button', { class: 'btn pequeno fantasma estudei', type: 'button' });
  var ctl = {
    chave: chave,
    pintar: function () {
      var ok = !!S.blocos[chave];
      caixa.classList.toggle('estudado', ok);
      botao.setAttribute('aria-pressed', ok ? 'true' : 'false');
      botao.textContent = '';
      botao.appendChild(ic(ok ? 'check' : 'circulo'));
      botao.appendChild(document.createTextNode(ok ? 'Estudado' : 'Marcar como estudado'));
    }
  };
  botao.addEventListener('click', function () {
    if (S.blocos[chave]) delete S.blocos[chave]; else S.blocos[chave] = 1;
    salvar(); ctl.pintar();
    if (grupo && grupo.aoMudar) grupo.aoMudar();
    atualizarNav();
  });
  ctl.pintar();
  if (grupo) grupo.itens.push(ctl);
  caixa.appendChild(conteudo);
  caixa.appendChild(h('div', { class: 'bloco-m-rodape' }, botao));
  return caixa;
}

function conteudoTopico(raiz, t, r) {
  var secs = t.secoes || [];
  var marcar = secs.length > 0;
  if (marcar) raiz.appendChild(painelConteudoTopico(t));
  if (t.enfases && t.enfases.length) {
    var caixaEnf = h('section', { class: 'enfases' },
      h('h2', { text: 'Pontos essenciais' }),
      h('ul', { class: 'lista' }, t.enfases.map(function (e) {
        return h('li', null, e.titulo ? h('strong', { text: limpo(e.titulo) + '. ' }) : null, fmt(e.detalhe));
      })));
    raiz.appendChild(marcar ? unidade(caixaEnf, chaveEnfases(t), null) : caixaEnf);
  }
  if (secs.length > 1) {
    raiz.appendChild(h('nav', { class: 'indice', 'aria-label': 'Nesta página' }, secs.map(function (s) {
      return h('a', {
        href: '#sec-' + s.id,
        onclick: function (ev) {
          ev.preventDefault();
          var alvo = document.getElementById('sec-' + s.id);
          if (alvo) alvo.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
        }
      }, limpo(s.titulo));
    })));
  }
  secs.forEach(function (s) {
    var grupo = { itens: [], aoMudar: null };
    var corpo = (s.blocos || []).map(function (b, i) {
      var el = bloco(b);
      return el && blocoMarcavel(b) ? unidade(el, chaveBloco(t, s, i), grupo) : el;
    });
    var rodape = h('div', { class: 'secao-rodape' });
    if (grupo.itens.length) {
      var todos = h('button', { class: 'btn pequeno fantasma estudei', type: 'button' });
      var cont = h('span', { class: 'sec-cont' });
      grupo.aoMudar = function () {
        var n = grupo.itens.filter(function (c) { return S.blocos[c.chave]; }).length, tot = grupo.itens.length;
        var ok = n === tot;
        todos.setAttribute('aria-pressed', ok ? 'true' : 'false');
        todos.textContent = '';
        todos.appendChild(ic(ok ? 'check' : 'circulo'));
        todos.appendChild(document.createTextNode(ok ? 'Seção estudada' : 'Marcar a seção inteira'));
        cont.textContent = txtBlocos(n, tot);
      };
      todos.addEventListener('click', function () {
        var ok = grupo.itens.every(function (c) { return S.blocos[c.chave]; });
        grupo.itens.forEach(function (c) { if (ok) delete S.blocos[c.chave]; else S.blocos[c.chave] = 1; c.pintar(); });
        salvar(); grupo.aoMudar(); atualizarNav();
      });
      grupo.aoMudar();
      rodape.appendChild(todos); rodape.appendChild(cont);
    }
    raiz.appendChild(h('section', { class: 'secao', id: 'sec-' + s.id },
      h('h2', null, fmt(s.titulo)),
      corpo,
      rodape));
  });

  if (t.pegadinhas && t.pegadinhas.length) {
    raiz.appendChild(h('section', { class: 'secao', id: 'sec-pegadinhas' },
      h('h2', { text: 'Erros comuns e armadilhas' }),
      t.pegadinhas.map(function (p, i) {
        var cx = h('div', { class: 'pegadinha' },
          h('p', null, h('strong', { class: 'rot-erro', text: 'Armadilha: ' }), fmt(p.armadilha)),
          h('p', null, h('strong', { class: 'rot-ok', text: 'O que vale: ' }), fmt(p.verdade)));
        return marcar ? unidade(cx, chavePegadinha(t, i), null) : cx;
      })));
  }

  if (r.q.sec) {
    setTimeout(function () {
      var alvo = document.getElementById('sec-' + r.q.sec);
      if (alvo) alvo.scrollIntoView({ block: 'start' });
    }, 50);
  }
}

/* ---------- Glossário ---------- */
function vGlossario(m) {
  var itens = GLOS.slice().sort(function (a, b) { return a.termo.localeCompare(b.termo, 'pt-BR'); });
  var lista = h('dl', { class: 'glossario' });
  var vazio = h('p', { class: 'vazio', hidden: true, text: 'Nenhum termo encontrado.' });
  var busca = h('input', { type: 'search', class: 'campo', placeholder: 'Filtrar termos musicais', 'aria-label': 'Filtrar termos do glossário', autocomplete: 'off' });
  function desenhar() {
    var q = norm(busca.value.trim()), n = 0;
    lista.textContent = '';
    itens.forEach(function (i) {
      if (q && norm(i.termo + ' ' + i.definicao).indexOf(q) < 0) return;
      n++;
      lista.appendChild(h('div', { class: 'gl-item' }, h('dt', null, fmt(i.termo)), h('dd', null, fmt(i.definicao))));
    });
    vazio.hidden = n > 0;
  }
  busca.addEventListener('input', desenhar);
  m.appendChild(h('div', { class: 'pagina' },
    h('header', { class: 'cabeca-simples' }, h('h1', { text: 'Glossário Musical' }), h('p', { class: 'resumo', text: plural(itens.length, 'termo', 'termos') + ' para consulta rápida.' })),
    busca, lista, vazio));
  desenhar();
}

/* ==========================================================================
   20-CARDS — FLASHCARDS CATEGORIZADOS (COM PAUTA VISUAL) E REPETIÇÃO ESPAÇADA
   ========================================================================== */
var SESS = {};
var TECLAS = null;
var TIMERS = [];

function filtrarBaseCards(topico, categoria) {
  return CARDS.filter(function (c) {
    if (topico && c.topico !== topico) return false;
    if (categoria && c.categoria !== categoria) return false;
    return true;
  });
}

function filaCards(topico, categoria, modo) {
  var base = filtrarBaseCards(topico, categoria);
  if (modo === 'todos') return base.slice();
  if (modo === 'erros') return cardsErrados(base);
  return cardsDevidos(base);
}

function vCards(m, r) {
  var pagina = h('div', { class: 'pagina pagina-cards' });
  pagina.appendChild(h('header', { class: 'cabeca-compacta' },
    h('h1', { text: 'Flashcards' })));
  var corpo = h('div');
  pagina.appendChild(corpo);
  m.appendChild(pagina);
  cardsUI(corpo, {
    topico: r.q.t || null,
    categoria: r.q.cat || null,
    chave: 'cards|global',
    modo: r.q.m || 'devidos',
    base: '#/cards',
    global: true
  });
}

function cardsUI(raiz, o) {
  var tid = o.topico || null;
  var cat = o.categoria || null;
  var base = filtrarBaseCards(tid, cat);
  var modos = [
    ['devidos', 'Para hoje', cardsDevidos(base).length],
    ['todos', 'Todos', base.length],
    ['erros', 'Errei', cardsErrados(base).length]
  ];
  var modo = modos.some(function (x) { return x[0] === o.modo; }) ? o.modo : 'devidos';
  function href(md, t, ct) {
    var ps = ['m=' + encodeURIComponent(md)];
    if (o.global && t) ps.push('t=' + encodeURIComponent(t));
    if (ct) ps.push('cat=' + encodeURIComponent(ct));
    return o.base + '?' + ps.join('&');
  }

  var barra = h('div', { class: 'barra-filtros' });
  if (o.global && TOP.length > 1) {
    var selTop = h('select', {
      class: 'campo',
      'aria-label': 'Filtrar por tópico',
      onchange: function () { ir(href(modo, selTop.value, cat)); }
    },
      h('option', { value: '', text: 'Todos os tópicos' }),
      TOP.map(function (t) {
        return h('option', { value: t.id, selected: t.id === tid ? true : null, text: limpo(t.titulo) });
      }));
    barra.appendChild(selTop);
  }

  var catsDisp = CARD_CATEGORIAS.filter(function (x) {
    return filtrarBaseCards(tid, x[0]).length > 0;
  });
  if (catsDisp.length > 1 || cat) {
    var selCat = h('select', {
      class: 'campo',
      'aria-label': 'Filtrar por categoria',
      onchange: function () { ir(href(modo, tid, selCat.value)); }
    },
      h('option', { value: '', text: 'Todas as categorias' }),
      CARD_CATEGORIAS.map(function (x) {
        var qtd = filtrarBaseCards(tid, x[0]).length;
        return qtd ? h('option', { value: x[0], selected: x[0] === cat ? true : null, text: x[1] + ' (' + qtd + ')' }) : null;
      }));
    barra.appendChild(selCat);
  }

  barra.appendChild(h('div', { class: 'seg', role: 'group', 'aria-label': 'Quais cartas estudar' }, modos.map(function (x) {
    return h('a', { class: 'seg-b', href: href(x[0], tid, cat), 'aria-current': x[0] === modo ? 'true' : null },
      x[1], h('span', { class: 'seg-n', text: x[2] }));
  })));

  raiz.appendChild(painelCards(base));
  raiz.appendChild(barra);

  var area = h('div', { class: 'cards-area' });
  raiz.appendChild(area);

  var fila = filaCards(tid, cat, modo).map(function (c) { return c.id; });
  var chaveSes = o.chave + '|' + (cat || 'all') + '|' + modo;
  var assin = fila.join(',');
  var ses = SESS[chaveSes];
  if (!ses || ses.assin !== assin) {
    ses = SESS[chaveSes] = { assin: assin, fila: fila, pos: 0, virado: false, notas: [0, 0, 0, 0], reins: {} };
  }

  function virar() { ses.virado = !ses.virado; desenhar(); }
  function nota(n) {
    if (!ses.virado) return;
    var id = ses.fila[ses.pos];
    avaliarCard(id, n);
    ses.notas[n]++;
    if (n === 0 && (ses.reins[id] || 0) < 2) {
      ses.reins[id] = (ses.reins[id] || 0) + 1;
      ses.fila.splice(Math.min(ses.pos + 4, ses.fila.length), 0, id);
    }
    ses.pos++; ses.virado = false;
    atualizarNav(); atualizarPaineis(); desenhar();
  }

  function desenhar() {
    area.textContent = '';
    TECLAS = null;
    if (!ses.fila.length) {
      var msg = modo === 'devidos' ? 'Nenhuma carta para hoje neste filtro. Você está em dia com a revisão.'
        : modo === 'erros' ? 'Nenhuma carta marcada como errada na última avaliação.'
          : 'Não há flashcards neste filtro.';
      area.appendChild(h('div', { class: 'vazio-caixa' }, h('p', { text: msg }),
        modo !== 'todos' && base.length ? h('a', { class: 'btn', href: href('todos', tid, cat) }, 'Estudar todas as cartas') : null));
      return;
    }
    if (ses.pos >= ses.fila.length) { resumo(); return; }

    var c = C_POR_ID[ses.fila[ses.pos]];
    var total = ses.fila.length;
    area.appendChild(h('div', { class: 'medidor' },
      h('span', { text: 'Carta ' + (ses.pos + 1) + ' de ' + total }),
      h('span', { class: 'medidor-barra' }, h('i', { style: 'width:' + Math.round(100 * ses.pos / total) + '%' })),
      h('button', { class: 'link', type: 'button', onclick: function () { reiniciar(); } }, 'Recomeçar')));

    var t = TOPO[c.topico];
    var staffBox = null;
    if (c.staffNote) {
      var svgEl = (window.PianoModules && typeof window.PianoModules.renderFlashcardStaffSvg === 'function')
        ? window.PianoModules.renderFlashcardStaffSvg(c.staffNote)
        : null;
      if (svgEl) {
        staffBox = h('div', { class: 'fc-staff-wrap' }, svgEl);
      } else {
        staffBox = h('div', { class: 'fc-staff-wrap' },
          h('p', { class: 'nota', text: 'Pauta visual (' + (c.staffNote.clef === 'bass' ? 'Clave de Fá' : 'Clave de Sol') + ') em carregamento.' }));
      }
    }

    var carta = h('button', {
      class: 'carta ' + (t ? corTopico(t) : '') + (ses.virado ? ' virada' : ''),
      type: 'button',
      'aria-pressed': ses.virado ? 'true' : 'false',
      'aria-label': ses.virado ? 'Resposta mostrada' : 'Virar a carta para ver a resposta',
      onclick: virar
    },
      h('span', { class: 'carta-meta' },
        o.global && t ? h('span', { class: 'carta-topico', text: limpo(t.titulo) }) : null,
        c.categoria ? h('span', { class: 'carta-cat', text: CAT_ROTULO[c.categoria] || c.categoria }) : null),
      h('span', { class: 'carta-rot', text: 'Pergunta' }),
      h('span', { class: 'carta-frente' }, fmt(c.frente)),
      staffBox,
      ses.virado ? h('span', { class: 'carta-verso' },
        h('span', { class: 'carta-rot resp', text: 'Resposta' }),
        h('span', { class: 'carta-txt' }, fmt(c.verso)),
        c.dica ? h('span', { class: 'carta-dica' }, h('strong', { text: 'Para lembrar: ' }), fmt(c.dica)) : null) : null,
      ses.virado ? null : h('span', { class: 'carta-aviso', text: 'Toque na carta para ver a resposta' }));

    area.appendChild(carta);

    if (!ses.virado) {
      area.appendChild(h('div', { class: 'acoes-cartas' }, h('button', { class: 'btn primario grande', type: 'button', onclick: virar }, 'Ver resposta')));
    } else {
      var nomes = [['Errei', 'perigo'], ['Difícil', 'fantasma'], ['Bom', 'fantasma'], ['Fácil', 'fantasma']];
      area.appendChild(h('div', { class: 'acoes-cartas avaliar', role: 'group', 'aria-label': 'Como foi?' }, nomes.map(function (x, i) {
        return h('button', { class: 'btn grande ' + x[1], type: 'button', onclick: function () { nota(i); } },
          h('span', { class: 'av-t', text: x[0] }), h('span', { class: 'av-d', text: dicaIntervalo(c.id, i) }));
      })));
    }
    area.appendChild(h('p', { class: 'dica-teclado', text: 'Teclado: espaço vira a carta · 1 errei · 2 difícil · 3 bom · 4 fácil' }));

    TECLAS = function (e) {
      if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); virar(); }
      else if (ses.virado && '1234'.indexOf(e.key) >= 0 && e.key) nota(+e.key - 1);
    };
    var alvo = ses.virado ? $('.avaliar .btn', area) : null;
    if (alvo) alvo.focus({ preventScroll: true });
  }

  function reiniciar() {
    delete SESS[chaveSes];
    ir(location.hash);
  }

  function resumo() {
    var n = ses.notas, t = n[0] + n[1] + n[2] + n[3];
    area.appendChild(h('div', { class: 'fim' },
      h('p', { class: 'fim-num', text: t }),
      h('p', { class: 'resumo', text: 'avaliações nesta sessão.' }),
      h('div', { class: 'placar' },
        [['Errei', n[0]], ['Difícil', n[1]], ['Bom', n[2]], ['Fácil', n[3]]].map(function (x) { return h('div', null, h('strong', { text: x[1] }), h('span', { text: x[0] })); })),
      h('div', { class: 'linha-botoes' },
        n[0] ? h('a', { class: 'btn primario', href: href('erros', tid, cat) }, 'Rever as que errei') : null,
        h('button', { class: 'btn fantasma', type: 'button', onclick: reiniciar }, 'Estudar de novo'),
        h('a', { class: 'btn fantasma', href: '#/treino' }, 'Ir para o Treino Prático'))));
    anunciar('Sessão de flashcards concluída.');
  }

  desenhar();
}

/* ==========================================================================
   TREINO PRÁTICO E CADERNO DE ERROS COMBINADO
   ========================================================================== */
function vTreino(m, r) {
  var pagina = h('div', { class: 'pagina pagina-treino' });
  var palco = h('div');
  pagina.appendChild(palco);
  m.appendChild(pagina);
  montarTreinoEmContainer(palco, {
    initialMode: r.q.mode || null,
    initialClef: r.q.clef || null,
    focusErrors: r.q.focus === 'errors',
    drillItem: r.q.item || null
  });
}

/** Cor de uma nota fraca: vermelho abaixo de 50% de precisão recente, âmbar para o resto. */
function corFraqueza(it) { return it.recentPct < 50 ? 'no' : 'warn'; }

function notaDoItem(key) {
  var m = String(key || '').match(/^(?:(sol|fa):)?([A-G][#b]?-?\d)$/);
  return m ? { clef: m[1] === 'fa' ? 'bass' : (m[1] === 'sol' ? 'treble' : null), nota: m[2] } : null;
}

/** Mapa de fraquezas: as notas fracas desenhadas na pauta em que foram lidas. */
function mapaFraquezas(itens, limite, titulo, texto) {
  if (!itens.length || !window.PianoModules || typeof window.PianoModules.renderNoteRow !== 'function') return null;
  var porClave = { treble: [], bass: [] };
  itens.forEach(function (it) {
    var n = notaDoItem(it.itemKey);
    if (!n) return;
    var c = n.clef || (/-?\d$/.test(n.nota) && parseInt(n.nota.slice(-1), 10) >= 4 ? 'treble' : 'bass');
    porClave[c].push({ nota: n.nota, cor: corFraqueza(it), rotulo: it.slow && it.recentPct >= 50 ? 'lenta' : it.recentPct + '%', it: it });
  });
  var sec = h('section', { class: 'mapa-fraquezas' },
    h('h2', { text: titulo || 'Mapa de fraquezas' }),
    h('p', { class: 'nota', text: texto || 'Cada nota fraca na pauta em que você a leu. Vermelho: menos de 50% de acerto recente. Âmbar: acerta pouco ou demora.' }));
  var grade = h('div', { class: 'mapa-pautas' });
  var algum = false;
  ['treble', 'bass'].forEach(function (c) {
    var lista = porClave[c];
    if (!lista.length) return;
    algum = true;
    var ordem = lista.slice(0, limite || 12).sort(function (a, b) { return passoNota(a.nota) - passoNota(b.nota); });
    var fig = h('div', { class: 'mapa-pauta' });
    fig.appendChild(h('p', { class: 'mapa-tit', text: c === 'bass' ? 'Clave de Fá' : 'Clave de Sol' }));
    fig.appendChild(window.PianoModules.renderNoteRow({ clave: c, notas: ordem, legenda: 'Notas fracas na ' + (c === 'bass' ? 'clave de Fá' : 'clave de Sol') }));
    grade.appendChild(fig);
  });
  if (algum) sec.appendChild(grade);
  return algum ? sec : null;
}

function passoNota(n) {
  var m = String(n).match(/^([A-G])[#b]?(-?\d)$/);
  if (!m) return 0;
  return (parseInt(m[2], 10) - 4) * 7 + 'CDEFGAB'.indexOf(m[1]);
}

function vErros(m) {
  var pagina = h('div', { class: 'pagina' });
  m.appendChild(pagina);

  function render() {
    pagina.textContent = '';
    var cs = cardsErrados();
    var trErros = treinoErrosOrdenados();

    pagina.appendChild(h('header', { class: 'cabeca-simples' },
      h('h1', { text: 'Caderno de Erros' }),
      h('p', { class: 'resumo', text: 'Reúne os flashcards marcados como errados e as notas ou armaduras com maior taxa de erro no treino prático.' })));


    if (!cs.length && !trErros.length) {
      pagina.appendChild(h('div', { class: 'vazio-caixa' },
        h('p', { text: 'Nenhum erro pendente no momento. Excelente desempenho!' }),
        h('div', { class: 'linha-botoes', style: 'justify-content:center;' },
          h('a', { class: 'btn primario', href: '#/treino' }, 'Abrir Treino Prático'),
          h('a', { class: 'btn fantasma', href: '#/cards' }, 'Revisar Flashcards'))));
      return;
    }

    var trNotas = trErros.filter(function (it) { return it.tipo === 'nota'; });
    var trArm = trErros.filter(function (it) { return it.tipo === 'armadura'; });
    pagina.appendChild(h('div', { class: 'linha-botoes' },
      trNotas.length ? h('a', { class: 'btn primario', href: '#/treino?focus=errors&mode=teclado' }, 'Treinar Notas Mais Erradas (' + trNotas.length + ')', ic('seta')) : null,
      trArm.length ? h('a', { class: 'btn fantasma', href: '#/treino?focus=errors&mode=armaduras' }, 'Revisar armaduras (' + trArm.length + ')') : null,
      cs.length ? h('a', { class: 'btn fantasma', href: '#/cards?m=erros' }, 'Rever ' + plural(cs.length, 'flashcard errado', 'flashcards errados')) : null));

    var mapa = mapaFraquezas(trNotas);
    if (mapa) pagina.appendChild(mapa);

    if (trErros.length) {
      pagina.appendChild(h('section', { class: 'erros-grupo' },
        h('h2', { text: 'Itens fracos no treino prático (' + trErros.length + ')' }),
        h('p', { class: 'nota', text: 'Ordenados pela precisão nas últimas ' + TREINO_RECENTES + ' tentativas e pelo tempo de resposta. Um item sai daqui depois de ' + TREINO_DOMINIO + ' acertos seguidos em ritmo normal.' }),
        h('div', { class: 'erro-treino-lista' }, trErros.map(function (it) {
          var faltam = Math.max(0, TREINO_DOMINIO - it.streak);
          var modo = it.tipo === 'armadura' ? 'armaduras' : 'teclado';
          return h('div', { class: 'erro-treino-card' + (it.recentPct < 50 ? ' erro-forte' : '') },
            h('div', { class: 'erro-treino-info' },
              h('span', { class: 'erro-treino-titulo', text: it.label }),
              h('div', { class: 'erro-treino-stats' },
                h('span', { class: 'chip', text: it.tipo === 'armadura' ? 'Armadura de clave' : (it.clef === 'bass' ? 'Clave de Fá' : (it.clef === 'treble' ? 'Clave de Sol' : 'Nota na pauta')) }),
                h('span', { class: 'chip ' + (it.recentPct < 50 ? 'chip-erro' : 'chip-aviso'), text: 'Precisão recente: ' + it.recentPct + '%' }),
                it.avgMs ? h('span', { class: 'chip' + (it.slow ? ' chip-aviso' : ''), text: (it.slow ? 'Lenta · ' : '') + (it.avgMs / 1000).toFixed(1).replace('.', ',') + ' s' }) : null,
                h('span', { class: 'chip', text: plural(it.misses, 'erro', 'erros') + ' · ' + plural(it.hits, 'acerto', 'acertos') }),
                faltam > 0 && it.misses > 0 ? h('span', { class: 'chip chip-ok', text: 'Faltam ' + plural(faltam, 'acerto seguido', 'acertos seguidos') }) : null)),
            h('div', { class: 'linha-botoes', style: 'margin:0;' },
              h('a', {
                class: 'btn pequeno primario',
                href: '#/treino?focus=errors&mode=' + modo + '&item=' + encodeURIComponent(it.itemKey)
              }, 'Treinar'),
              h('button', {
                class: 'btn pequeno fantasma',
                type: 'button',
                onclick: function () {
                  if (S.treino && S.treino.erros && S.treino.erros[it.itemKey]) {
                    delete S.treino.erros[it.itemKey];
                    salvar();
                    atualizarNav();
                    atualizarPaineis();
                    render();
                    aviso('Item marcado como resolvido.');
                  }
                }
              }, 'Dar como resolvido')));
        }))));
    }

    if (cs.length) {
      pagina.appendChild(h('section', { class: 'erros-grupo' },
        h('h2', { text: 'Flashcards Marcados como Errei (' + cs.length + ')' }),
        h('div', { class: 'erro-card-lista' }, cs.map(function (c) {
          var t = TOPO[c.topico];
          return h('div', { class: 'erro-card-item' },
            h('div', { class: 'carta-meta', style: 'margin-bottom:.35rem;' },
              t ? h('span', { class: 'carta-topico', text: limpo(t.titulo) }) : null,
              c.categoria ? h('span', { class: 'carta-cat', text: CAT_ROTULO[c.categoria] || c.categoria }) : null),
            h('strong', null, fmt(c.frente)),
            h('p', { class: 'nota', style: 'margin:0;' }, fmt(c.verso)));
        }))));
    }
  }

  render();
}

/* ==========================================================================
   40-SHELL — INÍCIO, NAVEGAÇÃO, BUSCA, BACKUP, TEMA E ROTEADOR
   ========================================================================== */
var ROTA = { v: 'inicio', p: [], q: {} };
var ACENTOS = ['azul', 'verde', 'violeta', 'vinho', 'ambar', 'teal'];

function ir(destino) { if (location.hash === destino) rota(); else location.hash = destino; }
function contarDevidos() { return TEM.cards ? cardsDevidos().length : 0; }
function contarErros() { return (TEM.cards ? cardsErrados().length : 0) + treinoErrosOrdenados().length; }
function hrefTopico(t, aba) { return '#/topico/' + encodeURIComponent(t.id) + (aba ? '/' + aba : ''); }

function cartaoTopico(t) {
  var p = progressoTopico(t), nc = (C_POR_TOPICO[t.id] || []).length;
  var info = [];
  if ((t.secoes || []).length) info.push(plural(t.secoes.length, 'seção', 'seções'));
  if (nc) info.push(plural(nc, 'carta', 'cartas'));
  if (t.ferramenta && FERRAMENTA_POR_ID[t.ferramenta]) info.push('ferramenta interativa');
  return h('a', { class: 'topico-cartao ' + corTopico(t), href: hrefTopico(t) },
    h('span', { class: 'tc-num', 'aria-hidden': 'true', text: t.numero || (t._i + 1) }),
    h('span', { class: 'tc-corpo' },
      h('span', { class: 'tc-tit' }, fmt(t.titulo)),
      t.resumo ? h('span', { class: 'tc-res' }, fmt(t.resumo)) : null,
      h('span', { class: 'tc-info', text: info.join(' · ') }),
      h('span', { class: 'tc-prog' },
        h('span', { class: 'medidor-barra' }, h('i', { style: 'width:' + p + '%' })),
        h('span', { class: 'tc-pct', text: p + '%' }))));
}

function saudacao() {
  var hr = new Date().getHours();
  return hr < 5 ? 'Boa noite' : hr < 12 ? 'Bom dia' : hr < 18 ? 'Boa tarde' : 'Boa noite';
}

function atalhoInicio(href, icone, titulo, valor, detalhe, destaque) {
  return h('a', { class: 'atalho' + (destaque ? ' atalho-destaque' : ''), href: href },
    h('span', { class: 'atalho-ic' }, ic(icone)),
    h('span', { class: 'atalho-corpo' },
      h('span', { class: 'atalho-tit', text: titulo }),
      detalhe ? h('span', { class: 'atalho-det', text: detalhe }) : null),
    valor !== null && valor !== undefined ? h('span', { class: 'atalho-valor', text: valor }) : null);
}

function vInicio(m) {
  var pagina = h('div', { class: 'pagina inicio' });
  var ce = contarErros(), dv = contarDevidos(), tr = estatTreino();
  var ult = TOPO[S.cfg.ultimoTopico] || TOP[0];

  pagina.appendChild(h('header', { class: 'inicio-cabeca' },
    h('p', { class: 'inicio-saud', text: saudacao() }),
    h('h1', { text: 'O que vamos praticar hoje?' })));

  // Cartão principal: começar o treino ou continuar o estudo
  var heroAcoes = h('div', { class: 'linha-botoes' },
    h('a', { class: 'btn primario grande', href: '#/treino' }, ic('checar'), 'Começar treino'),
    ult ? h('a', { class: 'btn fantasma grande', href: hrefTopico(ult) }, ic('livro'), 'Continuar estudo') : null,
    h('button', {
      id: 'btn-instalar-home',
      class: 'btn fantasma grande',
      type: 'button',
      hidden: !podeInstalarDireto(),
      onclick: acionarInstalacao
    }, ic('baixar'), 'Instalar app'));
  pagina.appendChild(h('section', { class: 'hero hero-app' },
    h('div', { class: 'hero-txt' },
      h('p', { class: 'sobre', text: 'Treino rápido' }),
      h('h2', { class: 'hero-tit', text: 'Leia a nota e toque no teclado' }),
      h('p', { class: 'resumo', text: ult ? 'Último tópico: ' + (ult.curto || limpo(ult.titulo)) + ' · ' + progressoTopico(ult) + '% estudado.' : 'Pauta, teclado na tela ou piano MIDI pelo cabo USB.' }),
      heroAcoes)));

  // Atalhos com números (substituem os cartões de estatística)
  var atalhos = h('div', { class: 'atalhos' });
  if (TEM.cards) atalhos.appendChild(atalhoInicio('#/cards', 'cartas', 'Flashcards', String(dv), dv ? 'para revisar hoje' : 'em dia', dv > 0));
  if (TEM.treino) atalhos.appendChild(atalhoInicio('#/treino', 'alvo', 'Precisão no treino', tr.respondidas > 0 ? tr.pct + '%' : '—', tr.respondidas > 0 ? plural(tr.respondidas, 'nota avaliada', 'notas avaliadas') : 'pronto para começar'));
  if (TEM.erros) atalhos.appendChild(atalhoInicio(ce ? '#/treino?focus=errors' : '#/erros', 'caderno', 'Caderno de erros', String(ce), ce ? 'toque para reforçar' : 'nada pendente', ce > 0));
  pagina.appendChild(atalhos);

  pagina.appendChild(painelGeral());

  // As 3 notas mais fracas, desenhadas na pauta, com atalho para revisá-las
  var fracas = TEM.treino ? treinoErrosOrdenados().filter(function (it) { return it.tipo === 'nota'; }).slice(0, 3) : [];
  var mini = fracas.length ? mapaFraquezas(fracas, 3, 'Suas notas mais fracas', 'Pela precisão recente e pelo tempo de resposta.') : null;
  if (mini) {
    mini.classList.add('mapa-inicio');
    mini.appendChild(h('div', { class: 'linha-botoes' },
      h('a', { class: 'btn primario pequeno', href: '#/treino?focus=errors&mode=teclado' }, 'Treinar estas notas', ic('seta')),
      h('a', { class: 'btn fantasma pequeno', href: '#/erros' }, 'Ver caderno')));
    pagina.appendChild(mini);
  }

  pagina.appendChild(h('h2', { class: 'titulo-secao', text: 'Ferramentas' }));
  pagina.appendChild(h('div', { class: 'grade-ferramentas' }, FERRAMENTAS.map(function (f) {
    return h('a', { class: 'ferramenta-cartao', href: '#/x-' + f.id },
      h('span', { class: 'fc-ic' }, ic(f.icone)),
      h('span', { class: 'tc-corpo' },
        h('span', { class: 'tc-tit', text: f.rotulo }),
        h('span', { class: 'tc-res', text: f.desc })));
  })));

  if (TOP.length) {
    pagina.appendChild(h('h2', { class: 'titulo-secao', text: 'Tópicos de estudo' }));
    pagina.appendChild(h('div', { class: 'grade-topicos' }, TOP.map(cartaoTopico)));
  }

  if (META.aviso) pagina.appendChild(h('p', { class: 'nota-rodape' }, fmt(META.aviso)));
  m.appendChild(pagina);
}

/* ---------- Navegação Lateral e Inferior ---------- */
function itemNav(href, icone, rotulo, ativo, badge) {
  return h('a', { class: 'nav-item' + (ativo ? ' ativo' : ''), href: href, title: rotulo, 'aria-current': ativo ? 'page' : null },
    ic(icone), h('span', { class: 'nav-rot', text: rotulo }), badge ? h('span', { class: 'nav-badge', text: badge }) : null);
}

function montarNav() {
  var L = $('#lateral'); if (!L) return;
  var v = ROTA.v, tid = v === 'topico' ? ROTA.p[1] : null;
  L.textContent = '';
  L.appendChild(h('div', { class: 'nav-grupo' }, itemNav('#/', 'casa', 'Início', v === 'inicio')));

  var pr = h('div', { class: 'nav-grupo' }, h('p', { class: 'nav-titulo', text: 'Praticar' }));
  if (TEM.treino) pr.appendChild(itemNav('#/treino', 'checar', 'Treino Prático', v === 'treino'));
  if (TEM.cards) pr.appendChild(itemNav('#/cards', 'cartas', 'Flashcards', v === 'cards', contarDevidos() || null));
  if (TEM.erros) pr.appendChild(itemNav('#/erros', 'caderno', 'Caderno de erros', v === 'erros', contarErros() || null));
  L.appendChild(pr);

  var fx = h('div', { class: 'nav-grupo' }, h('p', { class: 'nav-titulo', text: 'Ferramentas' }));
  FERRAMENTAS.forEach(function (f) {
    fx.appendChild(itemNav('#/x-' + f.id, f.icone, f.curto || f.rotulo, v === 'x-' + f.id));
  });
  EXTRAS.forEach(function (ex) {
    if (!FERRAMENTA_POR_ID[ex.id]) {
      fx.appendChild(itemNav('#/x-' + ex.id, ex.icone || 'lista', ex.rotulo || ex.id, v === 'x-' + ex.id));
    }
  });
  L.appendChild(fx);

  if (TOP.length) {
    var gt = h('div', { class: 'nav-grupo' }, h('p', { class: 'nav-titulo', text: 'Estudo Teórico' }));
    TOP.forEach(function (t) {
      var p = progressoTopico(t), ativo = tid === t.id;
      gt.appendChild(h('a', { class: 'nav-top ' + corTopico(t) + (ativo ? ' ativo' : ''), href: hrefTopico(t), title: limpo(t.titulo), 'aria-current': ativo ? 'page' : null },
        h('span', { class: 'nav-num', text: t.numero || (t._i + 1) }),
        h('span', { class: 'nav-rot', text: t.curto || limpo(t.titulo) }),
        h('span', { class: 'nav-pct', text: p + '%', 'aria-label': p + ' por cento concluído' })));
    });
    if (TEM.glossario) gt.appendChild(itemNav('#/glossario', 'lista', 'Glossário', v === 'glossario'));
    L.appendChild(gt);
  }

  var compacta = !!S.cfg.navCompacta;
  L.appendChild(h('button', {
    class: 'nav-recolher', type: 'button',
    'aria-label': compacta ? 'Expandir menu lateral' : 'Recolher menu lateral',
    title: compacta ? 'Expandir menu' : 'Recolher menu',
    onclick: function () {
      S.cfg.navCompacta = !S.cfg.navCompacta; salvar();
      document.body.classList.toggle('nav-compacta', !!S.cfg.navCompacta);
      montarNav();
    }
  }, ic('recolher'), h('span', { class: 'nav-rot', text: compacta ? 'Expandir' : 'Recolher menu' })));

  montarInferior();
}

function montarInferior() {
  var B = $('#inferior'); if (!B) return;
  var v = ROTA.v, it = [];
  function bi(href, icone, rotulo, ativo, badge) {
    return h('a', { class: 'inf-item' + (ativo ? ' ativo' : ''), href: href, 'aria-current': ativo ? 'page' : null },
      h('span', { class: 'inf-ic' }, ic(icone), badge ? h('span', { class: 'nav-badge', text: badge }) : null),
      h('span', { text: rotulo }));
  }
  it.push(bi('#/', 'casa', 'Início', v === 'inicio'));
  it.push(bi('#/treino', 'checar', 'Treino', v === 'treino'));
  it.push(bi('#/x-partitura', 'musica', 'Partitura', v === 'x-partitura'));
  if (TEM.cards) it.push(bi('#/cards', 'cartas', 'Cartas', v === 'cards', contarDevidos() || null));
  it.push(bi('#/x-acordes', 'acorde', 'Acordes', v === 'x-acordes'));
  B.textContent = '';
  it.slice(0, 5).forEach(function (x) { B.appendChild(x); });
}

function atualizarNav() { montarNav(); atualizarPaineis(); }

function abrirGaveta() {
  $('#lateral').classList.add('aberta'); $('#veu').hidden = false;
  $('#btn-menu').setAttribute('aria-expanded', 'true'); document.body.classList.add('sem-rolagem');
  var a = $('#lateral a'); if (a) a.focus();
}
function fecharGaveta() {
  var L = $('#lateral'); if (!L) return;
  L.classList.remove('aberta'); $('#veu').hidden = true;
  $('#btn-menu').setAttribute('aria-expanded', 'false'); document.body.classList.remove('sem-rolagem');
}

/* ---------- Busca Global ---------- */
var INDICE = null;
function coletarTexto(b, out) {
  if (!b) return;
  if (b.x) out.push(limpo(b.x));
  (b.itens || []).forEach(function (i) { out.push(limpo(typeof i === 'string' ? i : (i.x || ''))); });
  (b.colunas || []).forEach(function (c) { out.push(limpo(c)); });
  (b.linhas || []).forEach(function (r) { r.forEach(function (c) { out.push(limpo(c)); }); });
}
function montarIndice() {
  INDICE = [];
  function put(g, t, s, href) { INDICE.push({ g: g, t: t, s: s, x: norm(t + ' ' + s), h: href }); }
  TOP.forEach(function (t) {
    put('Tópicos', limpo(t.titulo), limpo(t.resumo || ''), hrefTopico(t));
    (t.secoes || []).forEach(function (sc) {
      var txt = []; (sc.blocos || []).forEach(function (b) { coletarTexto(b, txt); });
      put('Conteúdo', limpo(t.titulo) + ' › ' + limpo(sc.titulo), txt.join(' '), hrefTopico(t, 'conteudo') + '?sec=' + encodeURIComponent(sc.id));
    });
    (t.pegadinhas || []).forEach(function (p) { put('Armadilhas', limpo(t.titulo), limpo(p.armadilha) + ' ' + limpo(p.verdade), hrefTopico(t, 'conteudo') + '?sec=pegadinhas'); });
    (t.enfases || []).forEach(function (e) { put('Conteúdo', limpo(t.titulo) + ' › ponto essencial', limpo(e.titulo) + ' ' + limpo(e.detalhe), hrefTopico(t, 'conteudo')); });
  });
  GLOS.forEach(function (g) { put('Glossário', limpo(g.termo), limpo(g.definicao), '#/glossario'); });
  CARDS.forEach(function (c) { put('Flashcards', limpo(c.frente), limpo(c.verso), '#/topico/' + encodeURIComponent(c.topico) + '/cards'); });
  FERRAMENTAS.forEach(function (f) { put('Ferramentas', f.rotulo, f.desc, '#/x-' + f.id); });
  put('Ferramentas', 'Treino Prático · Teclado Rolável e Web MIDI', 'Tocar notas pedidas na pauta no teclado com marcação C4 e USB MIDI', '#/treino?mode=teclado');
  put('Ferramentas', 'Treino Prático · Escrita na Pauta', 'Posicionar nota escrita (C4, F#3, Bb4) na clave de Sol, Fá ou dupla', '#/treino?mode=escrita');
  put('Ferramentas', 'Treino Prático · Armaduras de Clave', 'Identificar tonalidade, construir armadura e contar sustenidos ou bemóis', '#/treino?mode=armaduras');
}
function destacar(texto, termos) {
  var frag = document.createDocumentFragment(), nt = norm(texto), marcas = [];
  termos.forEach(function (t) { var i = nt.indexOf(t); if (i >= 0) marcas.push([i, i + t.length]); });
  marcas.sort(function (a, b) { return a[0] - b[0]; });
  var pos = 0;
  marcas.forEach(function (mk) {
    if (mk[0] < pos) return;
    frag.appendChild(document.createTextNode(texto.slice(pos, mk[0])));
    frag.appendChild(h('mark', { text: texto.slice(mk[0], mk[1]) }));
    pos = mk[1];
  });
  frag.appendChild(document.createTextNode(texto.slice(pos)));
  return frag;
}
function recorte(texto, termos) {
  var nt = norm(texto), i = -1;
  for (var k = 0; k < termos.length && i < 0; k++) i = nt.indexOf(termos[k]);
  if (i < 0) i = 0;
  var ini = Math.max(0, i - 40), fim = Math.min(texto.length, i + 110);
  return (ini > 0 ? '…' : '') + texto.slice(ini, fim) + (fim < texto.length ? '…' : '');
}
function fecharBusca() {
  var r = $('#busca-res'); if (r) { r.hidden = true; r.textContent = ''; }
  var t = $('.topo'); if (t) t.classList.remove('com-busca');
}
function executarBusca() {
  var campo = $('#busca-q'), res = $('#busca-res'), q = campo.value.trim();
  res.textContent = '';
  if (q.length < 2) { res.hidden = true; return; }
  if (!INDICE) montarIndice();
  var termos = norm(q).split(/\s+/).filter(Boolean);
  var achados = INDICE.filter(function (i) { return termos.every(function (t) { return i.x.indexOf(t) >= 0; }); });
  achados.sort(function (a, b) { return (norm(a.t).indexOf(termos[0]) >= 0 ? 0 : 1) - (norm(b.t).indexOf(termos[0]) >= 0 ? 0 : 1); });
  res.hidden = false;
  if (!achados.length) {
    res.appendChild(h('p', { class: 'busca-vazio', text: 'Nada encontrado para “' + q + '”.' }));
    anunciar('Nenhum resultado.');
    return;
  }
  var ordem = ['Tópicos', 'Ferramentas', 'Conteúdo', 'Armadilhas', 'Glossário', 'Flashcards'], total = 0;
  ordem.forEach(function (g) {
    var lista = achados.filter(function (a) { return a.g === g; }).slice(0, 5);
    if (!lista.length) return;
    res.appendChild(h('p', { class: 'busca-grupo', text: g }));
    lista.forEach(function (a) {
      total++;
      res.appendChild(h('a', { class: 'busca-item', href: a.h, onclick: function () { campo.value = ''; fecharBusca(); } },
        h('span', { class: 'busca-t' }, destacar(a.t.length > 100 ? a.t.slice(0, 100) + '…' : a.t, termos)),
        a.s ? h('span', { class: 'busca-s' }, destacar(recorte(a.s, termos), termos)) : null));
    });
  });
  anunciar(total + ' resultados.');
}

/* ---------- Tema Claro / Escuro ---------- */
function sistemaEscuro() {
  try { return matchMedia('(prefers-color-scheme: dark)').matches; } catch (e) { return false; }
}
function temaEfetivo() { return S.tema || (sistemaEscuro() ? 'dark' : 'light'); }
function aplicarTema(t) {
  document.documentElement.setAttribute('data-theme', t);
  var mt = document.querySelector('meta[name="theme-color"]');
  if (mt) mt.setAttribute('content', t === 'dark' ? '#0f1218' : '#f7f6f2');
}
/* pref: 'light' | 'dark' | null (segue o sistema) */
function definirTema(pref) {
  S.tema = (pref === 'light' || pref === 'dark') ? pref : null;
  salvar(); aplicarTema(temaEfetivo());
}
function alternarTema() { definirTema(temaEfetivo() === 'dark' ? 'light' : 'dark'); }

function acentoAtual() {
  if (S.cfg && ACENTOS.indexOf(S.cfg.acento) >= 0) return S.cfg.acento;
  return ACENTOS.indexOf(META.cor) >= 0 ? META.cor : 'azul';
}
function aplicarAcento() { document.documentElement.setAttribute('data-acento', acentoAtual()); }
function definirAcento(c) {
  if (ACENTOS.indexOf(c) < 0) return;
  S.cfg.acento = c; salvar(); aplicarAcento();
}

/* ---------- Progresso, Backup e Limpeza ---------- */
function abrirDialogo(conteudo) {
  var d = $('#dialogo'); d.textContent = '';
  d.className = '';
  d.appendChild(conteudo);
  if (d.showModal) { if (!d.open) d.showModal(); } else d.setAttribute('open', '');
}
function fecharDialogo() { var d = $('#dialogo'); if (d.close) d.close(); else d.removeAttribute('open'); }

function confirmarDialogo(titulo, texto, rotulo, aoConfirmar) {
  abrirDialogo(h('div', { class: 'dlg' },
    h('h2', { text: titulo }), h('p', { text: texto }),
    h('div', { class: 'linha-botoes' },
      h('button', { class: 'btn perigo', type: 'button', onclick: function () { fecharDialogo(); aoConfirmar(); } }, rotulo),
      h('button', { class: 'btn fantasma', type: 'button', onclick: fecharDialogo }, 'Cancelar'))));
}

function exportarProgresso() {
  flushTreinoPersist();
  var blob = new Blob([JSON.stringify({ plataforma: KEY, exportadoEm: new Date().toISOString(), estado: S }, null, 2)], { type: 'application/json' });
  var url = URL.createObjectURL(blob);
  var a = h('a', { href: url, download: 'progresso-' + KEY + '-' + hoje() + '.json' });
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(function () { URL.revokeObjectURL(url); }, 1500);
  aviso('Progresso exportado em JSON.');
}

function importarProgresso(arquivo, msg) {
  var rd = new FileReader();
  rd.onload = function () {
    try {
      var o = JSON.parse(rd.result);
      if (!o || typeof o !== 'object' || !o.estado || typeof o.estado !== 'object') throw new Error('formato');
      if (o.plataforma && o.plataforma !== KEY) { msg.textContent = 'Este arquivo pertence a outra plataforma e não foi importado.'; return; }
      cancelTreinoPersist();
      S = limparEstado(o.estado); salvar();
      aplicarTema(temaEfetivo()); aplicarAcento();
      if (window.PianoModules && typeof window.PianoModules.applyStoredPrefs === 'function') window.PianoModules.applyStoredPrefs();
      SESS = {}; fecharDialogo(); rota(); aviso('Progresso importado com sucesso.');
    } catch (e) {
      msg.textContent = 'Não foi possível ler esse arquivo. Use um backup JSON exportado por esta plataforma.';
    }
  };
  rd.readAsText(arquivo);
}

function limparTodosDados() {
  confirmarDialogo(
    'Limpar todos os dados?',
    'Isso apaga os blocos estudados, avaliações dos flashcards, histórico do treino prático e caderno de erros. Não é possível desfazer.',
    'Sim, limpar dados',
    function () {
      cancelTreinoPersist();
      S = estadoVazio();
      try { localStorage.removeItem(KEY); } catch (e) { SEM_ARMAZENAMENTO = true; }
      SESS = {};
      aplicarTema(temaEfetivo()); aplicarAcento();
      if (window.PianoModules && typeof window.PianoModules.applyStoredPrefs === 'function') window.PianoModules.applyStoredPrefs();
      rota();
      aviso('Dados limpos.');
    }
  );
}

function montarPainelDados() {
  var ec = estatConteudo();
  var cc = estatCards();
  var tr = estatTreino();
  var linhas = [
    'Conteúdo estudado: ' + ec.pct + '% (' + txtBlocos(ec.feitos, ec.total) + ')',
    'Flashcards feitos: ' + cc.feitos + ' de ' + cc.total + ' (' + cc.pct + '%), ' + cc.dominados + ' dominados',
    'Treino prático: ' + tr.acertos + ' de ' + tr.respondidas + ' acertos (' + tr.pct + '%), ' + plural(tr.sessoes, 'sessão concluída', 'sessões concluídas')
  ];
  var msg = h('p', { class: 'erro-form', role: 'alert' });
  var arq = h('input', { type: 'file', accept: 'application/json,.json', hidden: true, onchange: function () { if (arq.files[0]) importarProgresso(arq.files[0], msg); } });
  return h('div', { class: 'painel-dados' },
    h('ul', { class: 'lista' }, linhas.map(function (l) { return h('li', { text: l }); })),
    h('p', { class: 'nota' }, SEM_ARMAZENAMENTO
      ? 'Este navegador bloqueou o armazenamento local. Exporte o backup em JSON para não perder seu histórico.'
      : 'Seu progresso fica salvo neste navegador (' + KEY + '). Para transferir para outro aparelho, exporte o backup em JSON.'),
    h('div', { class: 'linha-botoes coluna' },
      h('button', { class: 'btn', type: 'button', onclick: exportarProgresso }, ic('baixar'), 'Exportar JSON'),
      h('button', { class: 'btn fantasma', type: 'button', onclick: function () { arq.click(); } }, ic('subir'), 'Importar JSON'),
      h('button', { class: 'btn perigo', type: 'button', onclick: limparTodosDados }, ic('lixeira'), 'Limpar Dados')),
    arq, msg);
}

function abrirConfiguracoes(secao) {
  if (window.PianoModules && typeof window.PianoModules.openSettingsDialog === 'function') {
    window.PianoModules.openSettingsDialog(secao);
    return;
  }
  abrirDialogo(h('div', { class: 'dlg' }, h('h2', { text: 'Progresso e backup' }), montarPainelDados(),
    h('div', { class: 'linha-botoes' }, h('button', { class: 'btn fantasma', type: 'button', onclick: fecharDialogo }, 'Fechar'))));
}
function abrirProgresso() { abrirConfiguracoes('dados'); }

/* ---------- Instalação PWA ---------- */
function emModoStandalone() {
  try {
    return matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  } catch (e) { return false; }
}

var promptInstalacao = window.__pwaInstallPrompt || null;
var appJaInstalado = Boolean(window.__pwaInstalled) || emModoStandalone();
var instalacaoEmAndamento = false;

function podeInstalarDireto() {
  return !appJaInstalado && !instalacaoEmAndamento && Boolean(promptInstalacao);
}

function atualizarBotoesInstalacao() {
  var mostrar = podeInstalarDireto();
  var bTopo = $('#btn-instalar');
  if (bTopo) {
    bTopo.hidden = !mostrar;
    if (mostrar) bTopo.disabled = false;
  }
  var bHome = $('#btn-instalar-home');
  if (bHome) {
    bHome.hidden = !mostrar;
    if (mostrar) bHome.disabled = false;
  }
}

function sincronizarPromptInstalacao(foiInstalado) {
  if (foiInstalado) {
    appJaInstalado = true;
    promptInstalacao = null;
    atualizarBotoesInstalacao();
    aviso('PianoPractice instalado no dispositivo.');
    return;
  }
  if (emModoStandalone()) {
    appJaInstalado = true;
    promptInstalacao = null;
    atualizarBotoesInstalacao();
    return;
  }
  if (window.__pwaInstallPrompt) {
    appJaInstalado = false;
    window.__pwaInstalled = false;
    promptInstalacao = window.__pwaInstallPrompt;
  } else {
    promptInstalacao = null;
    if (window.__pwaInstalled) appJaInstalado = true;
  }
  atualizarBotoesInstalacao();
}

function acionarInstalacao() {
  var ev = promptInstalacao || window.__pwaInstallPrompt;
  if (!ev || instalacaoEmAndamento) return;
  instalacaoEmAndamento = true;
  promptInstalacao = null;
  if (window.__pwaInstallPrompt === ev) window.__pwaInstallPrompt = null;

  var bTopo = $('#btn-instalar');
  var bHome = $('#btn-instalar-home');
  if (bTopo) bTopo.disabled = true;
  if (bHome) bHome.disabled = true;

  var finalizar = function (choice) {
    instalacaoEmAndamento = false;
    if (choice && choice.outcome === 'accepted') {
      if (!window.__pwaInstallPrompt) {
        appJaInstalado = true;
        window.__pwaInstalled = true;
      }
      aviso('Instalação do PianoPractice iniciada.');
    }
    var curTopo = $('#btn-instalar');
    var curHome = $('#btn-instalar-home');
    if (curTopo) curTopo.disabled = false;
    if (curHome) curHome.disabled = false;
    atualizarBotoesInstalacao();
  };

  try {
    Promise.resolve(ev.prompt())
      .then(function () { return ev.userChoice; })
      .then(finalizar, function () { finalizar(null); });
  } catch (e) {
    finalizar(null);
  }
}

/* ---------- Roteador ---------- */
function lerRota() {
  var raw = (location.hash || '#/').slice(1), q = {}, i = raw.indexOf('?');
  var caminho = i >= 0 ? raw.slice(0, i) : raw;
  if (i >= 0) raw.slice(i + 1).split('&').forEach(function (kv) {
    var a = kv.split('=');
    if (a[0]) { try { q[decodeURIComponent(a[0])] = decodeURIComponent(a[1] || ''); } catch (e) { } }
  });
  var p = caminho.split('/').filter(Boolean).map(function (x) { try { return decodeURIComponent(x); } catch (e) { return x; } });
  return { v: p[0] || 'inicio', p: p, q: q };
}
var VIEWS = { inicio: vInicio, topico: vTopico, cards: vCards, treino: vTreino, erros: vErros, glossario: vGlossario };
function moduloExtra(v) {
  for (var i = 0; i < EXTRAS.length; i++) if ('x-' + EXTRAS[i].id === v) return EXTRAS[i];
  return null;
}
function ferramentaRota(v) {
  if (v.indexOf('x-') !== 0) return null;
  return FERRAMENTA_POR_ID[v.slice(2)] || null;
}
function disponivel(v) {
  if (v.indexOf('x-') === 0) return !!(ferramentaRota(v) || moduloExtra(v));
  switch (v) {
    case 'inicio': return true;
    case 'topico': return TOP.length > 0;
    case 'cards': return TEM.cards;
    case 'treino': return TEM.treino;
    case 'erros': return TEM.erros;
    case 'glossario': return TEM.glossario;
  }
  return false;
}
var TITULOS = {
  inicio: 'Início',
  topico: 'Tópico',
  cards: 'Flashcards',
  treino: 'Treino Prático',
  erros: 'Caderno de erros',
  glossario: 'Glossário'
};

function rota() {
  flushTreinoPersist();
  TIMERS.forEach(function (t) { clearInterval(t); }); TIMERS = []; TECLAS = null;
  if (window.PianoModules && typeof window.PianoModules.cleanup === 'function') window.PianoModules.cleanup();
  ROTA = lerRota();
  var extra = moduloExtra(ROTA.v);
  var ferr = ferramentaRota(ROTA.v);
  if ((!VIEWS[ROTA.v] && !extra && !ferr) || !disponivel(ROTA.v)) ROTA = { v: 'inicio', p: [], q: {} };
  extra = moduloExtra(ROTA.v);
  ferr = ferramentaRota(ROTA.v);
  fecharGaveta(); fecharBusca();
  var main = $('#principal'); main.textContent = '';

  if (ferr) {
    var pgf = h('div', { class: 'pagina pagina-ferramenta' });
    pgf.appendChild(h('header', { class: 'cabeca-compacta' },
      h('h1', { text: ferr.rotulo })));
    var palcoFerr = h('div');
    pgf.appendChild(palcoFerr);
    main.appendChild(pgf);
    montarFerramentaEmContainer(palcoFerr, ferr.id);
  } else if (extra) {
    var pge = h('div', { class: 'pagina' }); main.appendChild(pge);
    try { extra.render(pge, ROTA); } catch (e) { pge.appendChild(h('p', { class: 'erro-form', text: 'Este módulo não pôde ser carregado.' })); }
  } else {
    VIEWS[ROTA.v](main, ROTA);
  }

  montarNav();
  var t = ROTA.v === 'topico' && TOPO[ROTA.p[1]] ? limpo(TOPO[ROTA.p[1]].titulo)
    : ferr ? ferr.rotulo
      : extra ? (extra.rotulo || extra.id)
        : TITULOS[ROTA.v];
  document.title = t + ' · PianoPractice';
  var tCurto = ROTA.v === 'topico' && TOPO[ROTA.p[1]] ? (TOPO[ROTA.p[1]].curto || t) : ferr ? (ferr.curto || t) : t;
  var ms = $('#marca-s'); if (ms) ms.textContent = ROTA.v === 'inicio' ? 'Prática diária' : limpo(tCurto);
  document.body.setAttribute('data-rota', ROTA.v);
  window.scrollTo(0, 0);
  main.focus({ preventScroll: true });
  anunciar(t);
}

/* ---------- Inicialização ---------- */
var _iniciado = false;
function iniciar() {
  if (_iniciado) return;
  _iniciado = true;
  carregar();
  aplicarAcento();
  aplicarTema(temaEfetivo());
  $('#marca-t').textContent = META.marca || 'PianoPractice';
  document.body.classList.toggle('nav-compacta', !!S.cfg.navCompacta);

  $('#btn-menu').addEventListener('click', function () { $('#lateral').classList.contains('aberta') ? fecharGaveta() : abrirGaveta(); });
  $('#veu').addEventListener('click', fecharGaveta);
  $('#btn-config').addEventListener('click', function () { abrirConfiguracoes(); });
  if ($('#btn-instalar')) $('#btn-instalar').addEventListener('click', acionarInstalacao);
  window.__onPwaInstallChange = sincronizarPromptInstalacao;
  if (!window.__pwaCaptureReady) {
    window.addEventListener('beforeinstallprompt', function (e) {
      e.preventDefault();
      window.__pwaInstallPrompt = e;
      window.__pwaInstalled = false;
      sincronizarPromptInstalacao(false);
    });
    window.addEventListener('appinstalled', function () {
      window.__pwaInstallPrompt = null;
      window.__pwaInstalled = true;
      sincronizarPromptInstalacao(true);
    });
  }
  sincronizarPromptInstalacao(false);
  $('#btn-busca').addEventListener('click', function () {
    var t = $('.topo'); t.classList.toggle('com-busca');
    if (t.classList.contains('com-busca')) $('#busca-q').focus();
  });
  var campo = $('#busca-q');
  campo.addEventListener('input', executarBusca);
  campo.addEventListener('focus', function () { if (campo.value.trim().length >= 2) executarBusca(); });
  campo.addEventListener('keydown', function (e) { if (e.key === 'Escape') { campo.value = ''; fecharBusca(); campo.blur(); } });
  document.addEventListener('click', function (e) { if (!e.target.closest('.busca') && !e.target.closest('#btn-busca')) { var r = $('#busca-res'); if (r) r.hidden = true; } });
  $('#dialogo').addEventListener('click', function (e) { if (e.target === this) fecharDialogo(); });
  try { matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function (e) { if (!S.tema) aplicarTema(e.matches ? 'dark' : 'light'); }); } catch (e) { }

  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (e.key === 'Escape') { fecharGaveta(); return; }
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
    if (t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable)) return;
    if (t && (t.tagName === 'BUTTON' || t.tagName === 'A' || t.tagName === 'SUMMARY') && (e.key === ' ' || e.key === 'Enter')) return;
    if (TECLAS) TECLAS(e);
  });
  window.addEventListener('hashchange', rota);
  window.addEventListener('pagehide', flushTreinoPersist);
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) flushTreinoPersist();
  });
  if (SEM_ARMAZENAMENTO) aviso('Este navegador não salva o progresso automaticamente. Use “Progresso e backup” para exportar.');
  rota();
}

/* ---------- Exposição Global (Contrato Seção 11) ---------- */
Object.defineProperty(window, 'S', {
  get: function () { return S; },
  set: function (v) { S = v; },
  configurable: true
});
window.KEY = KEY;
window.salvar = salvar;
window.carregar = carregar;
window.aviso = aviso;
window.anunciar = anunciar;
window.h = h;
window.fmt = fmt;
window.ic = ic;
window.atualizarNav = atualizarNav;
window.atualizarPaineis = atualizarPaineis;
window.registrarTreinoResultado = registrarTreinoResultado;
window.treinoErrosOrdenados = treinoErrosOrdenados;
window.registrarSessaoTreino = registrarSessaoTreino;
window.flushTreinoPersist = flushTreinoPersist;
window.cancelTreinoPersist = cancelTreinoPersist;
window.registrarModulo = registrarModulo;
window.ir = ir;
window.limpo = limpo;
window.norm = norm;
window.embaralhar = embaralhar;
window.plural = plural;
window.hoje = hoje;
window.exportarProgresso = exportarProgresso;
window.limparTodosDados = limparTodosDados;
window.PianoShell = {
  iniciar: iniciar, rota: rota, ir: ir,
  temaPreferido: function () { return S.tema; },
  definirTema: definirTema,
  ACENTOS: ACENTOS.slice(),
  acentoAtual: acentoAtual,
  definirAcento: definirAcento,
  montarPainelDados: montarPainelDados,
  podeInstalar: function () { return podeInstalarDireto(); },
  instalar: acionarInstalacao,
  fecharDialogo: fecharDialogo
};

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', iniciar);
} else {
  setTimeout(iniciar, 0);
}
