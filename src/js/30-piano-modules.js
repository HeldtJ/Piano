
(function () {
  'use strict';

  /* ==========================================================================
     1. WEB AUDIO API PIANO SYNTHESIZER
     ========================================================================== */
  class PianoAudioEngine {
    constructor() {
      this.ctx = null;
      this.masterGain = null;
      this.enabled = true;
      this.volume = 0.8;
      this.voices = [];
      this.maxVoices = 14;
      this._wave = null;
      this._resuming = null;
      this._seqTimers = [];
      this._unlockHandler = null;
      this._unlockArmed = false;
    }

    init() {
      if (this.ctx) return;
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        try {
          // 'interactive' pede o menor buffer de saída que o aparelho suporta
          this.ctx = new AudioCtx({ latencyHint: 'interactive' });
        } catch (e) {
          this.ctx = new AudioCtx();
        }
        this.masterGain = this.ctx.createGain();
        this.masterGain.gain.setValueAtTime(this.volume, this.ctx.currentTime);
        // Compressor suave evita estouro quando várias notas soam juntas
        let out = this.ctx.destination;
        try {
          const comp = this.ctx.createDynamicsCompressor();
          comp.threshold.setValueAtTime(-14, this.ctx.currentTime);
          comp.knee.setValueAtTime(12, this.ctx.currentTime);
          comp.ratio.setValueAtTime(3, this.ctx.currentTime);
          comp.attack.setValueAtTime(0.002, this.ctx.currentTime);
          comp.release.setValueAtTime(0.18, this.ctx.currentTime);
          comp.connect(this.ctx.destination);
          out = comp;
        } catch (e) {}
        this.masterGain.connect(out);
        if (typeof this.ctx.addEventListener === 'function') {
          this.ctx.addEventListener('statechange', () => {
            if (this.ctx && this.ctx.state !== 'running') this._armUnlock();
          });
        }
      } catch (e) {
        this.ctx = null;
      }
    }

    /** Devolve uma Promise resolvida quando o contexto estiver tocando. */
    resume() {
      this.init();
      if (!this.ctx) return Promise.resolve(false);
      if (this.ctx.state === 'running') return Promise.resolve(true);
      if (!this._resuming) {
        let pr;
        try { pr = this.ctx.resume(); } catch (e) { pr = null; }
        this._resuming = Promise.resolve(pr)
          .then(() => this.ctx.state === 'running')
          .catch(() => false)
          .finally(() => { this._resuming = null; });
      }
      return this._resuming;
    }

    _armUnlock() {
      if (this._unlockArmed || !this._unlockHandler || typeof document === 'undefined') return;
      this._unlockArmed = true;
      ['pointerdown', 'touchend', 'click', 'keydown'].forEach(ev => {
        document.addEventListener(ev, this._unlockHandler, true);
      });
    }

    _disarmUnlock() {
      if (!this._unlockArmed || !this._unlockHandler || typeof document === 'undefined') return;
      this._unlockArmed = false;
      ['pointerdown', 'touchend', 'click', 'keydown'].forEach(ev => {
        document.removeEventListener(ev, this._unlockHandler, true);
      });
    }

    /**
     * Destrava o áudio no primeiro gesto do usuário (toque, clique ou tecla), para que
     * a primeira nota já saia sem esperar a criação do contexto, e re-arma caso seja suspenso.
     */
    installUnlock() {
      if (this._unlockInstalled || typeof document === 'undefined') return;
      this._unlockInstalled = true;
      this._unlockHandler = () => {
        this.resume().then(ok => {
          if (ok && this.ctx && this.ctx.state === 'running') {
            this._disarmUnlock();
          }
        });
      };
      this._armUnlock();
      document.addEventListener('visibilitychange', () => {
        if (!document.hidden && this.ctx && this.ctx.state !== 'running') {
          this._armUnlock();
          this.resume();
        }
      });
    }

    getLatencyInfo() {
      if (!this.ctx) return null;
      return {
        baseLatencyMs: typeof this.ctx.baseLatency === 'number' ? Math.round(this.ctx.baseLatency * 1000) : null,
        outputLatencyMs: typeof this.ctx.outputLatency === 'number' ? Math.round(this.ctx.outputLatency * 1000) : null,
        state: this.ctx.state
      };
    }

    setVolume(val) {
      this.volume = Math.max(0, Math.min(1, Number(val) || 0));
      if (this.masterGain && this.ctx) {
        const now = this.ctx.currentTime;
        if (this.ctx.state === 'running' && typeof this.masterGain.gain.setTargetAtTime === 'function') {
          this.masterGain.gain.setTargetAtTime(this.volume, now, 0.01);
        } else {
          this.masterGain.gain.setValueAtTime(this.volume, now);
        }
      }
    }

    /** Forma de onda de piano: harmônicos que decaem rápido, com o 2º e o 3º reforçados. */
    pianoWave() {
      if (this._wave || !this.ctx) return this._wave;
      const n = 16;
      const real = new Float32Array(n);
      const imag = new Float32Array(n);
      const amps = [0, 1, 0.42, 0.3, 0.16, 0.11, 0.06, 0.05, 0.03, 0.022, 0.015, 0.01, 0.007, 0.005, 0.003, 0.002];
      for (let i = 1; i < n; i++) imag[i] = amps[i] || 0;
      try { this._wave = this.ctx.createPeriodicWave(real, imag); } catch (e) { this._wave = null; }
      return this._wave;
    }

    playNote(freq, duration = 1.4, startOffset = 0) {
      if (!this.enabled || !freq) return null;
      this.init();
      if (!this.ctx || !this.masterGain) return null;
      if (this.ctx.state === 'running') {
        return this._voice(freq, duration, startOffset);
      }
      // Contexto suspenso: tocar assim que retomar (agendar no currentTime congelado atrasaria a nota)
      const handle = { pending: true, cancelled: false, voice: null };
      this.resume().then(ok => {
        handle.pending = false;
        if (ok && !handle.cancelled) handle.voice = this._voice(freq, duration, startOffset);
      });
      return handle;
    }

    _holdAndFadeVoice(voice, now, timeConstant, stopDelay) {
      if (!voice || !voice.gain) return;
      try {
        const g = voice.gain.gain;
        if (typeof g.cancelAndHoldAtTime === 'function') {
          g.cancelAndHoldAtTime(now);
        } else {
          const cur = Math.max(0.0001, g.value);
          g.cancelScheduledValues(now);
          g.setValueAtTime(cur, now);
        }
        g.setTargetAtTime(0.0001, now, timeConstant);
        voice.released = true;
        const stopAt = now + stopDelay;
        voice.oscs.forEach(o => { try { o.stop(stopAt); } catch (e) {} });
      } catch (e) {}
    }

    /** Abafa uma nota que acabou de começar (ex.: ao soltar a tecla ou cancelar gesto). */
    releaseNote(handle) {
      if (!handle || !this.ctx) return;
      if (handle.pending) {
        handle.cancelled = true;
        if (handle.voice) this.releaseNote(handle.voice);
        return;
      }
      if (handle.voice) {
        this.releaseNote(handle.voice);
        return;
      }
      if (handle.released) return;
      this._holdAndFadeVoice(handle, this.ctx.currentTime, 0.012, 0.08);
    }

    _voice(freq, duration, startOffset = 0) {
      const ctx = this.ctx;
      const now = ctx.currentTime;
      const t0 = now + Math.max(0, Number(startOffset) || 0);
      // Notas graves soam mais; agudas decaem mais rápido, como num piano
      const dur = Math.max(0.35, duration * (freq > 900 ? 0.7 : (freq < 150 ? 1.25 : 1)));
      const stopTime = t0 + dur + 0.3;

      // Polifonia limitada: prioriza roubar vozes já soltas antes de cortar notas ativas
      while (this.voices.length >= this.maxVoices) {
        const relIdx = this.voices.findIndex(v => v.released);
        const old = this.voices.splice(relIdx >= 0 ? relIdx : 0, 1)[0];
        this._holdAndFadeVoice(old, now, 0.015, 0.08);
      }

      const voiceGain = ctx.createGain();
      const peak = 0.5;
      voiceGain.gain.setValueAtTime(0.0001, t0);
      voiceGain.gain.linearRampToValueAtTime(peak, t0 + 0.003);
      // Dois estágios: queda rápida logo após o martelo, depois sustentação que se apaga
      voiceGain.gain.setTargetAtTime(peak * 0.38, t0 + 0.004, 0.09);
      voiceGain.gain.setTargetAtTime(0.0001, t0 + 0.25, Math.max(0.12, dur / 4.2));
      voiceGain.gain.linearRampToValueAtTime(0.0001, stopTime - 0.015);

      const filter = ctx.createBiquadFilter();
      filter.type = 'lowpass';
      filter.Q.setValueAtTime(0.4, t0);
      filter.frequency.setValueAtTime(Math.min(14000, freq * 9 + 800), t0);
      filter.frequency.setTargetAtTime(Math.min(4200, freq * 2.6 + 300), t0 + 0.01, 0.25);

      const wave = this.pianoWave();
      const oscs = [];
      [-3, 3].forEach(cents => {
        const osc = ctx.createOscillator();
        if (wave) osc.setPeriodicWave(wave); else osc.type = 'triangle';
        osc.frequency.setValueAtTime(freq, t0);
        osc.detune.setValueAtTime(cents, t0);
        osc.connect(filter);
        osc.start(t0);
        osc.stop(stopTime);
        oscs.push(osc);
      });

      filter.connect(voiceGain);
      voiceGain.connect(this.masterGain);
      const voice = { gain: voiceGain, oscs, released: false };
      this.voices.push(voice);

      oscs[0].onended = () => {
        const i = this.voices.indexOf(voice);
        if (i >= 0) this.voices.splice(i, 1);
        try {
          voiceGain.disconnect();
          filter.disconnect();
        } catch (e) {}
      };
      return voice;
    }

    scheduleSequence(fn, delayMs) {
      const id = setTimeout(() => {
        const idx = this._seqTimers.indexOf(id);
        if (idx >= 0) this._seqTimers.splice(idx, 1);
        fn();
      }, delayMs);
      this._seqTimers.push(id);
      return id;
    }

    cancelSequences() {
      while (this._seqTimers.length) {
        clearTimeout(this._seqTimers.pop());
      }
    }

    playChord(notes, duration = 2.0) {
      if (!this.enabled || !notes || !notes.length) return;
      this.init();
      if (!this.ctx || !this.masterGain) return;
      const scheduleAll = () => {
        notes.forEach((note, idx) => {
          if (note && note.freq) this._voice(note.freq, duration, idx * 0.008);
        });
      };
      if (this.ctx.state === 'running') {
        scheduleAll();
      } else {
        this.resume().then(ok => {
          if (ok) scheduleAll();
        });
      }
    }

    playArpeggio(notes, upDown = false, stepDelay = 210, duration = 0.95, scopeEl = null) {
      if (!this.enabled || !notes || !notes.length) return;
      this.cancelSequences();
      this.resume();
      let sequence = [...notes];
      if (upDown && notes.length > 2) {
        const middleDesc = [...notes.slice(1, -1)].reverse();
        sequence = [...notes, ...middleDesc];
      }
      sequence.forEach((note, idx) => {
        this.scheduleSequence(() => {
          this.playNote(note.freq, duration);
          const root = scopeEl || document;
          if (root !== document && !root.isConnected) return;
          const keyEl = root.querySelector(`.piano-key[data-midi="${note.midi}"]`);
          if (keyEl) {
            keyEl.classList.add('active-press');
            this.scheduleSequence(() => {
              if (keyEl.isConnected) keyEl.classList.remove('active-press');
            }, stepDelay * 0.85);
          }
        }, idx * stepDelay);
      });
    }
  }

  const audio = new PianoAudioEngine();
  audio.installUnlock();

  /* ==========================================================================
     2. MODULE & SHELL HELPERS
     ========================================================================== */
  function getShellState() {
    return (typeof window !== 'undefined' && window.S) ? window.S : null;
  }

  function saveShellState() {
    if (typeof window !== 'undefined' && typeof window.salvar === 'function') {
      try { window.salvar(); } catch (e) {}
    }
  }

  function getCfgFlag(key, fallback) {
    const s = getShellState();
    if (s && s.cfg && typeof s.cfg[key] === 'boolean') return s.cfg[key];
    return fallback;
  }

  function setCfgFlag(key, val) {
    const s = getShellState();
    if (s) {
      if (!s.cfg || typeof s.cfg !== 'object') s.cfg = {};
      s.cfg[key] = val;
      saveShellState();
    }
  }

  function notifyUser(msg) {
    if (typeof window !== 'undefined' && typeof window.aviso === 'function') {
      window.aviso(msg);
    }
  }

  const TIMEOUT_REVEAL_MS = 1200; // pausa que mostra a resposta quando o tempo acaba
  const MAX_REACTION_MS = 20000; // respostas mais demoradas contam como este tempo

  const DEFAULT_TRAINING_PREFS = {
    clef: 'treble',
    keySigMode: 'c-major',
    keySigAffectsNotes: false,
    includeAccidentals: true,
    includeLedgerLines: false,
    ledgerWeight: 50,
    accidentalRate: 25,
    avoidWhiteEnharmonics: true,
    motionMode: 'livre',
    armaduraSubMode: 'armadura_para_tonalidade',
    armaduraFilter: 'all',
    sessionLength: 10,
    flowMode: true,
    timedTraining: false,
    timedSeconds: 5
  };

  /* ==========================================================================
     3. INTERNAL STATE FOR TOOLS, TRAINING & WEB MIDI
     ========================================================================== */
  const modState = {
    activeViewType: null, // 'tool' | 'training'
    activeToolId: null,
    activeToolRoot: null,
    activeTrainingRoot: null,

    tool: {
      writtenNote: {
        letter: 'C',
        solfege: 'Dó',
        octave: 4,
        accidental: 'natural',
        midi: 60,
        step: 0
      },
      octaveShift: 0,
      semitoneShift: 0,
      currentKey: TONALITIES[0],
      circleMode: 'major',
      keyOverlayMode: 'anglo',
      showKeyLabels: false,
      showMiddleCMarker: false,
      pianoRange: 'medium',
      highlightScaleNotes: false,
      showClefConnection: false,
      compasso: {
        activeRepertoireIndex: 0,
        currentNoteIndex: 0,
        isPlaying: false,
        timer: null
      },
      chord: {
        rootId: 'C',
        typeId: 'major',
        inversion: 0,
        baseOctave: 4,
        currentData: null
      }
    },

    training: {
      mode: 'teclado', // 'teclado' | 'escrita' | 'armaduras'
      ...DEFAULT_TRAINING_PREFS,
      focusErrors: false,
      pianoRange: 'medium', // 'mobile' | 'medium' | 'full'
      labelFormat: 'anglo', // 'anglo' | 'solfege' | 'complete'
      showKeyLabels: false,
      showMiddleCMarker: false,

      // Active session state
      respondidas: 0,
      acertos: 0,
      errosCount: 0,
      streak: 0,
      bestStreak: 0,
      promptStartedAt: 0,
      promptTimerId: null,
      promptTimerRaf: null,
      promptTimerEndsAt: 0,
      promptTimerPausedRemaining: null,
      totalReactionMs: 0,
      reactionSamples: 0,
      ended: false,
      isAdvancing: false,
      waitingToStart: true,
      advanceTimer: null,
      missedItems: [],
      errorDrillQueue: [],
      flowQueue: [],
      stepBag: null, // saco embaralhado de alturas (cobertura uniforme)
      sessionLog: [], // tentativas da sessão: { itemKey, label, ms, ok, step, clef }
      drillItem: null, // revisão de um único item do caderno
      sessionItems: null, // revisão só das notas desta sessão
      savedClef: null, // clave escolhida pelo usuário enquanto a revisão usa outra
      manualDrillClef: false, // usuário alterou manualmente a clave durante a revisão
      currentPrompt: null,

      // Interactive state for 'escrita' mode
      placedStep: 0,
      placedAcc: 'natural',
      lastFeedback: null,

      // Interactive state for 'tonalidade_para_armadura' builder
      builderType: 'none', // 'none' | '#' | 'b'
      builderCount: 0
    },

    midi: {
      supported: typeof navigator !== 'undefined' && typeof navigator.requestMIDIAccess === 'function',
      status: (typeof navigator !== 'undefined' && typeof navigator.requestMIDIAccess === 'function')
        ? 'disconnected'
        : 'unavailable', // 'disconnected' | 'connected' | 'unavailable'
      statusText: (typeof navigator !== 'undefined' && typeof navigator.requestMIDIAccess === 'function')
        ? 'Desconectado'
        : 'Web MIDI indisponível neste navegador',
      access: null,
      inputs: [],
      selectedDeviceId: 'all',
      lastNote: null
    }
  };

  /* ==========================================================================
     4. STAFF ENGINE v3 — SVG vetorial, altura dinâmica e linhas suplementares
     Claves, acidentes, cabeças de nota, chave (brace) e fórmula de compasso são caminhos SVG
     embutidos (nenhuma dependência de fontes do sistema: mesmo desenho no Windows, Android e iOS).
     Contornos dos glifos: Bravura © Steinberg Media Technologies GmbH, SIL Open Font License 1.1.
     Unidades dos glifos: w, y0, y1 em "espaços de pauta" (sp = distância entre duas linhas).
     ========================================================================== */
  const STAFF_GLYPHS = {"gClef":{"d":"M376 415C374 427 376 428 382 434C490 535 572 662 572 815C572 902 548 988 507 1048C492 1070 466 1098 455 1098C441 1098 410 1072 390 1050C316 968 292 843 292 739C292 681 299 616 306 575C308 563 309 561 297 551C153 432 0 289 0 87C0 -87 119 -252 364 -252C387 -252 413 -250 433 -246C444 -244 446 -243 448 -255C460 -322 475 -409 475 -456C475 -604 375 -622 316 -622C262 -622 236 -606 236 -593C236 -586 245 -583 268 -576C299 -567 335 -540 335 -482C335 -427 300 -380 239 -380C172 -380 132 -433 132 -495C132 -560 171 -658 322 -658C389 -658 519 -628 519 -458C519 -401 501 -306 490 -244C488 -232 489 -233 503 -227C604 -187 671 -102 671 11C671 139 577 252 430 252C404 252 404 252 401 270ZM470 943C503 943 530 916 530 861C530 750 435 660 356 591C349 585 345 586 343 599C339 625 337 659 337 691C337 847 409 943 470 943ZM361 262C364 243 364 244 346 238C258 208 201 129 201 44C201 -46 248 -110 316 -133C324 -136 336 -139 343 -139C351 -139 355 -134 355 -128C355 -121 347 -118 340 -115C298 -97 268 -54 268 -8C268 49 307 92 368 109C384 113 386 112 388 101L438 -197C440 -208 439 -208 424 -211C408 -214 388 -216 368 -216C193 -216 80 -119 80 20C80 79 90 158 173 252C233 319 279 356 326 394C336 402 338 401 340 390ZM430 103C428 115 429 118 441 117C522 110 589 42 589 -46C589 -109 551 -160 495 -188C483 -194 481 -194 479 -182Z","w":2.684,"y0":-2.632,"y1":4.392},"fClef":{"d":"M252 262C78 262 0 135 0 39C0 -41 42 -110 123 -110C186 -110 229 -66 229 -4C229 60 182 100 133 100C106 100 96 93 83 93C70 93 67 101 67 111C67 151 127 224 229 224C335 224 381 120 381 -37C381 -316 243 -472 10 -605C1 -610 -5 -615 -5 -623C-5 -629 -1 -635 8 -635C13 -635 19 -633 25 -630C271 -510 531 -332 531 -28C531 146 425 262 252 262ZM629 180C598 180 574 156 574 125C574 94 598 70 629 70C660 70 684 94 684 125C684 156 660 180 629 180ZM630 -71C599 -71 576 -94 576 -125C576 -156 599 -179 630 -179C661 -179 684 -156 684 -125C684 -94 661 -71 630 -71Z","w":2.736,"y0":-2.54,"y1":1.048},"sharp":{"d":"M237 118C244 121 249 129 249 135V206C249 211 246 214 242 214C240 214 239 214 237 213C237 213 217 205 212 204C205 204 198 209 198 217V339C198 345 192 350 184 350C174 350 168 345 168 339V209C167 199 164 186 155 180C143 173 109 159 92 155C83 155 80 167 80 175V295C80 301 73 306 66 306C56 306 50 301 50 295V160C50 146 44 136 38 133C32 130 12 122 12 122C5 120 0 112 0 106V35C0 29 3 26 9 26L11 27C12 27 27 33 35 37L36 38C44 38 50 28 50 20V-79C50 -90 45 -99 39 -102C33 -104 12 -113 12 -113C5 -115 0 -123 0 -129V-200C0 -206 3 -209 9 -209L11 -208C12 -208 26 -202 35 -199C36 -198 37 -198 38 -198C45 -198 50 -209 50 -214V-337C50 -343 56 -348 63 -348C73 -348 80 -343 80 -337V-198C80 -185 85 -178 90 -176L151 -151C151 -151 152 -151 152 -151L154 -150C163 -150 168 -162 168 -168V-293C168 -299 174 -304 181 -304C192 -304 198 -299 198 -293V-151C198 -143 202 -131 209 -128C216 -125 237 -117 237 -117C244 -114 249 -106 249 -100V-29C249 -24 246 -21 242 -21C240 -21 239 -21 237 -22L211 -32C205 -32 198 -26 198 -14V79C198 86 203 105 211 108ZM168 -45C162 -65 115 -85 92 -85C86 -85 81 -83 80 -80C78 -76 77 -54 77 -30C77 1 78 36 80 44C82 61 128 82 153 82C160 82 166 80 168 76C170 71 172 46 172 19C172 -8 170 -36 168 -45Z","w":0.996,"y0":-1.392,"y1":1.4},"flat":{"d":"M12 -170C15 -174 18 -175 21 -175C24 -175 27 -173 27 -173C57 -156 81 -129 106 -112C195 -50 226 11 226 57C226 114 182 150 136 153C119 153 95 145 81 136C75 131 64 122 59 122C57 122 56 122 54 123C47 126 43 133 43 140C44 162 50 402 50 422C50 433 41 439 31 439C17 439 1 429 0 411C0 411 4 -160 12 -170ZM47 -81C47 -81 44 -21 44 19C44 35 45 47 46 51C53 71 93 100 116 100C145 100 157 67 157 42C157 -12 111 -66 68 -93C64 -95 61 -96 58 -96C49 -96 47 -86 47 -81Z","w":0.904,"y0":-0.7,"y1":1.756},"natural":{"d":"M141 181C139 181 138 180 137 180C137 180 73 157 47 157C41 157 37 158 37 162V329C37 336 31 341 25 341H12C5 341 0 336 0 329V-186C0 -192 3 -195 9 -195L11 -194C12 -194 14 -194 15 -193C29 -187 85 -163 114 -163C124 -163 131 -166 131 -174V-323C131 -330 136 -335 143 -335H156C162 -335 168 -330 168 -323V179C168 184 164 187 160 187C159 187 157 187 156 186ZM37 39C37 53 98 79 122 79C128 79 131 78 131 74V-29C131 -47 74 -70 49 -70C42 -70 37 -68 37 -64Z","w":0.672,"y0":-1.34,"y1":1.364},"noteBlack":{"d":"M97 -125C186 -125 295 -43 295 42C295 93 255 125 198 125C88 125 0 44 0 -42C0 -94 43 -125 97 -125Z","w":1.18,"y0":-0.5,"y1":0.5},"brace":{"d":"M20 498C49 516 82 587 82 646C82 651 82 657 81 662C74 722 44 815 44 869C44 921 67 971 72 980C75 986 77 987 77 990C77 993 74 997 71 997C69 997 67 995 63 990C41 963 14 905 14 805C14 706 49 666 49 603C49 556 30 530 2 498C20 478 49 462 49 397C49 327 14 265 14 192C14 92 41 34 63 6C67 1 69 0 71 0C74 0 77 3 77 6C77 9 76 11 72 17C67 25 44 75 44 128C44 181 74 275 81 334C82 339 82 344 82 350C82 409 49 480 20 498Z","w":0.336,"y0":0.0,"y1":3.988},"ts0":{"d":"M450 0C450 139 354 251 235 251C116 251 20 139 20 0C20 -138 116 -250 235 -250C354 -250 450 -138 450 0ZM235 220C276 220 310 125 310 7C310 -110 276 -205 235 -205C193 -205 160 -110 160 7C160 125 193 220 235 220Z","w":1.88,"y0":-1.0,"y1":1.004},"ts1":{"d":"M24 13C24 13 20 7 20 0C20 -5 23 -11 31 -14C35 -15 39 -16 40 -16C50 -16 54 -7 54 -7C54 -7 97 62 108 81C112 88 116 91 118 91C122 91 124 83 124 77V-181C124 -204 101 -219 80 -219C73 -219 63 -222 63 -234C63 -245 72 -250 85 -250H298C314 -250 314 -234 314 -234C314 -234 314 -219 299 -219C285 -219 267 -201 267 -184V228C267 244 261 250 247 251C233 251 208 247 195 247C176 247 158 248 143 250C141 250 139 251 138 251C128 251 124 241 120 232Z","w":1.336,"y0":-1.0,"y1":1.004},"ts2":{"d":"M421 -91C421 -79 416 -77 409 -77C401 -77 398 -81 396 -88L395 -89C385 -114 377 -133 356 -133C351 -133 346 -132 339 -130C326 -125 319 -124 309 -119C289 -111 242 -95 201 -95C188 -95 175 -97 164 -101C186 -65 271 -35 293 -29C363 -10 426 19 426 102C426 208 322 254 229 254C159 254 97 248 48 191C31 170 20 145 20 118C20 104 23 90 29 75C44 44 75 20 111 20C172 20 181 83 181 108C181 168 112 171 112 191C114 205 132 229 191 229C280 229 281 162 281 133C281 42 206 -27 134 -71C79 -106 40 -155 23 -220L22 -223C22 -236 33 -257 48 -257C70 -257 82 -196 141 -196C181 -196 196 -250 285 -250C328 -250 405 -246 421 -91Z","w":1.784,"y0":-1.028,"y1":1.016},"ts3":{"d":"M213 248C212 248 211 248 209 248L202 249C201 249 199 249 198 249C112 249 26 192 26 139C26 106 45 62 107 58H112C156 58 178 90 178 123V131C175 168 150 170 145 172C140 174 125 172 125 186V190C127 207 158 215 167 215C252 215 260 162 260 138V131C260 57 201 28 138 25C128 24 114 19 114 8C114 -4 131 -4 139 -4C254 -4 263 -82 263 -95C263 -201 209 -213 187 -213C183 -213 179 -212 178 -212C170 -211 151 -211 150 -196V-191C150 -169 172 -154 173 -125C173 -83 144 -53 101 -53C97 -53 94 -53 90 -54C73 -57 54 -67 42 -80C25 -95 20 -119 20 -141C22 -219 93 -249 191 -251H200C299 -251 401 -200 401 -112V-105C399 -76 392 -57 373 -35C367 -27 359 -20 349 -14L328 -2L295 7C290 8 287 8 285 12C284 14 284 15 284 17C284 21 285 25 288 26C299 29 310 30 319 35C359 54 380 80 380 126C380 218 255 245 213 248Z","w":1.684,"y0":-1.004,"y1":0.996},"ts4":{"d":"M362 -74V140C362 148 361 157 350 157C341 157 336 155 330 148L235 33C231 28 226 22 226 10V-74H91C171 -6 331 221 334 233L335 236C335 245 328 251 320 251C311 251 270 249 252 249C234 249 189 251 181 251C172 251 158 248 158 232C158 108 60 -31 30 -73L24 -81C24 -81 24 -82 24 -82L23 -83C21 -88 20 -92 20 -95C20 -105 28 -112 40 -112H226V-175C226 -202 204 -210 186 -210C170 -210 163 -219 163 -229C163 -239 167 -250 182 -250H395C405 -250 415 -243 415 -229C415 -215 403 -209 393 -209C383 -209 362 -203 362 -171V-112H435C445 -112 450 -105 450 -93C450 -81 446 -74 435 -74Z","w":1.88,"y0":-1.0,"y1":1.004},"ts5":{"d":"M76 59C76 59 80 115 81 124C82 132 87 137 96 137H100C110 135 157 128 198 128C337 128 342 208 342 224C342 237 339 245 328 245C315 245 237 236 205 236C173 236 87 244 70 246C52 246 47 237 46 229L35 7V5C35 -8 45 -10 55 -10C65 -10 66 -1 77 10C87 20 111 43 145 43C179 43 248 24 248 -87C248 -197 189 -211 163 -211C155 -211 147 -211 140 -208C135 -205 129 -201 128 -194C128 -187 135 -183 140 -180C163 -166 178 -141 178 -113C178 -69 143 -35 100 -35C46 -35 24 -74 21 -109C20 -115 20 -121 20 -127C20 -210 74 -251 197 -251C317 -251 383 -177 383 -87C383 4 309 78 218 78C160 78 117 68 85 49C83 48 81 48 80 48C76 48 76 52 76 55Z","w":1.612,"y0":-1.004,"y1":0.984},"ts6":{"d":"M305 83C347 83 385 116 385 159C385 163 385 166 384 170C374 234 296 251 242 251C166 250 95 213 59 145C37 103 20 50 20 3V-1C21 -47 29 -99 51 -139C92 -213 141 -249 225 -249C270 -249 320 -242 356 -213C391 -185 414 -140 414 -95C414 -17 340 50 263 50C231 50 198 38 172 15C170 13 168 13 166 13C160 13 157 21 157 37C160 222 219 227 240 227C260 227 273 222 273 212C273 198 254 186 248 174C243 165 241 155 241 145C241 130 246 115 256 104C263 91 292 83 305 83ZM222 2C254 2 281 -48 281 -110C281 -172 254 -222 222 -222C190 -222 164 -172 164 -110C164 -48 190 2 222 2Z","w":1.736,"y0":-0.996,"y1":1.004},"ts7":{"d":"M421 204C421 231 421 244 404 244C403 244 387 240 383 233C376 221 362 164 337 164C312 164 265 249 182 249C124 249 109 226 95 213C81 200 75 196 68 195C60 195 47 209 42 219C40 223 35 226 30 226C25 226 20 223 20 214V49C20 49 21 33 31 33C39 33 42 42 46 53C56 78 69 136 114 136C154 136 202 61 260 61C288 61 302 76 310 82C313 84 317 86 319 86C323 86 325 83 326 77C326 49 249 -7 189 -78C151 -122 120 -180 120 -219C120 -240 120 -250 139 -250C157 -250 179 -241 204 -241C229 -241 276 -250 286 -250C296 -250 302 -242 302 -213C302 -46 421 97 421 200Z","w":1.764,"y0":-1.0,"y1":0.996},"ts8":{"d":"M334 36C370 59 394 92 394 142C394 244 247 259 220 259C104 259 25 206 25 122C25 53 64 16 112 -11C60 -36 20 -69 20 -132C20 -219 110 -259 209 -259C309 -259 416 -216 416 -81C416 -21 381 12 334 36ZM282 59C202 87 117 104 117 167C117 209 174 230 218 230C250 230 335 214 335 144C335 104 315 78 282 59ZM205 -226C138 -226 77 -192 77 -127C77 -87 112 -50 156 -33C229 -65 303 -86 303 -152C303 -192 272 -226 205 -226Z","w":1.744,"y0":-1.036,"y1":1.036},"ts9":{"d":"M129 -81C87 -81 49 -114 49 -157C49 -161 49 -164 50 -168C60 -232 138 -249 192 -249C268 -248 339 -211 375 -143C397 -101 414 -48 414 -1V3C413 49 405 101 383 141C342 215 293 251 209 251C164 251 114 244 78 215C43 187 20 142 20 97C20 19 94 -48 171 -48C203 -48 236 -36 262 -13C264 -11 266 -11 268 -11C274 -11 277 -19 277 -35C274 -220 215 -225 194 -225C174 -225 161 -220 161 -210C161 -196 180 -184 186 -172C191 -163 193 -153 193 -143C193 -128 188 -113 178 -102C171 -89 142 -81 129 -81ZM212 0C180 0 153 50 153 112C153 174 180 224 212 224C244 224 270 174 270 112C270 50 244 0 212 0Z","w":1.736,"y0":-0.996,"y1":1.004},"dsharp":{"d":"M190 -32C179 -26 143 -6 143 1C143 15 176 30 190 35C191 35 192 35 193 35L199 34C211 34 230 36 240 44C245 49 247 64 247 80C247 121 244 127 203 127C185 127 167 125 162 120C158 117 157 99 157 81C152 70 136 34 124 34C110 34 94 67 90 81C90 98 87 116 82 120C78 125 62 127 46 127C29 127 11 125 5 120C2 118 0 101 0 83C0 65 2 47 5 44C12 38 30 34 47 34C51 34 54 35 57 35C68 29 104 9 104 2C104 -11 72 -27 58 -32H48C30 -32 11 -34 5 -39C2 -42 0 -59 0 -77C0 -95 2 -113 5 -115C12 -121 28 -125 45 -125C60 -125 76 -122 82 -115C88 -110 90 -93 90 -77C90 -76 91 -74 92 -73C98 -59 110 -31 123 -31C136 -31 153 -63 157 -77C157 -95 158 -112 162 -115C169 -121 185 -125 202 -125C240 -125 247 -115 247 -79C247 -62 244 -44 240 -39C235 -34 217 -32 200 -32Z","w":1.0,"y0":-0.5,"y1":0.508},"dflat":{"d":"M314 151C296 151 283 144 267 135C260 131 252 122 243 122C241 122 239 122 238 123C231 125 228 132 228 140C228 161 234 402 234 421C234 432 225 437 215 437C202 437 186 428 184 411C184 411 185 274 187 135C172 145 155 151 136 151H130C111 151 99 144 83 135C75 131 68 122 59 122C57 122 56 122 54 123C47 125 43 132 43 140C43 161 50 402 50 421C50 432 41 437 31 437C17 437 1 428 0 411C0 411 5 -161 12 -170C15 -174 18 -175 21 -175C24 -175 27 -173 27 -173C58 -157 83 -129 106 -112C143 -86 171 -59 190 -35C192 -110 194 -167 197 -170C200 -174 203 -175 205 -175C208 -175 211 -173 211 -173C242 -157 266 -129 289 -113C379 -50 411 11 411 57C411 113 367 150 320 151ZM67 -93C64 -95 60 -96 58 -96C50 -96 47 -86 47 -80C47 -80 44 -21 44 18C44 34 45 46 46 50C52 70 93 100 117 100C147 100 157 66 157 41C157 -15 112 -65 67 -93ZM251 -93C247 -95 244 -96 242 -96C234 -96 231 -86 231 -80C231 -80 228 -11 228 27C228 38 228 47 229 50C235 70 277 100 301 100C311 100 319 97 325 90C334 78 340 61 340 41C340 -15 296 -65 251 -93Z","w":1.652,"y0":-0.7,"y1":1.748}};

  const STAFF_LINE_W = 0.085;   // espessura delicada de gravura profissional (× sp)
  const STAFF_LEDGER_W = 0.125; // espessura das linhas suplementares (× sp)
  const STAFF_STEM_W = 0.105;   // espessura esguia das hastes (× sp)
  const STAFF_PIANO_MIN_STEP = -23; // A0
  const STAFF_PIANO_MAX_STEP = 28;  // C8

  // Padrão de armadura de clave (Dó central = passo 0)
  const KEYSIG_SHARP_STEPS_TREBLE = [10, 7, 11, 8, 5, 9, 6]; // F5 C5 G5 D5 A4 E5 B4
  const KEYSIG_SHARP_STEPS_BASS   = [-4, -7, -3, -6, -9, -5, -8]; // F3 C3 G3 D3 A2 E3 B2
  const KEYSIG_FLAT_STEPS_TREBLE  = [6, 9, 5, 8, 4, 7, 3]; // B4 E5 A4 D5 G4 C5 F4
  const KEYSIG_FLAT_STEPS_BASS    = [-8, -5, -9, -6, -10, -7, -11]; // B2 E3 A2 D3 G2 C3 F2

  // Janela vertical mínima (em passos diatônicos acima/abaixo do Dó central) por clave.
  const STAFF_WINDOWS = {
    treble: { lo: -4, hi: 15 },
    bass:   { lo: -15, hi: 7 },
    grand:  { lo: -15, hi: 15 }
  };

  function stepToY(step, middleCY, spacing) {
    return middleCY - step * (spacing / 2);
  }

  function glyphPath(name, x, y, sp, fill, attrs) {
    const g = STAFF_GLYPHS[name];
    if (!g) return '';
    const s = sp / 250;
    return `<path data-glyph="${name}" d="${g.d}" transform="translate(${x.toFixed(2)} ${y.toFixed(2)}) scale(${s.toFixed(5)} ${(-s).toFixed(5)})" fill="${fill}"${attrs ? ' ' + attrs : ''}/>`;
  }

  function glyphWidthPx(name, sp) {
    const g = STAFF_GLYPHS[name];
    return g ? g.w * sp : 0;
  }

  /**
   * Janela vertical (em passos) que contém TODAS as notas pedidas, com margem para
   * linhas suplementares, acidentes e hastes. Nenhuma nota sai do desenho.
   * @param {string} clef 'treble' | 'bass' | 'grand'
   * @param {number[]} noteSteps passos das notas desenhadas (margem de 3,5 passos)
   * @param {number[]} rangeSteps limites de interação/anotações (margem de 1 passo)
   */
  function staffWindow(clef, noteSteps, rangeSteps) {
    const base = STAFF_WINDOWS[clef] || STAFF_WINDOWS.treble;
    let lo = base.lo;
    let hi = base.hi;
    (noteSteps || []).forEach(s => {
      if (typeof s !== 'number' || !isFinite(s)) return;
      lo = Math.min(lo, Math.floor(s - 3.5));
      hi = Math.max(hi, Math.ceil(s + 3.5));
    });
    (rangeSteps || []).forEach(s => {
      if (typeof s !== 'number' || !isFinite(s)) return;
      lo = Math.min(lo, Math.floor(s - 1));
      hi = Math.max(hi, Math.ceil(s + 1));
    });
    return { lo, hi };
  }

  function staffLinesMarkup(x1, x2, topY, sp) {
    const w = Math.max(0.85, sp * STAFF_LINE_W).toFixed(2);
    let html = '';
    for (let i = 0; i < 5; i++) {
      const y = topY + i * sp;
      html += `<line data-staff-line="${i}" x1="${x1}" y1="${y}" x2="${x2}" y2="${y}" stroke="var(--tx)" stroke-opacity="0.48" stroke-width="${w}"/>`;
    }
    return html;
  }

  function renderLedgerLinesMarkup(step, clef, x, middleCY, spacing, strokeColor) {
    const color = strokeColor || 'var(--tx)';
    const halfW = spacing * 0.98;
    const w = Math.max(1.1, spacing * STAFF_LEDGER_W).toFixed(2);
    let html = '';
    const addLine = (s) => {
      const ly = stepToY(s, middleCY, spacing);
      const isMidC = s === 0;
      html += `<line x1="${(x - halfW).toFixed(2)}" y1="${ly}" x2="${(x + halfW).toFixed(2)}" y2="${ly}" stroke="${isMidC ? 'var(--warn)' : color}" stroke-opacity="${isMidC ? '0.9' : '0.68'}" stroke-width="${w}" stroke-linecap="round"/>`;
    };

    if (clef === 'treble') {
      for (let s = 0; s >= step; s -= 2) addLine(s);
      for (let s = 12; s <= step; s += 2) addLine(s);
    } else if (clef === 'bass') {
      for (let s = 0; s <= step; s += 2) addLine(s);
      for (let s = -12; s >= step; s -= 2) addLine(s);
    } else {
      if (step === 0) addLine(0);
      for (let s = 12; s <= step; s += 2) addLine(s);
      for (let s = -12; s >= step; s -= 2) addLine(s);
    }
    return html;
  }

  function keySigWidth(accType, accCount, sp) {
    if (!accCount || accType === 'none') return 0;
    const name = accType === '#' ? 'sharp' : 'flat';
    return accCount * (glyphWidthPx(name, sp) + sp * 0.16);
  }

  function renderKeySigAccidentalsMarkup(clef, accType, accCount, startX, middleCY, spacing) {
    if (!accCount || accType === 'none') return '';
    const name = accType === '#' ? 'sharp' : 'flat';
    const stepX = glyphWidthPx(name, spacing) + spacing * 0.16;
    let html = '';
    for (let i = 0; i < accCount && i < 7; i++) {
      const x = startX + i * stepX;
      if (clef === 'treble' || clef === 'grand') {
        const tStep = accType === '#' ? KEYSIG_SHARP_STEPS_TREBLE[i] : KEYSIG_FLAT_STEPS_TREBLE[i];
        html += glyphPath(name, x, stepToY(tStep, middleCY, spacing), spacing, 'var(--tx)');
      }
      if (clef === 'bass' || clef === 'grand') {
        const bStep = accType === '#' ? KEYSIG_SHARP_STEPS_BASS[i] : KEYSIG_FLAT_STEPS_BASS[i];
        html += glyphPath(name, x, stepToY(bStep, middleCY, spacing), spacing, 'var(--tx)');
      }
    }
    return html;
  }

  function getAccidentalGlyph(acc) {
    if (acc === '#') return '♯';
    if (acc === 'b') return '♭';
    if (acc === 'natural-explicit' || acc === 'bequadro') return '♮';
    return '';
  }

  function accidentalNamesFrom(acc) {
    if (!acc) return [];
    if (acc === '#') return ['sharp'];
    if (acc === 'b') return ['flat'];
    if (acc === 'natural-explicit' || acc === 'bequadro') return ['natural'];
    const out = [];
    for (const ch of String(acc)) {
      if (ch === '♯') out.push('sharp');
      else if (ch === '♭') out.push('flat');
      else if (ch === '♮') out.push('natural');
      else if (ch === '𝄪') out.push('dsharp');
      else if (ch === '𝄫') out.push('dflat');
    }
    return out;
  }

  /** Acidentes (um ou mais glifos) à esquerda de xRight, alinhados ao passo da nota. */
  function accidentalsMarkup(acc, xRight, y, sp, fill, attrs) {
    const names = accidentalNamesFrom(acc);
    let x = xRight;
    let html = '';
    for (let i = names.length - 1; i >= 0; i--) {
      x -= glyphWidthPx(names[i], sp);
      html += glyphPath(names[i], x, y, sp, fill, attrs);
      x -= sp * 0.12;
    }
    return html;
  }

  function braceMarkup(xRight, yTop, yBot, sp) {
    const g = STAFF_GLYPHS.brace;
    if (!g) return '';
    const H = yBot - yTop;
    const sy = H / ((g.y1 - g.y0) * 250);
    const wantW = sp * 1.7;
    const sx = wantW / (g.w * 250);
    const tx = xRight - wantW;
    const ty = yBot + g.y0 * 250 * sy;
    return `<path d="${g.d}" transform="translate(${tx.toFixed(2)} ${ty.toFixed(2)}) scale(${sx.toFixed(5)} ${(-sy).toFixed(5)})" fill="var(--tx)" fill-opacity="0.9"/>`;
  }

  function timeSigMarkup(top, bottom, x, topLineY, sp) {
    const draw = (txt, cy) => {
      const digits = String(txt).split('');
      const total = digits.reduce((acc, d) => acc + glyphWidthPx('ts' + d, sp), 0);
      let cx = x - total / 2;
      let out = '';
      digits.forEach(d => {
        out += glyphPath('ts' + d, cx, cy, sp, 'var(--tx)');
        cx += glyphWidthPx('ts' + d, sp);
      });
      return out;
    };
    return draw(top, topLineY + sp) + draw(bottom, topLineY + 3 * sp);
  }

  /**
   * Sistema completo (linhas, claves, barras e chave) para 'treble', 'bass' ou 'grand'.
   * Devolve { html, clefEndX, tTop, bBot, ... } para o chamador posicionar armadura e notas.
   */
  function staffSystemMarkup(o) {
    const { clef, xStart, xEnd, middleCY, sp } = o;
    const showT = clef === 'treble' || clef === 'grand';
    const showB = clef === 'bass' || clef === 'grand';
    const tTop = stepToY(10, middleCY, sp);
    const tBot = stepToY(2, middleCY, sp);
    const bTop = stepToY(-2, middleCY, sp);
    const bBot = stepToY(-10, middleCY, sp);
    const clefX = xStart + sp * 0.72;
    const barW = Math.max(1.05, sp * 0.11);
    let html = '';

    if (showT) {
      html += staffLinesMarkup(xStart, xEnd, tTop, sp);
      html += glyphPath('gClef', clefX, stepToY(4, middleCY, sp), sp, 'var(--tx)', 'fill-opacity="0.78"');
    }
    if (showB) {
      html += staffLinesMarkup(xStart, xEnd, bTop, sp);
      html += glyphPath('fClef', clefX, stepToY(-4, middleCY, sp), sp, 'var(--tx)', 'fill-opacity="0.78"');
    }

    const yTop = showT ? tTop : bTop;
    const yBot = showB ? bBot : tBot;
    html += `<line x1="${xStart}" y1="${yTop - 0.3}" x2="${xStart}" y2="${yBot + 0.3}" stroke="var(--tx)" stroke-opacity="0.68" stroke-width="${barW.toFixed(2)}"/>`;
    if (clef === 'grand') html += braceMarkup(xStart - barW / 2 - 2, tTop, bBot, sp);

    if (o.finalBar === true) {
      html += `<line x1="${xEnd - sp * 0.55}" y1="${yTop}" x2="${xEnd - sp * 0.55}" y2="${yBot}" stroke="var(--tx)" stroke-opacity="0.65" stroke-width="${Math.max(1.0, sp * 0.095).toFixed(2)}"/>`;
      html += `<line x1="${xEnd - sp * 0.14}" y1="${yTop}" x2="${xEnd - sp * 0.14}" y2="${yBot}" stroke="var(--tx)" stroke-opacity="0.78" stroke-width="${(sp * 0.28).toFixed(2)}"/>`;
    } else if (o.finalBar === 'single') {
      html += `<line x1="${xEnd}" y1="${yTop}" x2="${xEnd}" y2="${yBot}" stroke="var(--tx)" stroke-opacity="0.45" stroke-width="${barW.toFixed(2)}"/>`;
    }

    if (clef === 'grand' && o.midCGuide !== false) {
      const strong = !!o.midCStrong;
      html += `<line x1="${(o.midCFrom != null ? o.midCFrom : clefX + sp * 3.4)}" y1="${middleCY}" x2="${xEnd - sp * 1.2}" y2="${middleCY}" stroke="${strong ? 'var(--warn)' : 'var(--mu)'}" stroke-opacity="${strong ? 0.95 : 0.38}" stroke-dasharray="${(sp * 0.24).toFixed(1)} ${(sp * 0.32).toFixed(1)}" stroke-width="${strong ? 1.7 : 1.0}"/>`;
    }

    return {
      html,
      clefEndX: clefX + Math.max(glyphWidthPx('gClef', sp), glyphWidthPx('fClef', sp)),
      tTop, tBot, bTop, bBot
    };
  }

  function stemInfo(step, clef) {
    const mid = clef === 'treble' ? 6 : (clef === 'bass' ? -6 : (step >= 0 ? 6 : -6));
    return { down: step >= mid, mid };
  }

  /** Desenha uma nota: linhas suplementares, acidente, cabeça (Bravura), haste e rótulo opcional. */
  function noteMarkup(n) {
    const sp = n.sp;
    const y = stepToY(n.step, n.middleCY, sp);
    const hw = 0.59 * sp;
    const opacity = typeof n.opacity === 'number' ? n.opacity : (n.ghost ? 0.7 : 1);
    const fill = n.fill || (n.step === 0 ? 'var(--warn)' : 'var(--ac)');
    const stroke = n.stroke || 'var(--tx)';
    let html = renderLedgerLinesMarkup(n.step, n.clef, n.x, n.middleCY, sp, stroke);

    html += accidentalsMarkup(n.accidental, n.x - hw - sp * 0.38, y, sp, stroke, opacity < 1 ? `opacity="${opacity}"` : '');

    if (n.stem !== false) {
      const sd = stemInfo(n.step, n.clef);
      const stemW = Math.max(1.15, sp * STAFF_STEM_W);
      const reach = Math.abs(n.step - sd.mid) * sp / 2;
      const len = Math.max(3.3 * sp, reach);
      const sx = sd.down ? n.x - hw + stemW / 2 : n.x + hw - stemW / 2;
      const y2 = sd.down ? y + len : y - len;
      html += `<line x1="${sx.toFixed(2)}" y1="${y}" x2="${sx.toFixed(2)}" y2="${y2.toFixed(2)}" stroke="${stroke}" stroke-opacity="${(opacity * 0.85).toFixed(2)}" stroke-width="${stemW.toFixed(2)}"/>`;
    }

    if (n.ghost) {
      html += `<ellipse cx="${n.x}" cy="${y}" rx="${(hw * 1.6).toFixed(2)}" ry="${(sp * 0.82).toFixed(2)}" fill="none" stroke="${fill}" stroke-width="1.7" stroke-dasharray="3.5 3" opacity="0.9"/>`;
    }
    html += glyphPath('noteBlack', n.x - hw, y, sp, fill, `opacity="${opacity}"`);

    if (n.label) {
      html += `<text x="${(n.x + sp * 1.55).toFixed(2)}" y="${(y + sp * 0.28).toFixed(2)}" font-size="${Math.round(sp * 0.74)}" font-weight="800" fill="${n.labelColor || stroke}" stroke="var(--paper)" stroke-width="${(sp * 0.28).toFixed(2)}" stroke-linejoin="round" paint-order="stroke" font-family="var(--sans)">${n.label}</text>`;
    }
    return html;
  }

  /* ==========================================================================
     5. PAUTA COMPACTA (flashcards, treino, armaduras) + FLASHCARD STAFF CONTRACT
     ========================================================================== */
  function buildCompactStaffMarkup(options) {
    const clef = options.clef || 'treble';
    const sp = options.spacing || 15;
    const accType = options.accType || 'none';
    const accCount = options.accCount || 0;
    const note = options.note || null;
    const compareNote = options.compareNote || null;
    const upcomingNotes = Array.isArray(options.upcomingNotes) ? options.upcomingNotes : [];
    const interactive = !!options.interactive;

    const noteSteps = [];
    if (note && typeof note.step === 'number') noteSteps.push(note.step);
    if (compareNote && typeof compareNote.step === 'number') noteSteps.push(compareNote.step);
    upcomingNotes.forEach(u => { if (u && typeof u.step === 'number') noteSteps.push(u.step); });
    const win = staffWindow(clef, noteSteps, options.windowSteps || []);
    const height = (win.hi - win.lo) * sp / 2;
    const middleCY = win.hi * sp / 2;

    const xStart = clef === 'grand' ? 36 : 20;
    const clefEnd = xStart + sp * 0.72 + Math.max(glyphWidthPx('gClef', sp), glyphWidthPx('fClef', sp));
    const keyStart = clefEnd + sp * 0.55;
    const keyEnd = keyStart + keySigWidth(accType, accCount, sp);
    const hasFlow = upcomingNotes.length > 0 && !compareNote;
    const noteX = Math.max(clefEnd + sp * 3.8, keyEnd + sp * 3.4);
    const flowGap = sp * 4.4;
    const minW = hasFlow ? (noteX + upcomingNotes.length * flowGap + sp * 3.2) : 440;
    const xEnd = Math.max(noteX + sp * (compareNote ? 7.4 : 5.4), minW - 14);
    const width = xEnd + 14;

    const sys = staffSystemMarkup({ clef, xStart, xEnd, middleCY, sp, midCStrong: false, finalBar: options.finalBar || false });
    let html = sys.html;

    if (accCount > 0 && accType !== 'none') {
      html += renderKeySigAccidentalsMarkup(clef, accType, accCount, keyStart, middleCY, sp);
    }

    if (hasFlow && note) {
      const bandTop = (clef === 'bass' ? sys.bTop : sys.tTop) - sp * 1.4;
      const bandBot = (clef === 'treble' ? sys.tBot : sys.bBot) + sp * 1.4;
      html += `<rect x="${(noteX - sp * 1.85).toFixed(1)}" y="${bandTop.toFixed(1)}" width="${(sp * 3.7).toFixed(1)}" height="${(bandBot - bandTop).toFixed(1)}" rx="${(sp * 0.55).toFixed(1)}" fill="var(--ac)" fill-opacity="0.07"/>`;
    }

    if (note) {
      html += noteMarkup({
        x: compareNote ? noteX - sp * 1.5 : noteX, step: note.step, clef, middleCY, sp,
        fill: note.fill, stroke: note.stroke, ghost: note.ghost, label: note.label,
        accidental: note.drawAccidental
      });
    }
    if (hasFlow) {
      upcomingNotes.forEach((u, idx) => {
        const ux = noteX + (idx + 1) * flowGap;
        const fade = Math.max(0.24, 0.48 - idx * 0.07);
        html += noteMarkup({
          x: ux, step: u.step, clef, middleCY, sp,
          fill: 'var(--tx)', stroke: 'var(--tx)', opacity: fade,
          accidental: u.drawAccidental
        });
      });
    }
    if (compareNote) {
      html += noteMarkup({
        x: noteX + sp * 2.1, step: compareNote.step, clef, middleCY, sp,
        fill: compareNote.fill || 'var(--ok)', stroke: compareNote.stroke || 'var(--ok)', label: compareNote.label,
        accidental: compareNote.drawAccidental
      });
    }

    if (interactive) {
      html = `<g pointer-events="none">${html}</g><rect x="0" y="0" width="${width}" height="${height}" fill="transparent" class="compact-staff-catcher" style="cursor:crosshair;"/>`;
    }

    return { width, height, middleCY, spacing: sp, html, minStep: win.lo, maxStep: win.hi };
  }

  /**
   * Evita que pautas compactas sejam ampliadas demais em telas largas (o que engrossa
   * linhas, claves e notas): no máximo 110% do tamanho desenhado.
   */
  function capStaffScale(svg, width) {
    if (!svg || !width) return;
    svg.style.maxWidth = Math.round(width * 1.1) + 'px';
    svg.style.marginInline = 'auto';
  }

  /**
   * Figuras de pauta do conteúdo didático, desenhadas pelo mesmo motor do treino.
   * spec = { pautas: [{ clave: 'treble'|'bass'|'grand', oitava: '8va'|'8vb', legenda,
   *          notas: [{ nota: 'C4' | 'F#3', cor: 'ac'|'warn'|'ok'|'no'|'tx', rotulo }] }] }
   */
  function parseNoteName(txt) {
    const m = /^([A-Ga-g])([#b]?)(-?\d)$/.exec(String(txt || '').trim());
    if (!m) return null;
    const letter = m[1].toUpperCase();
    return { step: (parseInt(m[3], 10) - 4) * 7 + DIATONIC_OFFSETS[letter], acc: m[2] || null };
  }

  /**
   * Uma pauta com várias notas lado a lado e um rótulo curto embaixo de cada uma.
   * spec: { clave: 'treble'|'bass', notas: [{ nota: 'F#4', cor: 'no'|'warn'|'ok'|'ac', rotulo }], legenda }
   * Usada no caderno de erros (mapa de fraquezas), no início e no fim da sessão.
   */
  function renderNoteRow(spec) {
    const clef = spec && spec.clave === 'bass' ? 'bass' : (spec && spec.clave === 'grand' ? 'grand' : 'treble');
    const sp = 15;
    const notas = (spec && Array.isArray(spec.notas) ? spec.notas : []).map(n => {
      const pn = parseNoteName(n.nota);
      return pn ? { ...pn, cor: n.cor, rotulo: n.rotulo } : null;
    }).filter(Boolean);
    const steps = notas.map(n => n.step);
    const win = staffWindow(clef, steps, []);
    const labelH = notas.some(n => n.rotulo) ? sp * 2.0 : 0;
    const staffH = (win.hi - win.lo) * sp / 2;
    const height = staffH + labelH;
    const middleCY = win.hi * sp / 2;
    const xStart = clef === 'grand' ? 36 : 20;
    const gap = notas.length <= 3 ? sp * 4.6 : sp * 3.8;
    const sysProbe = staffSystemMarkup({ clef, xStart, xEnd: xStart + 100, middleCY, sp });
    const minFirstX = sysProbe.clefEndX + sp * 2.8;
    const spanW = Math.max(0, notas.length - 1) * gap;
    const xEnd = Math.max(minFirstX + spanW + sp * 2.8, 300);
    const usableEnd = xEnd - sp * 2.0;
    const firstX = notas.length <= 3
      ? Math.max(minFirstX, minFirstX + ((usableEnd - minFirstX) - spanW) / 2)
      : minFirstX;
    const width = xEnd + 14;
    const sys = staffSystemMarkup({ clef, xStart, xEnd, middleCY, sp, midCGuide: clef === 'grand' });
    let html = sys.html;
    notas.forEach((n, i) => {
      const x = firstX + i * gap;
      const col = `var(--${['ac', 'warn', 'ok', 'no', 'tx'].indexOf(n.cor) >= 0 ? n.cor : 'ac'})`;
      html += noteMarkup({ x, step: n.step, clef, middleCY, sp, fill: col, stroke: col, accidental: n.acc, stem: false });
      if (n.rotulo) {
        html += `<text x="${x.toFixed(1)}" y="${(staffH + labelH * 0.72).toFixed(1)}" text-anchor="middle" font-size="${Math.round(sp * 0.88)}" font-weight="700" fill="${col}" stroke="var(--paper)" stroke-width="2.5" stroke-linejoin="round" paint-order="stroke" font-family="var(--sans)">${String(n.rotulo).replace(/[<>&]/g, '')}</text>`;
      }
    });
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', `0 0 ${width.toFixed(1)} ${height.toFixed(1)}`);
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', (spec && spec.legenda) || 'Notas na pauta');
    svg.setAttribute('class', 'nota-linha-svg');
    svg.innerHTML = html;
    capStaffScale(svg, Math.max(width, 320));
    return svg;
  }

  function renderStaffFigure(spec) {
    const svgNS = 'http://www.w3.org/2000/svg';
    const wrap = document.createElement('div');
    wrap.className = 'figura-pautas';
    const pautas = (spec && Array.isArray(spec.pautas)) ? spec.pautas : [];
    pautas.forEach(pz => {
      const clef = (pz.clave === 'bass' || pz.clave === 'grand') ? pz.clave : 'treble';
      const sp = 15;
      const notas = (Array.isArray(pz.notas) ? pz.notas : []).map(n => {
        const pn = parseNoteName(n.nota);
        return pn ? { ...pn, cor: n.cor, rotulo: n.rotulo } : null;
      }).filter(Boolean);
      const steps = notas.map(n => n.step);
      const range = [];
      const shift = pz.oitava === '8va' ? 1 : (pz.oitava === '8vb' ? -1 : 0);
      let bracketStep = null;
      if (shift) {
        bracketStep = shift > 0 ? Math.max(Math.max(...steps, 10) + 4, 13) : Math.min(Math.min(...steps, -10) - 4, clef === 'bass' ? -13 : -1);
        range.push(bracketStep + (shift > 0 ? 2 : -2));
      }
      const win = staffWindow(clef, steps, range);
      const height = (win.hi - win.lo) * sp / 2;
      const middleCY = win.hi * sp / 2;
      const xStart = clef === 'grand' ? 36 : 20;
      const hasLabels = notas.some(n => n.rotulo);
      const xEnd = hasLabels ? 400 : 240;
      const width = xEnd + 14;
      const sys = staffSystemMarkup({ clef, xStart, xEnd, middleCY, sp, midCGuide: clef === 'grand', midCStrong: notas.some(n => n.step === 0) });
      let html = sys.html;
      const noteX = sys.clefEndX + sp * 3.2;
      notas.forEach(n => {
        const col = `var(--${['ac', 'warn', 'ok', 'no', 'tx'].indexOf(n.cor) >= 0 ? n.cor : 'ac'})`;
        html += noteMarkup({
          x: noteX, step: n.step, clef, middleCY, sp, fill: col, accidental: n.acc,
          stem: notas.length === 1, label: n.rotulo || null, labelColor: col
        });
      });
      if (bracketStep !== null) {
        const by = stepToY(bracketStep, middleCY, sp);
        const col = shift > 0 ? 'var(--ac)' : 'var(--warn)';
        const bx = noteX - sp * 2.2;
        const bEnd = xEnd - sp * 1.2;
        const hook = shift > 0 ? sp * 0.8 : -sp * 0.8;
        html += `<text x="${bx.toFixed(1)}" y="${(by + sp * 0.32).toFixed(1)}" font-size="${Math.round(sp * 0.95)}" font-weight="800" font-style="italic" fill="${col}" font-family="serif">${shift > 0 ? '8va' : '8vb'}</text>`;
        html += `<line x1="${(bx + sp * 2.1).toFixed(1)}" y1="${by.toFixed(1)}" x2="${bEnd.toFixed(1)}" y2="${by.toFixed(1)}" stroke="${col}" stroke-width="1.4" stroke-dasharray="5 4"/>`;
        html += `<line x1="${bEnd.toFixed(1)}" y1="${by.toFixed(1)}" x2="${bEnd.toFixed(1)}" y2="${(by + hook).toFixed(1)}" stroke="${col}" stroke-width="1.4"/>`;
      }
      const svg = document.createElementNS(svgNS, 'svg');
      svg.setAttribute('viewBox', `0 0 ${width} ${height.toFixed(1)}`);
      svg.setAttribute('role', 'img');
      svg.setAttribute('aria-label', pz.legenda || 'Pauta');
      svg.setAttribute('class', 'figura-pauta-svg');
      svg.innerHTML = html;
      capStaffScale(svg, width);
      const cell = document.createElement('div');
      cell.className = 'figura-pauta';
      cell.appendChild(svg);
      if (pz.legenda) {
        const cap = document.createElement('p');
        cap.className = 'figura-pauta-leg';
        cap.textContent = pz.legenda;
        cell.appendChild(cap);
      }
      wrap.appendChild(cell);
    });
    return wrap;
  }

  function renderFlashcardStaffSvg(staffNote) {
    const svgNS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(svgNS, 'svg');

    const cfg = staffNote || {};
    const clef = (cfg.clef === 'bass' || cfg.clef === 'grand') ? cfg.clef : 'treble';
    const letter = (cfg.letter || 'C').toUpperCase();
    const octave = typeof cfg.octave === 'number' ? cfg.octave : 4;
    const acc = (cfg.accidental === '#' || cfg.accidental === 'b') ? cfg.accidental : '';
    const step = (octave - 4) * 7 + (DIATONIC_OFFSETS[letter] ?? 0);

    let accType = 'none';
    let accCount = 0;
    if (cfg.keySigId) {
      const k = TONALITIES.find(t => t.id === cfg.keySigId);
      if (k) {
        accType = k.accType;
        accCount = k.accCount;
      }
    }

    const built = buildCompactStaffMarkup({
      clef,
      accType,
      accCount,
      interactive: false,
      note: {
        step,
        drawAccidental: acc || null
      }
    });

    svg.setAttribute('viewBox', `0 0 ${built.width} ${built.height}`);

    capStaffScale(svg, built.width);
    svg.setAttribute('class', 'fc-staff-svg');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Partitura exibindo nota musical na clave para identificação');
    svg.innerHTML = built.html;
    return svg;
  }

  /* ==========================================================================
     6. PAUTA DUPLA GRANDE (Partitura & Teclado) — layout largo e layout de celular
     ========================================================================== */
  let lastGrandLayoutNarrow = null;

  function getGrandLayout(svgElement) {
    const host = svgElement && svgElement.parentElement;
    const hostW = host ? host.clientWidth : 0;
    const narrow = hostW > 0 ? hostW < 560 : (typeof window !== 'undefined' && window.innerWidth < 700);
    return narrow
      ? { narrow: true, W: 380, sp: 17, xStart: 54, xEnd: 366, noteX: 216 }
      : { narrow: false, W: 780, sp: 16, xStart: 80, xEnd: 752, noteX: 420 };
  }

  function renderGrandStaffSvg(svgElement, noteData, options = {}) {
    if (!svgElement || !noteData) return;
    const { showTransBracket = true, interactive = true, octaveShift = 0, showClefConnection = false, onStepPicked = null } = options;
    const L = getGrandLayout(svgElement);
    lastGrandLayoutNarrow = L.narrow;
    const sp = L.sp;
    const step = noteData.step;

    const wantBracket = showTransBracket && octaveShift !== 0;
    const bracketStep = wantBracket
      ? (octaveShift > 0 ? Math.max(step + 5.5, 13.5) : Math.min(step - 5.5, -13.5))
      : null;
    const win = staffWindow('grand', [step], wantBracket ? [bracketStep + (octaveShift > 0 ? 2.5 : -2.5)] : []);
    const H = (win.hi - win.lo) * sp / 2;
    const middleCY = win.hi * sp / 2;
    svgElement.setAttribute('viewBox', `0 0 ${L.W} ${H.toFixed(1)}`);

    const sys = staffSystemMarkup({
      clef: 'grand', xStart: L.xStart, xEnd: L.xEnd, middleCY, sp,
      midCStrong: showClefConnection, midCFrom: L.xStart + sp * 3.6, finalBar: 'single'
    });
    let html = sys.html;

    if (!L.narrow) {
      html += `<text x="${L.xStart + sp * 3.7}" y="${sys.tTop - sp * 0.55}" font-size="11.5" fill="var(--mu)" font-family="var(--sans)">Clave de Sol · mão direita</text>`;
      html += `<text x="${L.xStart + sp * 3.7}" y="${sys.bBot + sp * 1.25}" font-size="11.5" fill="var(--mu)" font-family="var(--sans)">Clave de Fá · mão esquerda</text>`;
    }
    const midTagTxt = L.narrow ? 'C4' : 'Dó central (C4)';
    const midTagW = L.narrow ? 28 : 96;
    const midTagX = L.xEnd - sp * 0.8 - midTagW;
    html += `<rect x="${midTagX.toFixed(1)}" y="${(middleCY - 9).toFixed(1)}" width="${midTagW}" height="18" rx="6" fill="var(--paper)" stroke="var(--warn)" stroke-opacity="0.35" stroke-width="1"/>`;
    html += `<text x="${(midTagX + midTagW / 2).toFixed(1)}" y="${(middleCY + 3.5).toFixed(1)}" font-size="${L.narrow ? 10 : 11}" fill="var(--warn)" font-weight="700" text-anchor="middle" font-family="var(--sans)">${midTagTxt}</text>`;

    const acc = noteData.accidental === '#' ? '#' : (noteData.accidental === 'b' ? 'b' : null);
    const accGlyph = acc === '#' ? '♯' : (acc === 'b' ? '♭' : '');
    const label = `${noteData.letter}${accGlyph}${noteData.octave}<tspan font-size="${Math.round(sp * 0.62)}" font-weight="600" fill="var(--mu)"> ${noteData.solfege || ''}</tspan>`;
    html += noteMarkup({
      x: L.noteX, step, clef: 'grand', middleCY, sp,
      fill: step === 0 ? 'var(--warn)' : 'var(--ac)', accidental: acc, label
    });

    if (wantBracket) {
      const by = stepToY(bracketStep, middleCY, sp);
      const bStartX = L.noteX - sp * 2.4;
      const bEndX = L.noteX + sp * (L.narrow ? 6.2 : 7.4);
      const up = octaveShift > 0;
      const col = up ? 'var(--ac)' : 'var(--warn)';
      const txt = up ? (octaveShift === 1 ? '8va' : '15ma') : (octaveShift === -1 ? '8vb' : '15mb');
      const hook = up ? sp * 0.8 : -sp * 0.8;
      html += `
        <g class="${up ? 'octave-bracket-alta' : 'octave-bracket-bassa'}">
          <text x="${bStartX}" y="${by + 5}" font-size="${Math.round(sp * 0.95)}" font-weight="800" font-style="italic" fill="${col}" font-family="serif">${txt}</text>
          <line x1="${bStartX + sp * 2.1}" y1="${by}" x2="${bEndX}" y2="${by}" stroke="${col}" stroke-width="1.9" stroke-dasharray="5 4"/>
          <line x1="${bEndX}" y1="${by}" x2="${bEndX}" y2="${by + hook}" stroke="${col}" stroke-width="1.9"/>
          <text x="${bStartX + sp * 2.1}" y="${by + (up ? -sp * 0.45 : sp * 1.15)}" font-size="${Math.round(sp * 0.62)}" font-weight="700" fill="${col}" font-family="var(--sans)">${up ? `Tocar ${Math.abs(octaveShift)} oitava(s) acima` : `Tocar ${Math.abs(octaveShift)} oitava(s) abaixo`}</text>
        </g>`;
    }

    if (interactive) {
      html = `<g pointer-events="none">${html}</g><rect x="0" y="0" width="${L.W}" height="${H.toFixed(1)}" fill="transparent" class="staff-click-catcher" style="cursor:crosshair;"></rect>`;
    }

    svgElement.innerHTML = html;

    if (interactive && onStepPicked) {
      const clickCatcher = svgElement.querySelector('.staff-click-catcher');
      if (clickCatcher) {
        clickCatcher.addEventListener('click', (e) => {
          const rect = svgElement.getBoundingClientRect();
          if (!rect.height) return;
          const viewY = ((e.clientY - rect.top) / rect.height) * H;
          const rawStep = Math.round((middleCY - viewY) / (sp / 2));
          onStepPicked(Math.max(STAFF_PIANO_MIN_STEP, Math.min(STAFF_PIANO_MAX_STEP, rawStep)));
        });
      }
    }
  }

  // Re-desenha a pauta dupla quando o layout muda entre celular e computador (rotação, redimensionamento).
  (function wireStaffResize() {
    if (typeof window === 'undefined') return;
    let timer = null;
    window.addEventListener('resize', () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        const svg = document.querySelector('[data-role="grand-svg"]');
        if (!svg || !document.contains(svg) || lastGrandLayoutNarrow === null) return;
        if (getGrandLayout(svg).narrow !== lastGrandLayoutNarrow && typeof modState !== 'undefined' &&
            typeof modState._updateReflectorFn === 'function') {
          modState._updateReflectorFn();
          if (typeof modState._renderCompassoFn === 'function') modState._renderCompassoFn();
        }
      }, 180);
    });
  })();

  /* ==========================================================================
     7. DRAGGABLE / SCROLLABLE INTERACTIVE PIANO KEYBOARD COMPONENT
     ========================================================================== */
  function getKeyOverlayHtml(key, format) {
    if (format === 'solfege') {
      return `${key.sharpSolfege}<span class="key-label-octave">${key.octave}</span>`;
    }
    if (format === 'complete') {
      return `${key.sharpName}${key.octave}<span class="key-label-octave">${key.sharpSolfege}</span>`;
    }
    // default 'anglo'
    return `${key.sharpName}<span class="key-label-octave">${key.octave}</span>`;
  }

  function centerKeyboardOnC4(scrollWrapper, instant = false) {
    if (!scrollWrapper) return;
    const middleCKey = scrollWrapper.querySelector('.piano-key[data-midi="60"], .is-middle-c');
    if (middleCKey) {
      const offset = middleCKey.offsetLeft - (scrollWrapper.clientWidth / 2) + (middleCKey.clientWidth / 2);
      try {
        scrollWrapper.scrollTo({ left: Math.max(0, offset), behavior: instant ? 'auto' : 'smooth' });
      } catch (e) {
        scrollWrapper.scrollLeft = Math.max(0, offset);
      }
    }
  }

  function populateOctaveStrip(stripEl, trackEl, labelFormat, showMiddleC, clefRange) {
    if (!stripEl || !trackEl) return [];
    const whites = Array.from(trackEl.querySelectorAll('.key-white'));
    const whiteMidis = whites.map(el => parseInt(el.dataset.midi, 10));
    let html = '';
    if (clefRange && Number.isInteger(clefRange.lo) && Number.isInteger(clefRange.hi) && clefRange.hi >= clefRange.lo) {
      const span = clefRange.hi - clefRange.lo + 1;
      html += `<span class="tk-oct-range" style="left: calc(var(--wk) * ${clefRange.lo}); width: calc(var(--wk) * ${span})" aria-hidden="true"></span>`;
    }
    whites.forEach((el, idx) => {
      const midi = whiteMidis[idx];
      if (midi % 12 === 0) {
        const key = ALL_KEYS.find(k => k.midi === midi);
        if (!key) return;
        const label = labelFormat === 'solfege' ? `Dó${key.octave}` : `C${key.octave}`;
        html += `<span class="tk-oct${showMiddleC && midi === 60 ? ' tk-oct-c4' : ''}" style="left: calc(var(--wk) * ${idx})">${label}</span>`;
      } else if (midi % 12 === 5) {
        html += `<span class="tk-oct tk-oct-tick" style="left: calc(var(--wk) * ${idx})" aria-hidden="true"></span>`;
      }
    });
    stripEl.innerHTML = html;
    return whiteMidis;
  }

  function wireOctaveStripScroll(stripEl, scrollWrap) {
    if (!stripEl || !scrollWrap) return;
    let drag = null;
    stripEl.addEventListener('pointerdown', (e) => {
      e.stopPropagation();
      if (e.pointerType !== 'mouse' || e.button !== 0) return;
      if (e.cancelable) e.preventDefault();
      drag = { x: e.clientX, left: scrollWrap.scrollLeft, id: e.pointerId };
      stripEl.classList.add('is-dragging');
      try { stripEl.setPointerCapture(e.pointerId); } catch (err) {}
    });
    stripEl.addEventListener('pointermove', (e) => {
      e.stopPropagation();
      if (!drag || e.pointerId !== drag.id) return;
      scrollWrap.scrollLeft = drag.left - (e.clientX - drag.x);
    });
    const endDrag = (e) => {
      e.stopPropagation();
      if (!drag || (e.pointerId !== undefined && e.pointerId !== drag.id)) return;
      drag = null;
      stripEl.classList.remove('is-dragging');
    };
    stripEl.addEventListener('pointerup', endDrag);
    stripEl.addEventListener('pointercancel', endDrag);
    stripEl.addEventListener('click', (e) => e.stopPropagation());
  }

  function renderPianoTrackKeys(trackEl, opts) {
    if (!trackEl) return;
    trackEl._renderOpts = opts;
    trackEl.innerHTML = '';
    const range = opts.range || 'medium';
    const labelFormat = opts.labelFormat || 'anglo';
    const showLabels = opts.showLabels === true;
    const showMiddleC = opts.showMiddleC === true;
    const mode = opts.mode || 'plain'; // 'plain' | 'reflector' | 'chord' | 'training'
    const onKeyActivated = opts.onKeyActivated || null;

    trackEl.classList.toggle('labels-hidden', !showLabels);

    let filteredKeys = ALL_KEYS;
    if (range === 'mobile') {
      filteredKeys = ALL_KEYS.filter(k => k.midi >= 48 && k.midi <= 83);
    } else if (range === 'medium') {
      filteredKeys = ALL_KEYS.filter(k => k.midi >= 36 && k.midi <= 96);
    }

    const writtenMidi = opts.writtenMidi || 60;
    const soundingMidi = opts.soundingMidi || 60;
    const chordNotes = opts.chordNotes || [];
    const scalePitchClasses = opts.scalePitchClasses || [];

    const createKeyEl = (key, leftPos = null) => {
      const el = document.createElement('div');
      el.className = `piano-key ${key.isBlack ? 'key-black' : 'key-white'}`;
      el.dataset.midi = String(key.midi);
      el.dataset.name = key.fullNameSharp;
      el.setAttribute('role', 'button');
      el.setAttribute('tabindex', '0');
      el.setAttribute('aria-label', `${key.fullNameSharp} (${key.fullSolfegeSharp})`);
      if (leftPos !== null) el.style.left = typeof leftPos === 'number' ? `${leftPos}px` : leftPos;

      if (key.isMiddleC && showMiddleC) {
        el.classList.add('is-middle-c');
        const marker = document.createElement('div');
        marker.className = 'middle-c-marker';
        const tag = document.createElement('div');
        tag.className = 'middle-c-tag';
        tag.textContent = 'C4';
        el.appendChild(marker);
        el.appendChild(tag);
      }

      if (mode === 'chord') {
        const chordMatch = chordNotes.find(cn => cn.midi === key.midi);
        if (chordMatch) {
          el.classList.add('highlight-chord');
          const degChar = chordMatch.degreeLabel[0] || 'T';
          if (degChar === 'T' || degChar === '1') el.classList.add('chord-root');
          else if (degChar === '3') el.classList.add('chord-third');
          else if (degChar === '5') el.classList.add('chord-fifth');
          else if (degChar === '7') el.classList.add('chord-seventh');
          else el.classList.add('chord-ext');

          const badge = document.createElement('div');
          badge.className = `key-role-badge chord-degree-badge chord-badge-${degChar}`;
          badge.textContent = chordMatch.degreeLabel;
          el.appendChild(badge);
        }
      } else if (mode === 'reflector') {
        const isWritten = key.midi === writtenMidi;
        const isSounding = key.midi === soundingMidi;
        if (isWritten && isSounding) {
          el.classList.add('highlight-sounding');
          const badge = document.createElement('div');
          badge.className = 'key-role-badge exact-badge';
          badge.textContent = 'NOTA';
          el.appendChild(badge);
        } else if (isWritten) {
          el.classList.add('highlight-written');
          const badge = document.createElement('div');
          badge.className = 'key-role-badge written-badge';
          badge.textContent = key.isBlack ? 'ESC' : 'ESCRITA';
          el.appendChild(badge);
        } else if (isSounding) {
          el.classList.add('highlight-sounding');
          const badge = document.createElement('div');
          badge.className = 'key-role-badge sounding-badge';
          badge.textContent = key.isBlack ? 'TOC' : 'TOCADA';
          el.appendChild(badge);
        }
      }

      // Enharmonic pitch-class matching for scale highlight (fixes E#, B#, Cb, Fb!)
      if (scalePitchClasses.length && scalePitchClasses.includes(key.semitone)) {
        el.classList.add('highlight-scale');
      }

      const labelEl = document.createElement('div');
      labelEl.className = 'key-label';
      labelEl.innerHTML = getKeyOverlayHtml(key, labelFormat);
      el.appendChild(labelEl);

      el.addEventListener('keydown', (ev) => {
        if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          el.classList.add('active-press');
          setTimeout(() => el.classList.remove('active-press'), 180);
          if (onKeyActivated) onKeyActivated(key, el, 'keyboard');
        }
      });

      return el;
    };

    // White keys
    filteredKeys.forEach(key => {
      if (!key.isBlack) trackEl.appendChild(createKeyEl(key));
    });

    // Black keys positioned over white keys
    let whiteCount = 0;
    filteredKeys.forEach(key => {
      if (!key.isBlack) {
        whiteCount++;
      } else {
        // A posição acompanha a largura proporcional definida por CSS (--wk/--bk)
        const leftPos = `calc(var(--wk) * ${whiteCount} - var(--bk) / 2)`;
        trackEl.appendChild(createKeyEl(key, leftPos));
      }
    });
    trackEl.classList.toggle('keys-fluid', !!opts.fluid);
    if (typeof trackEl._afterRender === 'function') trackEl._afterRender();
  }

  function wireKeyboardScrollAndPointer(scrollWrapper, trackEl, onKeyActivated) {
    if (!scrollWrapper || !trackEl) return;

    let pointerState = null;

    scrollWrapper.addEventListener('pointerdown', (e) => {
      if (e.target.closest('.tk-oct-strip')) return;
      audio.resume();
      const keyEl = e.target.closest('.piano-key');
      pointerState = {
        id: e.pointerId,
        startX: e.clientX,
        startY: e.clientY,
        startScrollLeft: scrollWrapper.scrollLeft,
        moved: false,
        pointerType: e.pointerType,
        keyEl
      };
    });

    scrollWrapper.addEventListener('pointermove', (e) => {
      if (!pointerState || e.pointerId !== pointerState.id) return;
      const dx = e.clientX - pointerState.startX;
      const dy = e.clientY - pointerState.startY;
      if (Math.hypot(dx, dy) > 14) {
        pointerState.moved = true;
      }
      if (pointerState.pointerType === 'mouse' && pointerState.moved) {
        scrollWrapper.scrollLeft = pointerState.startScrollLeft - dx;
      }
    });

    scrollWrapper.addEventListener('pointerup', (e) => {
      if (!pointerState || e.pointerId !== pointerState.id) return;
      const st = pointerState;
      pointerState = null;
      if (st.moved || !st.keyEl) return;
      const midi = parseInt(st.keyEl.dataset.midi, 10);
      const keyObj = ALL_KEYS.find(k => k.midi === midi);
      if (!keyObj) return;
      st.keyEl.classList.add('active-press');
      setTimeout(() => st.keyEl.classList.remove('active-press'), 180);
      if (onKeyActivated) onKeyActivated(keyObj, st.keyEl, 'pointer');
    });

    scrollWrapper.addEventListener('pointercancel', () => {
      pointerState = null;
    });
  }

  /* ==========================================================================
     8. PREFERÊNCIAS PERSISTENTES E CENTRAL DE CONFIGURAÇÕES (engrenagem do topo)
     Todas as preferências do app ficam aqui; as telas mostram apenas ações.
     ========================================================================== */
  const PIANO_RANGES = [
    { id: 'mobile', label: 'Central (C3–B5)' },
    { id: 'medium', label: 'Estendida (C2–C7)' },
    { id: 'full', label: '88 teclas (A0–C8)' }
  ];
  const LABEL_FORMATS = [
    { id: 'anglo', label: 'Cifra (C4, F#3)' },
    { id: 'solfege', label: 'Solfejo (Dó 4)' },
    { id: 'complete', label: 'Completo (C4 / Dó 4)' }
  ];
  const TRAINING_CLEFS = [
    { id: 'treble', label: 'Clave de Sol' },
    { id: 'bass', label: 'Clave de Fá' },
    { id: 'grand', label: 'Pauta dupla (Sol e Fá)' }
  ];
  const SESSION_LENGTHS = [
    { id: '5', label: '5 itens' },
    { id: '10', label: '10 itens' },
    { id: '20', label: '20 itens' },
    { id: '50', label: '50 itens' },
    { id: '100', label: '100 itens' },
    { id: 'unlimited', label: 'Ilimitada (até Encerrar)' }
  ];
  const ARM_SUBMODES = [
    { id: 'armadura_para_tonalidade', label: 'Armadura → Tonalidade' },
    { id: 'tonalidade_para_armadura', label: 'Tonalidade → Armadura' },
    { id: 'contagem', label: 'Contagem de sustenidos e bemóis' }
  ];
  const ARM_FILTERS = [
    { id: 'all', label: 'Maiores e menores' },
    { id: 'major', label: 'Apenas maiores' },
    { id: 'minor', label: 'Apenas menores' }
  ];
  const TRAINING_PREF_KEYS = [
    'clef', 'keySigMode', 'keySigAffectsNotes', 'includeAccidentals',
    'includeLedgerLines', 'ledgerWeight', 'accidentalRate', 'avoidWhiteEnharmonics',
    'motionMode', 'armaduraSubMode', 'armaduraFilter',
    'sessionLength', 'flowMode', 'timedTraining', 'timedSeconds'
  ];
  const LEDGER_WEIGHTS = [
    { id: '25', label: 'Poucas (25%)' },
    { id: '50', label: 'Metade (50%)' },
    { id: '75', label: 'Maioria (75%)' }
  ];
  const ACCIDENTAL_RATES = [
    { id: '10', label: 'Poucos (10%)' },
    { id: '25', label: 'Alguns (25%)' },
    { id: '50', label: 'Muitos (50%)' }
  ];
  const MOTION_MODES = [
    { id: 'livre', label: 'Livre (qualquer altura)' },
    { id: 'conjunto', label: 'Graus conjuntos e terças' },
    { id: 'saltos', label: 'Saltos (quarta até oitava)' }
  ];

  function hasId(list, id) { return list.some(o => o.id === id); }
  function validTrainingPref(key, v) {
    switch (key) {
      case 'clef': return hasId(TRAINING_CLEFS, v);
      case 'keySigMode': return v === 'random' || TONALITIES.some(k => k.id === v);
      case 'armaduraSubMode': return hasId(ARM_SUBMODES, v);
      case 'armaduraFilter': return hasId(ARM_FILTERS, v);
      case 'sessionLength': return v === 'unlimited' || [5, 10, 20, 50, 100].indexOf(v) >= 0;
      case 'ledgerWeight': return [25, 50, 75].indexOf(v) >= 0;
      case 'accidentalRate': return [10, 25, 50].indexOf(v) >= 0;
      case 'motionMode': return hasId(MOTION_MODES, v);
      case 'timedSeconds': return typeof v === 'number' && Number.isInteger(v) && v >= 1 && v <= 10;
      default: return typeof v === 'boolean';
    }
  }

  function getCfg() {
    const s = getShellState();
    if (!s) return null;
    if (!s.cfg || typeof s.cfg !== 'object') s.cfg = {};
    return s.cfg;
  }

  /** Carrega as preferências salvas (S.cfg) para o estado das ferramentas e do treino. */
  function applyStoredPrefs() {
    audio.setVolume(0.8);
    audio.enabled = true;
    modState.tool.pianoRange = 'medium';
    modState.training.pianoRange = 'medium';
    modState.tool.keyOverlayMode = 'anglo';
    modState.training.labelFormat = 'anglo';
    modState.tool.showKeyLabels = false;
    modState.training.showKeyLabels = false;
    modState.tool.showMiddleCMarker = false;
    modState.training.showMiddleCMarker = false;
    TRAINING_PREF_KEYS.forEach(k => {
      modState.training[k] = DEFAULT_TRAINING_PREFS[k];
    });

    const cfg = getCfg();
    if (!cfg) {
      modState.training.savedClef = null;
      modState.training.manualDrillClef = false;
      return;
    }
    if (typeof cfg.volume === 'number' && isFinite(cfg.volume)) audio.setVolume(cfg.volume);
    if (typeof cfg.audioOn === 'boolean') audio.enabled = cfg.audioOn;
    if (hasId(PIANO_RANGES, cfg.pianoRange)) {
      modState.tool.pianoRange = cfg.pianoRange;
      modState.training.pianoRange = cfg.pianoRange;
    }
    if (hasId(LABEL_FORMATS, cfg.labelFormat)) {
      modState.tool.keyOverlayMode = cfg.labelFormat;
      modState.training.labelFormat = cfg.labelFormat;
    }
    modState.tool.showKeyLabels = getCfgFlag('showKeyLabels', false);
    modState.training.showKeyLabels = modState.tool.showKeyLabels;
    modState.tool.showMiddleCMarker = getCfgFlag('showMiddleCMarker', false);
    modState.training.showMiddleCMarker = modState.tool.showMiddleCMarker;
    const tp = cfg.treino;
    if (tp && typeof tp === 'object' && !Array.isArray(tp)) {
      TRAINING_PREF_KEYS.forEach(k => {
        if (Object.prototype.hasOwnProperty.call(tp, k) && validTrainingPref(k, tp[k])) modState.training[k] = tp[k];
      });
    } else {
      modState.training.savedClef = null;
      modState.training.manualDrillClef = false;
    }
  }

  function savePref(key, val) {
    const cfg = getCfg();
    if (!cfg) return;
    cfg[key] = val;
    saveShellState();
  }

  function saveTrainingPrefs() {
    const out = {};
    TRAINING_PREF_KEYS.forEach(k => { out[k] = modState.training[k]; });
    // Durante a revisão do caderno a clave pode ser trocada só para a sessão
    if (modState.training.savedClef) out.clef = modState.training.savedClef;
    savePref('treino', out);
  }

  /** Aplica uma mudança de preferência à tela aberta (treino ou ferramenta). */
  function rerenderActiveView(restartTraining, startOpts) {
    if (modState.activeViewType === 'training' && modState.activeTrainingRoot && modState.activeTrainingRoot.isConnected) {
      if (restartTraining) startTrainingSession(Object.assign({ focusErrors: modState.training.focusErrors }, startOpts || {}));
      else renderTrainingActiveDOM();
    } else if (modState.activeViewType === 'tool' && modState.activeToolRoot && modState.activeToolId && modState.activeToolRoot.isConnected) {
      renderTool(modState.activeToolRoot, modState.activeToolId);
    }
  }

  /* ---- Pequenos construtores de controles do painel ---- */
  function cfgEl(tag, cls, text) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text) el.textContent = text;
    return el;
  }

  function cfgRow(title, hint, control, wide) {
    const row = cfgEl('div', 'cfg-row' + (wide ? ' cfg-row-wide' : ''));
    const txt = cfgEl('div', 'cfg-row-txt');
    txt.appendChild(cfgEl('span', 'cfg-row-tit', title));
    if (hint) txt.appendChild(cfgEl('span', 'cfg-row-hint', hint));
    row.appendChild(txt);
    if (control) row.appendChild(control);
    return row;
  }

  function cfgSelect(ariaLabel, options, value, onChange) {
    const sel = cfgEl('select', 'campo cfg-select');
    sel.setAttribute('aria-label', ariaLabel);
    options.forEach(o => {
      const opt = document.createElement('option');
      opt.value = o.id;
      opt.textContent = o.label;
      sel.appendChild(opt);
    });
    sel.value = String(value);
    sel.addEventListener('change', (e) => onChange(e.target.value));
    return sel;
  }

  function cfgSwitch(id, ariaLabel, checked, onChange) {
    const wrap = cfgEl('label', 'cfg-switch');
    const inp = document.createElement('input');
    inp.type = 'checkbox';
    if (id) inp.id = id;
    inp.setAttribute('role', 'switch');
    inp.setAttribute('aria-label', ariaLabel);
    inp.checked = !!checked;
    inp.addEventListener('change', (e) => onChange(!!e.target.checked));
    wrap.appendChild(inp);
    wrap.appendChild(cfgEl('span', 'cfg-switch-track'));
    return wrap;
  }

  function cfgSegmented(ariaLabel, options, value, onChange) {
    const grp = cfgEl('div', 'cfg-seg');
    grp.setAttribute('role', 'radiogroup');
    grp.setAttribute('aria-label', ariaLabel);
    const sync = (v) => grp.querySelectorAll('button').forEach(b => {
      const on = b.dataset.val === v;
      b.classList.toggle('ativo', on);
      b.setAttribute('aria-checked', on ? 'true' : 'false');
    });
    options.forEach(o => {
      const b = cfgEl('button', '', o.label);
      b.type = 'button';
      b.setAttribute('role', 'radio');
      b.dataset.val = o.id;
      b.addEventListener('click', () => { sync(o.id); onChange(o.id); });
      grp.appendChild(b);
    });
    sync(value);
    return grp;
  }

  function cfgSection(id, title, icon) {
    const sec = cfgEl('section', 'cfg-sec');
    sec.id = 'cfg-sec-' + id;
    sec.dataset.sec = id;
    const h = cfgEl('h3', 'cfg-sec-tit');
    if (icon) h.innerHTML = `<svg class="ic" aria-hidden="true"><use href="#i-${icon}"/></svg>`;
    h.appendChild(document.createTextNode(title));
    sec.appendChild(h);
    const card = cfgEl('div', 'cfg-card');
    sec.appendChild(card);
    return { sec, card };
  }

  function closeSettingsDialog() {
    const dlg = document.getElementById('dialogo');
    if (!dlg) return;
    if (dlg.close) dlg.close(); else dlg.removeAttribute('open');
  }

  function openSettingsDialog(section) {
    const dlg = document.getElementById('dialogo');
    if (!dlg) return;
    stopPromptTimer();
    const t = modState.training;
    const keepDrillClef = t.focusErrors
      ? { clef: t.clef, savedClef: t.savedClef, manualDrillClef: t.manualDrillClef, pianoRange: t.pianoRange }
      : null;
    applyStoredPrefs();
    if (keepDrillClef) {
      t.clef = keepDrillClef.clef;
      t.savedClef = keepDrillClef.savedClef;
      t.manualDrillClef = keepDrillClef.manualDrillClef;
      t.pianoRange = keepDrillClef.pianoRange; // a revisão pode ter ampliado o teclado
    }
    const shell = window.PianoShell || {};

    const wrap = cfgEl('div', 'cfg-modal');
    const head = cfgEl('div', 'cfg-modal-head');
    head.appendChild(cfgEl('h2', '', 'Configurações'));
    const closeX = cfgEl('button', 'ib');
    closeX.type = 'button';
    closeX.setAttribute('aria-label', 'Fechar configurações');
    closeX.innerHTML = '<svg class="ic" aria-hidden="true"><use href="#i-fechar"/></svg>';
    closeX.addEventListener('click', closeSettingsDialog);
    head.appendChild(closeX);
    wrap.appendChild(head);

    const nav = cfgEl('nav', 'cfg-nav');
    nav.setAttribute('aria-label', 'Seções das configurações');
    wrap.appendChild(nav);
    const body = cfgEl('div', 'cfg-body');
    wrap.appendChild(body);

    const syncNavFade = () => nav.classList.toggle('no-fim', nav.scrollLeft + nav.clientWidth >= nav.scrollWidth - 2);
    const centerNavChip = (c) => {
      if (!c) return;
      nav.scrollLeft = Math.max(0, c.offsetLeft - (nav.clientWidth - c.offsetWidth) / 2);
      syncNavFade();
    };

    const addSection = (id, title, icon, navLabel) => {
      const s = cfgSection(id, title, icon);
      body.appendChild(s.sec);
      const chip = cfgEl('button', 'cfg-nav-chip', navLabel || title);
      chip.type = 'button';
      chip.dataset.sec = id;
      chip.addEventListener('click', () => {
        s.sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
        nav.querySelectorAll('.cfg-nav-chip').forEach(c => c.classList.toggle('ativo', c === chip));
        centerNavChip(chip);
      });
      nav.appendChild(chip);
      return s.card;
    };

    // 1. Aparência
    const cAp = addSection('aparencia', 'Aparência', 'sol');
    const temaPref = typeof shell.temaPreferido === 'function' ? shell.temaPreferido() : null;
    cAp.appendChild(cfgRow('Tema', 'Automático segue o tema do sistema.', cfgSegmented('Tema do aplicativo', [
      { id: 'auto', label: 'Automático' }, { id: 'light', label: 'Claro' }, { id: 'dark', label: 'Escuro' }
    ], temaPref || 'auto', (v) => { if (shell.definirTema) shell.definirTema(v === 'auto' ? null : v); }), true));
    if (Array.isArray(shell.ACENTOS)) {
      const sw = cfgEl('div', 'cfg-swatches');
      sw.setAttribute('role', 'radiogroup');
      sw.setAttribute('aria-label', 'Cor de destaque');
      const cur = shell.acentoAtual ? shell.acentoAtual() : 'azul';
      const nomes = { azul: 'Azul', verde: 'Verde', violeta: 'Violeta', vinho: 'Vinho', ambar: 'Âmbar', teal: 'Turquesa' };
      shell.ACENTOS.forEach(c => {
        const b = cfgEl('button', 'cfg-swatch' + (c === cur ? ' ativo' : ''));
        b.type = 'button';
        b.dataset.acento = c;
        b.setAttribute('role', 'radio');
        b.setAttribute('aria-checked', c === cur ? 'true' : 'false');
        b.setAttribute('aria-label', nomes[c] || c);
        b.title = nomes[c] || c;
        b.addEventListener('click', () => {
          if (shell.definirAcento) shell.definirAcento(c);
          sw.querySelectorAll('.cfg-swatch').forEach(x => {
            const on = x === b;
            x.classList.toggle('ativo', on);
            x.setAttribute('aria-checked', on ? 'true' : 'false');
          });
        });
        sw.appendChild(b);
      });
      cAp.appendChild(cfgRow('Cor de destaque', null, sw, true));
    }

    // 2. Som
    const cAu = addSection('audio', 'Som', 'som');
    const vol = document.createElement('input');
    vol.type = 'range';
    vol.min = '0'; vol.max = '1'; vol.step = '0.05';
    vol.value = String(audio.volume);
    vol.className = 'cfg-range';
    vol.setAttribute('aria-label', 'Volume do áudio');
    vol.addEventListener('input', (e) => audio.setVolume(parseFloat(e.target.value)));
    vol.addEventListener('change', () => savePref('volume', audio.volume));
    cAu.appendChild(cfgRow('Som do piano', 'Toca as notas no navegador.', cfgSwitch('cfgAudioOn', 'Som do piano', audio.enabled, (v) => {
      audio.enabled = v;
      savePref('audioOn', v);
      vol.disabled = !v;
    })));
    vol.disabled = !audio.enabled;
    cAu.appendChild(cfgRow('Volume', null, vol, true));
    const lat = audio.getLatencyInfo();
    if (lat && (lat.baseLatencyMs != null || lat.outputLatencyMs != null)) {
      const parts = [];
      if (lat.baseLatencyMs != null) parts.push(`processamento ${lat.baseLatencyMs} ms`);
      if (lat.outputLatencyMs) parts.push(`saída ${lat.outputLatencyMs} ms`);
      cAu.appendChild(cfgRow('Atraso do áudio neste aparelho', parts.join(' · '), null));
    }

    // 3. Piano MIDI
    const cMi = addSection('midi', 'Piano MIDI (USB)', 'midi', 'MIDI');
    const midiEl = buildMidiBarElement(true);
    const innerMidiBtn = midiEl.querySelector('#btnConnectMidi');
    const existingMidiBtn = document.getElementById('btnConnectMidi');
    if (innerMidiBtn && existingMidiBtn && !dlg.contains(existingMidiBtn)) innerMidiBtn.removeAttribute('id');
    cMi.appendChild(midiEl);

    // 4. Teclado
    const cKb = addSection('teclado', 'Teclado na tela', 'acorde', 'Teclado');
    cKb.appendChild(cfgRow('Extensão do teclado', null, cfgSelect('Extensão do teclado', PIANO_RANGES, modState.tool.pianoRange, (v) => {
      modState.tool.pianoRange = v;
      modState.training.pianoRange = v;
      savePref('pianoRange', v);
      rerenderActiveView(true);
    })));
    cKb.appendChild(cfgRow('Mostrar nomes nas teclas', null, cfgSwitch('cfgShowKeyLabels', 'Mostrar nomes das notas sobre as teclas', modState.tool.showKeyLabels, (v) => {
      modState.tool.showKeyLabels = v;
      modState.training.showKeyLabels = v;
      setCfgFlag('showKeyLabels', v);
      rerenderActiveView(false);
    })));
    cKb.appendChild(cfgRow('Marcar Dó central (C4) no teclado', null, cfgSwitch('cfgShowMiddleC', 'Marcar Dó central (C4) no teclado', modState.tool.showMiddleCMarker, (v) => {
      modState.tool.showMiddleCMarker = v;
      modState.training.showMiddleCMarker = v;
      setCfgFlag('showMiddleCMarker', v);
      rerenderActiveView(false);
    })));
    cKb.appendChild(cfgRow('Formato dos nomes', null, cfgSelect('Rótulo sobre as teclas', LABEL_FORMATS, modState.tool.keyOverlayMode, (v) => {
      modState.tool.keyOverlayMode = v;
      modState.training.labelFormat = v;
      savePref('labelFormat', v);
      rerenderActiveView(false);
    })));

    // 5. Treino prático
    const cTr = addSection('treino', 'Treino prático', 'checar', 'Treino');
    const trainingChanged = (restart, startOpts) => {
      saveTrainingPrefs();
      if (modState.activeViewType === 'training') rerenderActiveView(restart, startOpts);
    };
    cTr.appendChild(cfgRow('Itens por sessão', null, cfgSelect('Quantidade de itens na sessão', SESSION_LENGTHS, t.sessionLength, (v) => {
      t.sessionLength = v === 'unlimited' ? 'unlimited' : parseInt(v, 10);
      trainingChanged(true);
    })));
    cTr.appendChild(cfgEl('p', 'cfg-sub', 'Leitura de notas (modos Teclado e Escrita)'));
    cTr.appendChild(cfgRow('Clave', null, cfgSelect('Selecionar clave', TRAINING_CLEFS, t.clef, (v) => {
      t.clef = v;
      t.savedClef = null;
      if (t.focusErrors) t.manualDrillClef = true;
      trainingChanged(true, { preserveClef: true });
    })));
    const keyOpts = [{ id: 'random', label: 'Aleatória' }].concat(TONALITIES.map(k => ({
      id: k.id, label: `${k.name} (${k.accCount === 0 ? 'sem acidentes' : k.accCount + k.accType})`
    })));
    cTr.appendChild(cfgRow('Armadura de clave', null, cfgSelect('Armadura de clave ativa no treino', keyOpts, t.keySigMode, (v) => {
      t.keySigMode = v;
      trainingChanged(true);
    })));
    cTr.appendChild(cfgRow('Armadura altera as notas', 'Ex.: em Sol maior, todo Fá vira Fá♯.', cfgSwitch('chkKeySigAffectsNotes', 'Armadura altera os acidentes das notas', t.keySigAffectsNotes, (v) => {
      t.keySigAffectsNotes = v;
      trainingChanged(true);
    })));
    cTr.appendChild(cfgRow('Incluir acidentes (♯ / ♭)', null, cfgSwitch('chkIncludeAccidentals', 'Incluir acidentes cromáticos', t.includeAccidentals, (v) => {
      t.includeAccidentals = v;
      if (typeof accRateRow !== 'undefined') { accRateRow.hidden = !v; enhRow.hidden = !v; }
      trainingChanged(true);
    })));
    const accRateRow = cfgRow('Frequência dos acidentes', null, cfgSelect('Frequência de notas com acidente', ACCIDENTAL_RATES, String(t.accidentalRate), (v) => {
      t.accidentalRate = parseInt(v, 10);
      trainingChanged(true);
    }));
    const enhRow = cfgRow('Evitar Mi♯, Si♯, Fá♭ e Dó♭', 'Enarmonias de teclas brancas. Desligue para um nível avançado.', cfgSwitch('chkAvoidWhiteEnh', 'Evitar enarmonias de teclas brancas', t.avoidWhiteEnharmonics, (v) => {
      t.avoidWhiteEnharmonics = v;
      trainingChanged(true);
    }));
    accRateRow.hidden = !t.includeAccidentals;
    enhRow.hidden = !t.includeAccidentals;
    cTr.appendChild(accRateRow);
    cTr.appendChild(enhRow);
    cTr.appendChild(cfgRow(
      'Incluir linhas suplementares',
      'Desligado: só a pauta, mais o Dó central e o Lá agudo (Sol) ou o Mi grave e o Dó central (Fá). Ligado: até 3 linhas acima e abaixo.',
      cfgSwitch('chkIncludeLedgerLines', 'Incluir notas em linhas suplementares', t.includeLedgerLines, (v) => {
        t.includeLedgerLines = v;
        ledgerWRow.hidden = !v;
        trainingChanged(true);
      })
    ));
    const ledgerWRow = cfgRow('Notas em linhas suplementares', 'Parte das notas sorteadas fora da pauta, alternando acima e abaixo.', cfgSelect('Proporção de notas em linhas suplementares', LEDGER_WEIGHTS, String(t.ledgerWeight), (v) => {
      t.ledgerWeight = parseInt(v, 10);
      trainingChanged(true);
    }));
    ledgerWRow.hidden = !t.includeLedgerLines;
    cTr.appendChild(ledgerWRow);
    cTr.appendChild(cfgRow('Movimento entre notas', 'Livre mede a posição absoluta; os outros treinam a leitura por intervalos.', cfgSelect('Movimento entre notas seguidas', MOTION_MODES, t.motionMode, (v) => {
      t.motionMode = v;
      trainingChanged(true);
    })));
    cTr.appendChild(cfgRow('Leitura em fluxo', 'Mostra uma fila de 5 notas na pauta (modo Teclado).', cfgSwitch('chkFlowMode', 'Leitura em fluxo contínuo', t.flowMode, (v) => {
      t.flowMode = v;
      trainingChanged(false);
    })));
    const timedVal = cfgEl('span', 'cfg-range-val', `${t.timedSeconds} s`);
    timedVal.dataset.role = 'timed-seconds-val';
    const rngTimed = document.createElement('input');
    rngTimed.id = 'rngTimedSeconds';
    rngTimed.type = 'range';
    rngTimed.min = '1';
    rngTimed.max = '10';
    rngTimed.step = '1';
    rngTimed.value = String(t.timedSeconds);
    rngTimed.className = 'cfg-range';
    rngTimed.setAttribute('aria-label', 'Tempo limite por nota em segundos');
    rngTimed.addEventListener('input', (e) => {
      const raw = parseInt(e.target.value, 10);
      const clamped = Math.max(1, Math.min(10, Number.isFinite(raw) ? raw : 5));
      t.timedSeconds = clamped;
      timedVal.textContent = `${clamped} s`;
    });
    rngTimed.addEventListener('change', () => {
      trainingChanged(false);
    });
    const timedCtrl = cfgEl('div', 'cfg-range-wrap');
    timedCtrl.appendChild(rngTimed);
    timedCtrl.appendChild(timedVal);
    const timedSecRow = cfgRow('Tempo por nota', null, timedCtrl, true);
    timedSecRow.hidden = !t.timedTraining;
    cTr.appendChild(cfgRow('Treino temporizado', 'Avança automaticamente quando o tempo acabar e registra a nota como lenta.', cfgSwitch('chkTimedTraining', 'Ativar treino temporizado', t.timedTraining, (v) => {
      t.timedTraining = v;
      timedSecRow.hidden = !v;
      if (!v) stopPromptTimer();
      trainingChanged(false);
    })));
    cTr.appendChild(timedSecRow);
    cTr.appendChild(cfgEl('p', 'cfg-sub', 'Modo Armaduras'));
    const filterRow = cfgRow('Tonalidades', null, cfgSelect('Filtrar tonalidades maiores ou menores', ARM_FILTERS, t.armaduraFilter, (v) => {
      t.armaduraFilter = v;
      trainingChanged(true);
    }));
    cTr.appendChild(cfgRow('Exercício', null, cfgSelect('Vertente do treino de armaduras', ARM_SUBMODES, t.armaduraSubMode, (v) => {
      t.armaduraSubMode = v;
      filterRow.hidden = v !== 'armadura_para_tonalidade';
      trainingChanged(true);
    })));
    filterRow.hidden = t.armaduraSubMode !== 'armadura_para_tonalidade';
    cTr.appendChild(filterRow);
    const drill = cfgEl('button', 'btn fantasma pequeno cfg-acao', 'Treinar as notas mais erradas');
    drill.type = 'button';
    drill.addEventListener('click', () => {
      closeSettingsDialog();
      t.manualDrillClef = false;
      if (modState.activeViewType === 'training' && modState.activeTrainingRoot && modState.activeTrainingRoot.isConnected) {
        startTrainingSession({ focusErrors: true });
      } else if (typeof window.ir === 'function') {
        window.ir('#/treino?focus=errors');
      }
    });
    cTr.appendChild(drill);

    // 6. Progresso e dados
    const cDa = addSection('dados', 'Progresso e backup', 'progresso', 'Dados');
    if (typeof shell.montarPainelDados === 'function') cDa.appendChild(shell.montarPainelDados());

    // 7. Aplicativo
    const cApp = addSection('app', 'Aplicativo', 'baixar', 'App');
    const standalone = (() => { try { return matchMedia('(display-mode: standalone)').matches || navigator.standalone === true; } catch (e) { return false; } })();
    if (typeof shell.podeInstalar === 'function' && shell.podeInstalar()) {
      const inst = cfgEl('button', 'btn primario pequeno', 'Instalar PianoPractice');
      inst.type = 'button';
      inst.addEventListener('click', () => { closeSettingsDialog(); shell.instalar(); });
      cApp.appendChild(cfgRow('Instalar no dispositivo', 'Abre em janela própria e funciona offline.', inst));
    } else {
      cApp.appendChild(cfgRow(standalone ? 'Aplicativo instalado' : 'Instalação', standalone
        ? 'Você está usando o PianoPractice como aplicativo.'
        : 'No Chrome, use o menu ⋮ > Instalar app (ou Adicionar à tela inicial).', null));
    }
    cApp.appendChild(cfgRow('Funciona offline', 'Depois do primeiro acesso, tudo fica salvo no dispositivo.', null));

    const foot = cfgEl('div', 'cfg-foot');
    const btnOk = cfgEl('button', 'btn primario', 'Concluir');
    btnOk.type = 'button';
    btnOk.addEventListener('click', closeSettingsDialog);
    foot.appendChild(btnOk);
    wrap.appendChild(foot);

    // Destaca a seção visível na barra de atalhos
    body.addEventListener('scroll', () => {
      const bodyRect = body.getBoundingClientRect();
      const top = bodyRect.top + Math.min(110, Math.max(40, bodyRect.height * 0.25));
      const secs = Array.from(body.querySelectorAll('.cfg-sec'));
      let atual = null;
      secs.forEach(sec => { if (sec.getBoundingClientRect().top <= top) atual = sec.dataset.sec; });
      if (body.scrollTop + body.clientHeight >= body.scrollHeight - 4) {
        const lastSec = secs[secs.length - 1];
        if (lastSec && lastSec.getBoundingClientRect().top < bodyRect.bottom) {
          atual = lastSec.dataset.sec;
        }
      }
      if (!atual && secs[0]) atual = secs[0].dataset.sec;
      nav.querySelectorAll('.cfg-nav-chip').forEach(c => {
        const on = c.dataset.sec === atual;
        const wasOn = c.classList.contains('ativo');
        c.classList.toggle('ativo', on);
        if (on && !wasOn) centerNavChip(c);
      });
    }, { passive: true });
    // A faixa de abas esmaece na borda enquanto houver abas escondidas à direita
    nav.addEventListener('scroll', syncNavFade, { passive: true });
    requestAnimationFrame(syncNavFade);

    dlg.textContent = '';
    dlg.className = 'cfg-sheet';
    dlg.setAttribute('aria-label', 'Configurações');
    dlg.appendChild(wrap);
    if (!modState._cfgCloseWired) {
      modState._cfgCloseWired = true;
      dlg.addEventListener('close', () => {
        dlg.classList.remove('cfg-sheet');
        resumePromptClock();
      });
    }
    if (dlg.showModal) { if (!dlg.open) dlg.showModal(); } else dlg.setAttribute('open', '');

    const alvo = section && body.querySelector('#cfg-sec-' + section);
    const chipAlvo = nav.querySelector(`.cfg-nav-chip[data-sec="${section || 'aparencia'}"]`) || nav.querySelector('.cfg-nav-chip');
    if (chipAlvo) chipAlvo.classList.add('ativo');
    if (alvo) {
      requestAnimationFrame(() => {
        body.scrollTop = alvo.offsetTop - body.offsetTop - 8;
        centerNavChip(chipAlvo);
      });
    } else {
      requestAnimationFrame(() => centerNavChip(chipAlvo));
    }
  }

  function refreshAllMidiBars() {
    const isConn = modState.midi.status === 'connected';
    const isUnavail = modState.midi.status === 'unavailable';
    const topDot = document.getElementById('cfg-midi-dot');
    if (topDot) {
      topDot.classList.toggle('connected', isConn);
    }
    document.querySelectorAll('.midi-bar').forEach(bar => {
      const dot = bar.querySelector('.midi-dot');
      const txt = bar.querySelector('.midi-status-text');
      const sel = bar.querySelector('.midi-device-select');
      if (dot) {
        dot.className = 'midi-dot' + (isConn ? ' connected' : (isUnavail ? ' unavailable' : ''));
      }
      if (txt) {
        txt.textContent = modState.midi.statusText;
      }
      if (sel) {
        const cur = modState.midi.selectedDeviceId;
        sel.innerHTML = '';
        const optAll = document.createElement('option');
        optAll.value = 'all';
        optAll.textContent = 'Todos os dispositivos MIDI';
        sel.appendChild(optAll);
        modState.midi.inputs.forEach(inp => {
          const opt = document.createElement('option');
          opt.value = inp.id;
          opt.textContent = inp.name || `Dispositivo ${inp.id}`;
          sel.appendChild(opt);
        });
        sel.value = modState.midi.inputs.some(i => i.id === cur) ? cur : 'all';
      }
    });
  }

  function buildMidiBarElement() {
    const bar = document.createElement('div');
    bar.className = 'midi-bar midi-bar-expanded';

    const statusWrap = document.createElement('div');
    statusWrap.className = 'midi-status';
    const dot = document.createElement('span');
    dot.className = 'midi-dot' + (modState.midi.status === 'connected' ? ' connected' : (modState.midi.status === 'unavailable' ? ' unavailable' : ''));
    const txt = document.createElement('span');
    txt.className = 'midi-status-text';
    txt.textContent = modState.midi.statusText;
    statusWrap.appendChild(dot);
    statusWrap.appendChild(txt);

    const controls = document.createElement('div');
    controls.className = 'midi-controls';

    const connectBtn = document.createElement('button');
    connectBtn.type = 'button';
    connectBtn.className = 'btn pequeno primario';
    connectBtn.id = 'btnConnectMidi';
    connectBtn.textContent = 'Conectar Piano MIDI (USB)';
    connectBtn.addEventListener('click', () => {
      initMidi().then((st) => {
        if (st.status === 'unavailable') notifyUser('Web MIDI indisponível neste navegador.');
        else if (st.status === 'connected') notifyUser(`MIDI conectado: ${st.inputs.map(i => i.name).join(', ')}`);
        else notifyUser('Acesso MIDI autorizado. Conecte seu piano via cabo USB.');
      });
    });

    const devSelect = document.createElement('select');
    devSelect.className = 'campo cfg-select midi-device-select';
    devSelect.setAttribute('aria-label', 'Selecionar dispositivo MIDI');
    devSelect.addEventListener('change', (e) => {
      modState.midi.selectedDeviceId = e.target.value;
    });

    controls.appendChild(connectBtn);
    bar.appendChild(statusWrap);
    bar.appendChild(controls);
    bar.appendChild(cfgRow('Dispositivo', null, devSelect));
    bar.appendChild(cfgRow('Som no app ao tocar o piano MIDI', 'Desligue se o seu piano já tem som próprio.', cfgSwitch(null, 'Som no navegador ao tocar MIDI', getCfgFlag('midiEchoAudio', true), (v) => setCfgFlag('midiEchoAudio', v))));
    setTimeout(refreshAllMidiBars, 0);
    return bar;
  }

  /* ==========================================================================
     9. WEB MIDI ENGINE (initMidi, handleMidiMessage, getMidiStatus)
     ========================================================================== */
  function refreshMidiInputs() {
    const access = modState.midi.access;
    if (!access) return;
    const list = [];
    try {
      access.inputs.forEach(input => {
        // Single assignment avoids duplicate event listeners across onstatechange calls
        input.onmidimessage = handleMidiMessage;
        list.push({
          id: input.id || '',
          name: input.name || 'Dispositivo MIDI USB',
          manufacturer: input.manufacturer || '',
          state: input.state || 'connected'
        });
      });
    } catch (e) {}

    modState.midi.inputs = list;
    const connected = list.filter(i => i.state === 'connected');
    if (connected.length > 0) {
      modState.midi.status = 'connected';
      modState.midi.statusText = `Conectado: ${connected.map(i => i.name).join(', ')}`;
    } else {
      modState.midi.status = 'disconnected';
      modState.midi.statusText = 'Nenhum teclado MIDI conectado no momento';
    }
    refreshAllMidiBars();
  }

  function initMidi() {
    if (typeof navigator === 'undefined' || typeof navigator.requestMIDIAccess !== 'function') {
      modState.midi.supported = false;
      modState.midi.status = 'unavailable';
      modState.midi.statusText = 'Web MIDI indisponível neste navegador';
      refreshAllMidiBars();
      return Promise.resolve(getMidiStatus());
    }

    modState.midi.supported = true;
    try {
      return navigator.requestMIDIAccess({ sysex: false })
        .then((access) => {
          modState.midi.access = access;
          access.onstatechange = () => refreshMidiInputs();
          refreshMidiInputs();
          return getMidiStatus();
        })
        .catch(() => {
          modState.midi.status = 'unavailable';
          modState.midi.statusText = 'Acesso Web MIDI não autorizado ou indisponível';
          refreshAllMidiBars();
          return getMidiStatus();
        });
    } catch (e) {
      modState.midi.status = 'unavailable';
      modState.midi.statusText = 'Web MIDI indisponível neste navegador';
      refreshAllMidiBars();
      return Promise.resolve(getMidiStatus());
    }
  }

  /** Garante que a tecla MIDI tocada fique visível: amplia o teclado para 88 teclas se faltar e rola até ela. */
  function revealMidiKey(root, midi) {
    if (!root) return null;
    let keyEl = root.querySelector(`.piano-key[data-midi="${midi}"]`);
    let rerendered = false;
    const track = root.querySelector('.piano-keys-track');
    if (!keyEl && track && track._renderOpts) {
      rerendered = true;
      const o = Object.assign({}, track._renderOpts, { range: 'full' });
      if (modState.activeViewType === 'tool') modState.tool.pianoRange = 'full';
      renderPianoTrackKeys(track, o);
      keyEl = root.querySelector(`.piano-key[data-midi="${midi}"]`);
    }
    if (keyEl) {
      const wrap = keyEl.closest('.piano-scroll-container');
      if (wrap) {
        const kr = keyEl.getBoundingClientRect();
        const wr = wrap.getBoundingClientRect();
        const margin = 36;
        if (kr.left < wr.left + margin || kr.right > wr.right - margin) {
          const target = keyEl.offsetLeft - (wrap.clientWidth / 2) + (keyEl.clientWidth / 2);
          try { wrap.scrollTo({ left: Math.max(0, target), behavior: rerendered ? 'auto' : 'smooth' }); } catch (e) { wrap.scrollLeft = Math.max(0, target); }
        }
      }
    }
    return keyEl;
  }

  function handleMidiMessage(event) {
    const data = event && event.data ? event.data : [];
    if (!data || data.length < 2) return;

    // Filter by selected device when an input target ID is provided
    if (modState.midi.selectedDeviceId !== 'all' && event.target && event.target.id && event.target.id !== modState.midi.selectedDeviceId) {
      return;
    }

    const status = data[0] & 0xf0;
    const midi = data[1];
    const velocity = data.length > 2 ? data[2] : 0;

    // Ignore non-note messages (control change 0xB0 sustain pedal, active sensing 0xFE, clock, etc.)
    if (status !== 0x90 && status !== 0x80) return;
    if (midi < 21 || midi > 108) return;

    const isNoteOn = (status === 0x90 && velocity > 0);
    const isNoteOff = (status === 0x80 || (status === 0x90 && velocity === 0));

    const activeRoot = modState.activeViewType === 'training' ? modState.activeTrainingRoot : modState.activeToolRoot;

    if (isNoteOff) {
      const offKeyEl = (activeRoot && document.contains(activeRoot))
        ? activeRoot.querySelector(`.piano-key[data-midi="${midi}"]`)
        : document.querySelector(`.piano-key[data-midi="${midi}"]`);
      if (offKeyEl) offKeyEl.classList.remove('active-press');
      return;
    }

    if (isNoteOn) {
      // A8: disparar o áudio antes de qualquer reconstrução/reflow do teclado
      const keyObj = ALL_KEYS.find(k => k.midi === midi);
      if (keyObj && getCfgFlag('midiEchoAudio', true)) {
        audio.playNote(keyObj.freq);
      }

      modState.midi.lastNote = { midi, velocity, timestamp: Date.now() };
      const dlg = typeof document !== 'undefined' ? document.getElementById('dialogo') : null;
      if (
        modState.activeViewType === 'training' &&
        modState.activeTrainingRoot &&
        document.contains(modState.activeTrainingRoot) &&
        modState.training.waitingToStart &&
        !modState.training.ended &&
        !(dlg && dlg.open)
      ) {
        beginTrainingRun();
        return;
      }

      let keyEl = (activeRoot && document.contains(activeRoot))
        ? activeRoot.querySelector(`.piano-key[data-midi="${midi}"]`)
        : document.querySelector(`.piano-key[data-midi="${midi}"]`);
      if (activeRoot && document.contains(activeRoot)) {
        keyEl = revealMidiKey(activeRoot, midi) || keyEl;
      }
      if (keyEl) {
        keyEl.classList.add('active-press');
        setTimeout(() => keyEl.classList.remove('active-press'), 260);
      }

      // Route to Practical Training in keyboard mode
      if (
        modState.activeViewType === 'training' &&
        modState.activeTrainingRoot &&
        document.contains(modState.activeTrainingRoot) &&
        modState.training.mode === 'teclado' &&
        !modState.training.ended &&
        !modState.training.isAdvancing &&
        modState.training.currentPrompt
      ) {
        evaluateKeyboardAnswer(midi, keyEl || null, 'midi');
        return;
      }

      // Route to Partitura Reflector tool if active
      if (
        modState.activeViewType === 'tool' &&
        modState.activeToolId === 'partitura' &&
        modState.activeToolRoot &&
        document.contains(modState.activeToolRoot)
      ) {
        const resolved = resolveMidiForReflector(midi, modState.tool.writtenNote.accidental);
        if (resolved) {
          modState.tool.writtenNote = resolved;
          if (typeof modState._updateReflectorFn === 'function') {
            modState._updateReflectorFn();
          }
        }
      }
    }
  }

  function getMidiStatus() {
    return {
      supported: modState.midi.supported,
      status: modState.midi.status,
      statusText: modState.midi.statusText,
      selectedDeviceId: modState.midi.selectedDeviceId,
      inputs: modState.midi.inputs.map(i => ({ ...i })),
      lastNote: modState.midi.lastNote ? { ...modState.midi.lastNote } : null
    };
  }

  function resolveMidiForReflector(midi, preferredAccidental = 'natural') {
    const clamped = Math.max(21, Math.min(108, midi));
    const key = ALL_KEYS.find(k => k.midi === clamped);
    if (!key) return null;

    let letter = key.sharpLetter;
    let solfege = key.sharpSolfege;
    let accidental = key.isBlack ? '#' : 'natural';
    let step = key.stepSharp;

    if (key.isBlack) {
      const useFlat = (preferredAccidental === 'b') ||
                      (preferredAccidental === 'natural' && modState.tool.currentKey && modState.tool.currentKey.accType === 'b');
      if (useFlat) {
        letter = key.flatLetter;
        solfege = key.flatSolfege;
        accidental = 'b';
        step = key.stepFlat;
      }
    } else {
      step = (key.octave - 4) * 7 + DIATONIC_OFFSETS[letter];
    }

    return {
      midi: clamped,
      octave: key.octave,
      letter,
      solfege,
      accidental,
      step,
      freq: key.freq
    };
  }

  /* ==========================================================================
     10. PRESERVED TOOL RENDERERS (renderTool)
     ========================================================================== */
  function buildToolPianoDock(options) {
    const {
      mode = 'reflector',
      labelFormat = modState.tool.keyOverlayMode,
      showMiddleC = modState.tool.showMiddleCMarker,
      onKeyActivated,
      onSkip = null,
      legendType = 'reflector'
    } = options;

    const panel = document.createElement('div');
    panel.className = 'piano-panel' + (mode === 'training' ? ' piano-panel-stage' : '');

    const toolbar = document.createElement('div');
    toolbar.className = 'piano-mini-bar';

    const left = document.createElement('div');
    left.className = 'piano-mini-group';

    const centerBtn = document.createElement('button');
    centerBtn.type = 'button';
    centerBtn.className = 'btn-mini btn-mini-c4';
    centerBtn.textContent = 'Centralizar C4';
    centerBtn.title = 'Centralizar teclado no Dó central (C4)';
    left.appendChild(centerBtn);

    const right = document.createElement('div');
    right.className = 'piano-mini-group';

    if (onSkip) {
      const skipBtn = document.createElement('button');
      skipBtn.type = 'button';
      skipBtn.className = 'btn-mini';
      skipBtn.textContent = 'Pular →';
      skipBtn.addEventListener('click', onSkip);
      right.appendChild(skipBtn);
    }

    toolbar.appendChild(left);
    toolbar.appendChild(right);

    const scrollWrap = document.createElement('div');
    scrollWrap.className = 'piano-scroll-container';
    const board = document.createElement('div');
    board.className = 'piano-board';
    const strip = document.createElement('div');
    strip.className = 'tk-oct-strip';
    strip.setAttribute('aria-label', 'Régua de oitavas — arraste para rolar o teclado');
    const track = document.createElement('div');
    track.className = 'piano-keys-track';
    board.appendChild(strip);
    board.appendChild(track);
    scrollWrap.appendChild(board);

    const legend = mode !== 'training' ? document.createElement('div') : null;
    const renderLegend = (showC4) => {
      if (!legend) return;
      legend.className = 'dock-legend';
      const c4Item = showC4
        ? (legendType === 'chord'
            ? '<span class="legend-item"><span class="legend-dot" style="background:var(--warn);border-radius:50%;"></span><strong>Dó central (C4)</strong></span>'
            : '<span class="legend-item"><span class="legend-dot" style="background:var(--warn);border-radius:50%;"></span><strong>Dó central (C4 · MIDI 60)</strong></span>')
        : '';
      if (legendType === 'chord') {
        legend.innerHTML = `
          <span class="legend-item"><span class="legend-dot" style="background:var(--ac);"></span><strong>Tônica</strong></span>
          <span class="legend-item"><span class="legend-dot" style="background:var(--ok);"></span><strong>Terça (3ª)</strong></span>
          <span class="legend-item"><span class="legend-dot" style="background:var(--warn);"></span><strong>Quinta (5ª)</strong></span>
          <span class="legend-item"><span class="legend-dot" style="background:var(--h-teal);"></span><strong>Sétima (7ª)</strong></span>
          ${c4Item}
        `;
      } else {
        legend.innerHTML = `
          <span class="legend-item"><span class="legend-dot" style="background:var(--ac);"></span><strong>Escrita na pauta</strong></span>
          <span class="legend-item"><span class="legend-dot" style="background:var(--warn);"></span><strong>Tecla real a tocar</strong></span>
          ${c4Item}
        `;
      }
    };
    if (legend) renderLegend(showMiddleC === true);

    track._afterRender = () => {
      const opts = track._renderOpts || {};
      const fmt = opts.labelFormat || labelFormat;
      const showC4 = opts.showMiddleC === true;
      populateOctaveStrip(strip, track, fmt, showC4);
      renderLegend(showC4);
    };

    centerBtn.addEventListener('click', () => centerKeyboardOnC4(scrollWrap, false));
    wireOctaveStripScroll(strip, scrollWrap);
    wireKeyboardScrollAndPointer(scrollWrap, track, onKeyActivated);

    panel.appendChild(toolbar);
    panel.appendChild(scrollWrap);
    if (legend) panel.appendChild(legend);

    return { panel, scrollWrap, track, board, strip };
  }

  /* --- 10.1 PARTITURA & TECLADO REFLECTOR + COMPASSO EXPLORER --- */
  function renderPartituraTool(container) {
    const shell = document.createElement('div');
    shell.className = 'tool-shell';

    // Reflection Dual Banner
    const banner = document.createElement('div');
    banner.className = 'reflection-banner';
    banner.innerHTML = `
      <div class="banner-col banner-written">
        <span class="banner-label">Nota Escrita na Partitura</span>
        <div class="banner-note-title" data-role="written-title">C4 (Dó 4)</div>
        <div class="banner-sub" data-role="written-sub">Linha Suplementar Central (Dó central)</div>
      </div>
      <div class="banner-bridge">
        <div class="trans-badge-active trans-badge-loco" data-role="bridge-badge">Loco (0 oitavas)</div>
        <div class="banner-arrow" data-role="bridge-diff">↔ Mesma Tecla Física</div>
      </div>
      <div class="banner-col banner-sounding">
        <span class="banner-label">Tecla Real a Tocar no Piano</span>
        <div class="banner-note-title" data-role="sounding-title">C4 (Dó 4)</div>
        <div class="banner-sub" data-role="sounding-sub">Tecla 40 de 88 • Dó central (MIDI 60)</div>
      </div>
    `;
    shell.appendChild(banner);

    // Grand Staff Card
    const staffCard = document.createElement('div');
    staffCard.className = 'staff-card';
    staffCard.innerHTML = `
      <div class="staff-card-header">
        <div class="staff-title-group">
          <h2>Pauta Dupla Interativa</h2>
          <span class="middle-c-pill">Dó central: C4 (MIDI 60)</span>
        </div>
        <div class="staff-tools">
          <button class="btn-accidental active" data-acc="natural" type="button">♮ Natural</button>
          <button class="btn-accidental" data-acc="#" type="button">♯ Sustenido</button>
          <button class="btn-accidental" data-acc="b" type="button">♭ Bemol</button>
          <button class="btn-accidental" data-role="clef-conn" type="button">Elo Dó Central</button>
        </div>
      </div>
      <div class="diatonic-fast-bar" data-role="fast-bar"></div>
      <div class="svg-staff-container">
        <svg viewBox="0 0 880 230" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Partitura Dupla Interativa" data-role="grand-svg"></svg>
      </div>
      <div class="staff-footer-controls">
        <div class="staff-tip">Clique em qualquer linha ou espaço da pauta, ou toque no teclado abaixo.</div>
        <div class="staff-steppers">
          <button class="btn-step" data-role="step-down" type="button">▼ Descer</button>
          <button class="btn-step" data-role="step-up" type="button">▲ Subir</button>
          <button class="btn-step btn-play-note" data-role="play-note" type="button"><svg class="ic" aria-hidden="true"><use href="#i-som"/></svg>Tocar Nota</button>
        </div>
      </div>
    `;
    shell.appendChild(staffCard);

    // Transposition Bar
    const transBar = document.createElement('div');
    transBar.className = 'trans-selector-bar';
    transBar.innerHTML = `
      <div class="trans-selector-label">Transposição de Oitava:</div>
      <div class="trans-buttons-group">
        <button class="trans-btn" data-shift="-2" type="button">15mb (-2 oitavas)</button>
        <button class="trans-btn" data-shift="-1" type="button">8vb (-1 oitava)</button>
        <button class="trans-btn" data-shift="0" type="button">Loco (Normal)</button>
        <button class="trans-btn" data-shift="1" type="button">8va (+1 oitava)</button>
        <button class="trans-btn" data-shift="2" type="button">15ma (+2 oitavas)</button>
      </div>
    `;
    shell.appendChild(transBar);

    // Piano Keyboard Dock
    const dock = buildToolPianoDock({
      mode: 'reflector',
      labelFormat: modState.tool.keyOverlayMode,
      showMiddleC: modState.tool.showMiddleCMarker,
      onKeyActivated: (key) => {
        audio.playNote(key.freq);
        const resolved = resolveMidiForReflector(key.midi, modState.tool.writtenNote.accidental);
        if (resolved) {
          modState.tool.writtenNote = resolved;
          syncReflector();
        }
      }
    });
    shell.appendChild(dock.panel);

    // Compasso & Seções Explorer
    const compCard = document.createElement('div');
    compCard.className = 'compasso-explorer-card';
    compCard.innerHTML = `
      <div class="compasso-header">
        <h3>Decifrador de Compassos com Transposição</h3>
        <select class="repertoire-select" data-role="rep-select" aria-label="Escolha um trecho de repertório"></select>
      </div>
      <div class="compasso-description" data-role="rep-desc"></div>
      <div class="compasso-svg-wrapper">
        <svg viewBox="0 0 880 180" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Compasso da partitura" data-role="comp-svg"></svg>
      </div>
      <div class="compasso-controls">
        <div class="compasso-step-status" data-role="comp-status">Nota 1 de 6</div>
        <div class="compasso-btn-group">
          <button class="btn-comp" data-role="comp-reset" type="button">⏮ Reiniciar</button>
          <button class="btn-comp" data-role="comp-prev" type="button">◀ Anterior</button>
          <button class="btn-comp" data-role="comp-next" type="button">Próxima ▶</button>
          <button class="btn-comp btn-play-comp" data-role="comp-play" type="button">▶ Tocar Compasso</button>
        </div>
      </div>
    `;
    shell.appendChild(compCard);

    container.innerHTML = '';
    container.appendChild(shell);

    // Populate Fast Diatonic Bar (C3..E5)
    const fastBar = staffCard.querySelector('[data-role="fast-bar"]');
    const fastNotes = [
      { step: -7, name: 'C3 (Dó 3)' }, { step: -6, name: 'D3' }, { step: -5, name: 'E3' },
      { step: -4, name: 'F3' }, { step: -3, name: 'G3' }, { step: -2, name: 'A3' },
      { step: -1, name: 'B3' }, { step: 0, name: 'C4 (Dó central)', isC4: true },
      { step: 1, name: 'D4' }, { step: 2, name: 'E4' }, { step: 3, name: 'F4' },
      { step: 4, name: 'G4' }, { step: 5, name: 'A4' }, { step: 6, name: 'B4' },
      { step: 7, name: 'C5' }, { step: 8, name: 'D5' }, { step: 9, name: 'E5' }
    ];
    fastNotes.forEach(fn => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `fast-note-pill ${fn.isC4 ? 'is-middle-c' : ''}`;
      btn.dataset.step = String(fn.step);
      btn.textContent = fn.name;
      btn.addEventListener('click', () => {
        const res = resolveNoteFromStepAndKey(fn.step, modState.tool.writtenNote.accidental, 'c-major', false);
        modState.tool.writtenNote = res;
        syncReflector();
        const sMidi = Math.max(21, Math.min(108, res.midi + modState.tool.octaveShift * 12 + modState.tool.semitoneShift));
        const sk = ALL_KEYS.find(k => k.midi === sMidi);
        if (sk) audio.playNote(sk.freq);
      });
      fastBar.appendChild(btn);
    });

    // Populate Repertoire Select
    const repSelect = compCard.querySelector('[data-role="rep-select"]');
    REPERTOIRE_MEASURES.forEach((m, idx) => {
      const opt = document.createElement('option');
      opt.value = String(idx);
      opt.textContent = `${m.title} (${m.shift > 0 ? '8va' : '8vb'})`;
      repSelect.appendChild(opt);
    });
    repSelect.value = String(modState.tool.compasso.activeRepertoireIndex);

    const renderCompasso = () => {
      const rep = REPERTOIRE_MEASURES[modState.tool.compasso.activeRepertoireIndex];
      const svg = compCard.querySelector('[data-role="comp-svg"]');
      if (!rep || !svg) return;
      compCard.querySelector('[data-role="rep-desc"]').textContent = rep.description;
      const curNote = rep.notes[modState.tool.compasso.currentNoteIndex];
      compCard.querySelector('[data-role="comp-status"]').innerHTML =
        `Nota <strong>${modState.tool.compasso.currentNoteIndex + 1}</strong> de ${rep.notes.length} (${curNote.letter}${curNote.accidental === '#' ? '♯' : (curNote.accidental === 'b' ? '♭' : '')}${curNote.octave} · ${curNote.solfege})`;

      const clefKind = rep.clef === 'bass' ? 'bass' : 'treble';
      const host = svg.parentElement;
      const narrow = host && host.clientWidth > 0 ? host.clientWidth < 560 : (typeof window !== 'undefined' && window.innerWidth < 700);
      const sp = narrow ? 15 : 16;
      const W = narrow ? 380 : 780;
      const xStart = narrow ? 16 : 36;
      const xEnd = W - (narrow ? 14 : 36);

      const steps = rep.notes.map(n => (n.octave - 4) * 7 + DIATONIC_OFFSETS[n.letter]);
      const maxStep = Math.max(...steps);
      const minStep = Math.min(...steps);
      const bracketStep = rep.shift > 0 ? Math.max(maxStep + 5, 13.5) : (rep.shift < 0 ? Math.min(minStep - 5, clefKind === 'bass' ? -13.5 : 0) : null);
      const rangeSteps = bracketStep === null ? [] : [bracketStep + (rep.shift > 0 ? 2.5 : -2.5)];
      const win = staffWindow(clefKind, steps, rangeSteps);
      const labelRowH = sp * 1.9;
      const H = (win.hi - win.lo) * sp / 2 + labelRowH;
      const middleCY = win.hi * sp / 2;
      svg.setAttribute('viewBox', `0 0 ${W} ${H.toFixed(1)}`);

      const sys = staffSystemMarkup({ clef: clefKind, xStart, xEnd, middleCY, sp });
      let html = sys.html;
      const topLineY = clefKind === 'bass' ? sys.bTop : sys.tTop;

      const tsParts = String(rep.timeSignature).split('/');
      const tsX = sys.clefEndX + sp * 1.3;
      html += timeSigMarkup(tsParts[0], tsParts[1], tsX, topLineY, sp);

      const firstX = tsX + sp * 3.4;
      const lastX = xEnd - sp * 2.4;
      const stepX = rep.notes.length > 1 ? (lastX - firstX) / (rep.notes.length - 1) : 0;

      rep.notes.forEach((n, idx) => {
        const nx = rep.notes.length > 1 ? firstX + idx * stepX : (firstX + lastX) / 2;
        const baseStep = steps[idx];
        const ny = stepToY(baseStep, middleCY, sp);
        const isActive = idx === modState.tool.compasso.currentNoteIndex;
        const noteColor = isActive ? 'var(--warn)' : 'var(--ac)';
        const acc = n.accidental === '#' ? '#' : (n.accidental === 'b' ? 'b' : null);

        html += `<g class="comp-note-head" data-note-idx="${idx}" style="cursor:pointer;">`;
        html += `<circle cx="${nx.toFixed(1)}" cy="${ny.toFixed(1)}" r="${(sp * 1.25).toFixed(1)}" fill="${isActive ? 'var(--warn)' : 'transparent'}" fill-opacity="${isActive ? 0.16 : 0}"/>`;
        html += noteMarkup({ x: nx, step: baseStep, clef: clefKind, middleCY, sp, fill: noteColor, accidental: acc });
        html += `</g>`;
        html += `<text x="${nx.toFixed(1)}" y="${(H - sp * 0.55).toFixed(1)}" font-size="${Math.round(sp * 0.74)}" font-weight="${isActive ? '800' : '600'}" fill="${isActive ? 'var(--warn)' : 'var(--mu)'}" text-anchor="middle" font-family="var(--sans)">${n.letter}${n.accidental === '#' ? '♯' : (n.accidental === 'b' ? '♭' : '')}${n.octave}</text>`;
      });

      if (bracketStep !== null) {
        const by = stepToY(bracketStep, middleCY, sp);
        const up = rep.shift > 0;
        const col = up ? 'var(--ac)' : 'var(--warn)';
        const bStartX = firstX - sp * 1.6;
        const bEndX = xEnd - sp * 1.2;
        const hook = up ? sp * 0.8 : -sp * 0.8;
        html += `
          <text x="${bStartX}" y="${by + 5}" font-size="${Math.round(sp * 0.95)}" font-weight="800" font-style="italic" fill="${col}" font-family="serif">${up ? '8va' : '8vb'}</text>
          <line x1="${bStartX + sp * 2.1}" y1="${by}" x2="${bEndX}" y2="${by}" stroke="${col}" stroke-width="1.9" stroke-dasharray="6 4"/>
          <line x1="${bEndX}" y1="${by}" x2="${bEndX}" y2="${by + hook}" stroke="${col}" stroke-width="1.9"/>`;
      }

      svg.innerHTML = html;
      svg.querySelectorAll('.comp-note-head').forEach(el => {
        el.addEventListener('click', () => selectCompNote(parseInt(el.dataset.noteIdx, 10)));
      });
    };
    modState._renderCompassoFn = renderCompasso;

    const selectCompNote = (idx) => {
      const rep = REPERTOIRE_MEASURES[modState.tool.compasso.activeRepertoireIndex];
      if (!rep || idx < 0 || idx >= rep.notes.length) return;
      modState.tool.compasso.currentNoteIndex = idx;
      const n = rep.notes[idx];
      const baseOffset = DIATONIC_OFFSETS[n.letter];
      let midi = (n.octave + 1) * 12 + NATURAL_SEMITONES[n.letter];
      if (n.accidental === '#') midi += 1;
      if (n.accidental === 'b') midi -= 1;

      modState.tool.writtenNote = {
        midi,
        letter: n.letter,
        octave: n.octave,
        accidental: n.accidental,
        solfege: n.solfege.replace(/\s+\d+$/, ''),
        step: (n.octave - 4) * 7 + baseOffset
      };
      modState.tool.octaveShift = rep.shift;
      syncReflector();
      renderCompasso();

      const soundingMidi = Math.max(21, Math.min(108, midi + rep.shift * 12));
      const k = ALL_KEYS.find(x => x.midi === soundingMidi);
      if (k) audio.playNote(k.freq);
    };

    const syncReflector = () => {
      const w = modState.tool.writtenNote;
      const totalShift = modState.tool.octaveShift * 12 + modState.tool.semitoneShift;
      const soundingMidi = Math.max(21, Math.min(108, w.midi + totalShift));
      const soundingKey = ALL_KEYS.find(k => k.midi === soundingMidi);
      const wAccGlyph = w.accidental === '#' ? '♯' : (w.accidental === 'b' ? '♭' : '');

      banner.querySelector('[data-role="written-title"]').textContent = `${w.letter}${wAccGlyph}${w.octave} (${w.solfege} ${w.octave})`;
      banner.querySelector('[data-role="written-sub"]').textContent =
        w.step === 0 ? 'Linha Suplementar Central (Dó central / MIDI 60)' : (w.step > 0 ? 'Clave de Sol (Mão Direita)' : 'Clave de Fá (Mão Esquerda)');

      const bridgeBadge = banner.querySelector('[data-role="bridge-badge"]');
      const bridgeDiff = banner.querySelector('[data-role="bridge-diff"]');
      if (totalShift === 0) {
        bridgeBadge.className = 'trans-badge-active trans-badge-loco';
        bridgeBadge.textContent = 'Loco (0 oitavas)';
        bridgeDiff.textContent = '↔ Mesma Tecla Física';
      } else {
        bridgeBadge.className = 'trans-badge-active trans-badge-shift';
        let lbl = `${totalShift > 0 ? '+' : ''}${totalShift} semitons`;
        if (modState.tool.octaveShift === 1) lbl = '8va (+1 oitava)';
        else if (modState.tool.octaveShift === -1) lbl = '8vb (-1 oitava)';
        else if (modState.tool.octaveShift === 2) lbl = '15ma (+2 oitavas)';
        else if (modState.tool.octaveShift === -2) lbl = '15mb (-2 oitavas)';
        bridgeBadge.textContent = lbl;
        bridgeDiff.textContent = `➔ Desloca ${Math.abs(totalShift)} teclas ${totalShift > 0 ? 'à direita' : 'à esquerda'}`;
      }

      if (soundingKey) {
        const keyIndex = soundingMidi - 20;
        banner.querySelector('[data-role="sounding-title"]').textContent =
          `${soundingKey.fullNameSharp} (${soundingKey.fullSolfegeSharp})`;
        banner.querySelector('[data-role="sounding-sub"]').textContent =
          `Tecla ${keyIndex} de 88${soundingMidi === 60 ? ' • Dó central (MIDI 60)' : ''}`;
      }

      const grandSvg = staffCard.querySelector('[data-role="grand-svg"]');
      renderGrandStaffSvg(grandSvg, w, {
        showTransBracket: true,
        interactive: true,
        octaveShift: modState.tool.octaveShift,
        showClefConnection: modState.tool.showClefConnection,
        onStepPicked: (rawStep) => {
          const res = resolveNoteFromStepAndKey(rawStep, modState.tool.writtenNote.accidental, 'c-major', false);
          modState.tool.writtenNote = res;
          syncReflector();
          const sMidi = Math.max(21, Math.min(108, res.midi + modState.tool.octaveShift * 12 + modState.tool.semitoneShift));
          const sk = ALL_KEYS.find(k => k.midi === sMidi);
          if (sk) audio.playNote(sk.freq);
        }
      });

      staffCard.querySelectorAll('.btn-accidental[data-acc]').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.acc === w.accidental);
      });
      fastBar.querySelectorAll('.fast-note-pill').forEach(btn => {
        btn.classList.toggle('active', parseInt(btn.dataset.step, 10) === w.step);
      });
      transBar.querySelectorAll('.trans-btn').forEach(btn => {
        btn.classList.toggle('active', parseInt(btn.dataset.shift, 10) === modState.tool.octaveShift);
      });

      renderPianoTrackKeys(dock.track, {
        mode: 'reflector',
        range: modState.tool.pianoRange,
        labelFormat: modState.tool.keyOverlayMode,
        showLabels: modState.tool.showKeyLabels,
        showMiddleC: modState.tool.showMiddleCMarker,
        writtenMidi: w.midi,
        soundingMidi,
        onKeyActivated: (key) => {
          audio.playNote(key.freq);
          const resolved = resolveMidiForReflector(key.midi, modState.tool.writtenNote.accidental);
          if (resolved) {
            modState.tool.writtenNote = resolved;
            syncReflector();
          }
        }
      });
    };

    modState._updateReflectorFn = syncReflector;

    // Event bindings
    staffCard.querySelectorAll('.btn-accidental[data-acc]').forEach(btn => {
      btn.addEventListener('click', () => {
        modState.tool.writtenNote = resolveNoteFromStepAndKey(modState.tool.writtenNote.step, btn.dataset.acc, 'c-major', false);
        syncReflector();
      });
    });

    const connBtn = staffCard.querySelector('[data-role="clef-conn"]');
    connBtn.classList.toggle('active', modState.tool.showClefConnection);
    connBtn.addEventListener('click', () => {
      modState.tool.showClefConnection = !modState.tool.showClefConnection;
      connBtn.classList.toggle('active', modState.tool.showClefConnection);
      syncReflector();
    });

    staffCard.querySelector('[data-role="step-up"]').addEventListener('click', () => {
      modState.tool.writtenNote = resolveNoteFromStepAndKey(modState.tool.writtenNote.step + 1, modState.tool.writtenNote.accidental, 'c-major', false);
      syncReflector();
    });
    staffCard.querySelector('[data-role="step-down"]').addEventListener('click', () => {
      modState.tool.writtenNote = resolveNoteFromStepAndKey(modState.tool.writtenNote.step - 1, modState.tool.writtenNote.accidental, 'c-major', false);
      syncReflector();
    });
    staffCard.querySelector('[data-role="play-note"]').addEventListener('click', () => {
      const sMidi = Math.max(21, Math.min(108, modState.tool.writtenNote.midi + modState.tool.octaveShift * 12 + modState.tool.semitoneShift));
      const sk = ALL_KEYS.find(k => k.midi === sMidi);
      if (sk) audio.playNote(sk.freq);
    });

    transBar.querySelectorAll('.trans-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        modState.tool.octaveShift = parseInt(btn.dataset.shift, 10);
        syncReflector();
      });
    });

    repSelect.addEventListener('change', (e) => {
      modState.tool.compasso.activeRepertoireIndex = parseInt(e.target.value, 10);
      modState.tool.compasso.currentNoteIndex = 0;
      selectCompNote(0);
    });
    compCard.querySelector('[data-role="comp-reset"]').addEventListener('click', () => selectCompNote(0));
    compCard.querySelector('[data-role="comp-prev"]').addEventListener('click', () => {
      selectCompNote(Math.max(0, modState.tool.compasso.currentNoteIndex - 1));
    });
    compCard.querySelector('[data-role="comp-next"]').addEventListener('click', () => {
      const rep = REPERTOIRE_MEASURES[modState.tool.compasso.activeRepertoireIndex];
      selectCompNote(Math.min(rep.notes.length - 1, modState.tool.compasso.currentNoteIndex + 1));
    });
    compCard.querySelector('[data-role="comp-play"]').addEventListener('click', () => {
      const rep = REPERTOIRE_MEASURES[modState.tool.compasso.activeRepertoireIndex];
      if (!rep || modState.tool.compasso.isPlaying) return;
      modState.tool.compasso.isPlaying = true;
      const playBtn = compCard.querySelector('[data-role="comp-play"]');
      playBtn.textContent = 'Tocando Compasso...';
      let idx = 0;
      if (modState.tool.compasso.timer) clearInterval(modState.tool.compasso.timer);
      modState.tool.compasso.timer = setInterval(() => {
        if (!document.contains(compCard) || idx >= rep.notes.length) {
          clearInterval(modState.tool.compasso.timer);
          modState.tool.compasso.timer = null;
          modState.tool.compasso.isPlaying = false;
          if (document.contains(playBtn)) playBtn.textContent = '▶ Tocar Compasso';
          return;
        }
        selectCompNote(idx);
        idx++;
      }, 420);
    });

    syncReflector();
    renderCompasso();
    setTimeout(() => centerKeyboardOnC4(dock.scrollWrap, true), 40);
  }

  /* --- 10.2 DICIONÁRIO DE ACORDES --- */
  function renderChordStaffSvgThemeAdaptive(svgElement, chordData) {
    if (!svgElement || !chordData) return;
    const host = svgElement.parentElement;
    const narrow = host && host.clientWidth > 0 ? host.clientWidth < 560 : (typeof window !== 'undefined' && window.innerWidth < 700);
    const sp = narrow ? 15 : 16;
    const W = narrow ? 380 : 780;
    const xStart = narrow ? 52 : 80;
    const xEnd = W - 22;
    const chordX = narrow ? 150 : 300;
    const hw = 0.59 * sp;

    const steps = chordData.notes.map(n => n.step);
    const topStep = Math.max(...steps);
    const win = staffWindow('grand', steps, [topStep + 6.5]);
    const topMargin = sp * (narrow ? 3.6 : 3.1);
    const H = topMargin + (win.hi - win.lo) * sp / 2;
    const middleCY = topMargin + win.hi * sp / 2;
    svgElement.setAttribute('viewBox', `0 0 ${W} ${H.toFixed(1)}`);

    const sys = staffSystemMarkup({ clef: 'grand', xStart, xEnd, middleCY, sp, midCFrom: xStart + sp * 3.6, finalBar: 'single' });
    let html = sys.html;

    html += `<text x="${xStart + sp * 3.7}" y="${(sp * 1.75).toFixed(1)}" font-size="${Math.round(sp * 1.6)}" font-weight="900" fill="var(--ac)" font-family="var(--mono)">${chordData.prettySymbol}</text>`;
    if (narrow) {
      html += `<text x="${xStart + sp * 3.7}" y="${(sp * 3.0).toFixed(1)}" font-size="${Math.round(sp * 0.78)}" font-weight="700" fill="var(--mu)" font-family="var(--sans)">${chordData.inversionName}</text>`;
    } else {
      html += `<text x="${xEnd - 8}" y="${(sp * 1.75).toFixed(1)}" font-size="${Math.round(sp * 0.78)}" font-weight="700" fill="var(--mu)" text-anchor="end" font-family="var(--sans)">${chordData.inversionName}</text>`;
    }
    const cMidW = narrow ? 28 : 94;
    const cMidX = xEnd - sp * 0.8 - cMidW;
    html += `<rect x="${cMidX.toFixed(1)}" y="${(middleCY - 8.5).toFixed(1)}" width="${cMidW}" height="17" rx="5" fill="var(--paper)" stroke="var(--warn)" stroke-opacity="0.35" stroke-width="1"/>`;
    html += `<text x="${(cMidX + cMidW / 2).toFixed(1)}" y="${(middleCY + 3.2).toFixed(1)}" font-size="10.5" fill="var(--warn)" font-weight="700" text-anchor="middle" font-family="var(--sans)">${narrow ? 'C4' : 'Dó central (C4)'}</text>`;

    chordData.notes.forEach(note => {
      html += renderLedgerLinesMarkup(note.step, 'grand', chordX, middleCY, sp, 'var(--tx)');
    });

    const ys = chordData.notes.map(note => stepToY(note.step, middleCY, sp));
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);
    const stemW = Math.max(1.15, sp * STAFF_STEM_W);
    const stemX = chordX + hw - stemW / 2;
    html += `<line x1="${stemX.toFixed(1)}" y1="${(minY - 3.5 * sp).toFixed(1)}" x2="${stemX.toFixed(1)}" y2="${maxY.toFixed(1)}" stroke="var(--tx)" stroke-width="${stemW.toFixed(2)}"/>`;

    const labelY = [];
    chordData.notes.forEach((note, idx) => {
      const nat = stepToY(note.step, middleCY, sp);
      if (idx === 0) labelY.push(nat);
      else labelY.push(Math.min(nat, labelY[idx - 1] - sp * 0.95));
    });

    const getRoleColor = (label) => {
      const c = (label || 'T')[0];
      if (c === 'T' || c === '1') return 'var(--ac)';
      if (c === '3') return 'var(--ok)';
      if (c === '5') return 'var(--warn)';
      if (c === '7') return 'var(--h-teal, var(--ac))';
      return 'var(--h-violeta, var(--ac))';
    };

    chordData.notes.forEach((note, idx) => {
      const ny = stepToY(note.step, middleCY, sp);
      const color = getRoleColor(note.degreeLabel);
      const isSecondApart = (idx > 0 && Math.abs(note.step - chordData.notes[idx - 1].step) === 1);
      const headX = isSecondApart ? chordX + 2 * hw - 1 : chordX;

      if (note.accGlyph) {
        const col = (idx % 2) * (sp * 1.35);
        html += accidentalsMarkup(note.accGlyph, chordX - hw - sp * 0.38 - col, ny, sp, 'var(--tx)');
      }
      html += glyphPath('noteBlack', headX - hw, ny, sp, color);
      html += `<text x="${(chordX + sp * 3.2).toFixed(1)}" y="${(labelY[idx] + sp * 0.28).toFixed(1)}" font-size="${Math.round(sp * (narrow ? 0.74 : 0.78))}" font-weight="800" fill="var(--tx)" font-family="var(--sans)">${note.fullName}<tspan font-size="${Math.round(sp * 0.66)}" font-weight="700" fill="${color}"> [${note.degreeLabel} · ${note.degreeName}]</tspan></text>`;
    });

    svgElement.innerHTML = html;
  }

  function renderAcordesTool(container) {
    const shell = document.createElement('div');
    shell.className = 'tool-shell chord-dictionary-container';

    const selCard = document.createElement('div');
    selCard.className = 'card chord-selector-card chord-selector-compact';
    selCard.innerHTML = `
      <div class="chord-compact-bar">
        <div class="chord-quick-selects">
          <select class="repertoire-select" data-role="root-select" aria-label="Fundamental do Acorde"></select>
          <select class="repertoire-select" data-role="type-select" aria-label="Qualidade do Acorde"></select>
        </div>
        <div class="chord-compact-controls">
          <div class="inversion-btn-group">
            <button class="btn-inversion" data-inv="0" type="button">Fund.</button>
            <button class="btn-inversion" data-inv="1" type="button">1ª inv.</button>
            <button class="btn-inversion" data-inv="2" type="button">2ª inv.</button>
            <button class="btn-inversion" data-inv="3" data-role="inv-3" type="button">3ª inv.</button>
          </div>
          <div class="octave-toggle-group">
            <button class="btn-octave-preset" data-oct="3" type="button">Oit. 3</button>
            <button class="btn-octave-preset" data-oct="4" type="button">Oit. 4</button>
          </div>
        </div>
      </div>
      <details class="chord-matrix-details">
        <summary>Grade completa (21 fundamentais × 16 qualidades)</summary>
        <div class="chord-matrix-body">
          <div class="roots-button-matrix">
            <div class="roots-category-group"><span class="roots-category-label">Naturais (♮):</span><div class="roots-pills-row" data-role="roots-natural"></div></div>
            <div class="roots-category-group"><span class="roots-category-label">Sustenidos (♯):</span><div class="roots-pills-row" data-role="roots-sharp"></div></div>
            <div class="roots-category-group"><span class="roots-category-label">Bemóis (♭):</span><div class="roots-pills-row" data-role="roots-flat"></div></div>
          </div>
          <div class="chord-types-matrix">
            <div class="chord-type-category-group"><span class="type-category-label">Tríades:</span><div class="chord-types-pills" data-role="types-triad"></div></div>
            <div class="chord-type-category-group"><span class="type-category-label">Tétrades (7ª):</span><div class="chord-types-pills" data-role="types-seventh"></div></div>
            <div class="chord-type-category-group"><span class="type-category-label">Sextas & Adições:</span><div class="chord-types-pills" data-role="types-ext"></div></div>
          </div>
        </div>
      </details>
    `;
    shell.appendChild(selCard);

    const dispGrid = document.createElement('div');
    dispGrid.className = 'chord-display-grid';
    dispGrid.innerHTML = `
      <div class="card chord-staff-card">
        <div class="chord-staff-header">
          <div class="chord-main-title-box">
            <div class="chord-huge-symbol" data-role="sym">C</div>
            <div>
              <h3 data-role="full-pt">Dó Maior (C Major)</h3>
              <div class="chord-spelling-line" data-role="spelling"></div>
            </div>
          </div>
          <div class="chord-badge-pill" data-role="inv-pill">Posição Fundamental</div>
        </div>
        <div class="svg-staff-container">
          <svg viewBox="0 0 760 240" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Acorde na partitura" data-role="chord-svg"></svg>
        </div>
        <div class="chord-audio-bar">
          <button class="btn-chord-audio btn-play-chord-main" data-role="play-block" type="button"><svg class="ic" aria-hidden="true"><use href="#i-som"/></svg>Tocar Acorde (Bloco)</button>
          <button class="btn-chord-audio" data-role="play-arp" type="button"><svg class="ic" aria-hidden="true"><use href="#i-musica"/></svg>Arpejo Ascendente</button>
          <button class="btn-chord-audio" data-role="play-arp-ud" type="button"><svg class="ic" aria-hidden="true"><use href="#i-oitava"/></svg>Arpejo Subindo & Descendo</button>
        </div>
      </div>
      <div class="card chord-theory-card">
        <h3>Estrutura Teórica & Digitação</h3>
        <div class="chord-info-item"><span class="chord-info-label">Fórmula de Intervalos</span><div class="chord-formula-badge" data-role="formula"></div></div>
        <div class="chord-info-item"><span class="chord-info-label">Vozes & Teclas</span><div class="chord-voices-table" data-role="voices"></div></div>
        <div class="chord-info-item"><span class="chord-info-label">Digitação Recomendada</span><div class="fingering-tip-box" data-role="fingering"></div></div>
        <div class="chord-info-item"><span class="chord-info-label">Contexto Harmônico</span><div class="chord-keys-context-box" data-role="context"></div></div>
      </div>
    `;
    shell.appendChild(dispGrid);

    const dock = buildToolPianoDock({
      mode: 'chord',
      legendType: 'chord',
      labelFormat: modState.tool.keyOverlayMode,
      showMiddleC: modState.tool.showMiddleCMarker,
      onKeyActivated: (key) => audio.playNote(key.freq)
    });
    shell.appendChild(dock.panel);

    container.innerHTML = '';
    container.appendChild(shell);

    const rootSelect = selCard.querySelector('[data-role="root-select"]');
    const typeSelect = selCard.querySelector('[data-role="type-select"]');
    const natRow = selCard.querySelector('[data-role="roots-natural"]');
    const sharpRow = selCard.querySelector('[data-role="roots-sharp"]');
    const flatRow = selCard.querySelector('[data-role="roots-flat"]');

    CHORD_ROOTS.forEach(r => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn-root-pill';
      btn.dataset.rootId = r.id;
      btn.textContent = `${r.name} (${r.solf})`;
      btn.addEventListener('click', () => { modState.tool.chord.rootId = r.id; syncChordUI(); });
      if (r.category === 'natural') natRow.appendChild(btn);
      else if (r.category === 'sharp') sharpRow.appendChild(btn);
      else flatRow.appendChild(btn);

      const opt = document.createElement('option');
      opt.value = r.id;
      opt.textContent = `${r.name} (${r.solf})`;
      rootSelect.appendChild(opt);
    });
    rootSelect.addEventListener('change', (e) => { modState.tool.chord.rootId = e.target.value; syncChordUI(); });

    const triadRow = selCard.querySelector('[data-role="types-triad"]');
    const seventhRow = selCard.querySelector('[data-role="types-seventh"]');
    const extRow = selCard.querySelector('[data-role="types-ext"]');
    CHORD_TYPES.forEach(t => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn-type-pill';
      btn.dataset.typeId = t.id;
      btn.textContent = `${t.namePt} (${t.displaySymbol || 'M'})`;
      btn.addEventListener('click', () => { modState.tool.chord.typeId = t.id; syncChordUI(); });
      if (t.category === 'triad') triadRow.appendChild(btn);
      else if (t.category === 'seventh') seventhRow.appendChild(btn);
      else extRow.appendChild(btn);

      const opt = document.createElement('option');
      opt.value = t.id;
      opt.textContent = `${t.namePt} (${t.displaySymbol || 'M'})`;
      typeSelect.appendChild(opt);
    });
    typeSelect.addEventListener('change', (e) => { modState.tool.chord.typeId = e.target.value; syncChordUI(); });

    selCard.querySelectorAll('.btn-inversion').forEach(b => {
      b.addEventListener('click', () => { modState.tool.chord.inversion = parseInt(b.dataset.inv, 10); syncChordUI(); });
    });
    selCard.querySelectorAll('.btn-octave-preset').forEach(b => {
      b.addEventListener('click', () => { modState.tool.chord.baseOctave = parseInt(b.dataset.oct, 10); syncChordUI(); });
    });

    dispGrid.querySelector('[data-role="play-block"]').addEventListener('click', () => {
      if (modState.tool.chord.currentData) audio.playChord(modState.tool.chord.currentData.notes);
    });
    dispGrid.querySelector('[data-role="play-arp"]').addEventListener('click', () => {
      if (modState.tool.chord.currentData) audio.playArpeggio(modState.tool.chord.currentData.notes, false, 210, 0.95, dock.track);
    });
    dispGrid.querySelector('[data-role="play-arp-ud"]').addEventListener('click', () => {
      if (modState.tool.chord.currentData) audio.playArpeggio(modState.tool.chord.currentData.notes, true, 210, 0.95, dock.track);
    });

    const syncChordUI = () => {
      const data = buildChordData(modState.tool.chord.rootId, modState.tool.chord.typeId, modState.tool.chord.inversion, modState.tool.chord.baseOctave);
      modState.tool.chord.currentData = data;

      dispGrid.querySelector('[data-role="sym"]').textContent = data.prettySymbol;
      dispGrid.querySelector('[data-role="full-pt"]').textContent = `${data.fullNamePt} (${data.fullNameEn})`;
      dispGrid.querySelector('[data-role="spelling"]').textContent = `Notas: ${data.notes.map(n => `${n.fullName} (${n.solfege})`).join(' • ')}`;
      dispGrid.querySelector('[data-role="inv-pill"]').textContent = data.inversionName;
      dispGrid.querySelector('[data-role="formula"]').textContent = data.typeInfo.formulaPt;

      const voicesEl = dispGrid.querySelector('[data-role="voices"]');
      voicesEl.innerHTML = '';
      data.notes.forEach(n => {
        const row = document.createElement('div');
        row.className = 'chord-voice-row';
        row.innerHTML = `
          <span><span class="voice-degree-badge voice-degree-${n.degreeLabel[0] || 'T'}">${n.degreeLabel}</span> <strong>${n.degreeName}</strong></span>
          <span><strong>${n.fullName}</strong> (${n.solfege}) · Tecla ${n.midi - 20}</span>
        `;
        voicesEl.appendChild(row);
      });

      dispGrid.querySelector('[data-role="fingering"]').innerHTML = data.notes.length === 3
        ? '<strong>Mão Direita:</strong> 1 (Polegar) - 3 (Médio) - 5 (Mínimo).<br><strong>Mão Esquerda:</strong> 5 (Mínimo) - 3 (Médio) - 1 (Polegar).'
        : '<strong>Mão Direita:</strong> 1 (Polegar) - 2 (Indicador) - 3 (Médio) - 5 (Mínimo).<br><strong>Mão Esquerda:</strong> 5 (Mínimo) - 3 (Médio) - 2 (Indicador) - 1 (Polegar).';

      const matches = [];
      TONALITIES.forEach(t => {
        const triIdx = t.triads.indexOf(data.standardSymbol);
        if (triIdx !== -1) {
          const roman = t.type === 'minor' ? ['i', 'ii°', 'III', 'iv', 'V', 'VI', 'vii°'] : ['I', 'ii', 'iii', 'IV', 'V', 'vi', 'vii°'];
          matches.push(`${t.name} (${roman[triIdx]})`);
        }
        const tetIdx = t.tetrads.indexOf(data.standardSymbol);
        if (tetIdx !== -1) {
          const roman = t.type === 'minor' ? ['i7', 'iiø7', 'III7M', 'iv7', 'V7', 'VI7M', 'vii°7'] : ['I7M', 'ii7', 'iii7', 'IV7M', 'V7', 'vi7', 'viiø7'];
          matches.push(`${t.name} (${roman[tetIdx]})`);
        }
      });
      dispGrid.querySelector('[data-role="context"]').textContent = matches.length
        ? `Encontrado em: ${matches.slice(0, 4).join(', ')}.`
        : 'Acorde cromático ou modulante, usado em transições e rearmonizações.';

      selCard.querySelectorAll('.btn-root-pill').forEach(b => b.classList.toggle('active', b.dataset.rootId === modState.tool.chord.rootId));
      selCard.querySelectorAll('.btn-type-pill').forEach(b => b.classList.toggle('active', b.dataset.typeId === modState.tool.chord.typeId));
      rootSelect.value = modState.tool.chord.rootId;
      typeSelect.value = modState.tool.chord.typeId;

      const inv3Btn = selCard.querySelector('[data-role="inv-3"]');
      inv3Btn.style.display = data.typeInfo.intervals.length >= 4 ? 'inline-flex' : 'none';
      if (data.typeInfo.intervals.length < 4 && modState.tool.chord.inversion === 3) {
        modState.tool.chord.inversion = 0;
      }
      selCard.querySelectorAll('.btn-inversion').forEach(b => b.classList.toggle('active', parseInt(b.dataset.inv, 10) === modState.tool.chord.inversion));
      selCard.querySelectorAll('.btn-octave-preset').forEach(b => b.classList.toggle('active', parseInt(b.dataset.oct, 10) === modState.tool.chord.baseOctave));

      renderChordStaffSvgThemeAdaptive(dispGrid.querySelector('[data-role="chord-svg"]'), data);
      renderPianoTrackKeys(dock.track, {
        mode: 'chord',
        range: modState.tool.pianoRange,
        labelFormat: modState.tool.keyOverlayMode,
        showLabels: modState.tool.showKeyLabels,
        showMiddleC: modState.tool.showMiddleCMarker,
        chordNotes: data.notes,
        onKeyActivated: (key) => audio.playNote(key.freq)
      });
    };

    syncChordUI();
    setTimeout(() => centerKeyboardOnC4(dock.scrollWrap, true), 40);
  }

  /* --- 10.3 CÍRCULO DE QUINTAS & 24 TONALIDADES (WITH BUG FIXES) --- */
  function renderCircleOfFifthsInto(svg, currentKeyId, onSelectKey) {
    if (!svg) return;
    const cx = 250, cy = 250, rOut = 235, rMid = 165, rIn = 100;
    const circleMap = [
      { majorId: 'c-major',       minorId: 'a-minor',        major: 'C',  minor: 'Am',  acc: '0',  angle: 0 },
      { majorId: 'g-major',       minorId: 'e-minor',        major: 'G',  minor: 'Em',  acc: '1♯', angle: 30 },
      { majorId: 'd-major',       minorId: 'b-minor',        major: 'D',  minor: 'Bm',  acc: '2♯', angle: 60 },
      { majorId: 'a-major',       minorId: 'f-sharp-minor',  major: 'A',  minor: 'F#m', acc: '3♯', angle: 90 },
      { majorId: 'e-major',       minorId: 'c-sharp-minor',  major: 'E',  minor: 'C#m', acc: '4♯', angle: 120 },
      { majorId: 'b-major',       minorId: 'g-sharp-minor',  major: 'B',  minor: 'G#m', acc: '5♯', angle: 150 },
      { majorId: 'f-sharp-major', minorId: 'd-sharp-minor',  major: 'F#', minor: 'D#m', acc: '6♯', angle: 180 },
      { majorId: 'd-flat-major',  minorId: 'b-flat-minor',   major: 'Db', minor: 'Bbm', acc: '5♭', angle: 210 },
      { majorId: 'a-flat-major',  minorId: 'f-minor',        major: 'Ab', minor: 'Fm',  acc: '4♭', angle: 240 },
      { majorId: 'e-flat-major',  minorId: 'c-minor',        major: 'Eb', minor: 'Cm',  acc: '3♭', angle: 270 },
      { majorId: 'b-flat-major',  minorId: 'g-minor',        major: 'Bb', minor: 'Gm',  acc: '2♭', angle: 300 },
      { majorId: 'f-major',       minorId: 'd-minor',        major: 'F',  minor: 'Dm',  acc: '1♭', angle: 330 }
    ];

    const polarToCart = (r, deg) => {
      const rad = (deg - 90) * Math.PI / 180;
      return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
    };

    let svgHtml = '';
    circleMap.forEach(item => {
      const startDeg = item.angle - 15;
      const endDeg = item.angle + 15;
      const midRad = (item.angle - 90) * Math.PI / 180;

      const pOut1 = polarToCart(rOut, startDeg), pOut2 = polarToCart(rOut, endDeg);
      const pMid1 = polarToCart(rMid, startDeg), pMid2 = polarToCart(rMid, endDeg);
      const pIn1  = polarToCart(rIn, startDeg),  pIn2  = polarToCart(rIn, endDeg);

      const isCurMaj = currentKeyId === item.majorId;
      const isCurMin = currentKeyId === item.minorId;

      const pathMajor = `M ${pMid1.x} ${pMid1.y} L ${pOut1.x} ${pOut1.y} A ${rOut} ${rOut} 0 0 1 ${pOut2.x} ${pOut2.y} L ${pMid2.x} ${pMid2.y} A ${rMid} ${rMid} 0 0 0 ${pMid1.x} ${pMid1.y} Z`;
      const pathMinor = `M ${pIn1.x} ${pIn1.y} L ${pMid1.x} ${pMid1.y} A ${rMid} ${rMid} 0 0 1 ${pMid2.x} ${pMid2.y} L ${pIn2.x} ${pIn2.y} A ${rIn} ${rIn} 0 0 0 ${pIn1.x} ${pIn1.y} Z`;

      const rMajorText = (rOut + rMid) / 2 - 7;
      const txMaj = cx + rMajorText * Math.cos(midRad), tyMaj = cy + rMajorText * Math.sin(midRad) + 8;
      const rMinorText = (rMid + rIn) / 2;
      const txMin = cx + rMinorText * Math.cos(midRad), tyMin = cy + rMinorText * Math.sin(midRad) + 6;
      const rAccText = rOut - 15;
      const txAcc = cx + rAccText * Math.cos(midRad), tyAcc = cy + rAccText * Math.sin(midRad) + 5;

      svgHtml += `
        <g class="circle-sector" data-key-id="${item.majorId}">
          <path d="${pathMajor}" fill="${isCurMaj ? 'var(--ac)' : 'var(--surf2)'}" stroke="${isCurMaj ? 'var(--ac)' : 'var(--bd)'}" stroke-width="${isCurMaj ? 2.5 : 1.2}"/>
          <text x="${txMaj}" y="${tyMaj}" font-size="23" font-weight="900" fill="${isCurMaj ? 'var(--on-ac)' : 'var(--tx)'}" text-anchor="middle">${item.major}</text>
          <text x="${txAcc}" y="${tyAcc}" font-size="14.5" font-weight="800" fill="${isCurMaj ? 'var(--on-ac)' : 'var(--warn)'}" text-anchor="middle">${item.acc}</text>
        </g>
        <g class="circle-sector" data-key-id="${item.minorId}">
          <path d="${pathMinor}" fill="${isCurMin ? 'var(--warn)' : 'var(--surf)'}" stroke="${isCurMin ? 'var(--warn)' : 'var(--bd)'}" stroke-width="${isCurMin ? 2.5 : 1.2}"/>
          <text x="${txMin}" y="${tyMin}" font-size="17" font-weight="800" fill="${isCurMin ? 'var(--on-ac)' : 'var(--ac)'}" text-anchor="middle">${item.minor}</text>
        </g>
      `;
    });

    svgHtml += `
      <circle cx="${cx}" cy="${cy}" r="${rIn - 5}" fill="var(--surf)" stroke="var(--bd)" stroke-width="2"/>
      <text x="${cx}" y="${cy - 14}" font-size="20" font-weight="800" fill="var(--tx)" text-anchor="middle">CÍRCULO</text>
      <text x="${cx}" y="${cy + 12}" font-size="15" font-weight="700" fill="var(--mu)" text-anchor="middle">DE QUINTAS</text>
      <text x="${cx}" y="${cy + 33}" font-size="13" fill="var(--mu)" text-anchor="middle">24 Tonalidades</text>
    `;

    svg.innerHTML = svgHtml;
    svg.querySelectorAll('.circle-sector').forEach(g => {
      g.addEventListener('click', () => onSelectKey(g.dataset.keyId));
    });
  }

  function renderKeySigDualStaffInto(svg, keyObj) {
    if (!svg || !keyObj) return;
    const built = buildCompactStaffMarkup({
      clef: 'grand', accType: keyObj.accType, accCount: keyObj.accCount, interactive: false, spacing: 15
    });
    svg.setAttribute('viewBox', `0 0 ${built.width} ${built.height.toFixed(1)}`);
    capStaffScale(svg, built.width);
    svg.innerHTML = built.html;
  }

  function renderTonalidadesTool(container) {
    const shell = document.createElement('div');
    shell.className = 'tool-shell';

    const grid = document.createElement('div');
    grid.className = 'tonalities-grid';
    grid.innerHTML = `
      <div class="card circle-card">
        <div class="circle-header">
          <h3>Círculo de Quintas</h3>
          <div class="key-type-selector">
            <button class="key-type-btn active" data-mode="major" type="button">Maiores</button>
            <button class="key-type-btn" data-mode="minor" type="button">Menores</button>
          </div>
        </div>
        <div class="circle-svg-container">
          <svg viewBox="0 0 500 500" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Círculo de Quintas Interativo" data-role="circle-svg"></svg>
        </div>
        <div class="circle-legend">Anel externo: <strong>Tonalidades Maiores</strong> · Anel interno: <strong>Menores Relativas</strong></div>
      </div>

      <div class="card key-details-card">
        <div class="key-details-header">
          <div>
            <h2 data-role="key-name">Dó Maior (C Major)</h2>
            <p class="nota" data-role="key-rel">Relativa: Lá menor (Am)</p>
          </div>
          <select class="repertoire-select" data-role="key-dd" aria-label="Seleção rápida de tonalidade"></select>
        </div>
        <div class="key-rule-box" data-role="key-rule"></div>
        <div>
          <div class="nota" style="font-weight:700;margin-bottom:.3rem;" data-role="arm-desc">Armadura de clave</div>
          <div class="key-sig-staff-wrapper">
            <svg viewBox="0 0 480 130" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Armadura de clave nas duas claves" data-role="keysig-svg"></svg>
          </div>
        </div>
        <div>
          <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem;margin-bottom:.45rem;">
            <span style="font-weight:700;font-size:.9rem;">Escala Diatônica</span>
            <div style="display:flex;flex-wrap:wrap;gap:.4rem;">
              <button class="btn-step" data-role="play-scale" type="button"><svg class="ic" aria-hidden="true"><use href="#i-som"/></svg>Ouvir Escala</button>
              <button class="btn-step" data-role="hl-scale" type="button"><svg class="ic" aria-hidden="true"><use href="#i-acorde"/></svg>Destacar no Teclado</button>
            </div>
          </div>
          <div class="scale-notes-row" data-role="scale-row"></div>
        </div>
        <div>
          <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem;margin-bottom:.45rem;">
            <span style="font-weight:700;font-size:.9rem;">Campo Harmônico & Cadência</span>
            <button class="btn-step" data-role="play-cadence" type="button"><svg class="ic" aria-hidden="true"><use href="#i-som"/></svg>Ouvir Cadência (I–IV–V–I)</button>
          </div>
          <div class="harmonic-table-wrapper">
            <table class="harmonic-table">
              <thead><tr><th>Grau</th><th>Tríade</th><th>Tétrade</th><th>Função</th></tr></thead>
              <tbody data-role="harm-body"></tbody>
            </table>
          </div>
        </div>
      </div>
    `;
    shell.appendChild(grid);

    const dock = buildToolPianoDock({
      mode: 'reflector',
      labelFormat: modState.tool.keyOverlayMode,
      showMiddleC: modState.tool.showMiddleCMarker,
      onKeyActivated: (key) => audio.playNote(key.freq)
    });
    shell.appendChild(dock.panel);

    container.innerHTML = '';
    container.appendChild(shell);

    const keyDd = grid.querySelector('[data-role="key-dd"]');
    TONALITIES.forEach(t => {
      const opt = document.createElement('option');
      opt.value = t.id;
      opt.textContent = `${t.name} (${t.type === 'major' ? 'Maior' : 'menor'})`;
      keyDd.appendChild(opt);
    });
    keyDd.addEventListener('change', (e) => {
      const found = TONALITIES.find(t => t.id === e.target.value);
      if (found) { modState.tool.currentKey = found; syncKeyUI(); }
    });

    grid.querySelectorAll('.key-type-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const mode = btn.dataset.mode;
        const cur = modState.tool.currentKey;
        if (cur.type !== mode) {
          const rel = TONALITIES.find(t => t.id === cur.relId);
          if (rel) modState.tool.currentKey = rel;
        }
        syncKeyUI();
      });
    });

    const hlBtn = grid.querySelector('[data-role="hl-scale"]');
    hlBtn.addEventListener('click', () => {
      modState.tool.highlightScaleNotes = !modState.tool.highlightScaleNotes;
      hlBtn.classList.toggle('active', modState.tool.highlightScaleNotes);
      syncKeyUI();
    });

    // FIXED: Enharmonic + monotonic ascending octave scale audio playback
    grid.querySelector('[data-role="play-scale"]').addEventListener('click', () => {
      audio.cancelSequences();
      audio.resume();
      const seq = buildScaleMidiSequence(modState.tool.currentKey, 4);
      seq.forEach((item, idx) => {
        audio.scheduleSequence(() => audio.playNote(item.freq, 0.55), idx * 280);
      });
    });

    // FIXED: Full chord parsing via parseChordSymbol + buildChordData for I-IV-V-I cadences
    grid.querySelector('[data-role="play-cadence"]').addEventListener('click', () => {
      audio.cancelSequences();
      audio.resume();
      const k = modState.tool.currentKey;
      (k.cadenceChords || []).forEach((chordStr, idx) => {
        audio.scheduleSequence(() => {
          const parsed = parseChordSymbol(chordStr);
          const chordData = buildChordData(parsed.rootId, parsed.typeId, 0, 4);
          if (chordData && chordData.notes) {
            audio.playChord(chordData.notes, 0.95);
          }
        }, idx * 620);
      });
    });

    const syncKeyUI = () => {
      const k = modState.tool.currentKey;
      grid.querySelector('[data-role="key-name"]').textContent = `${k.name} (${k.nameEn})`;
      grid.querySelector('[data-role="key-rel"]').textContent = `Relativa: ${k.relName}`;
      grid.querySelector('[data-role="key-rule"]').textContent = k.rule;
      const accDesc = k.accCount === 0
        ? '0 acidentes (nenhum sustenido ou bemol)'
        : `${k.accCount} ${k.accType === '#' ? (k.accCount === 1 ? 'sustenido' : 'sustenidos') : (k.accCount === 1 ? 'bemol' : 'bemóis')}: ${k.accNotes.join(', ')}`;
      grid.querySelector('[data-role="arm-desc"]').textContent = `Armadura de Clave: ${accDesc}`;
      keyDd.value = k.id;
      hlBtn.classList.toggle('active', modState.tool.highlightScaleNotes);

      grid.querySelectorAll('.key-type-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === k.type));

      renderCircleOfFifthsInto(grid.querySelector('[data-role="circle-svg"]'), k.id, (kid) => {
        const found = TONALITIES.find(t => t.id === kid);
        if (found) { modState.tool.currentKey = found; syncKeyUI(); }
      });

      renderKeySigDualStaffInto(grid.querySelector('[data-role="keysig-svg"]'), k);

      const scaleRow = grid.querySelector('[data-role="scale-row"]');
      scaleRow.innerHTML = '';
      k.scale.forEach((n, idx) => {
        const pill = document.createElement('div');
        pill.className = `scale-note-pill ${idx === 0 ? 'is-tonic' : ''}`;
        pill.innerHTML = `<span>${n}</span><small>${k.scaleSolfege[idx]}</small>`;
        scaleRow.appendChild(pill);
      });

      const tbody = grid.querySelector('[data-role="harm-body"]');
      tbody.innerHTML = '';
      const roman = k.type === 'minor' ? ['i', 'ii°', 'III', 'iv', 'V', 'VI', 'vii°'] : ['I', 'ii', 'iii', 'IV', 'V', 'vi', 'vii°'];
      const fns = [
        { text: 'Tônica', cls: 'fn-tonic' },
        { text: 'Subdominante', cls: 'fn-sub' },
        { text: 'Tônica / Mediante', cls: 'fn-tonic' },
        { text: 'Subdominante', cls: 'fn-sub' },
        { text: 'Dominante', cls: 'fn-dom' },
        { text: 'Subdominante / Relativa', cls: 'fn-sub' },
        { text: 'Sensível / Dominante', cls: 'fn-dom' }
      ];
      k.triads.forEach((tri, idx) => {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td><strong>${roman[idx]}</strong></td><td><strong>${tri}</strong></td><td>${k.tetrads[idx]}</td><td><span class="fn-badge ${fns[idx].cls}">${fns[idx].text}</span></td>`;
        tbody.appendChild(tr);
      });

      // FIXED: Enharmonic pitch-class matching for scale highlight on keyboard
      const scalePitchClasses = modState.tool.highlightScaleNotes
        ? k.scale.map(noteNameToPitchClass).filter(pc => pc !== null)
        : [];

      renderPianoTrackKeys(dock.track, {
        mode: 'plain',
        range: modState.tool.pianoRange,
        labelFormat: modState.tool.keyOverlayMode,
        showLabels: modState.tool.showKeyLabels,
        showMiddleC: modState.tool.showMiddleCMarker,
        scalePitchClasses,
        onKeyActivated: (key) => audio.playNote(key.freq)
      });
    };

    syncKeyUI();
    setTimeout(() => centerKeyboardOnC4(dock.scrollWrap, true), 40);
  }

  /* --- 10.4 LABORATÓRIO DE TRANSPOSIÇÃO --- */
  function renderTransposicaoTool(container) {
    const shell = document.createElement('div');
    shell.className = 'tool-shell octaves-lab-container';

    const whyCard = document.createElement('div');
    whyCard.className = 'why-8va-card';
    whyCard.innerHTML = `
      <h3>Por que compositores usam indicações de oitava (8va, 8vb, 15ma, 15mb)?</h3>
      <p class="nota">Passagens muito agudas ou muito graves exigiriam dezenas de linhas suplementares difíceis de ler à primeira vista. As chaves de transposição de oitava mantêm a escrita dentro da pauta e instruem o pianista a deslocar a execução.</p>
      <div class="why-8va-grid">
        <div class="why-comparison-col"><strong>Sem 8va:</strong> C6 ou C7 acumulam muitas linhas suplementares acima da clave de Sol.</div>
        <div class="why-comparison-col"><strong>Com 8va:</strong> A nota aparece confortavelmente na pauta (por exemplo, C5) e é tocada uma oitava acima (C6).</div>
      </div>
    `;
    shell.appendChild(whyCard);

    const cardsGrid = document.createElement('div');
    cardsGrid.className = 'octaves-cards-grid';
    [
      { badge: '8va (Ottava Alta)', cls: 'badge-8va', shift: 1, letter: 'C', oct: 5, step: 7, desc: 'Toque 1 oitava acima (+12 semitons). Ex.: escrito C5 → toque C6.' },
      { badge: '8vb (Ottava Bassa)', cls: 'badge-8vb', shift: -1, letter: 'C', oct: 3, step: -7, desc: 'Toque 1 oitava abaixo (-12 semitons). Ex.: escrito C3 → toque C2.' },
      { badge: '15ma (Quindicesima)', cls: 'badge-15ma', shift: 2, letter: 'C', oct: 5, step: 7, desc: 'Toque 2 oitavas acima (+24 semitons). Ex.: escrito C5 → toque C7.' },
      { badge: '15mb (Quindicesima Bassa)', cls: 'badge-15mb', shift: -2, letter: 'C', oct: 3, step: -7, desc: 'Toque 2 oitavas abaixo (-24 semitons). Ex.: escrito C3 → toque C1.' }
    ].forEach(c => {
      const card = document.createElement('div');
      card.className = 'octave-card';
      card.innerHTML = `
        <div class="octave-card-header"><span class="octave-badge ${c.cls}">${c.badge}</span></div>
        <p class="nota">${c.desc}</p>
      `;
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'btn-test-octave';
      btn.textContent = `Experimentar ${c.letter}${c.oct} no Teclado →`;
      btn.addEventListener('click', () => {
        modState.tool.octaveShift = c.shift;
        modState.tool.writtenNote = resolveNoteFromStepAndKey(c.step, 'natural', 'c-major', false);
        location.hash = '#/x-partitura';
      });
      card.appendChild(btn);
      cardsGrid.appendChild(card);
    });
    shell.appendChild(cardsGrid);

    const semiCard = document.createElement('div');
    semiCard.className = 'semitone-transposer-card';
    semiCard.innerHTML = `
      <div>
        <h3>Transposição Geral por Semitons (±12)</h3>
        <p class="nota">Desloque a nota escrita em semitons individuais para testar adaptações de tonalidade diretamente no teclado.</p>
      </div>
      <div class="semi-controls">
        <button class="btn-step" data-role="semi-down" type="button">◀ -1 Semitom</button>
        <div class="semi-display" data-role="semi-display">Transposição: 0 semitons</div>
        <button class="btn-step" data-role="semi-up" type="button">+1 Semitom ▶</button>
        <button class="btn-step" data-role="semi-reset" type="button">Zerar</button>
      </div>
    `;
    shell.appendChild(semiCard);

    const dock = buildToolPianoDock({
      mode: 'reflector',
      labelFormat: modState.tool.keyOverlayMode,
      showMiddleC: modState.tool.showMiddleCMarker,
      onKeyActivated: (key) => {
        audio.playNote(key.freq);
        modState.tool.writtenNote = resolveMidiForReflector(key.midi, 'natural');
        syncTransUI();
      }
    });
    shell.appendChild(dock.panel);

    container.innerHTML = '';
    container.appendChild(shell);

    const syncTransUI = () => {
      const s = modState.tool.semitoneShift;
      semiCard.querySelector('[data-role="semi-display"]').textContent = `Transposição: ${s > 0 ? '+' : ''}${s} semitons`;
      const writtenMidi = modState.tool.writtenNote.midi;
      const soundingMidi = Math.max(21, Math.min(108, writtenMidi + modState.tool.octaveShift * 12 + s));
      renderPianoTrackKeys(dock.track, {
        mode: 'reflector',
        range: modState.tool.pianoRange,
        labelFormat: modState.tool.keyOverlayMode,
        showLabels: modState.tool.showKeyLabels,
        showMiddleC: modState.tool.showMiddleCMarker,
        writtenMidi,
        soundingMidi,
        onKeyActivated: (key) => {
          audio.playNote(key.freq);
          modState.tool.writtenNote = resolveMidiForReflector(key.midi, 'natural');
          syncTransUI();
        }
      });
    };

    semiCard.querySelector('[data-role="semi-down"]').addEventListener('click', () => {
      if (modState.tool.semitoneShift > -12) { modState.tool.semitoneShift--; syncTransUI(); }
    });
    semiCard.querySelector('[data-role="semi-up"]').addEventListener('click', () => {
      if (modState.tool.semitoneShift < 12) { modState.tool.semitoneShift++; syncTransUI(); }
    });
    semiCard.querySelector('[data-role="semi-reset"]').addEventListener('click', () => {
      modState.tool.semitoneShift = 0;
      modState.tool.octaveShift = 0;
      syncTransUI();
    });

    syncTransUI();
    setTimeout(() => centerKeyboardOnC4(dock.scrollWrap, true), 40);
  }

  function renderTool(container, toolId) {
    if (!container) return;
    stopPromptTimer();
    if (modState.training.advanceTimer) {
      clearTimeout(modState.training.advanceTimer);
      modState.training.advanceTimer = null;
    }
    if (modState.tool.compasso.timer) {
      clearInterval(modState.tool.compasso.timer);
      modState.tool.compasso.timer = null;
      modState.tool.compasso.isPlaying = false;
    }

    applyStoredPrefs();
    modState.activeViewType = 'tool';
    modState.activeToolId = toolId;
    modState.activeToolRoot = container;

    if (toolId === 'partitura') renderPartituraTool(container);
    else if (toolId === 'acordes') renderAcordesTool(container);
    else if (toolId === 'tonalidades') renderTonalidadesTool(container);
    else if (toolId === 'transposicao') renderTransposicaoTool(container);
    else renderPartituraTool(container);
  }

  /* ==========================================================================
     11. PRACTICAL TRAINING MODULE (teclado, escrita -> pauta, armaduras)
     ========================================================================== */
  function isLedgerStep(step, clef) {
    if (clef === 'treble') return step <= 0 || step >= 12;
    if (clef === 'bass') return step <= -12 || step >= 0;
    return step === 0 || step <= -12 || step >= 12;
  }

  function getPianoRangeMidiBounds(pianoRange) {
    if (pianoRange === 'mobile') return { minMidi: 48, maxMidi: 83 };
    if (pianoRange === 'medium') return { minMidi: 36, maxMidi: 96 };
    return { minMidi: 21, maxMidi: 108 };
  }

  function getClefStepBounds(clef, pianoRange, includeLedgerLines = modState.training.includeLedgerLines) {
    let minStep;
    let maxStep;
    if (includeLedgerLines) {
      if (clef === 'treble') {
        minStep = -4;  // F3 (3 linhas suplementares abaixo)
        maxStep = 16;  // E6 (3 linhas suplementares acima)
      } else if (clef === 'bass') {
        minStep = -16; // A1 (3 linhas suplementares abaixo)
        maxStep = 4;   // G4 (3 linhas suplementares acima)
      } else {
        minStep = -16; // A1
        maxStep = 16;  // E6
      }
    } else {
      minStep = -12; // E2
      maxStep = 12;  // A5
      if (clef === 'treble') {
        minStep = 0;   // C4 (Dó central)
        maxStep = 12;  // A5
      } else if (clef === 'bass') {
        minStep = -12; // E2
        maxStep = 0;   // C4 (Dó central)
      }
    }

    if (pianoRange === 'mobile') {
      // C3 (step -7) to B5 (step 13)
      minStep = Math.max(minStep, -7);
      maxStep = Math.min(maxStep, 13);
    } else if (pianoRange === 'medium') {
      // C2 (step -14) to C7 (step 21)
      minStep = Math.max(minStep, -14);
      maxStep = Math.min(maxStep, 21);
    }
    if (minStep > maxStep) { minStep = 0; maxStep = 0; }
    return { minStep, maxStep };
  }

  function getActiveTrainingTonality() {
    const mode = modState.training.keySigMode;
    if (mode === 'random') {
      return TONALITIES[Math.floor(Math.random() * TONALITIES.length)];
    }
    return TONALITIES.find(t => t.id === mode) || TONALITIES[0];
  }

  /**
   * Fila da revisão: itens do caderno ordenados pela fraqueza atual (precisão recente e tempo).
   * t.drillItem limita a um item; t.sessionItems usa só as notas de uma sessão.
   */
  function buildTargetedErrorQueue(tipo) {
    const t = modState.training;
    if (Array.isArray(t.sessionItems) && t.sessionItems.length) {
      return t.sessionItems.map(k => ({ key: k, tipo }));
    }
    let ranked = [];
    if (typeof window !== 'undefined' && typeof window.treinoErrosOrdenados === 'function') {
      ranked = window.treinoErrosOrdenados().map(it => ({ key: it.itemKey, ...it }));
    } else {
      const s = getShellState();
      const erros = (s && s.treino && s.treino.erros) ? s.treino.erros : {};
      ranked = Object.keys(erros).map(k => ({ key: k, ...erros[k] }))
        .filter(e => (e.misses || 0) > 0)
        .sort((x, y) => (y.misses || 0) - (x.misses || 0));
    }
    ranked = ranked.filter(e => e.tipo === tipo);
    if (t.drillItem) ranked = ranked.filter(e => e.key === t.drillItem);
    return ranked;
  }

  function parseItemKeyToNotePrompt(itemKey, clef, activeKey, keySigAffectsNotes) {
    const sp = splitRecordKey(itemKey);
    const m = sp.note.match(/^([A-G])([#b]?)(-?\d+)$/);
    if (!m) return null;
    const letter = m[1];
    const acc = m[2] || 'natural';
    const octave = parseInt(m[3], 10);
    const step = (octave - 4) * 7 + (DIATONIC_OFFSETS[letter] ?? 0);
    // Na pauta dupla esta nota cairia na outra clave: mostra só a clave em que ela foi errada
    if (crossesGrandStaff(clef, sp.clef, step)) clef = sp.clef;
    // Só credita a clave de origem quando a nota é de fato lida nela
    const sourceClef = clef === 'grand' || clef === sp.clef ? sp.clef : null;
    const bounds = getClefStepBounds(clef, modState.training.mode === 'teclado' ? modState.training.pianoRange : 'medium', true);
    if (step < bounds.minStep || step > bounds.maxStep) return null;

    const naturalMidi = (octave + 1) * 12 + NATURAL_SEMITONES[letter];
    const midi = naturalMidi + (acc === '#' ? 1 : (acc === 'b' ? -1 : 0));
    if (midi < 21 || midi > 108) return null;

    const keyAlt = keySigAffectsNotes ? (getKeySignatureAlterations(activeKey.id)[letter] || 0) : 0;
    const targetShift = acc === '#' ? 1 : (acc === 'b' ? -1 : 0);
    let drawAccidental = null;
    if (targetShift !== keyAlt) {
      if (targetShift === 1) drawAccidental = '#';
      else if (targetShift === -1) drawAccidental = 'b';
      else if (keyAlt !== 0) drawAccidental = 'natural-explicit';
    }

    const keyObj = ALL_KEYS.find(k => k.midi === midi);
    return {
      kind: 'nota',
      itemKey: formatNoteAscii(letter, acc, octave),
      letter,
      octave,
      step,
      midi,
      effectiveAccidental: acc,
      drawAccidental,
      asciiName: formatNoteAscii(letter, acc, octave),
      prettyName: formatNotePretty(letter, acc, octave),
      solfegeName: formatSolfegeNote(letter, acc, octave),
      freq: keyObj ? keyObj.freq : 440 * Math.pow(2, (midi - 69) / 12),
      clef,
      sourceClef,
      keySigId: activeKey.id,
      accType: keySigAffectsNotes ? activeKey.accType : 'none',
      accCount: keySigAffectsNotes ? activeKey.accCount : 0,
      keySigAffectsNotes
    };
  }

  function isWhiteKeyEnharmonic(letter, acc) {
    return (acc === '#' && (letter === 'E' || letter === 'B')) || (acc === 'b' && (letter === 'F' || letter === 'C'));
  }

  function shuffleInPlace(arr) {
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp;
    }
    return arr;
  }

  /** Clave em que a nota é lida: na pauta dupla, Dó central e acima contam como Sol. */
  function readingClefOf(clef, step) {
    if (clef === 'treble' || clef === 'bass') return clef;
    return step >= 0 ? 'treble' : 'bass';
  }

  /** Nota de uma clave que, na pauta dupla, seria desenhada na outra (o Dó central é comum às duas). */
  function crossesGrandStaff(sessionClef, sourceClef, step) {
    return sessionClef === 'grand' && !!sourceClef && step !== 0 && readingClefOf('grand', step) !== sourceClef;
  }

  /** Chave do registro no caderno: separa a mesma nota lida em claves diferentes. */
  function noteRecordKey(p) {
    const c = p.sourceClef || readingClefOf(p.clef, p.step);
    return (c === 'bass' ? 'fa:' : 'sol:') + p.itemKey;
  }

  function splitRecordKey(key) {
    const m = String(key || '').match(/^(sol|fa):(.+)$/);
    if (!m) return { clef: null, note: String(key || '') };
    return { clef: m[1] === 'fa' ? 'bass' : 'treble', note: m[2] };
  }

  function weakStepsForClef(clef) {
    const out = [];
    const list = (typeof window !== 'undefined' && typeof window.treinoErrosOrdenados === 'function') ? window.treinoErrosOrdenados() : [];
    list.slice(0, 8).forEach(it => {
      if (it.tipo !== 'nota') return;
      const k = splitRecordKey(it.itemKey);
      if (k.clef && clef !== 'grand' && k.clef !== clef) return;
      const m = k.note.match(/^([A-G])([#b]?)(-?\d+)$/);
      if (!m) return;
      out.push((parseInt(m[3], 10) - 4) * 7 + (DIATONIC_OFFSETS[m[1]] ?? 0));
    });
    return out;
  }

  /**
   * Saco embaralhado por categoria (dentro da pauta / suplementares abaixo / acima).
   * A proporção de suplementares segue t.ledgerWeight de forma exata (acumulador),
   * alternando abaixo e acima; as notas mais fracas do caderno ganham uma cópia extra.
   */
  function drawStepFromBag(t, bounds, prevStep) {
    const sig = [t.clef, bounds.minStep, bounds.maxStep, t.includeLedgerLines ? t.ledgerWeight : 0].join('|');
    if (!t.stepBag || t.stepBag.sig !== sig) {
      t.stepBag = { sig, bags: { normal: [], below: [], above: [] }, credit: 0, sideCredit: Math.random() < 0.5 ? 0.5 : 0 };
    }
    const bag = t.stepBag;
    const all = [];
    for (let s = bounds.minStep; s <= bounds.maxStep; s++) all.push(s);
    const ledgerSide = (s) => {
      // Abaixo / acima da pauta (pauta dupla: Dó central conta como "entre as pautas" = abaixo da de Sol)
      if (t.clef === 'treble') return s <= 0 ? 'below' : 'above';
      if (t.clef === 'bass') return s <= -12 ? 'below' : 'above';
      return s >= 12 ? 'above' : 'below';
    };
    const cats = { normal: [], below: [], above: [] };
    all.forEach(s => {
      if (t.includeLedgerLines && isLedgerStep(s, t.clef)) cats[ledgerSide(s)].push(s);
      else cats.normal.push(s);
    });
    const refill = (name) => {
      const extra = weakStepsForClef(t.clef).filter(s => cats[name].indexOf(s) >= 0);
      bag.bags[name] = shuffleInPlace(cats[name].concat(extra));
    };

    const motionOk = (s) => {
      if (typeof prevStep !== 'number') return true;
      const d = Math.abs(s - prevStep);
      if (d === 0) return all.length <= 1;
      if (t.motionMode === 'conjunto') return d <= 2;
      if (t.motionMode === 'saltos') return d >= 3 && d <= 7;
      return true;
    };

    const normalOk = cats.normal.some(motionOk);
    const belowOk = cats.below.some(motionOk);
    const aboveOk = cats.above.some(motionOk);
    const ledgerOk = belowOk || aboveOk;

    const pickLedgerSide = () => {
      if (belowOk && aboveOk) {
        const total = cats.below.length + cats.above.length;
        const belowRatio = total > 0 ? cats.below.length / total : 0.5;
        bag.sideCredit = (typeof bag.sideCredit === 'number' ? bag.sideCredit : 0) + belowRatio;
        if (bag.sideCredit >= 1) {
          bag.sideCredit -= 1;
          return 'below';
        }
        return 'above';
      }
      return belowOk ? 'below' : 'above';
    };

    // Escolhe a categoria validando reachability antes de consumir o crédito
    let cat = 'normal';
    const hasLedger = cats.below.length + cats.above.length > 0;
    if (t.includeLedgerLines && hasLedger && cats.normal.length > 0) {
      if (ledgerOk) {
        bag.credit += (t.ledgerWeight || 50) / 100;
        if (bag.credit >= 1 || !normalOk) {
          cat = pickLedgerSide();
        }
      }
    } else if (cats.normal.length === 0 && ledgerOk) {
      cat = pickLedgerSide();
    } else if (!normalOk && ledgerOk) {
      cat = pickLedgerSide();
    }

    const drawFrom = (name) => {
      if (!cats[name].some(motionOk)) return null;
      if (!bag.bags[name] || bag.bags[name].length === 0) refill(name);
      let idx = bag.bags[name].findIndex(motionOk);
      if (idx < 0) {
        const left = bag.bags[name];
        refill(name);
        bag.bags[name] = bag.bags[name].concat(left);
        idx = bag.bags[name].findIndex(motionOk);
      }
      if (idx >= 0) {
        if (name === 'below' || name === 'above') {
          bag.credit = Math.max(0, bag.credit - 1);
        }
        return bag.bags[name].splice(idx, 1)[0];
      }
      return null;
    };

    const chosen = drawFrom(cat);
    if (chosen !== null) return chosen;

    for (const name of ['normal', 'below', 'above']) {
      if (name === cat) continue;
      const alt = drawFrom(name);
      if (alt !== null) return alt;
    }

    const near = all.filter(motionOk);
    if (near.length) return near[Math.floor(Math.random() * near.length)];
    return all.length ? all[0] : bounds.minStep;
  }

  function generateNextNotePrompt(opts = {}) {
    const t = modState.training;
    const activeKey = getActiveTrainingTonality();
    const bounds = getClefStepBounds(t.clef, t.mode === 'teclado' ? t.pianoRange : 'medium');

    // Targeted error drill priority
    if (t.focusErrors && t.errorDrillQueue.length > 0) {
      while (t.errorDrillQueue.length > 0) {
        const entry = t.errorDrillQueue.shift();
        const parsed = parseItemKeyToNotePrompt(entry.key || entry.label, t.clef, activeKey, t.keySigAffectsNotes);
        if (parsed) return parsed;
      }
    }

    // Cada nota sai de um "saco embaralhado": todas as alturas da faixa aparecem antes de repetir
    const prevStep = typeof opts.avoidStep === 'number'
      ? opts.avoidStep
      : (t.currentPrompt && t.currentPrompt.kind === 'nota' ? t.currentPrompt.step : null);
    const chosenStep = drawStepFromBag(t, bounds, prevStep);

    const stepInOctave = ((chosenStep % 7) + 7) % 7;
    const octave = 4 + Math.floor(chosenStep / 7);
    const letter = LETTERS[stepInOctave];

    const naturalMidi = (octave + 1) * 12 + NATURAL_SEMITONES[letter];
    const midiBounds = t.mode === 'teclado'
      ? getPianoRangeMidiBounds(t.pianoRange)
      : { minMidi: 21, maxMidi: 108 };

    const keyAlt = t.keySigAffectsNotes ? (getKeySignatureAlterations(activeKey.id)[letter] || 0) : 0;
    const drawAccFor = (effAcc) => {
      const s = effAcc === '#' ? 1 : (effAcc === 'b' ? -1 : 0);
      if (s === keyAlt) return null;
      if (s === 1) return '#';
      if (s === -1) return 'b';
      return keyAlt !== 0 ? 'natural-explicit' : null;
    };

    let effectiveAcc = keyAlt === 1 ? '#' : (keyAlt === -1 ? 'b' : 'natural');
    let drawAccidental = null;

    if (t.mode === 'teclado' && keyAlt !== 0) {
      const keyMidi = naturalMidi + keyAlt;
      if (keyMidi < midiBounds.minMidi || keyMidi > midiBounds.maxMidi) {
        effectiveAcc = 'natural';
        drawAccidental = 'natural-explicit';
      }
    }

    const accRate = (typeof t.accidentalRate === 'number' ? t.accidentalRate : 25) / 100;
    if (t.includeAccidentals && Math.random() < accRate) {
      // Sempre um acidente visível: sustenido, bemol ou bequadro que cancela a armadura
      const candidates = ['natural', '#', 'b'].filter(acc => {
        const shift = acc === '#' ? 1 : (acc === 'b' ? -1 : 0);
        if (shift === keyAlt) return false;
        if (t.avoidWhiteEnharmonics && isWhiteKeyEnharmonic(letter, acc)) return false;
        const m = naturalMidi + shift;
        return m >= midiBounds.minMidi && m <= midiBounds.maxMidi;
      });
      if (candidates.length > 0) {
        effectiveAcc = candidates[Math.floor(Math.random() * candidates.length)];
        drawAccidental = drawAccFor(effectiveAcc);
      }
    }

    const resolved = resolveNoteFromStepAndKey(chosenStep, effectiveAcc, activeKey.id, false);
    return {
      kind: 'nota',
      itemKey: resolved.asciiName,
      letter: resolved.letter,
      octave: resolved.octave,
      step: resolved.step,
      midi: resolved.midi,
      effectiveAccidental: resolved.effectiveAccidental,
      drawAccidental,
      asciiName: resolved.asciiName,
      prettyName: resolved.fullName,
      solfegeName: resolved.fullSolfege,
      freq: resolved.freq,
      clef: t.clef,
      keySigId: activeKey.id,
      accType: t.keySigAffectsNotes ? activeKey.accType : 'none',
      accCount: t.keySigAffectsNotes ? activeKey.accCount : 0,
      keySigAffectsNotes: t.keySigAffectsNotes
    };
  }

  function tonalityAngloPt(k) {
    return `${k.scale[0]} ${k.type === 'minor' ? 'menor' : 'Maior'}`;
  }

  /** Nome da tonalidade no formato escolhido em Configurações › Teclado. */
  function tonalityDisplayName(k, format) {
    if (format === 'solfege') return k.name;
    if (format === 'complete') return `${k.name} · ${tonalityAngloPt(k)}`;
    return tonalityAngloPt(k);
  }

  function generateNextArmaduraPrompt() {
    const t = modState.training;
    let pool = TONALITIES;
    if (t.armaduraFilter === 'major') pool = TONALITIES.filter(k => k.type === 'major');
    else if (t.armaduraFilter === 'minor') pool = TONALITIES.filter(k => k.type === 'minor');

    let target = null;
    if (t.focusErrors && t.errorDrillQueue.length > 0) {
      while (t.errorDrillQueue.length > 0) {
        const entry = t.errorDrillQueue.shift();
        const found = pool.find(k => k.id === entry.key);
        if (found) { target = found; break; }
      }
    }
    if (!target) {
      target = pool[Math.floor(Math.random() * pool.length)];
    }

    let choices = [];
    if (t.armaduraSubMode === 'armadura_para_tonalidade') {
      // Explicitly filter by same mode (Major or Minor) and exclude relative key twin
      const sameModePool = TONALITIES.filter(k => k.type === target.type && k.id !== target.id && k.id !== target.relId);
      const shuffled = [...sameModePool].sort(() => Math.random() - 0.5).slice(0, 3);
      choices = [target, ...shuffled].sort(() => Math.random() - 0.5).map(k => ({
        id: k.id,
        label: tonalityDisplayName(k, t.labelFormat)
      }));
    } else if (t.armaduraSubMode === 'contagem') {
      const targetCode = target.accCount === 0 ? '0' : `${target.accCount}${target.accType}`;
      const allCodes = ['0', '1#', '2#', '3#', '4#', '5#', '6#', '1b', '2b', '3b', '4b', '5b', '6b'];
      const distractors = allCodes.filter(c => c !== targetCode).sort(() => Math.random() - 0.5).slice(0, 5);
      const formatCode = (code) => {
        if (code === '0') return '0 acidentes';
        const cnt = code[0];
        const tp = code.slice(1);
        return tp === '#'
          ? `${cnt} ${cnt === '1' ? 'sustenido' : 'sustenidos'} (${cnt}♯)`
          : `${cnt} ${cnt === '1' ? 'bemol' : 'bemóis'} (${cnt}♭)`;
      };
      choices = [targetCode, ...distractors].sort(() => Math.random() - 0.5).map(code => ({
        id: code,
        label: formatCode(code)
      }));
    }

    return {
      kind: 'armadura',
      subMode: t.armaduraSubMode,
      tonality: target,
      itemKey: target.id,
      clef: t.clef,
      choices
    };
  }

  function refillFlowQueue() {
    const t = modState.training;
    if (t.mode !== 'teclado') {
      t.flowQueue = [];
      return;
    }
    const maxAhead = t.sessionLength === 'unlimited'
      ? 5
      : Math.max(0, t.sessionLength - t.respondidas);
    const targetLen = Math.min(5, maxAhead);
    while (t.flowQueue.length < targetLen) {
      const isVeryFirst = (!t.currentPrompt && t.flowQueue.length === 0 && t.respondidas === 0);
      const prev = t.flowQueue.length > 0 ? t.flowQueue[t.flowQueue.length - 1] : t.currentPrompt;
      t.flowQueue.push(generateNextNotePrompt({
        allowInitialAnchor: isVeryFirst,
        avoidStep: prev ? prev.step : undefined
      }));
    }
    if (t.flowQueue.length > targetLen) {
      t.flowQueue = t.flowQueue.slice(0, targetLen);
    }
  }

  function stopPromptTimer() {
    const t = modState.training;
    if (t.promptTimerId) {
      clearTimeout(t.promptTimerId);
      t.promptTimerId = null;
    }
    if (t.promptTimerRaf) {
      cancelAnimationFrame(t.promptTimerRaf);
      t.promptTimerRaf = null;
    }
    t.promptTimerEndsAt = 0;
  }

  /** O tempo da nota não corre com as Configurações abertas nem com o app em segundo plano. */
  function promptClockBlocked() {
    if (typeof document === 'undefined') return false;
    const dlg = document.getElementById('dialogo');
    return document.hidden || !!(dlg && dlg.open);
  }

  /** Volta de uma pausa: a nota atual recomeça com o tempo inteiro e a ausência não conta como resposta lenta. */
  function resumePromptClock() {
    const t = modState.training;
    if (
      promptClockBlocked() ||
      modState.activeViewType !== 'training' ||
      !modState.activeTrainingRoot ||
      !modState.activeTrainingRoot.isConnected ||
      t.waitingToStart || t.ended || t.isAdvancing || !t.currentPrompt
    ) return;
    t.promptStartedAt = Date.now();
    if (t.timedTraining) startPromptTimer();
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stopPromptTimer();
    else resumePromptClock();
  });

  function startPromptTimer(durationMsOverride) {
    stopPromptTimer();
    const t = modState.training;
    const root = modState.activeTrainingRoot;
    const bar = root ? root.querySelector('[data-role="timed-bar"]') : null;
    const fill = root ? root.querySelector('[data-role="timer-fill"]') : null;
    if (t.waitingToStart || !t.timedTraining || t.ended || t.isAdvancing || !t.currentPrompt) {
      if (bar) {
        bar.hidden = !t.timedTraining;
        if (t.timedTraining && t.waitingToStart) {
          bar.setAttribute('aria-valuenow', '100');
          if (fill) fill.style.width = '100%';
        }
      }
      return;
    }
    const totalMs = Math.max(1000, (t.timedSeconds || 5) * 1000);
    const durMs = Math.max(1, typeof durationMsOverride === 'number' && isFinite(durationMsOverride) ? durationMsOverride : totalMs);
    t.promptTimerEndsAt = Date.now() + durMs;

    if (bar) {
      bar.hidden = false;
      bar.setAttribute('aria-valuenow', String(Math.round((durMs / totalMs) * 100)));
    }
    if (fill) {
      fill.style.width = ((durMs / totalMs) * 100).toFixed(2) + '%';
    }

    const tick = () => {
      if (!t.timedTraining || t.ended || t.isAdvancing || !t.currentPrompt || !t.promptTimerEndsAt) {
        t.promptTimerRaf = null;
        return;
      }
      const rem = Math.max(0, t.promptTimerEndsAt - Date.now());
      const pct = Math.max(0, Math.min(100, (rem / totalMs) * 100));
      const curRoot = modState.activeTrainingRoot;
      const curBar = curRoot ? curRoot.querySelector('[data-role="timed-bar"]') : null;
      const curFill = curRoot ? curRoot.querySelector('[data-role="timer-fill"]') : null;
      if (curFill) curFill.style.width = pct.toFixed(2) + '%';
      if (curBar) curBar.setAttribute('aria-valuenow', String(Math.round(pct)));
      if (rem > 0) {
        t.promptTimerRaf = requestAnimationFrame(tick);
      } else {
        t.promptTimerRaf = null;
      }
    };
    t.promptTimerRaf = requestAnimationFrame(tick);
    t.promptTimerId = setTimeout(handlePromptTimeout, durMs);
  }

  function handlePromptTimeout() {
    const t = modState.training;
    if (t.waitingToStart || !t.timedTraining || t.isAdvancing || t.ended || !t.currentPrompt) return;
    stopPromptTimer();
    const root = modState.activeTrainingRoot;
    const fill = root ? root.querySelector('[data-role="timer-fill"]') : null;
    const bar = root ? root.querySelector('[data-role="timed-bar"]') : null;
    if (fill) fill.style.width = '0%';
    if (bar) bar.setAttribute('aria-valuenow', '0');

    t.isAdvancing = true;
    const p = t.currentPrompt;
    const elapsedMs = (t.timedSeconds || 5) * 1000;

    if (p.kind === 'nota') {
      recordTrainingAttempt(noteRecordKey(p), p.asciiName, 'nota', false, p, {
        timedOut: true,
        slow: true,
        elapsedMs
      });
      t.lastFeedback = {
        ok: false,
        text: 'Tempo esgotado: ' + promptDisplayName(p, t.labelFormat) + ' registrada como lenta.'
      };
    } else if (p.kind === 'armadura') {
      const k = p.tonality;
      recordTrainingAttempt(p.itemKey, `${k.name} (${k.accCount === 0 ? '0' : k.accCount + k.accType})`, 'armadura', false, p, {
        timedOut: true,
        slow: true,
        elapsedMs
      });
      t.lastFeedback = {
        ok: false,
        text: 'Tempo esgotado: ' + k.name + ' registrada como lenta.'
      };
    }

    // Mostra a resposta certa por um instante antes de avançar, como no erro comum
    const tk = t.mode === 'teclado' ? getTecladoStage() : null;
    if (tk) {
      setTrainerHint(tk, t.lastFeedback.text, 'erro');
      renderTrainingFeedbackAndHud();
      paintTrainerStaff(tk, t, p, { ok: true });
      revealCorrectKey(tk, p);
    } else {
      renderTrainingActiveDOM();
    }
    t.advanceTimer = setTimeout(() => loadNextTrainingPrompt(), TIMEOUT_REVEAL_MS);
  }

  /** Destaca na tela a tecla da nota pedida, com o nome dela. */
  function revealCorrectKey(tk, target) {
    const correctEl = tk.track.querySelector(`.piano-key[data-midi="${target.midi}"]`);
    if (!correctEl) return;
    correctEl.classList.add('highlight-sounding');
    setTimeout(() => correctEl.classList.remove('highlight-sounding'), 1300);
    showKeyFlag(tk, target.midi, promptDisplayName(target, modState.training.labelFormat), 'certa');
  }

  function loadNextTrainingPrompt(opts) {
    const t = modState.training;
    const leaving = opts && opts.leaving ? opts.leaving : null;
    stopPromptTimer();
    if (t.advanceTimer) {
      clearTimeout(t.advanceTimer);
      t.advanceTimer = null;
    }
    t.isAdvancing = false;
    t.lastFeedback = null;
    t.lastPlayed = null;

    if (t.sessionLength !== 'unlimited' && t.respondidas >= t.sessionLength) {
      finishTrainingSession();
      return;
    }

    if (t.mode === 'armaduras') {
      t.flowQueue = [];
      t.currentPrompt = generateNextArmaduraPrompt();
      t.builderType = 'none';
      t.builderCount = 0;
    } else if (t.mode === 'teclado') {
      refillFlowQueue();
      t.currentPrompt = t.flowQueue.shift() || generateNextNotePrompt();
      refillFlowQueue();
    } else {
      t.flowQueue = [];
      t.currentPrompt = generateNextNotePrompt();
      const pc = t.currentPrompt.clef;
      t.placedStep = pc === 'bass' ? -6 : (pc === 'treble' ? 4 : 0);
      t.placedAcc = (t.keySigAffectsNotes && t.currentPrompt.accCount > 0) ? 'key' : 'natural';
    }
    t.promptStartedAt = Date.now();
    const tk = t.mode === 'teclado' ? getTecladoStage() : null;
    if (tk && tk.sig === trainerStageSig(t)) {
      updateTecladoStage(tk, { leaving });
    } else {
      renderTrainingActiveDOM();
    }
    if (t.timedTraining && !t.ended && !promptClockBlocked()) {
      startPromptTimer();
    }
  }

  function beginTrainingRun() {
    const t = modState.training;
    if (!t.waitingToStart || t.ended) return;
    t.waitingToStart = false;
    loadNextTrainingPrompt();
  }

  function startTrainingSession(opts = {}) {
    const t = modState.training;
    stopPromptTimer();
    if (t.advanceTimer) {
      clearTimeout(t.advanceTimer);
      t.advanceTimer = null;
    }
    if (typeof opts.focusErrors === 'boolean') t.focusErrors = opts.focusErrors;
    t.sessionItems = Array.isArray(opts.sessionItems) && opts.sessionItems.length ? opts.sessionItems.slice() : null;
    if (Object.prototype.hasOwnProperty.call(opts, 'drillItem')) t.drillItem = opts.drillItem || null;
    if (!t.focusErrors) {
      t.drillItem = null;
      t.sessionItems = null;
      t.manualDrillClef = false;
    }
    // Sai de uma revisão: volta para a clave escolhida pelo usuário
    if (!opts.preserveClef && t.savedClef) {
      t.clef = t.savedClef;
      t.savedClef = null;
    }

    t.respondidas = 0;
    t.acertos = 0;
    t.errosCount = 0;
    t.streak = 0;
    t.bestStreak = 0;
    t.promptStartedAt = 0;
    t.totalReactionMs = 0;
    t.reactionSamples = 0;
    t.ended = false;
    t.isAdvancing = false;
    t.waitingToStart = true;
    t.missedItems = [];
    t.sessionLog = [];
    t.flowQueue = [];
    t.stepBag = null;
    t.currentPrompt = null;
    t.lastFeedback = null;
    t.lastPlayed = null;
    t.builderType = 'none';
    t.builderCount = 0;
    t.placedStep = t.clef === 'bass' ? -6 : (t.clef === 'treble' ? 4 : 0);
    t.placedAcc = 'natural';
    t.errorDrillQueue = t.focusErrors
      ? buildTargetedErrorQueue(t.mode === 'armaduras' ? 'armadura' : 'nota')
      : [];

    if (t.focusErrors && t.mode !== 'armaduras' && t.errorDrillQueue.length > 0) {
      // Revisa na clave em que o erro aconteceu; se houver erros em ambas, usa pauta dupla
      const votes = { treble: 0, bass: 0 };
      // Registros antigos não guardam a clave: abaixo do Dó central contam como Fá
      const clefOfEntry = (key) => {
        const sp = splitRecordKey(key);
        if (sp.clef) return sp.clef;
        const m = sp.note.match(/(-?\d+)$/);
        return m && parseInt(m[1], 10) < 4 ? 'bass' : 'treble';
      };
      t.errorDrillQueue.forEach((e, i) => {
        votes[clefOfEntry(e.key)] += Math.max(1, 10 - i);
      });
      let drillClef = null;
      if (votes.treble > 0 && votes.bass > 0) drillClef = 'grand';
      else if (votes.treble > 0) drillClef = 'treble';
      else if (votes.bass > 0) drillClef = 'bass';
      if (!t.manualDrillClef && !opts.preserveClef && drillClef && t.clef !== drillClef) {
        t.savedClef = t.clef;
        t.clef = drillClef;
      }

      const bounds = getClefStepBounds(t.clef, t.mode === 'teclado' ? t.pianoRange : 'medium', true);
      let needsGrand = false;
      let needsFullRange = false;
      let needsMediumRange = false;

      t.errorDrillQueue.forEach(entry => {
        const m = splitRecordKey(entry.key || entry.label).note.match(/^([A-G])([#b]?)(-?\d+)$/);
        if (!m) return;
        const letter = m[1];
        const accShift = m[2] === '#' ? 1 : (m[2] === 'b' ? -1 : 0);
        const octave = parseInt(m[3], 10);
        const step = (octave - 4) * 7 + (DIATONIC_OFFSETS[letter] ?? 0);
        const midi = (octave + 1) * 12 + (NATURAL_SEMITONES[letter] ?? 0) + accShift;
        if (step < bounds.minStep || step > bounds.maxStep) {
          needsGrand = true;
        }
        if (step < -14 || step > 21 || midi < 36 || midi > 96) needsFullRange = true;
        else if (step < -7 || step > 13 || midi < 48 || midi > 83) needsMediumRange = true;
      });

      if (needsGrand && t.clef !== 'grand' && !drillClef && !t.manualDrillClef && !opts.preserveClef) {
        if (!t.savedClef) t.savedClef = t.clef;
        t.clef = 'grand';
      }
      if (t.mode === 'teclado') {
        if (needsFullRange) t.pianoRange = 'full';
        else if (needsMediumRange && t.pianoRange === 'mobile') t.pianoRange = 'medium';
      }
      if (t.clef === 'grand') {
        // As notas que pedem uma clave só ficam para o fim, para a pauta trocar o mínimo possível
        const crosses = (e) => {
          const sp = splitRecordKey(e.key || e.label);
          const m = sp.note.match(/^([A-G])[#b]?(-?\d+)$/);
          return !!m && crossesGrandStaff('grand', sp.clef, (parseInt(m[2], 10) - 4) * 7 + (DIATONIC_OFFSETS[m[1]] ?? 0));
        };
        t.errorDrillQueue = t.errorDrillQueue.filter(e => !crosses(e)).concat(t.errorDrillQueue.filter(crosses));
      }
    }

    renderTrainingActiveDOM();
  }

  function finishTrainingSession() {
    const t = modState.training;
    t.waitingToStart = false;
    stopPromptTimer();
    if (t.advanceTimer) {
      clearTimeout(t.advanceTimer);
      t.advanceTimer = null;
    }
    if (t.ended) return;
    t.ended = true;
    t.isAdvancing = false;

    const pct = t.respondidas > 0 ? Math.round((t.acertos / t.respondidas) * 100) : 0;
    if (t.respondidas > 0 && typeof window !== 'undefined' && typeof window.registrarSessaoTreino === 'function') {
      window.registrarSessaoTreino({
        modo: t.mode,
        acertos: t.acertos,
        respondidas: t.respondidas,
        pct
      });
    }
    renderTrainingActiveDOM();
  }

  function recordTrainingAttempt(itemKey, label, tipo, ok, prompt, opts = {}) {
    const t = modState.training;
    t.respondidas += 1;
    let ms = null;
    if (typeof opts.elapsedMs === 'number' && isFinite(opts.elapsedMs) && opts.elapsedMs > 0) {
      ms = Math.round(opts.elapsedMs);
      t.totalReactionMs += ms;
      t.reactionSamples += 1;
    } else if (t.promptStartedAt > 0) {
      const dt = Date.now() - t.promptStartedAt;
      if (dt > 50) {
        ms = Math.min(dt, MAX_REACTION_MS);
        t.totalReactionMs += ms;
        t.reactionSamples += 1;
      }
    }
    if (ok) {
      t.acertos += 1;
      t.streak += 1;
      if (t.streak > t.bestStreak) t.bestStreak = t.streak;
    } else {
      t.errosCount += 1;
      t.streak = 0;
      t.missedItems.push({ itemKey, label, tipo });
    }
    const clef = prompt && tipo === 'nota' ? (prompt.sourceClef || readingClefOf(prompt.clef, prompt.step)) : null;
    if (!Array.isArray(t.sessionLog)) t.sessionLog = [];
    t.sessionLog.push({
      itemKey, label, tipo, ok, ms,
      step: prompt && typeof prompt.step === 'number' ? prompt.step : null,
      accidental: prompt ? prompt.drawAccidental : null,
      clef,
      timedOut: !!opts.timedOut
    });
    if (typeof window !== 'undefined' && typeof window.registrarTreinoResultado === 'function') {
      window.registrarTreinoResultado({
        itemKey, label, tipo, ok, ms, clef,
        slow: !!opts.slow,
        timedOut: !!opts.timedOut
      });
    }
  }

  /** Pauta do modo Teclado: suporta Leitura em Fluxo (fila de 5 notas) e comparação ao errar. */
  /* ==========================================================================
     PALCO DO TREINO NO TECLADO
     Montado uma vez por sessão/configuração; a cada nota só a pauta e o placar
     são atualizados. A pauta tem geometria fixa (não muda de tamanho) e a fila
     desliza para a esquerda a cada acerto. O teclado nunca é recriado.
     ========================================================================== */
  const FLOW_SLOTS = 5;
  const prefersReducedMotion = () => {
    try { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; }
  };

  function trainerStageSig(t) {
    return [t.mode, t.clef, t.pianoRange, t.labelFormat, t.showKeyLabels ? 1 : 0, t.showMiddleCMarker ? 1 : 0, t.flowMode ? 1 : 0, t.includeLedgerLines ? 1 : 0, t.keySigMode].join('|');
  }

  function trainerFlowOn(t) {
    return t.mode === 'teclado' && t.flowMode && t.keySigMode !== 'random';
  }

  function trainerUpcoming(t, p) {
    if (!trainerFlowOn(t) || !Array.isArray(t.flowQueue)) return [];
    return t.flowQueue.slice(0, FLOW_SLOTS - 1).filter(u => u && u.clef === p.clef && u.keySigId === p.keySigId);
  }

  /** Geometria da pauta do treino: travada pela clave e extensão da sessão, nunca expande em erros de oitava. */
  function computeTrainerGeometry(t, p) {
    const clef = (p && p.clef) || t.clef;
    const sp = 15;
    const bounds = getClefStepBounds(clef, t.pianoRange);
    const noteSteps = [bounds.minStep, bounds.maxStep];
    if (t.focusErrors) {
      if (p && typeof p.step === 'number') noteSteps.push(p.step);
      if (Array.isArray(t.flowQueue)) {
        t.flowQueue.forEach(u => {
          if (u && typeof u.step === 'number') noteSteps.push(u.step);
        });
      }
      if (Array.isArray(t.errorDrillQueue)) {
        t.errorDrillQueue.forEach(entry => {
          const m = splitRecordKey((entry && (entry.key || entry.label)) || '').note.match(/^([A-G])([#b]?)(-?\d+)$/);
          if (!m) return;
          const step = (parseInt(m[3], 10) - 4) * 7 + (DIATONIC_OFFSETS[m[1]] ?? 0);
          if (typeof step === 'number' && isFinite(step)) noteSteps.push(step);
        });
      }
    }
    const win = staffWindow(clef, noteSteps);
    // Nota de clave única dentro da pauta dupla: mantém a mesma caixa, para o teclado não mudar de lugar
    const boxed = clef !== 'grand' && t.clef === 'grand';
    const height = (win.hi - win.lo) * sp / 2;
    const boxH = boxed ? Math.max(height, computeTrainerGeometry(t, null).height) : height;
    const xStart = clef === 'grand' || boxed ? 36 : 20;
    const clefEnd = xStart + sp * 0.72 + Math.max(glyphWidthPx('gClef', sp), glyphWidthPx('fClef', sp));
    const keyStart = clefEnd + sp * 0.55;
    let accType = p && p.accType ? p.accType : 'none';
    let accCount = p && p.accCount ? p.accCount : 0;
    if (!p && t.keySigAffectsNotes && t.keySigMode !== 'random') {
      const activeKey = getActiveTrainingTonality();
      accType = activeKey.accType;
      accCount = activeKey.accCount;
    }
    // No modo armadura aleatória reserva o espaço de 7 acidentes, para a nota não mudar de lugar
    const reserveCount = t.keySigMode === 'random' ? 7 : accCount;
    const reserveType = accType && accType !== 'none' ? accType : '#';
    const keyEnd = keyStart + keySigWidth(reserveType, reserveCount, sp);
    const noteX = Math.max(clefEnd + sp * 3.8, keyEnd + sp * 3.4);
    const flowGap = sp * 4.6;
    const xEnd = noteX + (FLOW_SLOTS - 1) * flowGap + sp * 3.2;
    return {
      clef, sp, win, xStart, keyStart, noteX, flowGap, xEnd,
      width: xEnd + 14,
      height: boxH,
      middleCY: win.hi * sp / 2 + (boxH - height) / 2,
      sig: trainerStageSig(t)
    };
  }

  /**
   * Desenha a pauta do treino. state:
   *   ok: true      → nota atual em verde (acerto sem fluxo)
   *   played: {...} → erro: nota tocada em vermelho ao lado da correta (verde); a fila continua visível
   *   leaving: {...}→ acerto em fluxo: a nota acertada sai pela esquerda e a fila desliza
   */
  function paintTrainerStaff(tk, t, p, state = {}) {
    if (!tk) return;
    const isWaiting = !p || t.waitingToStart;
    const clefTarget = (p && p.clef) || t.clef;
    const upcoming = isWaiting ? [] : trainerUpcoming(t, p);
    let geo = tk.geo;
    if (!geo || geo.clef !== clefTarget || geo.sig !== trainerStageSig(t)) {
      geo = tk.geo = computeTrainerGeometry(t, p || null);
      tk.svg.setAttribute('viewBox', `0 0 ${geo.width.toFixed(1)} ${geo.height.toFixed(1)}`);
    }
    const { sp, noteX, flowGap, middleCY, clef } = geo;

    let accType = 'none';
    let accCount = 0;
    if (p) {
      accType = p.accType || 'none';
      accCount = p.accCount || 0;
    } else if (t.keySigAffectsNotes && t.keySigMode !== 'random') {
      const activeKey = getActiveTrainingTonality();
      accType = activeKey.accType;
      accCount = activeKey.accCount;
    }

    // Camada fixa: pauta, clave, armadura e a faixa que marca a posição da nota atual
    const sys = staffSystemMarkup({ clef, xStart: geo.xStart, xEnd: geo.xEnd, middleCY, sp, midCStrong: false });
    let stat = sys.html;
    if (accCount > 0 && accType && accType !== 'none') {
      stat += renderKeySigAccidentalsMarkup(clef, accType, accCount, geo.keyStart, middleCY, sp);
    }
    if (!isWaiting) {
      const bandTop = (clef === 'bass' ? sys.bTop : sys.tTop) - sp * 1.6;
      const bandBot = (clef === 'treble' ? sys.tBot : sys.bBot) + sp * 1.6;
      stat += `<rect class="tk-band" x="${(noteX - sp * 2.1).toFixed(1)}" y="${bandTop.toFixed(1)}" width="${(sp * 4.2).toFixed(1)}" height="${(bandBot - bandTop).toFixed(1)}" rx="${(sp * 0.6).toFixed(1)}"/>`;
      // Segundo sinal da nota atual, além da cor: uma seta acima da faixa
      const cy = bandTop - sp * 0.15;
      stat += `<path class="tk-caret" d="M${(noteX - sp * 0.5).toFixed(1)} ${(cy - sp * 0.55).toFixed(1)} L${(noteX + sp * 0.5).toFixed(1)} ${(cy - sp * 0.55).toFixed(1)} L${noteX.toFixed(1)} ${cy.toFixed(1)} Z"/>`;
    }
    const statKey = stat.length + '|' + accType + accCount + '|' + clef + '|' + (t.waitingToStart ? 1 : 0);
    if (tk.statKey !== statKey) {
      tk.staticG.innerHTML = stat;
      tk.statKey = statKey;
    }

    const g = tk.notesG;
    if (isWaiting) {
      g.innerHTML = '';
      g.style.transform = '';
      return;
    }

    // Camada móvel: notas
    // Se a clave mudou, a nota anterior não faz sentido na pauta nova: troca sem deslizar
    const leaving = state.leaving && state.leaving.clef === clef ? state.leaving : null;
    const note = (cls, n) => `<g class="${cls}">${noteMarkup(Object.assign({ clef, middleCY, sp }, n))}</g>`;
    let html = '';
    if (leaving) {
      html += note('tk-leaving', { x: noteX - flowGap, step: leaving.step, accidental: leaving.drawAccidental, fill: 'var(--ok)', stroke: 'var(--ok)' });
    }
    if (state.played) {
      const minClamped = Math.ceil(geo.win.lo + 2);
      const maxClamped = Math.floor(geo.win.hi - 2);
      const rawStep = Math.round(state.played.step);
      const clampedStep = Math.max(minClamped, Math.min(maxClamped, rawStep));
      const octDir = rawStep > maxClamped ? '↑' : (rawStep < minClamped ? '↓' : '');
      const playedX = noteX - sp * 1.9;
      html += note('tk-played', {
        x: playedX,
        step: clampedStep,
        accidental: state.played.drawAccidental,
        fill: 'var(--no)',
        stroke: 'var(--no)'
      });
      if (octDir) {
        const py = stepToY(clampedStep, middleCY, sp);
        const dirX = playedX - sp * (state.played.drawAccidental ? 1.85 : 0.95);
        html += `<text class="tk-played-dir" x="${dirX.toFixed(1)}" y="${(py + sp * 0.3).toFixed(1)}" font-size="${Math.round(sp * 0.85)}" font-weight="800" fill="var(--no)" text-anchor="end" font-family="var(--sans)">${octDir}</text>`;
      }
    }
    const answered = !!(state.ok || state.played);
    html += note('tk-current', {
      x: noteX, step: p.step, accidental: p.drawAccidental,
      fill: answered ? 'var(--ok)' : undefined,
      stroke: answered ? 'var(--ok)' : undefined
    });
    upcoming.forEach((u, idx) => {
      const isNew = !!leaving && idx === upcoming.length - 1;
      html += note(isNew ? 'tk-next tk-entering' : 'tk-next', {
        x: noteX + (idx + 1) * flowGap, step: u.step, accidental: u.drawAccidental,
        fill: 'var(--tx)', stroke: 'var(--tx)', opacity: Math.max(0.5, 0.9 - idx * 0.1)
      });
    });

    g.innerHTML = html;
    g.style.transition = 'none';
    if (leaving && !prefersReducedMotion()) {
      g.style.transform = `translateX(${flowGap.toFixed(1)}px)`;
      void g.getBoundingClientRect();
      requestAnimationFrame(() => {
        g.style.transition = 'transform .22s cubic-bezier(.2,.7,.3,1)';
        g.style.transform = 'translateX(0px)';
      });
    } else {
      g.style.transform = '';
    }
  }

  function keyDisplayName(key, format) {
    if (!key) return '';
    return format === 'solfege' ? key.fullSolfegeSharp : key.fullNameSharp;
  }

  function promptDisplayName(p, format) {
    return format === 'solfege' ? p.solfegeName : p.prettyName;
  }

  /** Etiqueta curta acima da tecla (nome da nota), sem mexer no layout. */
  function showKeyFlag(tk, midi, text, kind) {
    if (!tk || !tk.board) return;
    const keyEl = tk.track.querySelector(`.piano-key[data-midi="${midi}"]`);
    if (!keyEl) return;
    const flag = document.createElement('div');
    flag.className = `tk-flag ${kind || ''}`;
    flag.textContent = text;
    let x = keyEl.offsetLeft + keyEl.offsetWidth / 2;
    // Duas etiquetas em teclas vizinhas (erro): afasta para não se sobreporem
    const minGap = 46;
    Array.from(tk.flags.children).forEach(other => {
      const ox = parseFloat(other.dataset.x || 'NaN');
      if (isFinite(ox) && Math.abs(ox - x) < minGap) {
        const dir = x >= ox ? 1 : -1;
        const mid = (x + ox) / 2;
        x = mid + dir * minGap / 2;
        other.style.left = `${mid - dir * minGap / 2}px`;
      }
    });
    flag.dataset.x = String(x);
    flag.style.left = `${x}px`;
    tk.flags.appendChild(flag);
    setTimeout(() => flag.remove(), kind === 'erro' || kind === 'certa' ? 1400 : 900);
  }

  function setTrainerHint(tk, text, kind) {
    if (!tk || !tk.hint) return;
    tk.hint.textContent = text || '';
    tk.hint.className = `tk-hint treino-feedback-line ${kind || ''}`;
  }

  function buildOctaveStrip(tk, t) {
    const whites = Array.from(tk.track.querySelectorAll('.key-white')).map(el => parseInt(el.dataset.midi, 10));
    const idxC4 = whites.indexOf(60);
    let clefRange = null;
    if (idxC4 >= 0 && whites.length > 0) {
      const bounds = getClefStepBounds(t.clef, t.pianoRange);
      const lo = Math.max(0, idxC4 + bounds.minStep);
      const hi = Math.min(whites.length - 1, idxC4 + bounds.maxStep);
      if (hi >= lo) clefRange = { lo, hi };
    }
    tk.whiteMidis = populateOctaveStrip(tk.strip, tk.track, t.labelFormat, t.showMiddleCMarker === true, clefRange);
  }

  const MAX_KEY_HEIGHT_VH = 0.38;

  function trainerFitKey(W) {
    return [W, window.innerHeight, document.body.classList.contains('modo-foco') ? 1 : 0].join('|');
  }

  /**
   * Teclado do treino: parte da tecla padrão do CSS e, quando sobra largura, amplia todas as medidas
   * na mesma proporção até preencher a tela. Com recenter === true, centraliza a extensão da clave.
   */
  function fitTrainerKeyboard(tk, t, recenter) {
    if (!tk || !tk.scrollWrap || !tk.whiteMidis) return;
    const wrap = tk.scrollWrap;
    const W = wrap.clientWidth;
    if (!W) return;
    const whitesTotal = tk.whiteMidis.length;
    const idxC4 = tk.whiteMidis.indexOf(60);
    const bounds = getClefStepBounds(t.clef, t.pianoRange);
    let lo = idxC4 >= 0 ? idxC4 + bounds.minStep - 1 : 0;
    let hi = idxC4 >= 0 ? idxC4 + bounds.maxStep + 1 : whitesTotal - 1;
    lo = Math.max(0, lo);
    hi = Math.min(whitesTotal - 1, hi);
    const vars = ['--wk', '--wh', '--bk', '--bh'];
    vars.forEach(v => tk.board.style.removeProperty(v));
    const cs = getComputedStyle(tk.board);
    const base = vars.map(v => parseFloat(cs.getPropertyValue(v)));
    // A altura fica limitada a uma fração da tela, para a pauta continuar grande
    const scale = Math.min(W / (whitesTotal * base[0]), window.innerHeight * MAX_KEY_HEIGHT_VH / base[1]);
    if (scale > 1) {
      // Arredonda para baixo: um pixel a mais criaria rolagem horizontal
      vars.forEach((v, i) => tk.board.style.setProperty(v, `${Math.floor(base[i] * scale * 100) / 100}px`));
    }
    const wk = base[0] * Math.max(1, scale);
    tk.fitKey = trainerFitKey(W);
    tk.fits = whitesTotal * wk <= W + 1;
    tk.fitW = W;
    if (recenter) {
      const center = (lo + hi + 1) / 2 * wk;
      wrap.scrollLeft = Math.max(0, center - W / 2);
    }
  }

  /**
   * Disparo síncrono no pointerdown para resposta imediata de áudio e avaliação,
   * com régua de oitavas dedicada à rolagem horizontal segura.
   */
  function wireGestureKeys(tk, onSound, onCommit) {
    const gestures = new Map();

    const releaseHeld = (g, force) => {
      if (!g || g.released) return;
      if (!force) {
        if (!g.voice || g.voice.pending) return;
        if (performance.now() - g.startedAt < 180) return;
      }
      g.released = true;
      if (g.voice) audio.releaseNote(g.voice);
    };

    const finish = (id, releaseForce) => {
      const g = gestures.get(id);
      if (!g) return;
      releaseHeld(g, releaseForce);
      g.keyEl.classList.remove('active-press');
      gestures.delete(id);
    };

    tk.board.addEventListener('pointerdown', (e) => {
      if (e.target.closest('.tk-oct-strip')) return;
      const keyEl = e.target.closest('.piano-key');
      if (!keyEl) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      if (e.pointerType === 'mouse' && e.cancelable) e.preventDefault();
      const midi = parseInt(keyEl.dataset.midi, 10);
      const keyObj = ALL_KEYS.find(k => k.midi === midi);
      if (!keyObj) return;

      audio.resume();
      const g = { keyEl, keyObj, startedAt: performance.now(), voice: null, released: false };
      gestures.set(e.pointerId, g);
      keyEl.classList.add('active-press');
      g.voice = onSound(keyObj);
      onCommit(keyObj, keyEl);
    });

    tk.board.addEventListener('pointerup', (e) => finish(e.pointerId, false));
    tk.board.addEventListener('pointercancel', (e) => finish(e.pointerId, true));
    tk.board.addEventListener('pointerleave', (e) => {
      if (e.target === tk.board) finish(e.pointerId, false);
    });
    tk.board.addEventListener('contextmenu', (e) => { if (e.target.closest('.piano-key')) e.preventDefault(); });

    wireOctaveStripScroll(tk.strip, tk.scrollWrap);
  }

  /** Cabeçalho único dos três modos: progresso, placar, sequência e Encerrar. */
  function trainingHudMarkup(t) {
    const focusLabel = t.sessionItems ? 'Revisão desta sessão' : (t.drillItem ? 'Revisão de um item' : 'Revisão do caderno');
    return `
      <div class="tk-hud${t.timedTraining ? ' has-timer' : ''}">
        <div class="tk-timer-track" data-role="timed-bar"${t.timedTraining ? '' : ' hidden'} role="progressbar" aria-label="Tempo restante da nota" aria-valuemin="0" aria-valuemax="100" aria-valuenow="100">
          <span class="tk-timer-fill" data-role="timer-fill"></span>
        </div>
        <button type="button" class="tk-exit" data-role="tk-exit" aria-label="Sair do modo foco" title="Sair do modo foco"><svg class="ic" aria-hidden="true"><use href="#i-fechar"/></svg></button>
        <div class="treino-progress-track tk-progress"><span data-role="hud-bar"></span></div>
        <div class="tk-hud-stats">
          <span class="tk-count" data-role="hud-progress"></span>
          <span class="hud-pill hud-ok" title="Acertos">✓ <strong data-role="hud-hits"></strong></span>
          <span class="hud-pill hud-err" title="Erros">✗ <strong data-role="hud-errors"></strong></span>
          <span class="hud-pill hud-streak" title="Sequência de acertos"><svg class="ic" aria-hidden="true"><use href="#i-fogo"/></svg> <strong data-role="hud-streak"></strong></span>
          ${t.focusErrors ? `<span class="chip chip-erro">${focusLabel}</span>` : ''}
        </div>
        <button id="btnEndTrainingSession" type="button" class="btn-mini btn-mini-danger tk-end">Encerrar</button>
        <button id="btnFocusCfg" type="button" class="tk-cfg" aria-label="Configurações" title="Configurações"><svg class="ic" aria-hidden="true"><use href="#i-config"/></svg></button>
      </div>`;
  }

  function wireTrainingHud(el, cfgSection) {
    el.querySelector('#btnEndTrainingSession').addEventListener('click', finishTrainingSession);
    el.querySelector('#btnFocusCfg').addEventListener('click', () => openSettingsDialog(cfgSection || 'treino'));
    el.querySelector('[data-role="tk-exit"]').addEventListener('click', () => setFocusMode(false));
  }

  function mountTecladoStage(stage) {
    const t = modState.training;
    const el = document.createElement('div');
    el.className = 'tk-stage';
    el.innerHTML = `
      ${trainingHudMarkup(t)}
      <div class="tk-staff">
        <svg data-role="trainer-staff-svg" role="img" aria-label="Nota para identificar e tocar no teclado" preserveAspectRatio="xMidYMid meet"><g data-role="tk-static"></g><g data-role="tk-notes" class="tk-notes"></g></svg>
        <div class="tk-start-overlay" data-role="tk-start-overlay"${t.waitingToStart ? '' : ' hidden'}>
          <button id="btnStartTraining" type="button" class="btn primario tk-start-btn" data-role="tk-start">
            <svg class="ic" aria-hidden="true" viewBox="0 0 24 24"><polygon points="6,4 20,12 6,20" fill="currentColor" stroke="none"/></svg>
            <span>Iniciar treino</span>
          </button>
          <span class="tk-start-cap">Toque para iniciar ou pressione qualquer tecla MIDI</span>
        </div>
      </div>
      <p class="tk-hint" data-role="training-feedback" aria-live="polite"></p>
      <div class="tk-keyboard piano-panel piano-panel-stage">
        <div class="piano-scroll-container tk-scroll">
          <div class="tk-board">
            <div class="tk-oct-strip" aria-label="Régua de oitavas — arraste para rolar o teclado"></div>
            <div class="tk-flags" aria-hidden="true"></div>
            <div class="piano-keys-track"></div>
          </div>
        </div>
      </div>
      <div class="tk-actions">
        <button type="button" class="tk-center" data-role="tk-center-c4" title="Centralizar o teclado no Dó central (C4)"><svg class="ic" aria-hidden="true"><use href="#i-alvo"/></svg><span>Centralizar C4</span></button>
        <button type="button" class="tk-skip" data-role="tk-skip">Pular</button>
      </div>
    `;
    stage.appendChild(el);

    const tk = {
      root: el,
      sig: trainerStageSig(t),
      svg: el.querySelector('[data-role="trainer-staff-svg"]'),
      staticG: el.querySelector('[data-role="tk-static"]'),
      notesG: el.querySelector('[data-role="tk-notes"]'),
      staffBox: el.querySelector('.tk-staff'),
      hint: el.querySelector('[data-role="training-feedback"]'),
      scrollWrap: el.querySelector('.tk-scroll'),
      board: el.querySelector('.tk-board'),
      strip: el.querySelector('.tk-oct-strip'),
      flags: el.querySelector('.tk-flags'),
      track: el.querySelector('.piano-keys-track'),
      geo: null
    };
    stage._tk = tk;

    wireTrainingHud(el, 'teclado');
    el.querySelector('#btnStartTraining').addEventListener('click', beginTrainingRun);
    el.querySelector('[data-role="tk-center-c4"]').addEventListener('click', () => {
      centerKeyboardOnC4(tk.scrollWrap, false);
    });
    el.querySelector('[data-role="tk-skip"]').addEventListener('click', () => {
      if (t.waitingToStart || t.isAdvancing || t.ended) return;
      setTrainerHint(tk, '', '');
      loadNextTrainingPrompt();
    });

    const onKey = (key, keyEl, src) => {
      audio.playNote(key.freq);
      evaluateKeyboardAnswer(key.midi, keyEl, src);
    };
    tk.track._afterRender = () => { buildOctaveStrip(tk, t); fitTrainerKeyboard(tk, t, false); };
    renderPianoTrackKeys(tk.track, {
      mode: 'training',
      range: t.pianoRange,
      labelFormat: t.labelFormat,
      showLabels: t.showKeyLabels,
      showMiddleC: t.showMiddleCMarker,
      fluid: true,
      onKeyActivated: onKey
    });
    wireGestureKeys(tk, (key) => audio.playNote(key.freq), (key, keyEl) => evaluateKeyboardAnswer(key.midi, keyEl, 'pointer'));
    fitTrainerKeyboard(tk, t, true);

    if (typeof ResizeObserver === 'function') {
      tk.ro = new ResizeObserver(() => {
        if (!tk.root.isConnected) { tk.ro.disconnect(); return; }
        const W = tk.scrollWrap.clientWidth;
        if (trainerFitKey(W) !== tk.fitKey) fitTrainerKeyboard(tk, t, Math.abs(W - (tk.fitW || 0)) > 1);
      });
      tk.ro.observe(tk.scrollWrap);
    }

    updateTecladoStage(tk, {});
    return tk;
  }

  function updateTecladoStage(tk, opts = {}) {
    const t = modState.training;
    const p = t.currentPrompt;
    if (!tk || (!p && !t.waitingToStart)) return;
    renderTrainingFeedbackAndHud();
    const overlay = tk.root.querySelector('[data-role="tk-start-overlay"]');
    if (overlay) overlay.hidden = !t.waitingToStart;
    const skipBtn = tk.root.querySelector('[data-role="tk-skip"]');
    if (skipBtn) skipBtn.disabled = !!t.waitingToStart;
    if (t.waitingToStart || !p) {
      paintTrainerStaff(tk, t, null, {});
      setTrainerHint(tk, 'Aguardando início: pressione Iniciar treino ou uma tecla MIDI.', 'neutro');
      return;
    }
    paintTrainerStaff(tk, t, p, { leaving: opts.leaving || null });
    if (t.respondidas === 0 && !opts.leaving) {
      setTrainerHint(tk, 'Toque no teclado a nota destacada na pauta.', 'neutro');
    } else if (t.lastFeedback) {
      setTrainerHint(tk, t.lastFeedback.text, t.lastFeedback.ok ? 'ok' : 'erro');
    }
  }

  function getTecladoStage() {
    const root = modState.activeTrainingRoot;
    const stage = root && root.querySelector('[data-role="training-stage"]');
    const tk = stage && stage._tk;
    return tk && tk.root.isConnected ? tk : null;
  }

  function buildPlayedNoteForStaff(pressedMidi, target) {
    const pref = target.effectiveAccidental === 'b' ? 'b' : 'natural';
    const res = resolveMidiForReflector(pressedMidi, pref);
    if (!res) return null;
    const keyAlt = target.keySigAffectsNotes ? (getKeySignatureAlterations(target.keySigId)[res.letter] || 0) : 0;
    const shift = res.accidental === '#' ? 1 : (res.accidental === 'b' ? -1 : 0);
    let drawAccidental = null;
    if (shift !== keyAlt) drawAccidental = shift === 1 ? '#' : (shift === -1 ? 'b' : 'natural-explicit');
    return { step: res.step, drawAccidental, midi: pressedMidi };
  }

  function evaluateKeyboardAnswer(pressedMidi, keyElOrNull, source = 'pointer') {
    const t = modState.training;
    if (t.waitingToStart || !t.currentPrompt || t.currentPrompt.kind !== 'nota' || t.isAdvancing || t.ended) return;

    const target = t.currentPrompt;
    stopPromptTimer();
    t.isAdvancing = true;

    const ok = pressedMidi === target.midi;
    const pressedKey = ALL_KEYS.find(k => k.midi === pressedMidi);
    const targetKey = ALL_KEYS.find(k => k.midi === target.midi);
    const fmt = t.labelFormat;
    const targetName = promptDisplayName(target, fmt);

    recordTrainingAttempt(noteRecordKey(target), target.asciiName, 'nota', ok, target);

    if (keyElOrNull) {
      keyElOrNull.classList.add(ok ? 'key-correct-flash' : 'key-wrong-flash');
      setTimeout(() => keyElOrNull.classList.remove('key-correct-flash', 'key-wrong-flash'), ok ? 260 : 700);
    }

    const tk = getTecladoStage();

    if (ok) {
      t.lastFeedback = {
        ok: true,
        text: `Correto: ${targetName}${source === 'midi' ? ' (piano MIDI)' : ''}.`
      };
    } else {
      let octaveDiag = '';
      if (pressedKey && targetKey && pressedKey.semitone === targetKey.semitone) {
        const octDiff = targetKey.octave - pressedKey.octave;
        const abs = Math.abs(octDiff);
        octaveDiag = ` (${abs} oitava${abs > 1 ? 's' : ''} ${octDiff > 0 ? 'acima' : 'abaixo'})`;
      }
      t.lastFeedback = {
        ok: false,
        text: `Você tocou ${keyDisplayName(pressedKey, fmt)}; a nota era ${targetName}${octaveDiag}.`
      };
    }

    if (!tk) {
      // Sem o palco montado (não deveria ocorrer): segue o fluxo antigo
      renderTrainingFeedbackAndHud();
      t.advanceTimer = setTimeout(() => loadNextTrainingPrompt(), ok ? 500 : 1200);
      return;
    }

    setTrainerHint(tk, t.lastFeedback.text, ok ? 'ok' : 'erro');
    showKeyFlag(tk, pressedMidi, ok ? targetName : keyDisplayName(pressedKey, fmt), ok ? 'ok' : 'erro');

    if (ok && trainerFlowOn(t)) {
      // Fluxo: a próxima nota já vale; a acertada sai deslizando pela esquerda
      const leaving = { step: target.step, drawAccidental: target.drawAccidental, clef: target.clef };
      loadNextTrainingPrompt({ leaving });
      return;
    }

    renderTrainingFeedbackAndHud();
    if (ok) {
      paintTrainerStaff(tk, t, target, { ok: true });
    } else {
      t.lastPlayed = buildPlayedNoteForStaff(pressedMidi, target);
      paintTrainerStaff(tk, t, target, { played: t.lastPlayed || { step: target.step } });
      revealCorrectKey(tk, target);
      tk.staffBox.classList.remove('staff-hit-err');
      void tk.staffBox.offsetWidth;
      tk.staffBox.classList.add('staff-hit-err');
    }
    t.advanceTimer = setTimeout(() => {
      loadNextTrainingPrompt();
    }, ok ? 520 : 1250);
  }

  function evaluateEscritaAnswer() {
    const t = modState.training;
    if (t.waitingToStart || !t.currentPrompt || t.currentPrompt.kind !== 'nota' || t.isAdvancing || t.ended) return;

    const target = t.currentPrompt;
    stopPromptTimer();
    t.isAdvancing = true;

    const placed = resolveNoteFromStepAndKey(
      t.placedStep,
      t.placedAcc,
      target.keySigId,
      target.keySigAffectsNotes
    );

    const ok = (placed.midi === target.midi && placed.step === target.step);
    recordTrainingAttempt(noteRecordKey(target), target.asciiName, 'nota', ok, target);
    audio.playNote(target.freq, 1.1);

    if (ok) {
      t.lastFeedback = {
        ok: true,
        text: `Correto! ${target.prettyName} (${target.solfegeName}) posicionada corretamente na pauta.`
      };
    } else {
      t.lastFeedback = {
        ok: false,
        text: `Incorreto. Você posicionou ${placed.fullName} (${placed.fullSolfege}), mas a nota pedida era ${target.prettyName} (${target.solfegeName}). Veja a posição correta em verde na pauta.`
      };
    }

    renderTrainingActiveDOM();
    t.advanceTimer = setTimeout(() => {
      loadNextTrainingPrompt();
    }, 1600);
  }

  function evaluateArmaduraChoice(choiceId) {
    const t = modState.training;
    if (t.waitingToStart || !t.currentPrompt || t.currentPrompt.kind !== 'armadura' || t.isAdvancing || t.ended) return;

    const p = t.currentPrompt;
    stopPromptTimer();
    t.isAdvancing = true;

    let ok = false;
    let correctText = '';
    const k = p.tonality;
    const accDetails = k.accCount === 0 ? 'sem acidentes' : `${k.accCount} ${k.accType === '#' ? (k.accCount === 1 ? 'sustenido' : 'sustenidos') : (k.accCount === 1 ? 'bemol' : 'bemóis')}: ${k.accNotes.join(', ')}`;

    if (p.subMode === 'armadura_para_tonalidade') {
      ok = (choiceId === k.id);
      correctText = `${k.name} (${tonalityAngloPt(k)}) — ${accDetails}.`;
    } else if (p.subMode === 'contagem') {
      const targetCode = k.accCount === 0 ? '0' : `${k.accCount}${k.accType}`;
      ok = (choiceId === targetCode);
      correctText = `${k.name} possui ${accDetails}.`;
    }

    recordTrainingAttempt(k.id, `${k.name} (${k.accCount === 0 ? '0' : k.accCount + k.accType})`, 'armadura', ok);

    t.lastFeedback = {
      ok,
      chosenId: choiceId,
      text: ok ? `Correto! ${correctText}` : `Incorreto. ${correctText}`
    };

    renderTrainingActiveDOM();
    t.advanceTimer = setTimeout(() => {
      loadNextTrainingPrompt();
    }, 1500);
  }

  function evaluateArmaduraBuilder() {
    const t = modState.training;
    if (t.waitingToStart || !t.currentPrompt || t.currentPrompt.kind !== 'armadura' || t.isAdvancing || t.ended) return;

    const k = t.currentPrompt.tonality;
    stopPromptTimer();
    t.isAdvancing = true;

    const ok = (t.builderType === k.accType && t.builderCount === k.accCount);
    const accDetails = k.accCount === 0 ? '0 acidentes' : `${k.accCount} ${k.accType === '#' ? (k.accCount === 1 ? 'sustenido' : 'sustenidos') : (k.accCount === 1 ? 'bemol' : 'bemóis')}: ${k.accNotes.join(', ')}`;
    recordTrainingAttempt(k.id, `${k.name} (${k.accCount === 0 ? '0' : k.accCount + k.accType})`, 'armadura', ok);

    t.lastFeedback = {
      ok,
      text: ok ? `Correto! A armadura de ${k.name} tem ${accDetails}.` : `Incorreto. A armadura correta de ${k.name} tem ${accDetails}.`
    };

    renderTrainingActiveDOM();
    t.advanceTimer = setTimeout(() => {
      loadNextTrainingPrompt();
    }, 1600);
  }

  function renderTrainingFeedbackAndHud() {
    const root = modState.activeTrainingRoot;
    if (!root) return;
    const t = modState.training;
    const hudProgress = root.querySelector('[data-role="hud-progress"]');
    const hudHits = root.querySelector('[data-role="hud-hits"]');
    const hudErrors = root.querySelector('[data-role="hud-errors"]');
    const hudPct = root.querySelector('[data-role="hud-pct"]');
    const hudStreak = root.querySelector('[data-role="hud-streak"]');
    const hudPace = root.querySelector('[data-role="hud-pace"]');
    const progBar = root.querySelector('[data-role="hud-bar"]');
    const pct = t.respondidas > 0 ? Math.round((t.acertos / t.respondidas) * 100) : 0;

    if (hudProgress) {
      hudProgress.textContent = t.sessionLength === 'unlimited'
        ? `Nota ${t.respondidas + (t.isAdvancing ? 0 : 1)} (Ilimitada)`
        : `${Math.min(t.respondidas + (t.isAdvancing ? 0 : 1), t.sessionLength)} / ${t.sessionLength}`;
    }
    if (hudHits) hudHits.textContent = String(t.acertos);
    if (hudErrors) hudErrors.textContent = String(t.errosCount);
    if (hudPct) hudPct.textContent = `${pct}%`;
    if (hudStreak) hudStreak.textContent = String(t.streak);
    if (hudPace) {
      hudPace.textContent = t.reactionSamples > 0
        ? `${(t.totalReactionMs / t.reactionSamples / 1000).toFixed(1)}s`
        : '—';
    }
    if (progBar) {
      const barPct = t.sessionLength === 'unlimited'
        ? Math.min(100, (t.respondidas % 20) * 5)
        : Math.min(100, Math.round((t.respondidas / t.sessionLength) * 100));
      progBar.style.width = `${barPct}%`;
    }

    const hudEl = root.querySelector('.tk-hud');
    if (hudEl) hudEl.classList.toggle('has-timer', !!t.timedTraining);
    const timedBar = root.querySelector('[data-role="timed-bar"]');
    const timerFill = root.querySelector('[data-role="timer-fill"]');
    if (timedBar) {
      timedBar.hidden = !t.timedTraining;
      if (t.waitingToStart) {
        timedBar.setAttribute('aria-valuenow', '100');
        if (timerFill) timerFill.style.width = '100%';
      }
    }

    const fbBox = root.querySelector('[data-role="training-feedback"]');
    if (fbBox && t.lastFeedback && !fbBox.classList.contains('tk-hint')) {
      fbBox.hidden = false;
      fbBox.className = `treino-feedback ${t.lastFeedback.ok ? 'ok' : 'erro'}`;
      fbBox.textContent = t.lastFeedback.text;
    }
  }

  function renderTrainingActiveDOM() {
    const root = modState.activeTrainingRoot;
    if (!root) return;
    const stage = root.querySelector('[data-role="training-stage"]');
    if (!stage) return;

    const t = modState.training;
    if (stage._tk && stage._tk.ro) stage._tk.ro.disconnect();
    stage._tk = null;
    stage.innerHTML = '';

    // 1. Session Completion Summary
    if (t.ended) {
      const pct = t.respondidas > 0 ? Math.round((t.acertos / t.respondidas) * 100) : 0;
      const summary = document.createElement('div');
      summary.className = 'treino-summary';
      summary.innerHTML = `
        <div class="fim" style="border:0;padding:0;">
          <p class="nota" style="font-weight:700;text-transform:uppercase;letter-spacing:.06em;">Resultado da Sessão</p>
          <p class="fim-num">${t.acertos}<span> / ${t.respondidas}</span></p>
          <p style="font-size:1.15rem;font-weight:700;margin:.3rem 0;">Precisão final: <span data-role="summary-pct">${pct}%</span></p>
          <p class="nota">${pct >= 80 ? 'Excelente leitura! Continue consolidando na prática.' : 'Bom treino! Use o treino direcionado para reforçar os itens com maior erro.'}</p>
        </div>
      `;

      // Notas erradas e mais lentas desta sessão, desenhadas na pauta em que foram lidas
      const log = Array.isArray(t.sessionLog) ? t.sessionLog : [];
      const notasLog = log.filter(e => e.tipo === 'nota');
      const erradas = [];
      notasLog.filter(e => !e.ok).forEach(e => { if (erradas.indexOf(e.itemKey) < 0) erradas.push(e.itemKey); });
      const lentas = notasLog.filter(e => e.ok && typeof e.ms === 'number' && erradas.indexOf(e.itemKey) < 0)
        .sort((x, y) => y.ms - x.ms)
        .filter((e, i, arr) => arr.findIndex(o => o.itemKey === e.itemKey) === i)
        .slice(0, 3);
      const revisar = erradas.concat(lentas.map(e => e.itemKey));

      if (notasLog.length && revisar.length) {
        const rev = document.createElement('div');
        rev.className = 'treino-revisao';
        const porClave = { treble: [], bass: [] };
        erradas.forEach(k => {
          const sp = splitRecordKey(k);
          const n = notasLog.filter(e => e.itemKey === k);
          porClave[sp.clef === 'bass' ? 'bass' : 'treble'].push({ nota: sp.note, cor: 'no', rotulo: n.length > 1 ? `${n.filter(e => !e.ok).length}×` : 'errou' });
        });
        lentas.forEach(e => {
          const sp = splitRecordKey(e.itemKey);
          porClave[sp.clef === 'bass' ? 'bass' : 'treble'].push({ nota: sp.note, cor: 'warn', rotulo: `${(e.ms / 1000).toFixed(1).replace('.', ',')} s` });
        });
        const tit = document.createElement('p');
        tit.className = 'treino-revisao-tit';
        tit.textContent = erradas.length ? 'Para revisar: notas erradas (vermelho) e as mais lentas (âmbar)' : 'Suas notas mais lentas nesta sessão';
        rev.appendChild(tit);
        ['treble', 'bass'].forEach(c => {
          if (!porClave[c].length) return;
          rev.appendChild(renderNoteRow({ clave: c, notas: porClave[c], legenda: 'Notas para revisar na ' + (c === 'bass' ? 'clave de Fá' : 'clave de Sol') }));
        });
        summary.appendChild(rev);
      } else if (t.missedItems.length > 0) {
        const missedWrap = document.createElement('div');
        missedWrap.className = 'treino-missed-list';
        const counts = {};
        t.missedItems.forEach(m => { counts[m.label] = (counts[m.label] || 0) + 1; });
        missedWrap.innerHTML = `<p style="font-weight:700;margin:.5rem 0;">Itens errados nesta sessão:</p>`;
        const chips = document.createElement('div');
        chips.className = 'linha-botoes';
        Object.keys(counts).forEach(lbl => {
          const ch = document.createElement('span');
          ch.className = 'chip chip-erro';
          ch.textContent = counts[lbl] > 1 ? `${lbl} (${counts[lbl]}×)` : lbl;
          chips.appendChild(ch);
        });
        missedWrap.appendChild(chips);
        summary.appendChild(missedWrap);
      }

      const actions = document.createElement('div');
      actions.className = 'linha-botoes';
      actions.style.justifyContent = 'center';

      const btnNew = document.createElement('button');
      btnNew.type = 'button';
      btnNew.className = 'btn primario';
      btnNew.textContent = 'Nova Sessão';
      btnNew.addEventListener('click', () => startTrainingSession({ focusErrors: false }));

      const btnDrill = document.createElement('button');
      btnDrill.type = 'button';
      btnDrill.className = 'btn fantasma';
      btnDrill.textContent = 'Treinar Notas Mais Erradas';
      btnDrill.addEventListener('click', () => {
        t.manualDrillClef = false;
        startTrainingSession({ focusErrors: true });
      });

      const btnNotebook = document.createElement('a');
      btnNotebook.href = '#/erros';
      btnNotebook.className = 'btn fantasma';
      btnNotebook.textContent = 'Ver Caderno de Erros';

      if (revisar.length && t.mode !== 'armaduras') {
        const btnThese = document.createElement('button');
        btnThese.type = 'button';
        btnThese.className = 'btn primario';
        btnThese.dataset.role = 'treinar-estas';
        btnThese.textContent = 'Treinar estas agora';
        btnThese.addEventListener('click', () => {
          const lim = Math.max(revisar.length, 5);
          // Repete cada nota algumas vezes: a revisão fecha com a nota fixada
          const itens = [];
          for (let r = 0; itens.length < lim * 2 && r < 4; r++) revisar.forEach(k => itens.push(k));
          shuffleInPlace(itens);
          for (let i = 1; i < itens.length; i++) {
            if (itens[i] === itens[i - 1]) {
              const j = itens.findIndex((k, idx) => idx > i && k !== itens[i]);
              if (j > 0) { const tmp = itens[i]; itens[i] = itens[j]; itens[j] = tmp; }
            }
          }
          t.manualDrillClef = false;
          startTrainingSession({ focusErrors: true, sessionItems: itens });
        });
        actions.appendChild(btnThese);
        btnNew.className = 'btn fantasma';
      }
      actions.appendChild(btnNew);
      actions.appendChild(btnDrill);
      actions.appendChild(btnNotebook);
      summary.appendChild(actions);

      stage.appendChild(summary);
      return;
    }

    // 2. Teclado: palco persistente (pauta fixa + teclado de borda a borda)
    if (t.mode === 'teclado' && (t.currentPrompt || t.waitingToStart)) {
      mountTecladoStage(stage);
      return;
    }

    // 3. Escrita / Armaduras: mesmo cabeçalho do Teclado + cartão da pergunta
    const hud = document.createElement('div');
    hud.className = 'tk-hud-wrap';
    hud.innerHTML = trainingHudMarkup(t);
    wireTrainingHud(hud, 'treino');
    stage.appendChild(hud);
    renderTrainingFeedbackAndHud();

    if (t.waitingToStart) {
      const waitCard = document.createElement('div');
      waitCard.className = 'treino-prompt-card treino-wait-card';
      const clefLabel = t.clef === 'treble' ? 'Clave de Sol' : (t.clef === 'bass' ? 'Clave de Fá' : 'Pauta dupla (Sol e Fá)');
      const subObj = ARM_SUBMODES.find(s => s.id === t.armaduraSubMode);
      const waitTitle = t.mode === 'escrita'
        ? `Escrita na pauta · ${clefLabel}`
        : `Armaduras de clave · ${subObj ? subObj.label : 'Identificação'}`;
      const waitDesc = t.mode === 'escrita'
        ? 'A primeira nota será exibida somente quando você iniciar. Acione Iniciar treino ou pressione qualquer tecla do controlador MIDI.'
        : 'O primeiro exercício de armadura será exibido somente quando você iniciar. Acione Iniciar treino ou pressione qualquer tecla do controlador MIDI.';
      waitCard.innerHTML = `
        <p class="treino-wait-title">${waitTitle}</p>
        <p class="treino-wait-desc">${waitDesc}</p>
        <div class="treino-wait-actions">
          <button id="btnStartTraining" type="button" class="btn primario tk-start-btn" data-role="tk-start">
            <svg class="ic" aria-hidden="true" viewBox="0 0 24 24"><polygon points="6,4 20,12 6,20" fill="currentColor" stroke="none"/></svg>
            <span>Iniciar treino</span>
          </button>
        </div>
      `;
      waitCard.querySelector('#btnStartTraining').addEventListener('click', beginTrainingRun);
      stage.appendChild(waitCard);
      return;
    }

    const p = t.currentPrompt;
    if (!p) return;

    // 3. Prompt Card (App Stage)
    const card = document.createElement('div');
    card.className = 'treino-prompt-card' + (t.mode === 'teclado' ? ' treino-stage-card' : '');

    if (t.mode === 'escrita') {
      const clefLabel = p.clef === 'treble' ? 'Clave de Sol' : (p.clef === 'bass' ? 'Clave de Fá' : 'Ambas as Claves');
      const keyInfo = TONALITIES.find(k => k.id === p.keySigId);
      const hasActiveKeySig = t.keySigAffectsNotes && p.accCount > 0;
      const inactiveKeyNote = (!t.keySigAffectsNotes && t.keySigMode !== 'c-major' && keyInfo)
        ? `<p class="nota" style="text-align:center;margin:0;">Armadura (${keyInfo.name}) inativa para acidentes: pauta exibida sem acidentes fixos na clave.</p>`
        : '';

      card.innerHTML = `
        <p style="font-weight:700;text-align:center;margin:0;">Posicione na pauta (${clefLabel}${hasActiveKeySig && keyInfo ? ` · ${keyInfo.name}` : ''}) a nota escrita:</p>
        ${inactiveKeyNote}
        <div class="treino-target-note">${p.asciiName} <span class="treino-target-sub">${p.solfegeName}</span></div>
        <div class="treino-staff-box treino-staff-box-lg">
          <svg data-role="escrita-staff-svg" role="img" aria-label="Pauta interativa: toque ou arraste para posicionar a nota"></svg>
        </div>
        <div class="linha-botoes" style="justify-content:center;margin:.3rem 0;">
          <button class="btn pequeno fantasma" data-role="esc-down" type="button">▼ Descer</button>
          <button class="btn pequeno fantasma" data-role="esc-up" type="button">▲ Subir</button>
        </div>
        <div class="acc-selector-group" data-role="esc-acc-group" style="display:flex;flex-wrap:wrap;gap:.45rem;justify-content:center;"></div>
        <div class="linha-botoes" style="justify-content:center;margin:.4rem 0;">
          <button id="btnConfirmStaffNote" class="btn primario" type="button" ${t.isAdvancing ? 'disabled' : ''}>Confirmar Posição</button>
          <button class="btn fantasma" data-role="esc-next" type="button">Próxima Nota ➔</button>
        </div>
        <div class="treino-feedback" data-role="training-feedback" hidden></div>
      `;

      const accGroup = card.querySelector('[data-role="esc-acc-group"]');
      const accChoices = hasActiveKeySig
        ? [
            { id: 'key', label: 'Armadura (sem acidente local)' },
            { id: 'natural', label: '♮ Bequadro' },
            { id: '#', label: '♯ Sustenido' },
            { id: 'b', label: '♭ Bemol' }
          ]
        : [
            { id: 'natural', label: '♮ Natural' },
            { id: '#', label: '♯ Sustenido' },
            { id: 'b', label: '♭ Bemol' }
          ];

      const renderEscritaStaff = () => {
        const svg = card.querySelector('[data-role="escrita-staff-svg"]');
        let previewDrawAcc = null;
        if (t.placedAcc === '#') previewDrawAcc = '#';
        else if (t.placedAcc === 'b') previewDrawAcc = 'b';
        else if (t.placedAcc === 'natural' && hasActiveKeySig) previewDrawAcc = 'natural-explicit';

        const showTargetCompare = t.isAdvancing && t.lastFeedback && !t.lastFeedback.ok;
        const escBounds = getClefStepBounds(p.clef, 'medium');
        const built = buildCompactStaffMarkup({
          clef: p.clef,
          accType: p.accType,
          accCount: p.accCount,
          windowSteps: [escBounds.minStep - 3, escBounds.maxStep + 3],
          interactive: !t.isAdvancing,
          note: {
            step: t.placedStep,
            drawAccidental: previewDrawAcc,
            ghost: !t.isAdvancing,
            fill: t.isAdvancing ? (t.lastFeedback && t.lastFeedback.ok ? 'var(--ok)' : 'var(--no)') : 'var(--ac)',
            stroke: t.isAdvancing ? (t.lastFeedback && t.lastFeedback.ok ? 'var(--ok)' : 'var(--no)') : 'var(--tx)'
          },
          compareNote: showTargetCompare ? {
            step: p.step,
            drawAccidental: p.drawAccidental,
            fill: 'var(--ok)',
            stroke: 'var(--ok)',
            label: p.asciiName
          } : null
        });

        svg.setAttribute('viewBox', `0 0 ${built.width} ${built.height.toFixed(1)}`);
        svg.style.maxWidth = '100%';
        svg.innerHTML = built.html;
        svg._built = built;

        // Toque ou arraste na pauta para posicionar a nota (Descer/Subir continuam disponíveis)
        if (!svg._wired) {
          svg._wired = true;
          let dragging = false;
          const placeAt = (clientY) => {
            const b = svg._built;
            const rect = svg.getBoundingClientRect();
            if (!b || !rect.height || t.isAdvancing) return;
            const viewY = ((clientY - rect.top) / rect.height) * b.height;
            const rawStep = Math.round((b.middleCY - viewY) / (b.spacing / 2));
            const bounds = getClefStepBounds(p.clef, 'medium');
            const next = Math.max(bounds.minStep - 3, Math.min(bounds.maxStep + 3, rawStep));
            if (next !== t.placedStep) {
              t.placedStep = next;
              renderEscritaStaff();
            }
          };
          svg.addEventListener('pointerdown', (e) => {
            if (t.isAdvancing) return;
            dragging = true;
            try { svg.setPointerCapture(e.pointerId); } catch (err) {}
            placeAt(e.clientY);
          });
          svg.addEventListener('pointermove', (e) => { if (dragging) placeAt(e.clientY); });
          const stop = () => { dragging = false; };
          svg.addEventListener('pointerup', stop);
          svg.addEventListener('pointercancel', stop);
        }
      };

      accChoices.forEach(ch => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = `btn-acc-opt ${t.placedAcc === ch.id ? 'active' : ''}`;
        b.setAttribute('aria-pressed', t.placedAcc === ch.id ? 'true' : 'false');
        b.textContent = ch.label;
        b.disabled = t.isAdvancing;
        b.addEventListener('click', () => {
          t.placedAcc = ch.id;
          accGroup.querySelectorAll('.btn-acc-opt').forEach(x => {
            const act = x === b;
            x.classList.toggle('active', act);
            x.setAttribute('aria-pressed', act ? 'true' : 'false');
          });
          renderEscritaStaff();
        });
        accGroup.appendChild(b);
      });

      card.querySelector('[data-role="esc-up"]').addEventListener('click', () => {
        if (t.isAdvancing) return;
        t.placedStep = Math.min(getClefStepBounds(p.clef, 'medium').maxStep + 3, t.placedStep + 1);
        renderEscritaStaff();
      });
      card.querySelector('[data-role="esc-down"]').addEventListener('click', () => {
        if (t.isAdvancing) return;
        t.placedStep = Math.max(getClefStepBounds(p.clef, 'medium').minStep - 3, t.placedStep - 1);
        renderEscritaStaff();
      });
      card.querySelector('#btnConfirmStaffNote').addEventListener('click', evaluateEscritaAnswer);
      card.querySelector('[data-role="esc-next"]').addEventListener('click', loadNextTrainingPrompt);

      if (t.lastFeedback) {
        const fb = card.querySelector('[data-role="training-feedback"]');
        fb.hidden = false;
        fb.className = `treino-feedback ${t.lastFeedback.ok ? 'ok' : 'erro'}`;
        fb.textContent = t.lastFeedback.text;
      }

      renderEscritaStaff();
      stage.appendChild(card);

    } else if (t.mode === 'armaduras') {
      const k = p.tonality;
      const clefLabel = t.clef === 'treble' ? 'Clave de Sol' : (t.clef === 'bass' ? 'Clave de Fá' : 'Ambas as Claves');

      if (p.subMode === 'armadura_para_tonalidade') {
        const modeText = k.type === 'major' ? 'Tonalidade Maior' : 'Tonalidade menor';
        card.innerHTML = `
          <p style="font-weight:700;text-align:center;margin:0;">Qual é a <strong>${modeText}</strong> representada por esta armadura na ${clefLabel}?</p>
          <div class="treino-staff-box">
            <svg data-role="arm-staff-svg" role="img" aria-label="Armadura de clave para identificação"></svg>
          </div>
          <div class="armadura-choices" data-role="arm-choices"></div>
          <div class="treino-feedback" data-role="training-feedback" hidden></div>
        `;
        const svg = card.querySelector('[data-role="arm-staff-svg"]');
        const built = buildCompactStaffMarkup({ clef: t.clef, accType: k.accType, accCount: k.accCount, interactive: false });
        svg.setAttribute('viewBox', `0 0 ${built.width} ${built.height}`);
        capStaffScale(svg, built.width);
        svg.innerHTML = built.html;

        const choicesBox = card.querySelector('[data-role="arm-choices"]');
        p.choices.forEach(ch => {
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'armadura-choice-btn';
          btn.textContent = ch.label;
          btn.disabled = t.isAdvancing;
          if (t.isAdvancing && t.lastFeedback) {
            if (ch.id === k.id) btn.classList.add('certa');
            else if (ch.id === t.lastFeedback.chosenId) btn.classList.add('errada');
          }
          btn.addEventListener('click', () => evaluateArmaduraChoice(ch.id));
          choicesBox.appendChild(btn);
        });
      } else if (p.subMode === 'tonalidade_para_armadura') {
        card.innerHTML = `
          <p style="font-weight:700;text-align:center;margin:0;">Monte a armadura de clave para a tonalidade:</p>
          <div class="treino-target-note treino-target-key">${tonalityDisplayName(k, t.labelFormat)}</div>
          <div class="treino-staff-box">
            <svg data-role="builder-staff-svg" role="img" aria-label="Pré-visualização da armadura montada"></svg>
          </div>
          <div class="armadura-builder" data-role="builder-types"></div>
          <div class="armadura-builder" data-role="builder-counts"></div>
          <div class="linha-botoes" style="justify-content:center;margin:.4rem 0;">
            <button id="btnConfirmArmadura" class="btn primario" type="button" ${t.isAdvancing ? 'disabled' : ''}>Confirmar Armadura</button>
          </div>
          <div class="treino-feedback" data-role="training-feedback" hidden></div>
        `;

        const renderBuilderPreview = () => {
          const svg = card.querySelector('[data-role="builder-staff-svg"]');
          const built = buildCompactStaffMarkup({ clef: t.clef, accType: t.builderType, accCount: t.builderCount, interactive: false });
          svg.setAttribute('viewBox', `0 0 ${built.width} ${built.height}`);
          capStaffScale(svg, built.width);
          svg.innerHTML = built.html;
        };

        const typesBox = card.querySelector('[data-role="builder-types"]');
        const countsBox = card.querySelector('[data-role="builder-counts"]');

        const syncBuilderBtns = () => {
          typesBox.querySelectorAll('button').forEach(b => b.classList.toggle('active', b.dataset.btype === t.builderType));
          countsBox.querySelectorAll('button').forEach(b => {
            const c = parseInt(b.dataset.bcount, 10);
            b.classList.toggle('active', c === t.builderCount);
            b.disabled = t.isAdvancing || (t.builderType === 'none' && c !== 0);
          });
          renderBuilderPreview();
        };

        [
          { id: 'none', label: 'Nenhum (0)' },
          { id: '#', label: 'Sustenidos (♯)' },
          { id: 'b', label: 'Bemóis (♭)' }
        ].forEach(tp => {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'btn-acc-opt';
          b.dataset.btype = tp.id;
          b.textContent = tp.label;
          b.disabled = t.isAdvancing;
          b.addEventListener('click', () => {
            t.builderType = tp.id;
            if (tp.id === 'none') t.builderCount = 0;
            else if (t.builderCount === 0) t.builderCount = 1;
            syncBuilderBtns();
          });
          typesBox.appendChild(b);
        });

        [0, 1, 2, 3, 4, 5, 6].forEach(cnt => {
          const b = document.createElement('button');
          b.type = 'button';
          b.className = 'btn-acc-opt';
          b.dataset.bcount = String(cnt);
          b.textContent = String(cnt);
          b.addEventListener('click', () => {
            if (t.builderType === 'none' && cnt > 0) return;
            t.builderCount = cnt;
            if (cnt === 0) t.builderType = 'none';
            syncBuilderBtns();
          });
          countsBox.appendChild(b);
        });

        card.querySelector('#btnConfirmArmadura').addEventListener('click', evaluateArmaduraBuilder);
        syncBuilderBtns();
      } else {
        // contagem
        const targetCode = k.accCount === 0 ? '0' : `${k.accCount}${k.accType}`;
        card.innerHTML = `
          <p style="font-weight:700;text-align:center;margin:0;">Quantos sustenidos ou bemóis possui a tonalidade:</p>
          <div class="treino-target-note treino-target-key">${tonalityDisplayName(k, t.labelFormat)}</div>
          <div class="armadura-choices" data-role="arm-choices"></div>
          <div class="treino-feedback" data-role="training-feedback" hidden></div>
        `;
        const choicesBox = card.querySelector('[data-role="arm-choices"]');
        p.choices.forEach(ch => {
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'armadura-choice-btn';
          btn.textContent = ch.label;
          btn.disabled = t.isAdvancing;
          if (t.isAdvancing && t.lastFeedback) {
            if (ch.id === targetCode) btn.classList.add('certa');
            else if (ch.id === t.lastFeedback.chosenId) btn.classList.add('errada');
          }
          btn.addEventListener('click', () => evaluateArmaduraChoice(ch.id));
          choicesBox.appendChild(btn);
        });
      }

      if (t.lastFeedback) {
        const fb = card.querySelector('[data-role="training-feedback"]');
        if (fb) {
          fb.hidden = false;
          fb.className = `treino-feedback ${t.lastFeedback.ok ? 'ok' : 'erro'}`;
          fb.textContent = t.lastFeedback.text;
        }
      }
      stage.appendChild(card);
    }
  }

  /** Modo foco: esconde topo e menus e, quando possível, entra em tela cheia. */
  function setFocusMode(on) {
    document.body.classList.toggle('modo-foco', !!on);
    document.querySelectorAll('#btnFocusMode').forEach(b => {
      b.classList.toggle('ativo-foco', !!on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    try {
      if (on && document.documentElement.requestFullscreen && !document.fullscreenElement) {
        document.documentElement.requestFullscreen().catch(() => {});
      } else if (!on && document.fullscreenElement && document.exitFullscreen) {
        document.exitFullscreen().catch(() => {});
      }
    } catch (e) {}
    if (!modState._focusWired) {
      modState._focusWired = true;
      document.addEventListener('fullscreenchange', () => {
        if (!document.fullscreenElement && document.body.classList.contains('modo-foco')) setFocusMode(false);
      });
      window.addEventListener('hashchange', () => { if (document.body.classList.contains('modo-foco')) setFocusMode(false); });
    }
  }

  function renderTraining(container, options = {}) {
    if (!container) return;
    stopPromptTimer();
    if (modState.training.advanceTimer) {
      clearTimeout(modState.training.advanceTimer);
      modState.training.advanceTimer = null;
    }

    modState.activeViewType = 'training';
    modState.activeTrainingRoot = container;

    applyStoredPrefs();
    const t = modState.training;
    t.manualDrillClef = false;
    t.showKeyLabels = getCfgFlag('showKeyLabels', false);
    t.showMiddleCMarker = getCfgFlag('showMiddleCMarker', false);
    if (options.initialMode) t.mode = options.initialMode;
    if (options.initialClef) t.clef = options.initialClef;
    if (typeof options.focusErrors === 'boolean') t.focusErrors = options.focusErrors;

    const wrap = document.createElement('div');
    wrap.className = 'treino-wrap treino-app-stage';

    const cfgCard = document.createElement('div');
    cfgCard.className = 'treino-top-bar';

    const topRow = document.createElement('div');
    topRow.className = 'treino-top-row';

    // Mode tabs (segmented app control)
    const modeTabs = document.createElement('div');
    modeTabs.className = 'treino-mode-tabs';
    [
      { id: 'teclado', label: 'Teclado' },
      { id: 'escrita', label: 'Escrita' },
      { id: 'armaduras', label: 'Armaduras' }
    ].forEach(m => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = `quiz-mode-btn ${t.mode === m.id ? 'active' : ''}`;
      b.dataset.tmode = m.id;
      b.textContent = m.label;
      b.addEventListener('click', () => {
        t.mode = m.id;
        syncConfigVisibility();
        startTrainingSession({ focusErrors: t.focusErrors });
      });
      modeTabs.appendChild(b);
    });
    topRow.appendChild(modeTabs);

    const rightTools = document.createElement('div');
    rightTools.className = 'treino-top-actions';

    const restartBtn = document.createElement('button');
    restartBtn.type = 'button';
    restartBtn.className = 'btn-mini btn-mini-icon';
    restartBtn.id = 'btnRestartSession';
    restartBtn.title = 'Reiniciar sessão';
    restartBtn.setAttribute('aria-label', 'Reiniciar sessão');
    restartBtn.innerHTML = '<svg class="ic" aria-hidden="true"><use href="#i-reiniciar"/></svg>';
    restartBtn.addEventListener('click', () => startTrainingSession({ focusErrors: false }));
    rightTools.appendChild(restartBtn);

    const focusBtn = document.createElement('button');
    focusBtn.type = 'button';
    focusBtn.className = 'btn-mini btn-mini-icon' + (document.body.classList.contains('modo-foco') ? ' ativo-foco' : '');
    focusBtn.id = 'btnFocusMode';
    focusBtn.title = 'Modo foco (tela cheia)';
    focusBtn.setAttribute('aria-label', 'Modo foco em tela cheia');
    focusBtn.setAttribute('aria-pressed', document.body.classList.contains('modo-foco') ? 'true' : 'false');
    focusBtn.innerHTML = '<svg class="ic" aria-hidden="true"><use href="#i-foco"/></svg>';
    focusBtn.addEventListener('click', () => setFocusMode(!document.body.classList.contains('modo-foco')));
    rightTools.appendChild(focusBtn);

    topRow.appendChild(rightTools);
    cfgCard.appendChild(topRow);
    wrap.appendChild(cfgCard);

    const stage = document.createElement('div');
    stage.dataset.role = 'training-stage';
    stage.className = 'treino-stage-body';
    wrap.appendChild(stage);

    container.innerHTML = '';
    container.appendChild(wrap);

    function syncConfigVisibility() {
      modeTabs.querySelectorAll('.quiz-mode-btn').forEach(b => {
        const on = b.dataset.tmode === t.mode;
        b.classList.toggle('active', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }

    syncConfigVisibility();
    startTrainingSession({ focusErrors: t.focusErrors, drillItem: options.drillItem || null });
  }

  /* ==========================================================================
     12. UNIFIED PUBLIC CONTRACT (window.PianoModules)
     ========================================================================== */
  function getState() {
    const t = modState.training;
    return {
      activeViewType: modState.activeViewType,
      activeToolId: modState.activeToolId,
      tool: {
        writtenNote: { ...modState.tool.writtenNote },
        octaveShift: modState.tool.octaveShift,
        semitoneShift: modState.tool.semitoneShift,
        currentKeyId: modState.tool.currentKey ? modState.tool.currentKey.id : null,
        pianoRange: modState.tool.pianoRange,
        showKeyLabels: modState.tool.showKeyLabels,
        showMiddleCMarker: modState.tool.showMiddleCMarker
      },
      training: {
        mode: t.mode,
        clef: t.clef,
        keySigMode: t.keySigMode,
        keySigAffectsNotes: t.keySigAffectsNotes,
        includeAccidentals: t.includeAccidentals,
        includeLedgerLines: t.includeLedgerLines,
        ledgerWeight: t.ledgerWeight,
        accidentalRate: t.accidentalRate,
        avoidWhiteEnharmonics: t.avoidWhiteEnharmonics,
        motionMode: t.motionMode,
        drillItem: t.drillItem,
        armaduraSubMode: t.armaduraSubMode,
        armaduraFilter: t.armaduraFilter,
        sessionLength: t.sessionLength,
        flowMode: t.flowMode,
        timedTraining: t.timedTraining,
        timedSeconds: t.timedSeconds,
        focusErrors: t.focusErrors,
        respondidas: t.respondidas,
        acertos: t.acertos,
        errosCount: t.errosCount,
        promptStartedAt: t.promptStartedAt || 0,
        ended: t.ended,
        isAdvancing: t.isAdvancing,
        waitingToStart: !!t.waitingToStart,
        showKeyLabels: t.showKeyLabels,
        showMiddleCMarker: t.showMiddleCMarker,
        placedStep: t.placedStep,
        placedAcc: t.placedAcc,
        builderType: t.builderType,
        builderCount: t.builderCount,
        currentPrompt: t.currentPrompt ? {
          kind: t.currentPrompt.kind,
          itemKey: t.currentPrompt.itemKey,
          midi: t.currentPrompt.midi,
          step: t.currentPrompt.step,
          clef: t.currentPrompt.clef,
          asciiName: t.currentPrompt.asciiName,
          subMode: t.currentPrompt.subMode,
          tonalityId: t.currentPrompt.tonality ? t.currentPrompt.tonality.id : null
        } : null
      },
      midi: getMidiStatus()
    };
  }

  function cleanup() {
    audio.cancelSequences();
    stopPromptTimer();
    if (modState.training.advanceTimer) {
      clearTimeout(modState.training.advanceTimer);
      modState.training.advanceTimer = null;
    }
    if (modState.tool.compasso.timer) {
      clearInterval(modState.tool.compasso.timer);
      modState.tool.compasso.timer = null;
      modState.tool.compasso.isPlaying = false;
    }
  }

  window.PianoModules = {
    renderTool,
    renderTraining,
    renderFlashcardStaffSvg,
    renderStaffFigure,
    renderNoteRow,
    openSettingsDialog,
    applyStoredPrefs,
    initMidi,
    handleMidiMessage,
    getMidiStatus,
    getState,
    cleanup
  };
})();
