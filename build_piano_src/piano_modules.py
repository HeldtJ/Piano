"""Interactive Piano Modules, Theme-Adaptive SVG Renderers, Practical Training Engine & Web MIDI
Exports `JS_PIANO_MODULES` which registers `window.PianoModules`:
  { renderTool, renderTraining, renderFlashcardStaffSvg, initMidi, handleMidiMessage, getMidiStatus, getState }
"""

JS_PIANO_MODULES = r'''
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
    }

    init() {
      if (this.ctx) return;
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        this.ctx = new AudioCtx();
        this.masterGain = this.ctx.createGain();
        this.masterGain.gain.setValueAtTime(this.volume, this.ctx.currentTime);
        this.masterGain.connect(this.ctx.destination);
      } catch (e) {
        this.ctx = null;
      }
    }

    resume() {
      this.init();
      if (this.ctx && this.ctx.state === 'suspended') {
        try { this.ctx.resume(); } catch (e) {}
      }
    }

    setVolume(val) {
      this.volume = Math.max(0, Math.min(1, Number(val) || 0));
      if (this.masterGain && this.ctx) {
        this.masterGain.gain.setValueAtTime(this.volume, this.ctx.currentTime);
      }
    }

    playNote(freq, duration = 1.4) {
      if (!this.enabled || !freq) return;
      this.resume();
      if (!this.ctx || !this.masterGain) return;

      const now = this.ctx.currentTime;
      const voiceGain = this.ctx.createGain();
      voiceGain.gain.setValueAtTime(0.0001, now);
      voiceGain.gain.linearRampToValueAtTime(0.65, now + 0.004);
      voiceGain.gain.exponentialRampToValueAtTime(0.0001, now + duration);

      const filter = this.ctx.createBiquadFilter();
      filter.type = 'lowpass';
      filter.frequency.setValueAtTime(Math.min(12000, freq * 8), now);
      filter.frequency.exponentialRampToValueAtTime(Math.min(2800, freq * 2.4), now + duration);

      const harmonics = [
        { mult: 1, gain: 0.65 },
        { mult: 2, gain: 0.24 },
        { mult: 3, gain: 0.11 },
        { mult: 4, gain: 0.05 }
      ];

      harmonics.forEach(hm => {
        const osc = this.ctx.createOscillator();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(freq * hm.mult, now);
        const hGain = this.ctx.createGain();
        hGain.gain.setValueAtTime(hm.gain, now);
        osc.connect(hGain);
        hGain.connect(filter);
        osc.start(now);
        osc.stop(now + duration + 0.02);
      });

      filter.connect(voiceGain);
      voiceGain.connect(this.masterGain);

      setTimeout(() => {
        try {
          voiceGain.disconnect();
          filter.disconnect();
        } catch (e) {}
      }, duration * 1000 + 120);
    }

    playChord(notes, duration = 2.0) {
      if (!this.enabled || !notes || !notes.length) return;
      this.resume();
      notes.forEach((note, idx) => {
        setTimeout(() => this.playNote(note.freq, duration), idx * 4);
      });
    }

    playArpeggio(notes, upDown = false, stepDelay = 210, duration = 0.95, scopeEl = null) {
      if (!this.enabled || !notes || !notes.length) return;
      this.resume();
      let sequence = [...notes];
      if (upDown && notes.length > 2) {
        const middleDesc = [...notes.slice(1, -1)].reverse();
        sequence = [...notes, ...middleDesc];
      }
      sequence.forEach((note, idx) => {
        setTimeout(() => {
          this.playNote(note.freq, duration);
          const root = scopeEl || document;
          const keyEl = root.querySelector(`.piano-key[data-midi="${note.midi}"]`);
          if (keyEl) {
            keyEl.classList.add('active-press');
            setTimeout(() => keyEl.classList.remove('active-press'), stepDelay * 0.85);
          }
        }, idx * stepDelay);
      });
    }
  }

  const audio = new PianoAudioEngine();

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
      showKeyLabels: true,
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
      clef: 'treble',  // 'treble' | 'bass' | 'grand'
      keySigMode: 'c-major', // 'c-major' | 'random' | <tonalityId>
      keySigAffectsNotes: false,
      includeAccidentals: true,
      armaduraSubMode: 'armadura_para_tonalidade', // 'armadura_para_tonalidade' | 'tonalidade_para_armadura' | 'contagem'
      armaduraFilter: 'all', // 'all' | 'major' | 'minor'
      sessionLength: 10, // 5 | 10 | 20 | 50 | 100 | 'unlimited'
      focusErrors: false,
      pianoRange: 'medium', // 'mobile' | 'medium' | 'full'
      labelFormat: 'anglo', // 'anglo' | 'solfege' | 'complete'
      showKeyLabels: true,

      // Active session state
      respondidas: 0,
      acertos: 0,
      errosCount: 0,
      streak: 0,
      ended: false,
      isAdvancing: false,
      advanceTimer: null,
      missedItems: [],
      errorDrillQueue: [],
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
      status: 'disconnected', // 'disconnected' | 'connected' | 'unavailable'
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
     4. THEME-ADAPTIVE SVG STAFF, CLEFS, KEY SIGNATURES & LEDGER LINES
     ========================================================================== */
  const STAFF_Y_METRICS = {
    treble: { width: 400, height: 185, middleCY: 136, spacing: 16, xStart: 28, xEnd: 378 },
    bass:   { width: 400, height: 190, middleCY: 54,  spacing: 16, xStart: 28, xEnd: 378 },
    grand:  { width: 400, height: 224, middleCY: 112, spacing: 13, xStart: 36, xEnd: 378 }
  };

  // Standard key signature diatonic steps (Middle C = step 0)
  const KEYSIG_SHARP_STEPS_TREBLE = [10, 7, 11, 8, 5, 9, 6]; // F5 C5 G5 D5 A4 E5 B4
  const KEYSIG_SHARP_STEPS_BASS   = [-4, -7, -3, -6, -9, -5, -8]; // F3 C3 G3 D3 A2 E3 B2
  const KEYSIG_FLAT_STEPS_TREBLE  = [6, 9, 5, 8, 4, 7, 3]; // B4 E5 A4 D5 G4 C5 F4
  const KEYSIG_FLAT_STEPS_BASS    = [-8, -5, -9, -6, -10, -7, -11]; // B2 E3 A2 D3 G2 C3 F2

  function stepToY(step, middleCY, spacing) {
    return middleCY - step * (spacing / 2);
  }

  function renderLedgerLinesMarkup(step, clef, x, middleCY, spacing, strokeColor) {
    const color = strokeColor || 'var(--tx)';
    let html = '';
    const halfW = 16;

    if (clef === 'treble') {
      if (step <= 0) {
        for (let s = 0; s >= step; s -= 2) {
          const ly = stepToY(s, middleCY, spacing);
          const sw = s === 0 ? 2.2 : 1.8;
          const sc = s === 0 ? 'var(--warn)' : color;
          html += `<line x1="${x - halfW}" y1="${ly}" x2="${x + halfW}" y2="${ly}" stroke="${sc}" stroke-width="${sw}"/>`;
        }
      }
      if (step >= 12) {
        for (let s = 12; s <= step; s += 2) {
          const ly = stepToY(s, middleCY, spacing);
          html += `<line x1="${x - halfW}" y1="${ly}" x2="${x + halfW}" y2="${ly}" stroke="${color}" stroke-width="1.8"/>`;
        }
      }
    } else if (clef === 'bass') {
      if (step >= 0) {
        for (let s = 0; s <= step; s += 2) {
          const ly = stepToY(s, middleCY, spacing);
          const sw = s === 0 ? 2.2 : 1.8;
          const sc = s === 0 ? 'var(--warn)' : color;
          html += `<line x1="${x - halfW}" y1="${ly}" x2="${x + halfW}" y2="${ly}" stroke="${sc}" stroke-width="${sw}"/>`;
        }
      }
      if (step <= -12) {
        for (let s = -12; s >= step; s -= 2) {
          const ly = stepToY(s, middleCY, spacing);
          html += `<line x1="${x - halfW}" y1="${ly}" x2="${x + halfW}" y2="${ly}" stroke="${color}" stroke-width="1.8"/>`;
        }
      }
    } else {
      // grand staff
      if (step === 0) {
        html += `<line x1="${x - halfW}" y1="${middleCY}" x2="${x + halfW}" y2="${middleCY}" stroke="var(--warn)" stroke-width="2.4"/>`;
      }
      if (step >= 12) {
        for (let s = 12; s <= step; s += 2) {
          const ly = stepToY(s, middleCY, spacing);
          html += `<line x1="${x - halfW}" y1="${ly}" x2="${x + halfW}" y2="${ly}" stroke="${color}" stroke-width="1.8"/>`;
        }
      }
      if (step <= -12) {
        for (let s = -12; s >= step; s -= 2) {
          const ly = stepToY(s, middleCY, spacing);
          html += `<line x1="${x - halfW}" y1="${ly}" x2="${x + halfW}" y2="${ly}" stroke="${color}" stroke-width="1.8"/>`;
        }
      }
    }
    return html;
  }

  function renderKeySigAccidentalsMarkup(clef, accType, accCount, startX, middleCY, spacing) {
    if (!accCount || accType === 'none') return '';
    const glyph = accType === '#' ? '♯' : '♭';
    const color = accType === '#' ? 'var(--ac)' : 'var(--h-teal, var(--ac))';
    const fontSize = Math.round(spacing * 1.35);
    const yOffset = accType === '#' ? spacing * 0.35 : spacing * 0.25;
    let html = '';

    for (let i = 0; i < accCount && i < 7; i++) {
      const x = startX + i * Math.max(11, Math.round(spacing * 0.85));
      if (clef === 'treble' || clef === 'grand') {
        const tStep = accType === '#' ? KEYSIG_SHARP_STEPS_TREBLE[i] : KEYSIG_FLAT_STEPS_TREBLE[i];
        const ty = stepToY(tStep, middleCY, spacing) + yOffset;
        html += `<text x="${x}" y="${ty}" font-family="serif" font-size="${fontSize}" font-weight="bold" fill="${color}" text-anchor="middle">${glyph}</text>`;
      }
      if (clef === 'bass' || clef === 'grand') {
        const bStep = accType === '#' ? KEYSIG_SHARP_STEPS_BASS[i] : KEYSIG_FLAT_STEPS_BASS[i];
        const by = stepToY(bStep, middleCY, spacing) + yOffset;
        html += `<text x="${x}" y="${by}" font-family="serif" font-size="${fontSize}" font-weight="bold" fill="${color}" text-anchor="middle">${glyph}</text>`;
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

  function buildCompactStaffMarkup(options) {
    const clef = options.clef || 'treble';
    const metrics = STAFF_Y_METRICS[clef] || STAFF_Y_METRICS.treble;
    const { width, height, middleCY, spacing, xStart, xEnd } = metrics;

    const accType = options.accType || 'none';
    const accCount = options.accCount || 0;
    const note = options.note || null;
    const compareNote = options.compareNote || null;
    const interactive = !!options.interactive;

    let html = '';

    const trebleTopY = stepToY(10, middleCY, spacing);
    const trebleBotY = stepToY(2, middleCY, spacing);
    const bassTopY = stepToY(-2, middleCY, spacing);
    const bassBotY = stepToY(-10, middleCY, spacing);

    if (clef === 'grand') {
      const midBrace = (trebleTopY + bassBotY) / 2;
      html += `<path d="M ${xStart - 8} ${trebleTopY} C ${xStart - 20} ${midBrace - 14}, ${xStart - 18} ${midBrace - 4}, ${xStart - 26} ${middleCY} C ${xStart - 18} ${midBrace + 4}, ${xStart - 20} ${midBrace + 14}, ${xStart - 8} ${bassBotY}" fill="none" stroke="var(--mu)" stroke-width="2.2" stroke-linecap="round"/>`;
      html += `<line x1="${xStart}" y1="${trebleTopY}" x2="${xStart}" y2="${bassBotY}" stroke="var(--mu)" stroke-width="2"/>`;
    } else if (clef === 'treble') {
      html += `<line x1="${xStart}" y1="${trebleTopY}" x2="${xStart}" y2="${trebleBotY}" stroke="var(--mu)" stroke-width="2"/>`;
    } else {
      html += `<line x1="${xStart}" y1="${bassTopY}" x2="${xStart}" y2="${bassBotY}" stroke="var(--mu)" stroke-width="2"/>`;
    }

    if (clef === 'treble' || clef === 'grand') {
      for (let i = 0; i < 5; i++) {
        const y = trebleTopY + i * spacing;
        html += `<line x1="${xStart}" y1="${y}" x2="${xEnd}" y2="${y}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1.3"/>`;
      }
      html += `<text x="${xStart + 20}" y="${trebleTopY + spacing * 3.15}" font-family="serif" font-size="${Math.round(spacing * 3.6)}" fill="var(--ac)" text-anchor="middle" style="user-select:none;">𝄞</text>`;
    }

    if (clef === 'bass' || clef === 'grand') {
      for (let i = 0; i < 5; i++) {
        const y = bassTopY + i * spacing;
        html += `<line x1="${xStart}" y1="${y}" x2="${xEnd}" y2="${y}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1.3"/>`;
      }
      html += `<text x="${xStart + 20}" y="${bassTopY + spacing * 2.55}" font-family="serif" font-size="${Math.round(spacing * 3.05)}" fill="var(--warn)" text-anchor="middle" style="user-select:none;">𝄢</text>`;
    }

    if (clef === 'grand') {
      html += `<line x1="${xStart + 36}" y1="${middleCY}" x2="${xEnd}" y2="${middleCY}" stroke="var(--bd)" stroke-dasharray="3,4" stroke-width="1"/>`;
    }

    // Key signature accidentals
    if (accCount > 0 && accType !== 'none') {
      html += renderKeySigAccidentalsMarkup(clef, accType, accCount, xStart + 48, middleCY, spacing);
    }

    const noteX = accCount > 0 ? Math.max(235, xStart + 72 + accCount * 15) : 225;

    const drawSingleNote = (n, xPos, opts = {}) => {
      if (!n || typeof n.step !== 'number') return '';
      const ny = stepToY(n.step, middleCY, spacing);
      const fill = opts.fill || (n.step === 0 ? 'var(--warn)' : 'var(--ac)');
      const stroke = opts.stroke || 'var(--tx)';
      const opacity = opts.ghost ? '0.68' : '1';
      const dash = opts.ghost ? 'stroke-dasharray="3,2"' : '';
      let nh = '';

      nh += renderLedgerLinesMarkup(n.step, clef, xPos, middleCY, spacing, stroke);

      const glyph = getAccidentalGlyph(n.drawAccidental);
      if (glyph) {
        nh += `<text x="${xPos - 21}" y="${ny + 6}" font-family="serif" font-size="${Math.round(spacing * 1.7)}" font-weight="bold" fill="${stroke}" text-anchor="middle" opacity="${opacity}">${glyph}</text>`;
      }

      const rx = clef === 'grand' ? 7.5 : 8.5;
      const ry = clef === 'grand' ? 5.5 : 6.2;
      nh += `
        <g transform="translate(${xPos}, ${ny}) rotate(-14)" opacity="${opacity}">
          <ellipse cx="0" cy="0" rx="${rx}" ry="${ry}" fill="${fill}" stroke="${stroke}" stroke-width="1.5" ${dash}/>
        </g>
      `;

      const stemDown = clef === 'treble'
        ? n.step >= 6
        : (clef === 'bass' ? n.step >= -6 : (n.step >= 6 || (n.step < 0 && n.step >= -6)));
      const stemLen = clef === 'grand' ? 32 : 38;
      if (stemDown) {
        nh += `<line x1="${xPos - rx + 1}" y1="${ny}" x2="${xPos - rx + 1}" y2="${ny + stemLen}" stroke="${stroke}" stroke-width="1.8" opacity="${opacity}"/>`;
      } else {
        nh += `<line x1="${xPos + rx - 1}" y1="${ny}" x2="${xPos + rx - 1}" y2="${ny - stemLen}" stroke="${stroke}" stroke-width="1.8" opacity="${opacity}"/>`;
      }

      if (opts.label) {
        nh += `<text x="${xPos + 16}" y="${ny + 4}" font-size="11" font-weight="700" fill="${stroke}">${opts.label}</text>`;
      }
      return nh;
    };

    if (note) {
      html += drawSingleNote(note, compareNote ? noteX - 24 : noteX, {
        fill: note.fill,
        stroke: note.stroke,
        ghost: note.ghost,
        label: note.label
      });
    }
    if (compareNote) {
      html += drawSingleNote(compareNote, noteX + 34, {
        fill: compareNote.fill || 'var(--ok)',
        stroke: compareNote.stroke || 'var(--ok)',
        label: compareNote.label
      });
    }

    if (interactive) {
      html = `<g pointer-events="none">${html}</g><rect x="0" y="0" width="${width}" height="${height}" fill="transparent" class="compact-staff-catcher" style="cursor:crosshair;"/>`;
    }

    return { width, height, middleCY, spacing, html };
  }

  /* ==========================================================================
     5. FLASHCARD STAFF SVG CONTRACT (renderFlashcardStaffSvg)
     ========================================================================== */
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
    svg.setAttribute('class', 'fc-staff-svg');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Partitura exibindo nota musical na clave para identificação');
    svg.innerHTML = built.html;
    return svg;
  }

  /* ==========================================================================
     6. FULL GRAND STAFF SVG RENDERER (USED IN PARTITURA & TRANSPOSICAO)
     ========================================================================== */
  const GRAND_STAFF_CFG = {
    width: 880,
    height: 230,
    xStart: 60,
    xEnd: 840,
    trebleTopY: 34,
    trebleSpacing: 14,
    middleCY: 104,
    bassTopY: 118,
    bassSpacing: 14
  };

  function calcGrandY(step) {
    return GRAND_STAFF_CFG.middleCY - (step * (GRAND_STAFF_CFG.trebleSpacing / 2));
  }

  function renderGrandStaffSvg(svgElement, noteData, options = {}) {
    if (!svgElement) return;
    const { showTransBracket = true, interactive = true, octaveShift = 0, showClefConnection = false, onStepPicked = null } = options;
    const noteX = 450;
    const noteY = calcGrandY(noteData.step);

    let svgHtml = `
      <path d="M ${GRAND_STAFF_CFG.xStart - 12} ${GRAND_STAFF_CFG.trebleTopY} C ${GRAND_STAFF_CFG.xStart - 25} ${(GRAND_STAFF_CFG.trebleTopY + GRAND_STAFF_CFG.bassTopY + 56) / 2}, ${GRAND_STAFF_CFG.xStart - 25} ${(GRAND_STAFF_CFG.trebleTopY + GRAND_STAFF_CFG.bassTopY + 56) / 2}, ${GRAND_STAFF_CFG.xStart - 32} ${GRAND_STAFF_CFG.middleCY} C ${GRAND_STAFF_CFG.xStart - 25} ${(GRAND_STAFF_CFG.trebleTopY + GRAND_STAFF_CFG.bassTopY + 56) / 2}, ${GRAND_STAFF_CFG.xStart - 25} ${(GRAND_STAFF_CFG.trebleTopY + GRAND_STAFF_CFG.bassTopY + 56) / 2}, ${GRAND_STAFF_CFG.xStart - 12} ${GRAND_STAFF_CFG.bassTopY + 56}" fill="none" stroke="var(--mu)" stroke-width="2.5" stroke-linecap="round"/>
      <line x1="${GRAND_STAFF_CFG.xStart}" y1="${GRAND_STAFF_CFG.trebleTopY}" x2="${GRAND_STAFF_CFG.xStart}" y2="${GRAND_STAFF_CFG.bassTopY + 56}" stroke="var(--mu)" stroke-width="2"/>
      <g class="treble-staff">
    `;

    for (let i = 0; i < 5; i++) {
      const y = GRAND_STAFF_CFG.trebleTopY + i * GRAND_STAFF_CFG.trebleSpacing;
      svgHtml += `<line x1="${GRAND_STAFF_CFG.xStart}" y1="${y}" x2="${GRAND_STAFF_CFG.xEnd}" y2="${y}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1.3"/>`;
    }

    svgHtml += `
        <text x="${GRAND_STAFF_CFG.xStart + 18}" y="${GRAND_STAFF_CFG.trebleTopY + 44}" font-family="serif" font-size="52" fill="var(--ac)" text-anchor="middle" style="user-select:none;">𝄞</text>
        <text x="${GRAND_STAFF_CFG.xStart + 44}" y="${GRAND_STAFF_CFG.trebleTopY + 14}" font-size="10" fill="var(--mu)" font-family="sans-serif">Clave de Sol (Mão Direita)</text>
      </g>
      <g class="bass-staff">
    `;

    for (let i = 0; i < 5; i++) {
      const y = GRAND_STAFF_CFG.bassTopY + i * GRAND_STAFF_CFG.bassSpacing;
      svgHtml += `<line x1="${GRAND_STAFF_CFG.xStart}" y1="${y}" x2="${GRAND_STAFF_CFG.xEnd}" y2="${y}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1.3"/>`;
    }

    svgHtml += `
        <text x="${GRAND_STAFF_CFG.xStart + 18}" y="${GRAND_STAFF_CFG.bassTopY + 36}" font-family="serif" font-size="44" fill="var(--warn)" text-anchor="middle" style="user-select:none;">𝄢</text>
        <text x="${GRAND_STAFF_CFG.xStart + 44}" y="${GRAND_STAFF_CFG.bassTopY + 14}" font-size="10" fill="var(--mu)" font-family="sans-serif">Clave de Fá (Mão Esquerda)</text>
      </g>
      <line x1="${GRAND_STAFF_CFG.xStart + 120}" y1="${GRAND_STAFF_CFG.middleCY}" x2="${GRAND_STAFF_CFG.xEnd - 95}" y2="${GRAND_STAFF_CFG.middleCY}" stroke="${showClefConnection ? 'var(--warn)' : 'var(--bd)'}" stroke-dasharray="3,4" stroke-width="${showClefConnection ? '1.8' : '1'}"/>
      <text x="${GRAND_STAFF_CFG.xEnd - 88}" y="${GRAND_STAFF_CFG.middleCY + 4}" font-size="10.5" fill="var(--warn)" font-weight="700">Dó Central (C4)</text>
    `;

    svgHtml += `<g class="ledger-lines">`;
    svgHtml += renderLedgerLinesMarkup(noteData.step, 'grand', noteX, GRAND_STAFF_CFG.middleCY, GRAND_STAFF_CFG.trebleSpacing, 'var(--tx)');
    svgHtml += `</g>`;

    if (noteData.accidental === '#') {
      svgHtml += `<text x="${noteX - 22}" y="${noteY + 7}" font-family="serif" font-size="28" fill="var(--tx)" font-weight="bold">♯</text>`;
    } else if (noteData.accidental === 'b') {
      svgHtml += `<text x="${noteX - 22}" y="${noteY + 5}" font-family="serif" font-size="28" fill="var(--tx)" font-weight="bold">♭</text>`;
    }

    const noteColor = noteData.step === 0 ? 'var(--warn)' : 'var(--ac)';
    svgHtml += `
      <g transform="translate(${noteX}, ${noteY}) rotate(-14)">
        <ellipse cx="0" cy="0" rx="8.5" ry="6.2" fill="${noteColor}" stroke="var(--tx)" stroke-width="1.3"/>
      </g>
    `;

    const stemDown = noteData.step >= 6 || (noteData.step < 0 && noteData.step >= -6);
    const stemLength = 40;
    if (stemDown) {
      svgHtml += `<line x1="${noteX - 7.5}" y1="${noteY}" x2="${noteX - 7.5}" y2="${noteY + stemLength}" stroke="var(--tx)" stroke-width="1.8"/>`;
    } else {
      svgHtml += `<line x1="${noteX + 7.5}" y1="${noteY}" x2="${noteX + 7.5}" y2="${noteY - stemLength}" stroke="var(--tx)" stroke-width="1.8"/>`;
    }

    const accGlyph = noteData.accidental === '#' ? '♯' : (noteData.accidental === 'b' ? '♭' : '');
    svgHtml += `
      <text x="${noteX + 24}" y="${noteY + 4}" font-size="13" font-weight="800" fill="var(--tx)" font-family="sans-serif">
        ${noteData.letter}${accGlyph}${noteData.octave}
        <tspan font-size="10.5" fill="var(--mu)" font-weight="normal"> (${noteData.solfege || ''} ${noteData.octave})</tspan>
      </text>
    `;

    if (showTransBracket && octaveShift !== 0) {
      if (octaveShift > 0) {
        const label = octaveShift === 1 ? '8va' : '15ma';
        const bracketY = Math.min(noteY - 32, GRAND_STAFF_CFG.trebleTopY - 14);
        const bStartX = noteX - 35;
        const bEndX = noteX + 120;
        svgHtml += `
          <g class="octave-bracket-alta">
            <text x="${bStartX - 4}" y="${bracketY + 3}" font-size="13" font-weight="800" font-style="italic" fill="var(--ac)" font-family="serif">${label}</text>
            <line x1="${bStartX + 28}" y1="${bracketY}" x2="${bEndX}" y2="${bracketY}" stroke="var(--ac)" stroke-width="1.8" stroke-dasharray="5,4"/>
            <line x1="${bEndX}" y1="${bracketY}" x2="${bEndX}" y2="${bracketY + 12}" stroke="var(--ac)" stroke-width="1.8"/>
            <text x="${bStartX + 35}" y="${bracketY - 5}" font-size="9.5" font-weight="bold" fill="var(--ac)">Tocar +${octaveShift} oitava(s) acima</text>
          </g>
        `;
      } else {
        const label = octaveShift === -1 ? '8vb' : '15mb';
        const bracketY = Math.max(noteY + 34, GRAND_STAFF_CFG.bassTopY + 56 + 18);
        const bStartX = noteX - 35;
        const bEndX = noteX + 120;
        svgHtml += `
          <g class="octave-bracket-bassa">
            <text x="${bStartX - 4}" y="${bracketY + 3}" font-size="13" font-weight="800" font-style="italic" fill="var(--warn)" font-family="serif">${label}</text>
            <line x1="${bStartX + 28}" y1="${bracketY}" x2="${bEndX}" y2="${bracketY}" stroke="var(--warn)" stroke-width="1.8" stroke-dasharray="5,4"/>
            <line x1="${bEndX}" y1="${bracketY}" x2="${bEndX}" y2="${bracketY - 12}" stroke="var(--warn)" stroke-width="1.8"/>
            <text x="${bStartX + 35}" y="${bracketY + 14}" font-size="9.5" font-weight="bold" fill="var(--warn)">Tocar ${Math.abs(octaveShift)} oitava(s) abaixo</text>
          </g>
        `;
      }
    }

    if (interactive) {
      svgHtml = `<g pointer-events="none">${svgHtml}</g><rect x="0" y="0" width="${GRAND_STAFF_CFG.width}" height="${GRAND_STAFF_CFG.height}" fill="transparent" class="staff-click-catcher" style="cursor:crosshair;"></rect>`;
    }

    svgElement.innerHTML = svgHtml;

    if (interactive && onStepPicked) {
      const clickCatcher = svgElement.querySelector('.staff-click-catcher');
      if (clickCatcher) {
        clickCatcher.addEventListener('click', (e) => {
          const rect = svgElement.getBoundingClientRect();
          if (!rect.height) return;
          const clickY = e.clientY - rect.top;
          const viewBoxY = (clickY / rect.height) * GRAND_STAFF_CFG.height;
          const rawStep = Math.round((GRAND_STAFF_CFG.middleCY - viewBoxY) / (GRAND_STAFF_CFG.trebleSpacing / 2));
          onStepPicked(rawStep);
        });
      }
    }
  }

  /* ==========================================================================
     7. DRAGGABLE / SCROLLABLE INTERACTIVE PIANO KEYBOARD COMPONENT
     ========================================================================== */
  function getKeyOverlayHtml(key, format) {
    if (format === 'solfege') {
      return `${key.sharpSolfege}<span class="key-label-octave">${key.octave}</span>`;
    }
    if (format === 'freq') {
      return `${Math.round(key.freq)}<span class="key-label-octave">Hz</span>`;
    }
    if (format === 'complete') {
      return `${key.sharpName}${key.octave}<span class="key-label-octave">${key.sharpSolfege}</span>`;
    }
    // default 'anglo'
    return `${key.sharpName}<span class="key-label-octave">${key.octave}</span>`;
  }

  function centerKeyboardOnC4(scrollWrapper, instant = false) {
    if (!scrollWrapper) return;
    const middleCKey = scrollWrapper.querySelector('.is-middle-c');
    if (middleCKey) {
      const offset = middleCKey.offsetLeft - (scrollWrapper.clientWidth / 2) + (middleCKey.clientWidth / 2);
      try {
        scrollWrapper.scrollTo({ left: Math.max(0, offset), behavior: instant ? 'auto' : 'smooth' });
      } catch (e) {
        scrollWrapper.scrollLeft = Math.max(0, offset);
      }
    }
  }

  function renderPianoTrackKeys(trackEl, opts) {
    if (!trackEl) return;
    trackEl.innerHTML = '';
    const range = opts.range || 'medium';
    const labelFormat = opts.labelFormat || 'anglo';
    const showLabels = opts.showLabels !== false;
    const mode = opts.mode || 'plain'; // 'plain' | 'reflector' | 'chord' | 'training'
    const onKeyActivated = opts.onKeyActivated || null;

    trackEl.classList.toggle('labels-hidden', !showLabels);

    let filteredKeys = ALL_KEYS;
    if (range === 'mobile') {
      filteredKeys = ALL_KEYS.filter(k => k.midi >= 48 && k.midi <= 83);
    } else if (range === 'medium') {
      filteredKeys = ALL_KEYS.filter(k => k.midi >= 36 && k.midi <= 96);
    }

    const isMobile = typeof window !== 'undefined' && window.innerWidth <= 600;
    const whiteKeyWidth = isMobile ? 34 : 42;
    const blackKeyWidth = isMobile ? 22 : 26;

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
      if (leftPos !== null) el.style.left = `${leftPos}px`;

      if (key.isMiddleC) {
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
          badge.textContent = isMobile ? 'NOTA' : 'ESCRITA/TOCADA';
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
        const leftPos = (whiteCount * whiteKeyWidth) - (blackKeyWidth / 2);
        trackEl.appendChild(createKeyEl(key, leftPos));
      }
    });
  }

  function wireKeyboardScrollAndPointer(scrollWrapper, trackEl, onKeyActivated) {
    if (!scrollWrapper || !trackEl) return;

    let pointerState = null;

    scrollWrapper.addEventListener('pointerdown', (e) => {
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
      if (Math.hypot(dx, dy) > 6) {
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
     8. INLINE AUDIO & WEB MIDI TOOLBAR BUILDERS
     ========================================================================== */
  function buildAudioBarElement() {
    const bar = document.createElement('div');
    bar.className = 'tool-audio-bar';

    const left = document.createElement('div');
    left.className = 'tool-audio-controls';
    left.innerHTML = `<span class="nota" style="font-weight:700;">Áudio Sintetizado</span>`;

    const right = document.createElement('div');
    right.className = 'tool-audio-controls';

    const volWrap = document.createElement('label');
    volWrap.className = 'volume-control';
    volWrap.innerHTML = `<span aria-hidden="true">🔊</span><span class="sr-only">Volume do áudio</span>`;
    const slider = document.createElement('input');
    slider.type = 'range';
    slider.min = '0';
    slider.max = '1';
    slider.step = '0.05';
    slider.value = String(audio.volume);
    slider.setAttribute('aria-label', 'Volume do áudio');
    slider.addEventListener('input', (e) => {
      audio.setVolume(parseFloat(e.target.value));
    });
    volWrap.appendChild(slider);

    const toggleBtn = document.createElement('button');
    toggleBtn.type = 'button';
    toggleBtn.className = `btn pequeno ${audio.enabled ? 'fantasma' : 'perigo'}`;
    const syncAudioBtn = () => {
      toggleBtn.className = `btn pequeno ${audio.enabled ? 'fantasma' : 'perigo'}`;
      toggleBtn.textContent = audio.enabled ? '🔊 Áudio Ativo' : '🔇 Áudio Mudo';
    };
    syncAudioBtn();
    toggleBtn.addEventListener('click', () => {
      audio.enabled = !audio.enabled;
      syncAudioBtn();
    });

    right.appendChild(volWrap);
    right.appendChild(toggleBtn);
    bar.appendChild(left);
    bar.appendChild(right);
    return bar;
  }

  function refreshAllMidiBars() {
    document.querySelectorAll('.midi-bar').forEach(bar => {
      const dot = bar.querySelector('.midi-dot');
      const txt = bar.querySelector('.midi-status-text');
      const sel = bar.querySelector('.midi-device-select');
      if (dot) {
        dot.className = 'midi-dot' + (modState.midi.status === 'connected' ? ' connected' : (modState.midi.status === 'unavailable' ? ' unavailable' : ''));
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
    bar.className = 'midi-bar';

    const statusWrap = document.createElement('div');
    statusWrap.className = 'midi-status';
    const dot = document.createElement('span');
    dot.className = 'midi-dot' + (modState.midi.status === 'connected' ? ' connected' : (modState.midi.status === 'unavailable' ? ' unavailable' : ''));
    const txt = document.createElement('span');
    txt.className = 'midi-status-text';
    txt.textContent = `Piano MIDI (USB): ${modState.midi.statusText}`;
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
    devSelect.className = 'dock-select midi-device-select';
    devSelect.setAttribute('aria-label', 'Selecionar dispositivo MIDI');
    devSelect.addEventListener('change', (e) => {
      modState.midi.selectedDeviceId = e.target.value;
    });

    const echoLabel = document.createElement('label');
    echoLabel.className = 'marcador';
    echoLabel.style.padding = '0 .4rem';
    const echoCheck = document.createElement('input');
    echoCheck.type = 'checkbox';
    echoCheck.checked = getCfgFlag('midiEchoAudio', true);
    echoCheck.addEventListener('change', (e) => {
      setCfgFlag('midiEchoAudio', !!e.target.checked);
    });
    echoLabel.appendChild(echoCheck);
    echoLabel.appendChild(document.createTextNode('Som no navegador ao tocar MIDI'));

    controls.appendChild(connectBtn);
    controls.appendChild(devSelect);
    controls.appendChild(echoLabel);
    bar.appendChild(statusWrap);
    bar.appendChild(controls);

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

    // Find visual key element in active view (null-safe if out of visible range)
    const activeRoot = modState.activeViewType === 'training' ? modState.activeTrainingRoot : modState.activeToolRoot;
    const keyEl = (activeRoot && document.contains(activeRoot))
      ? activeRoot.querySelector(`.piano-key[data-midi="${midi}"]`)
      : document.querySelector(`.piano-key[data-midi="${midi}"]`);

    if (isNoteOff) {
      if (keyEl) keyEl.classList.remove('active-press');
      return;
    }

    if (isNoteOn) {
      modState.midi.lastNote = { midi, velocity, timestamp: Date.now() };
      if (keyEl) {
        keyEl.classList.add('active-press');
        setTimeout(() => keyEl.classList.remove('active-press'), 260);
      }

      const keyObj = ALL_KEYS.find(k => k.midi === midi);
      if (keyObj && getCfgFlag('midiEchoAudio', true)) {
        audio.playNote(keyObj.freq);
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
      range = modState.tool.pianoRange,
      labelFormat = modState.tool.keyOverlayMode,
      showLabels = modState.tool.showKeyLabels,
      onRangeChange,
      onFormatChange,
      onToggleLabels,
      onKeyActivated,
      legendType = 'reflector'
    } = options;

    const panel = document.createElement('div');
    panel.className = 'piano-panel';

    const toolbar = document.createElement('div');
    toolbar.className = 'piano-toolbar';

    const left = document.createElement('div');
    left.className = 'dock-left-controls';
    left.innerHTML = `<span class="nota" style="font-weight:700;">Extensão:</span>`;
    [
      { id: 'mobile', label: 'Central (C3–B5)' },
      { id: 'medium', label: 'Estendida (C2–C7)' },
      { id: 'full',   label: '88 Teclas (A0–C8)' }
    ].forEach(r => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = `btn-dock ${range === r.id ? 'active' : ''}`;
      b.textContent = r.label;
      b.addEventListener('click', () => {
        if (onRangeChange) onRangeChange(r.id);
      });
      left.appendChild(b);
    });

    const centerBtn = document.createElement('button');
    centerBtn.type = 'button';
    centerBtn.className = 'btn-dock btn-center-c4';
    centerBtn.textContent = '🎯 Centralizar em C4';

    left.appendChild(centerBtn);

    const right = document.createElement('div');
    right.className = 'dock-right-controls';

    const toggleLblBtn = document.createElement('button');
    toggleLblBtn.type = 'button';
    toggleLblBtn.className = 'btn-dock';
    toggleLblBtn.textContent = showLabels ? 'Ocultar nomes das teclas' : 'Mostrar nomes das teclas';
    toggleLblBtn.addEventListener('click', () => {
      if (onToggleLabels) onToggleLabels();
    });
    right.appendChild(toggleLblBtn);

    const sel = document.createElement('select');
    sel.className = 'dock-select';
    sel.setAttribute('aria-label', 'Formato do texto nas teclas');
    [
      { val: 'anglo', label: 'Cifra (C4, F#3)' },
      { val: 'solfege', label: 'Solfejo (Dó 4)' },
      { val: 'complete', label: 'Completo (C4 / Dó 4)' },
      { val: 'freq', label: 'Frequência (Hz)' }
    ].forEach(o => {
      const opt = document.createElement('option');
      opt.value = o.val;
      opt.textContent = o.label;
      sel.appendChild(opt);
    });
    sel.value = labelFormat;
    sel.addEventListener('change', (e) => {
      if (onFormatChange) onFormatChange(e.target.value);
    });
    right.appendChild(sel);

    const jumpStrip = document.createElement('div');
    jumpStrip.className = 'octave-jumps-strip';
    [1, 2, 3, 4, 5, 6, 7].forEach(oct => {
      const jb = document.createElement('button');
      jb.type = 'button';
      jb.className = `oct-jump-btn ${oct === 4 ? 'is-c4' : ''}`;
      jb.textContent = oct === 4 ? '⭐ C4' : `C${oct}`;
      jb.addEventListener('click', () => {
        const target = scrollWrap.querySelector(`.piano-key[data-name="C${oct}"]`);
        if (target) {
          const off = target.offsetLeft - (scrollWrap.clientWidth / 2) + 20;
          try { scrollWrap.scrollTo({ left: Math.max(0, off), behavior: 'smooth' }); } catch (e) { scrollWrap.scrollLeft = Math.max(0, off); }
        }
      });
      jumpStrip.appendChild(jb);
    });
    right.appendChild(jumpStrip);

    toolbar.appendChild(left);
    toolbar.appendChild(right);

    const scrollWrap = document.createElement('div');
    scrollWrap.className = 'piano-scroll-container';
    const track = document.createElement('div');
    track.className = 'piano-keys-track';
    scrollWrap.appendChild(track);

    centerBtn.addEventListener('click', () => centerKeyboardOnC4(scrollWrap, false));
    wireKeyboardScrollAndPointer(scrollWrap, track, onKeyActivated);

    const legend = document.createElement('div');
    legend.className = 'dock-legend';
    if (legendType === 'chord') {
      legend.innerHTML = `
        <span class="legend-item"><span class="legend-dot" style="background:var(--ac);"></span><strong>Tônica</strong></span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--ok);"></span><strong>Terça (3ª)</strong></span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--warn);"></span><strong>Quinta (5ª)</strong></span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--h-teal);"></span><strong>Sétima (7ª)</strong></span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--warn);border-radius:50%;"></span><strong>Dó central (C4)</strong></span>
      `;
    } else {
      legend.innerHTML = `
        <span class="legend-item"><span class="legend-dot" style="background:var(--ac);"></span><strong>Escrita na pauta</strong></span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--warn);"></span><strong>Tecla real a tocar</strong></span>
        <span class="legend-item"><span class="legend-dot" style="background:var(--warn);border-radius:50%;"></span><strong>Dó central (C4 · MIDI 60)</strong></span>
      `;
    }

    panel.appendChild(toolbar);
    panel.appendChild(scrollWrap);
    panel.appendChild(legend);

    return { panel, scrollWrap, track, toggleLblBtn };
  }

  /* --- 10.1 PARTITURA & TECLADO REFLECTOR + COMPASSO EXPLORER --- */
  function renderPartituraTool(container) {
    const shell = document.createElement('div');
    shell.className = 'tool-shell';
    shell.appendChild(buildAudioBarElement());
    shell.appendChild(buildMidiBarElement());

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
        <div class="banner-note-title" data-role="sounding-title">C4 (Dó 4 • 261.63 Hz)</div>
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
          <button class="btn-step btn-play-note" data-role="play-note" type="button">🔊 Tocar Nota</button>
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
      range: modState.tool.pianoRange,
      labelFormat: modState.tool.keyOverlayMode,
      showLabels: modState.tool.showKeyLabels,
      onRangeChange: (newRange) => {
        modState.tool.pianoRange = newRange;
        renderPartituraTool(container);
      },
      onFormatChange: (fmt) => {
        modState.tool.keyOverlayMode = fmt;
        syncReflector();
      },
      onToggleLabels: () => {
        modState.tool.showKeyLabels = !modState.tool.showKeyLabels;
        dock.toggleLblBtn.textContent = modState.tool.showKeyLabels ? 'Ocultar nomes das teclas' : 'Mostrar nomes das teclas';
        syncReflector();
      },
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
      { step: -1, name: 'B3' }, { step: 0, name: '⭐ C4 (Dó central)', isC4: true },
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

      const isBass = rep.clef === 'bass';
      const topY = isBass ? 45 : 40;
      const spacing = 14;
      const startX = 60, endX = 820;
      let html = `
        <line x1="${startX}" y1="${topY}" x2="${startX}" y2="${topY + 4 * spacing}" stroke="var(--mu)" stroke-width="2.5"/>
        <line x1="${endX}" y1="${topY}" x2="${endX}" y2="${topY + 4 * spacing}" stroke="var(--mu)" stroke-width="2.5"/>
      `;
      for (let i = 0; i < 5; i++) {
        html += `<line x1="${startX}" y1="${topY + i * spacing}" x2="${endX}" y2="${topY + i * spacing}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1.3"/>`;
      }
      html += isBass
        ? `<text x="${startX + 20}" y="${topY + 36}" font-family="serif" font-size="44" fill="var(--warn)" text-anchor="middle">𝄢</text>`
        : `<text x="${startX + 20}" y="${topY + 44}" font-family="serif" font-size="50" fill="var(--ac)" text-anchor="middle">𝄞</text>`;

      const tsParts = rep.timeSignature.split('/');
      html += `
        <text x="${startX + 48}" y="${topY + 22}" font-size="18" font-weight="900" fill="var(--tx)" text-anchor="middle">${tsParts[0]}</text>
        <text x="${startX + 48}" y="${topY + 46}" font-size="18" font-weight="900" fill="var(--tx)" text-anchor="middle">${tsParts[1]}</text>
      `;

      const noteAreaWidth = endX - (startX + 80);
      const stepX = noteAreaWidth / (rep.notes.length + 1);
      const refMiddleCY = isBass ? 31 : 110;

      rep.notes.forEach((n, idx) => {
        const nx = startX + 80 + (idx + 1) * stepX;
        const baseStep = (n.octave - 4) * 7 + DIATONIC_OFFSETS[n.letter];
        const ny = refMiddleCY - (baseStep * 7);
        const isActive = idx === modState.tool.compasso.currentNoteIndex;
        const noteColor = isActive ? 'var(--warn)' : 'var(--ac)';

        html += renderLedgerLinesMarkup(baseStep, rep.clef, nx, refMiddleCY, spacing, 'var(--tx)');
        if (n.accidental === '#') {
          html += `<text x="${nx - 18}" y="${ny + 6}" font-family="serif" font-size="22" fill="var(--tx)" font-weight="bold">♯</text>`;
        } else if (n.accidental === 'b') {
          html += `<text x="${nx - 18}" y="${ny + 4}" font-family="serif" font-size="22" fill="var(--tx)" font-weight="bold">♭</text>`;
        }
        html += `
          <g transform="translate(${nx}, ${ny}) rotate(-14)" style="cursor:pointer;" class="comp-note-head" data-note-idx="${idx}">
            <ellipse cx="0" cy="0" rx="8" ry="5.8" fill="${noteColor}" stroke="var(--tx)" stroke-width="${isActive ? 2 : 1.2}"/>
          </g>
          <line x1="${nx + 7}" y1="${ny}" x2="${nx + 7}" y2="${ny - 34}" stroke="var(--tx)" stroke-width="1.8"/>
          <text x="${nx}" y="${ny + 22}" font-size="10.5" font-weight="${isActive ? '800' : '600'}" fill="${isActive ? 'var(--warn)' : 'var(--mu)'}" text-anchor="middle">${n.letter}${n.accidental === '#' ? '♯' : (n.accidental === 'b' ? '♭' : '')}${n.octave}</text>
        `;
        if (isActive) {
          html += `<polygon points="${nx},${ny - 42} ${nx - 6},${ny - 52} ${nx + 6},${ny - 52}" fill="var(--warn)"/>`;
        }
      });

      const bStartX = startX + 70, bEndX = endX - 10;
      if (rep.shift === 1) {
        const bY = topY - 14;
        html += `
          <text x="${bStartX - 4}" y="${bY + 3}" font-size="14" font-weight="800" font-style="italic" fill="var(--ac)" font-family="serif">8va</text>
          <line x1="${bStartX + 28}" y1="${bY}" x2="${bEndX}" y2="${bY}" stroke="var(--ac)" stroke-width="1.8" stroke-dasharray="6,4"/>
          <line x1="${bEndX}" y1="${bY}" x2="${bEndX}" y2="${bY + 12}" stroke="var(--ac)" stroke-width="1.8"/>
        `;
      } else if (rep.shift === -1) {
        const bY = topY + 4 * spacing + 22;
        html += `
          <text x="${bStartX - 4}" y="${bY + 3}" font-size="14" font-weight="800" font-style="italic" fill="var(--warn)" font-family="serif">8vb</text>
          <line x1="${bStartX + 28}" y1="${bY}" x2="${bEndX}" y2="${bY}" stroke="var(--warn)" stroke-width="1.8" stroke-dasharray="6,4"/>
          <line x1="${bEndX}" y1="${bY}" x2="${bEndX}" y2="${bY - 12}" stroke="var(--warn)" stroke-width="1.8"/>
        `;
      }

      svg.innerHTML = html;
      svg.querySelectorAll('.comp-note-head').forEach(el => {
        el.addEventListener('click', () => selectCompNote(parseInt(el.dataset.noteIdx, 10)));
      });
    };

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
          `${soundingKey.fullNameSharp} (${soundingKey.fullSolfegeSharp} • ${soundingKey.freq.toFixed(1)} Hz)`;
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
    const xStart = 50, xEnd = 710, trebleTopY = 54, trebleSpacing = 14, middleCY = 124, bassTopY = 138;
    const chordX = 320;
    const midBrace = (trebleTopY + bassTopY + 56) / 2;

    let svgHtml = `
      <path d="M ${xStart - 10} ${trebleTopY} C ${xStart - 22} ${midBrace}, ${xStart - 22} ${midBrace}, ${xStart - 28} ${middleCY} C ${xStart - 22} ${midBrace}, ${xStart - 22} ${midBrace}, ${xStart - 10} ${bassTopY + 56}" fill="none" stroke="var(--mu)" stroke-width="2.5" stroke-linecap="round"/>
      <line x1="${xStart}" y1="${trebleTopY}" x2="${xStart}" y2="${bassTopY + 56}" stroke="var(--mu)" stroke-width="2"/>
    `;
    for (let i = 0; i < 5; i++) {
      const y = trebleTopY + i * trebleSpacing;
      svgHtml += `<line x1="${xStart}" y1="${y}" x2="${xEnd}" y2="${y}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1.3"/>`;
    }
    svgHtml += `<text x="${xStart + 16}" y="${trebleTopY + 44}" font-family="serif" font-size="52" fill="var(--ac)" text-anchor="middle">𝄞</text>`;
    for (let i = 0; i < 5; i++) {
      const y = bassTopY + i * trebleSpacing;
      svgHtml += `<line x1="${xStart}" y1="${y}" x2="${xEnd}" y2="${y}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1.3"/>`;
    }
    svgHtml += `<text x="${xStart + 16}" y="${bassTopY + 36}" font-family="serif" font-size="44" fill="var(--warn)" text-anchor="middle">𝄢</text>`;
    svgHtml += `
      <line x1="${xStart + 70}" y1="${middleCY}" x2="${xEnd - 85}" y2="${middleCY}" stroke="var(--bd)" stroke-dasharray="3,4" stroke-width="1"/>
      <text x="${xEnd - 80}" y="${middleCY + 4}" font-size="10" fill="var(--warn)" font-weight="700">Dó Central (C4)</text>
      <text x="180" y="34" font-size="22" font-weight="900" fill="var(--ac)" text-anchor="middle" font-family="monospace">${chordData.prettySymbol}</text>
      <text x="${chordX + 120}" y="34" font-size="12" font-weight="700" fill="var(--mu)" text-anchor="start">${chordData.inversionName}</text>
    `;

    const notesY = chordData.notes.map(note => middleCY - (note.step * (trebleSpacing / 2)));
    const minY = Math.min(...notesY);
    const maxY = Math.max(...notesY);

    chordData.notes.forEach(note => {
      svgHtml += renderLedgerLinesMarkup(note.step, 'grand', chordX, middleCY, trebleSpacing, 'var(--tx)');
    });

    const stemX = chordX + 8.5;
    const stemTopY = Math.max(12, minY - 24);
    svgHtml += `<line x1="${stemX}" y1="${stemTopY}" x2="${stemX}" y2="${maxY}" stroke="var(--tx)" stroke-width="2"/>`;

    const labelYPositions = [];
    chordData.notes.forEach((note, idx) => {
      const naturalY = middleCY - (note.step * (trebleSpacing / 2));
      if (idx === 0) labelYPositions.push(naturalY);
      else labelYPositions.push(Math.min(naturalY, labelYPositions[idx - 1] - 15));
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
      const ny = middleCY - (note.step * (trebleSpacing / 2));
      const noteColor = getRoleColor(note.degreeLabel);
      const isSecondApart = (idx > 0 && Math.abs(note.step - chordData.notes[idx - 1].step) === 1);
      const headX = isSecondApart ? chordX + 17 : chordX;

      if (note.accGlyph) {
        const accX = chordX - 22 - ((idx % 2) * 13);
        svgHtml += `<text x="${accX}" y="${ny + 6}" font-family="serif" font-size="22" fill="var(--tx)" font-weight="bold" text-anchor="middle">${note.accGlyph}</text>`;
      }
      svgHtml += `
        <g transform="translate(${headX}, ${ny}) rotate(-14)">
          <ellipse cx="0" cy="0" rx="8.5" ry="6.2" fill="${noteColor}" stroke="var(--tx)" stroke-width="1.3"/>
        </g>
        <text x="${chordX + 32}" y="${labelYPositions[idx] + 4}" font-size="11.5" font-weight="800" fill="var(--tx)" font-family="sans-serif">
          ${note.fullName}
          <tspan font-size="10" font-weight="700" fill="${noteColor}"> [${note.degreeLabel} - ${note.degreeName}]</tspan>
        </text>
      `;
    });

    svgElement.innerHTML = svgHtml;
  }

  function renderAcordesTool(container) {
    const shell = document.createElement('div');
    shell.className = 'tool-shell chord-dictionary-container';
    shell.appendChild(buildAudioBarElement());

    const selCard = document.createElement('div');
    selCard.className = 'card chord-selector-card';
    selCard.innerHTML = `
      <div class="chord-selector-header">
        <div>
          <h2>Dicionário de Acordes</h2>
          <p class="nota">21 notas fundamentais (incluindo enarmônicos) × 16 qualidades harmônicas e inversões.</p>
        </div>
        <div class="chord-quick-selects">
          <select class="repertoire-select" data-role="root-select" aria-label="Fundamental do Acorde"></select>
          <select class="repertoire-select" data-role="type-select" aria-label="Qualidade do Acorde"></select>
        </div>
      </div>
      <div class="chord-step-section">
        <div class="step-title-row"><span class="step-num-badge">1</span><span class="step-title">Nota Fundamental</span></div>
        <div class="roots-button-matrix">
          <div class="roots-category-group"><span class="roots-category-label">Naturais (♮):</span><div class="roots-pills-row" data-role="roots-natural"></div></div>
          <div class="roots-category-group"><span class="roots-category-label">Sustenidos (♯):</span><div class="roots-pills-row" data-role="roots-sharp"></div></div>
          <div class="roots-category-group"><span class="roots-category-label">Bemóis (♭):</span><div class="roots-pills-row" data-role="roots-flat"></div></div>
        </div>
      </div>
      <div class="chord-step-section">
        <div class="step-title-row"><span class="step-num-badge">2</span><span class="step-title">Qualidade do Acorde</span></div>
        <div class="chord-types-matrix">
          <div class="chord-type-category-group"><span class="type-category-label">Tríades:</span><div class="chord-types-pills" data-role="types-triad"></div></div>
          <div class="chord-type-category-group"><span class="type-category-label">Tétrades (7ª):</span><div class="chord-types-pills" data-role="types-seventh"></div></div>
          <div class="chord-type-category-group"><span class="type-category-label">Sextas & Adições:</span><div class="chord-types-pills" data-role="types-ext"></div></div>
        </div>
      </div>
      <div class="chord-step-section">
        <div class="step-title-row"><span class="step-num-badge">3</span><span class="step-title">Inversão & Registro</span></div>
        <div class="inversion-controls-row">
          <div class="inversion-btn-group">
            <button class="btn-inversion" data-inv="0" type="button">Posição Fundamental</button>
            <button class="btn-inversion" data-inv="1" type="button">1ª Inversão</button>
            <button class="btn-inversion" data-inv="2" type="button">2ª Inversão</button>
            <button class="btn-inversion" data-inv="3" data-role="inv-3" type="button">3ª Inversão</button>
          </div>
          <div class="octave-toggle-group">
            <span class="nota" style="font-weight:700;">Oitava Base:</span>
            <button class="btn-octave-preset" data-oct="4" type="button">Oitava 4 (Médio)</button>
            <button class="btn-octave-preset" data-oct="3" type="button">Oitava 3 (Grave)</button>
          </div>
        </div>
      </div>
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
          <button class="btn-chord-audio btn-play-chord-main" data-role="play-block" type="button">🔊 Tocar Acorde (Bloco)</button>
          <button class="btn-chord-audio" data-role="play-arp" type="button">🎶 Arpejo Ascendente</button>
          <button class="btn-chord-audio" data-role="play-arp-ud" type="button">🔁 Arpejo Subindo & Descendo</button>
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
      range: modState.tool.pianoRange,
      labelFormat: modState.tool.keyOverlayMode,
      showLabels: modState.tool.showKeyLabels,
      onRangeChange: (nr) => { modState.tool.pianoRange = nr; renderAcordesTool(container); },
      onFormatChange: (fmt) => { modState.tool.keyOverlayMode = fmt; syncChordUI(); },
      onToggleLabels: () => {
        modState.tool.showKeyLabels = !modState.tool.showKeyLabels;
        dock.toggleLblBtn.textContent = modState.tool.showKeyLabels ? 'Ocultar nomes das teclas' : 'Mostrar nomes das teclas';
        syncChordUI();
      },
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
          <span><strong>${n.fullName}</strong> (${n.solfege}) · ${n.freq.toFixed(1)} Hz · Tecla ${n.midi - 20}</span>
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

      const rMajorText = (rOut + rMid) / 2 - 2;
      const txMaj = cx + rMajorText * Math.cos(midRad), tyMaj = cy + rMajorText * Math.sin(midRad) + 5;
      const rMinorText = (rMid + rIn) / 2;
      const txMin = cx + rMinorText * Math.cos(midRad), tyMin = cy + rMinorText * Math.sin(midRad) + 4;
      const rAccText = rOut - 13;
      const txAcc = cx + rAccText * Math.cos(midRad), tyAcc = cy + rAccText * Math.sin(midRad) + 3;

      svgHtml += `
        <g class="circle-sector" data-key-id="${item.majorId}">
          <path d="${pathMajor}" fill="${isCurMaj ? 'var(--ac)' : 'var(--surf2)'}" stroke="${isCurMaj ? 'var(--ac)' : 'var(--bd)'}" stroke-width="${isCurMaj ? 2.5 : 1.2}"/>
          <text x="${txMaj}" y="${tyMaj}" font-size="14" font-weight="900" fill="${isCurMaj ? 'var(--on-ac)' : 'var(--tx)'}" text-anchor="middle">${item.major}</text>
          <text x="${txAcc}" y="${tyAcc}" font-size="9.5" font-weight="700" fill="${isCurMaj ? 'var(--on-ac)' : 'var(--warn)'}" text-anchor="middle">${item.acc}</text>
        </g>
        <g class="circle-sector" data-key-id="${item.minorId}">
          <path d="${pathMinor}" fill="${isCurMin ? 'var(--warn)' : 'var(--surf)'}" stroke="${isCurMin ? 'var(--warn)' : 'var(--bd)'}" stroke-width="${isCurMin ? 2.5 : 1.2}"/>
          <text x="${txMin}" y="${tyMin}" font-size="11.5" font-weight="800" fill="${isCurMin ? 'var(--on-ac)' : 'var(--ac)'}" text-anchor="middle">${item.minor}</text>
        </g>
      `;
    });

    svgHtml += `
      <circle cx="${cx}" cy="${cy}" r="${rIn - 5}" fill="var(--surf)" stroke="var(--bd)" stroke-width="2"/>
      <text x="${cx}" y="${cy - 10}" font-size="12" font-weight="800" fill="var(--tx)" text-anchor="middle">CÍRCULO</text>
      <text x="${cx}" y="${cy + 6}" font-size="10" font-weight="700" fill="var(--mu)" text-anchor="middle">DE QUINTAS</text>
      <text x="${cx}" y="${cy + 22}" font-size="8.5" fill="var(--mu)" text-anchor="middle">24 Tonalidades</text>
    `;

    svg.innerHTML = svgHtml;
    svg.querySelectorAll('.circle-sector').forEach(g => {
      g.addEventListener('click', () => onSelectKey(g.dataset.keyId));
    });
  }

  function renderKeySigDualStaffInto(svg, keyObj) {
    if (!svg || !keyObj) return;
    const trebleTop = 22, bassTop = 76, spacing = 9;
    const xStart = 20, xEnd = 460;
    const middleCYTreble = trebleTop + 10 * (spacing / 2); // step 10 = trebleTop -> middleCY = trebleTop + 5*spacing
    const middleCYBass = bassTop - 2 * (spacing / 2);      // step -2 = bassTop -> middleCY = bassTop - spacing

    let html = '';
    for (let i = 0; i < 5; i++) {
      html += `<line x1="${xStart}" y1="${trebleTop + i * spacing}" x2="${xEnd}" y2="${trebleTop + i * spacing}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1"/>`;
      html += `<line x1="${xStart}" y1="${bassTop + i * spacing}" x2="${xEnd}" y2="${bassTop + i * spacing}" stroke="var(--mu)" stroke-opacity="0.72" stroke-width="1"/>`;
    }
    html += `
      <text x="36" y="${trebleTop + 28}" font-family="serif" font-size="30" fill="var(--ac)" text-anchor="middle">𝄞</text>
      <text x="36" y="${bassTop + 24}" font-family="serif" font-size="25" fill="var(--warn)" text-anchor="middle">𝄢</text>
    `;

    if (keyObj.accCount > 0 && keyObj.accType !== 'none') {
      html += renderKeySigAccidentalsMarkup('treble', keyObj.accType, keyObj.accCount, 68, middleCYTreble, spacing);
      html += renderKeySigAccidentalsMarkup('bass', keyObj.accType, keyObj.accCount, 68, middleCYBass, spacing);
    }
    svg.innerHTML = html;
  }

  function renderTonalidadesTool(container) {
    const shell = document.createElement('div');
    shell.className = 'tool-shell';
    shell.appendChild(buildAudioBarElement());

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
              <button class="btn-step" data-role="play-scale" type="button">🔊 Ouvir Escala</button>
              <button class="btn-step" data-role="hl-scale" type="button">🎹 Destacar no Teclado</button>
            </div>
          </div>
          <div class="scale-notes-row" data-role="scale-row"></div>
        </div>
        <div>
          <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem;margin-bottom:.45rem;">
            <span style="font-weight:700;font-size:.9rem;">Campo Harmônico & Cadência</span>
            <button class="btn-step" data-role="play-cadence" type="button">🔊 Ouvir Cadência (I–IV–V–I)</button>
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
      range: modState.tool.pianoRange,
      labelFormat: modState.tool.keyOverlayMode,
      showLabels: modState.tool.showKeyLabels,
      onRangeChange: (nr) => { modState.tool.pianoRange = nr; renderTonalidadesTool(container); },
      onFormatChange: (fmt) => { modState.tool.keyOverlayMode = fmt; syncKeyUI(); },
      onToggleLabels: () => {
        modState.tool.showKeyLabels = !modState.tool.showKeyLabels;
        dock.toggleLblBtn.textContent = modState.tool.showKeyLabels ? 'Ocultar nomes das teclas' : 'Mostrar nomes das teclas';
        syncKeyUI();
      },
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
      const seq = buildScaleMidiSequence(modState.tool.currentKey, 4);
      seq.forEach((item, idx) => {
        setTimeout(() => audio.playNote(item.freq, 0.55), idx * 280);
      });
    });

    // FIXED: Full chord parsing via parseChordSymbol + buildChordData for I-IV-V-I cadences
    grid.querySelector('[data-role="play-cadence"]').addEventListener('click', () => {
      const k = modState.tool.currentKey;
      (k.cadenceChords || []).forEach((chordStr, idx) => {
        setTimeout(() => {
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
    shell.appendChild(buildAudioBarElement());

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
      range: modState.tool.pianoRange,
      labelFormat: modState.tool.keyOverlayMode,
      showLabels: modState.tool.showKeyLabels,
      onRangeChange: (nr) => { modState.tool.pianoRange = nr; renderTransposicaoTool(container); },
      onFormatChange: (fmt) => { modState.tool.keyOverlayMode = fmt; syncTransUI(); },
      onToggleLabels: () => {
        modState.tool.showKeyLabels = !modState.tool.showKeyLabels;
        dock.toggleLblBtn.textContent = modState.tool.showKeyLabels ? 'Ocultar nomes das teclas' : 'Mostrar nomes das teclas';
        syncTransUI();
      },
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
    if (modState.training.advanceTimer) {
      clearTimeout(modState.training.advanceTimer);
      modState.training.advanceTimer = null;
    }
    if (modState.tool.compasso.timer) {
      clearInterval(modState.tool.compasso.timer);
      modState.tool.compasso.timer = null;
      modState.tool.compasso.isPlaying = false;
    }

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
  function getClefStepBounds(clef, pianoRange) {
    let minStep = -12; // E2
    let maxStep = 12;  // A5
    if (clef === 'treble') {
      minStep = 0;   // C4 (Dó central)
      maxStep = 12;  // A5
    } else if (clef === 'bass') {
      minStep = -12; // E2
      maxStep = 0;   // C4 (Dó central)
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

  function buildTargetedErrorQueue(tipo) {
    const s = getShellState();
    const erros = (s && s.treino && s.treino.erros) ? s.treino.erros : {};
    const entries = Object.keys(erros)
      .map(k => ({ key: k, ...erros[k] }))
      .filter(e => e.tipo === tipo && (e.misses || 0) > 0)
      .sort((a, b) => (b.misses || 0) - (a.misses || 0));
    return entries;
  }

  function parseItemKeyToNotePrompt(itemKey, clef, activeKey, keySigAffectsNotes) {
    const m = String(itemKey || '').match(/^([A-G])([#b]?)(-?\d+)$/);
    if (!m) return null;
    const letter = m[1];
    const acc = m[2] || 'natural';
    const octave = parseInt(m[3], 10);
    const step = (octave - 4) * 7 + (DIATONIC_OFFSETS[letter] ?? 0);
    const bounds = getClefStepBounds(clef, modState.training.mode === 'teclado' ? modState.training.pianoRange : 'medium');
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
      keySigId: activeKey.id,
      accType: keySigAffectsNotes ? activeKey.accType : 'none',
      accCount: keySigAffectsNotes ? activeKey.accCount : 0,
      keySigAffectsNotes
    };
  }

  function generateNextNotePrompt() {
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

    // First prompt of a clean C Major session anchors strictly on C4 = MIDI 60 (Dó central)
    if (t.respondidas === 0 && !t.focusErrors && t.keySigMode === 'c-major') {
      const c4Obj = ALL_KEYS.find(k => k.midi === 60);
      return {
        kind: 'nota',
        itemKey: 'C4',
        letter: 'C',
        octave: 4,
        step: 0,
        midi: 60,
        effectiveAccidental: 'natural',
        drawAccidental: null,
        asciiName: 'C4',
        prettyName: 'C4',
        solfegeName: 'Dó 4',
        freq: c4Obj ? c4Obj.freq : 261.625565,
        clef: t.clef,
        keySigId: activeKey.id,
        accType: t.keySigAffectsNotes ? activeKey.accType : 'none',
        accCount: t.keySigAffectsNotes ? activeKey.accCount : 0,
        keySigAffectsNotes: t.keySigAffectsNotes
      };
    }

    const stepRange = [];
    for (let s = bounds.minStep; s <= bounds.maxStep; s++) stepRange.push(s);
    const chosenStep = stepRange[Math.floor(Math.random() * stepRange.length)];
    const stepInOctave = ((chosenStep % 7) + 7) % 7;
    const octave = 4 + Math.floor(chosenStep / 7);
    const letter = LETTERS[stepInOctave];

    const keyAlt = t.keySigAffectsNotes ? (getKeySignatureAlterations(activeKey.id)[letter] || 0) : 0;
    let effectiveAcc = keyAlt === 1 ? '#' : (keyAlt === -1 ? 'b' : 'natural');
    let drawAccidental = null;

    if (t.includeAccidentals && Math.random() < 0.35) {
      const pool = ['natural', '#', 'b'];
      const picked = pool[Math.floor(Math.random() * pool.length)];
      effectiveAcc = picked;
      const pickedShift = picked === '#' ? 1 : (picked === 'b' ? -1 : 0);
      if (pickedShift !== keyAlt) {
        if (pickedShift === 1) drawAccidental = '#';
        else if (pickedShift === -1) drawAccidental = 'b';
        else if (keyAlt !== 0) drawAccidental = 'natural-explicit';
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
        label: `${k.name} (${k.nameEn})`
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

  function loadNextTrainingPrompt() {
    const t = modState.training;
    if (t.advanceTimer) {
      clearTimeout(t.advanceTimer);
      t.advanceTimer = null;
    }
    t.isAdvancing = false;
    t.lastFeedback = null;

    if (t.sessionLength !== 'unlimited' && t.respondidas >= t.sessionLength) {
      finishTrainingSession();
      return;
    }

    if (t.mode === 'armaduras') {
      t.currentPrompt = generateNextArmaduraPrompt();
      t.builderType = 'none';
      t.builderCount = 0;
    } else {
      t.currentPrompt = generateNextNotePrompt();
      t.placedStep = t.clef === 'bass' ? -6 : (t.clef === 'treble' ? 4 : 0);
      t.placedAcc = (t.keySigAffectsNotes && t.currentPrompt.accCount > 0) ? 'key' : 'natural';
    }
    renderTrainingActiveDOM();
  }

  function startTrainingSession(opts = {}) {
    const t = modState.training;
    if (t.advanceTimer) {
      clearTimeout(t.advanceTimer);
      t.advanceTimer = null;
    }
    if (typeof opts.focusErrors === 'boolean') t.focusErrors = opts.focusErrors;

    t.respondidas = 0;
    t.acertos = 0;
    t.errosCount = 0;
    t.streak = 0;
    t.ended = false;
    t.isAdvancing = false;
    t.missedItems = [];
    t.lastFeedback = null;
    t.errorDrillQueue = t.focusErrors
      ? buildTargetedErrorQueue(t.mode === 'armaduras' ? 'armadura' : 'nota')
      : [];

    if (t.focusErrors && t.mode !== 'armaduras' && t.errorDrillQueue.length > 0) {
      const bounds = getClefStepBounds(t.clef, t.mode === 'teclado' ? t.pianoRange : 'medium');
      let needsGrand = false;
      let needsFullRange = false;
      let needsMediumRange = false;

      t.errorDrillQueue.forEach(entry => {
        const m = String(entry.key || entry.label || '').match(/^([A-G])([#b]?)(-?\d+)$/);
        if (!m) return;
        const step = (parseInt(m[3], 10) - 4) * 7 + (DIATONIC_OFFSETS[m[1]] ?? 0);
        if (step < bounds.minStep || step > bounds.maxStep) {
          needsGrand = true;
        }
        if (step < -14 || step > 21) needsFullRange = true;
        else if (step < -7 || step > 13) needsMediumRange = true;
      });

      if (needsGrand && t.clef !== 'grand') {
        t.clef = 'grand';
        if (modState.activeTrainingRoot) {
          const clefEl = modState.activeTrainingRoot.querySelector('select[aria-label="Selecionar clave"]');
          if (clefEl) clefEl.value = 'grand';
        }
      }
      if (t.mode === 'teclado') {
        if (needsFullRange) t.pianoRange = 'full';
        else if (needsMediumRange && t.pianoRange === 'mobile') t.pianoRange = 'medium';
      }
    }

    loadNextTrainingPrompt();
  }

  function finishTrainingSession() {
    const t = modState.training;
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

  function recordTrainingAttempt(itemKey, label, tipo, ok) {
    const t = modState.training;
    t.respondidas += 1;
    if (ok) {
      t.acertos += 1;
      t.streak += 1;
    } else {
      t.errosCount += 1;
      t.streak = 0;
      t.missedItems.push({ itemKey, label, tipo });
    }
    if (typeof window !== 'undefined' && typeof window.registrarTreinoResultado === 'function') {
      window.registrarTreinoResultado({ itemKey, label, tipo, ok });
    }
  }

  function evaluateKeyboardAnswer(pressedMidi, keyElOrNull, source = 'pointer') {
    const t = modState.training;
    if (!t.currentPrompt || t.currentPrompt.kind !== 'nota' || t.isAdvancing || t.ended) return;

    const target = t.currentPrompt;
    t.isAdvancing = true;

    const ok = pressedMidi === target.midi;
    const pressedKey = ALL_KEYS.find(k => k.midi === pressedMidi);
    const targetKey = ALL_KEYS.find(k => k.midi === target.midi);

    recordTrainingAttempt(target.itemKey, target.asciiName, 'nota', ok);

    if (keyElOrNull) {
      keyElOrNull.classList.add(ok ? 'key-correct-flash' : 'key-wrong-flash');
      setTimeout(() => keyElOrNull.classList.remove('key-correct-flash', 'key-wrong-flash'), 700);
    }

    if (ok) {
      t.lastFeedback = {
        ok: true,
        text: `Correto! Você tocou ${target.prettyName} (${target.solfegeName}) — MIDI ${target.midi}${source === 'midi' ? ' via Piano MIDI' : ''}.`
      };
    } else {
      let octaveDiag = '';
      if (pressedKey && targetKey && pressedKey.semitone === targetKey.semitone) {
        const octDiff = targetKey.octave - pressedKey.octave;
        if (octDiff > 0) {
          octaveDiag = ` Você tocou ${pressedKey.fullNameSharp} (${pressedKey.fullSolfegeSharp}), mas a nota pedida é ${target.prettyName} (${octDiff} oitava${octDiff > 1 ? 's' : ''} acima / à direita).`;
        } else if (octDiff < 0) {
          const abs = Math.abs(octDiff);
          octaveDiag = ` Você tocou ${pressedKey.fullNameSharp} (${pressedKey.fullSolfegeSharp}), mas a nota pedida é ${target.prettyName} (${abs} oitava${abs > 1 ? 's' : ''} abaixo / à esquerda).`;
        }
      } else if (pressedKey) {
        octaveDiag = ` Você tocou ${pressedKey.fullNameSharp} (${pressedKey.fullSolfegeSharp}).`;
      }

      t.lastFeedback = {
        ok: false,
        text: `Incorreto.${octaveDiag} A tecla correta era ${target.prettyName} (${target.solfegeName} · MIDI ${target.midi}).`
      };

      const root = modState.activeTrainingRoot;
      if (root) {
        const correctEl = root.querySelector(`.piano-key[data-midi="${target.midi}"]`);
        if (correctEl) {
          correctEl.classList.add('highlight-sounding');
          try { correctEl.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' }); } catch (e) {}
          setTimeout(() => correctEl.classList.remove('highlight-sounding'), 1300);
        }
      }
    }

    renderTrainingFeedbackAndHud();
    t.advanceTimer = setTimeout(() => {
      loadNextTrainingPrompt();
    }, 1350);
  }

  function evaluateEscritaAnswer() {
    const t = modState.training;
    if (!t.currentPrompt || t.currentPrompt.kind !== 'nota' || t.isAdvancing || t.ended) return;

    const target = t.currentPrompt;
    t.isAdvancing = true;

    const placed = resolveNoteFromStepAndKey(
      t.placedStep,
      t.placedAcc,
      target.keySigId,
      target.keySigAffectsNotes
    );

    const ok = (placed.midi === target.midi && placed.step === target.step);
    recordTrainingAttempt(target.itemKey, target.asciiName, 'nota', ok);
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
    if (!t.currentPrompt || t.currentPrompt.kind !== 'armadura' || t.isAdvancing || t.ended) return;

    const p = t.currentPrompt;
    t.isAdvancing = true;

    let ok = false;
    let correctText = '';
    const k = p.tonality;
    const accDetails = k.accCount === 0 ? 'sem acidentes' : `${k.accCount} ${k.accType === '#' ? (k.accCount === 1 ? 'sustenido' : 'sustenidos') : (k.accCount === 1 ? 'bemol' : 'bemóis')}: ${k.accNotes.join(', ')}`;

    if (p.subMode === 'armadura_para_tonalidade') {
      ok = (choiceId === k.id);
      correctText = `${k.name} (${k.nameEn}) — ${accDetails}.`;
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
    if (!t.currentPrompt || t.currentPrompt.kind !== 'armadura' || t.isAdvancing || t.ended) return;

    const k = t.currentPrompt.tonality;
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
    const pct = t.respondidas > 0 ? Math.round((t.acertos / t.respondidas) * 100) : 0;

    if (hudProgress) {
      hudProgress.textContent = t.sessionLength === 'unlimited'
        ? `Nota ${t.respondidas + (t.isAdvancing ? 0 : 1)} (Ilimitada)`
        : `Nota ${Math.min(t.respondidas + (t.isAdvancing ? 0 : 1), t.sessionLength)} de ${t.sessionLength}`;
    }
    if (hudHits) hudHits.textContent = String(t.acertos);
    if (hudErrors) hudErrors.textContent = String(t.errosCount);
    if (hudPct) hudPct.textContent = `${pct}%`;

    const fbBox = root.querySelector('[data-role="training-feedback"]');
    if (fbBox && t.lastFeedback) {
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

      if (t.missedItems.length > 0) {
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
      btnDrill.addEventListener('click', () => startTrainingSession({ focusErrors: true }));

      const btnNotebook = document.createElement('a');
      btnNotebook.href = '#/erros';
      btnNotebook.className = 'btn fantasma';
      btnNotebook.textContent = 'Ver Caderno de Erros';

      actions.appendChild(btnNew);
      actions.appendChild(btnDrill);
      actions.appendChild(btnNotebook);
      summary.appendChild(actions);

      stage.appendChild(summary);
      return;
    }

    // 2. Active Session HUD
    const pct = t.respondidas > 0 ? Math.round((t.acertos / t.respondidas) * 100) : 0;
    const progressLabel = t.sessionLength === 'unlimited'
      ? `Nota ${t.respondidas + 1} (Ilimitada)`
      : `Nota ${Math.min(t.respondidas + 1, t.sessionLength)} de ${t.sessionLength}`;

    const hud = document.createElement('div');
    hud.className = 'treino-hud';
    hud.innerHTML = `
      <div class="treino-hud-stats">
        <div class="treino-hud-stat"><small>Progresso</small><strong data-role="hud-progress">${progressLabel}</strong></div>
        <div class="treino-hud-stat"><small>Acertos</small><strong data-role="hud-hits">${t.acertos}</strong></div>
        <div class="treino-hud-stat"><small>Erros</small><strong data-role="hud-errors">${t.errosCount}</strong></div>
        <div class="treino-hud-stat"><small>Precisão</small><strong data-role="hud-pct">${pct}%</strong></div>
        ${t.focusErrors ? `<span class="chip chip-erro">Foco nos mais errados</span>` : ''}
      </div>
      <button id="btnEndTrainingSession" type="button" class="btn pequeno perigo">Encerrar</button>
    `;
    hud.querySelector('#btnEndTrainingSession').addEventListener('click', finishTrainingSession);
    stage.appendChild(hud);

    const p = t.currentPrompt;
    if (!p) return;

    // 3. Prompt Card
    const card = document.createElement('div');
    card.className = 'treino-prompt-card';

    if (t.mode === 'teclado') {
      const clefLabel = t.clef === 'treble' ? 'Clave de Sol' : (t.clef === 'bass' ? 'Clave de Fá' : 'Ambas as Claves');
      const keyInfo = TONALITIES.find(k => k.id === p.keySigId);
      const keyLabel = (p.keySigAffectsNotes && p.accCount > 0 && keyInfo)
        ? ` · Armadura ativa: ${keyInfo.name}`
        : '';
      const inactiveKeyNote = (!p.keySigAffectsNotes && t.keySigMode !== 'c-major' && keyInfo)
        ? `<p class="nota" style="text-align:center;margin:0;">Armadura (${keyInfo.name}) inativa para acidentes: pauta exibida sem acidentes fixos na clave.</p>`
        : '';

      card.innerHTML = `
        <p style="font-weight:700;text-align:center;margin:0;">Toque no teclado (ou no piano MIDI) a nota exibida na pauta (${clefLabel}${keyLabel}):</p>
        ${inactiveKeyNote}
        <div class="treino-staff-box">
          <svg data-role="trainer-staff-svg" role="img" aria-label="Nota para identificar e tocar no teclado"></svg>
        </div>
        <div class="treino-feedback" data-role="training-feedback" hidden></div>
      `;

      const staffSvg = card.querySelector('[data-role="trainer-staff-svg"]');
      const built = buildCompactStaffMarkup({
        clef: p.clef,
        accType: p.accType,
        accCount: p.accCount,
        interactive: false,
        note: { step: p.step, drawAccidental: p.drawAccidental }
      });
      staffSvg.setAttribute('viewBox', `0 0 ${built.width} ${built.height}`);
      staffSvg.innerHTML = built.html;

      if (t.lastFeedback) {
        const fb = card.querySelector('[data-role="training-feedback"]');
        fb.hidden = false;
        fb.className = `treino-feedback ${t.lastFeedback.ok ? 'ok' : 'erro'}`;
        fb.textContent = t.lastFeedback.text;
      }

      const nextRow = document.createElement('div');
      nextRow.className = 'linha-botoes';
      nextRow.style.justifyContent = 'center';
      const nextBtn = document.createElement('button');
      nextBtn.type = 'button';
      nextBtn.className = 'btn pequeno fantasma';
      nextBtn.textContent = 'Pular / Próxima Nota ➔';
      nextBtn.addEventListener('click', loadNextTrainingPrompt);
      nextRow.appendChild(nextBtn);
      card.appendChild(nextRow);
      stage.appendChild(card);

      // Scrollable / Draggable Piano Keyboard for Training
      const dock = buildToolPianoDock({
        mode: 'training',
        range: t.pianoRange,
        labelFormat: t.labelFormat,
        showLabels: t.showKeyLabels,
        onRangeChange: (nr) => { t.pianoRange = nr; startTrainingSession({ focusErrors: t.focusErrors }); },
        onFormatChange: (fmt) => { t.labelFormat = fmt; renderTrainingActiveDOM(); },
        onToggleLabels: () => {
          t.showKeyLabels = !t.showKeyLabels;
          setCfgFlag('showKeyLabels', t.showKeyLabels);
          renderTrainingActiveDOM();
        },
        onKeyActivated: (key, keyEl, src) => {
          audio.playNote(key.freq);
          evaluateKeyboardAnswer(key.midi, keyEl, src);
        }
      });

      renderPianoTrackKeys(dock.track, {
        mode: 'training',
        range: t.pianoRange,
        labelFormat: t.labelFormat,
        showLabels: t.showKeyLabels,
        onKeyActivated: (key, keyEl, src) => {
          audio.playNote(key.freq);
          evaluateKeyboardAnswer(key.midi, keyEl, src);
        }
      });
      stage.appendChild(dock.panel);
      setTimeout(() => centerKeyboardOnC4(dock.scrollWrap, true), 30);

    } else if (t.mode === 'escrita') {
      const clefLabel = t.clef === 'treble' ? 'Clave de Sol' : (t.clef === 'bass' ? 'Clave de Fá' : 'Ambas as Claves');
      const keyInfo = TONALITIES.find(k => k.id === p.keySigId);
      const hasActiveKeySig = t.keySigAffectsNotes && p.accCount > 0;
      const inactiveKeyNote = (!t.keySigAffectsNotes && t.keySigMode !== 'c-major' && keyInfo)
        ? `<p class="nota" style="text-align:center;margin:0;">Armadura (${keyInfo.name}) inativa para acidentes: pauta exibida sem acidentes fixos na clave.</p>`
        : '';

      card.innerHTML = `
        <p style="font-weight:700;text-align:center;margin:0;">Posicione na pauta (${clefLabel}${hasActiveKeySig && keyInfo ? ` · ${keyInfo.name}` : ''}) a nota escrita:</p>
        ${inactiveKeyNote}
        <div class="treino-target-note">${p.asciiName} <span class="nota" style="font-size:1rem;">(${p.solfegeName})</span></div>
        <div class="treino-staff-box">
          <svg data-role="escrita-staff-svg" role="img" aria-label="Pauta interativa para posicionar a nota"></svg>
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
        const built = buildCompactStaffMarkup({
          clef: p.clef,
          accType: p.accType,
          accCount: p.accCount,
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

        svg.setAttribute('viewBox', `0 0 ${built.width} ${built.height}`);
        svg.innerHTML = built.html;

        if (!t.isAdvancing) {
          const catcher = svg.querySelector('.compact-staff-catcher');
          if (catcher) {
            catcher.addEventListener('click', (e) => {
              const rect = svg.getBoundingClientRect();
              if (!rect.height) return;
              const viewY = ((e.clientY - rect.top) / rect.height) * built.height;
              const rawStep = Math.round((built.middleCY - viewY) / (built.spacing / 2));
              const bounds = getClefStepBounds(p.clef, 'medium');
              t.placedStep = Math.max(bounds.minStep - 2, Math.min(bounds.maxStep + 2, rawStep));
              renderEscritaStaff();
            });
          }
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
        t.placedStep = Math.min(20, t.placedStep + 1);
        renderEscritaStaff();
      });
      card.querySelector('[data-role="esc-down"]').addEventListener('click', () => {
        if (t.isAdvancing) return;
        t.placedStep = Math.max(-20, t.placedStep - 1);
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
          <div class="treino-target-note" style="font-size:clamp(1.4rem,4.5vw,2rem);">${k.name} <span class="nota">(${k.nameEn})</span></div>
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
          <div class="treino-target-note" style="font-size:clamp(1.4rem,4.5vw,2rem);">${k.name} <span class="nota">(${k.nameEn})</span></div>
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

  function renderTraining(container, options = {}) {
    if (!container) return;
    if (modState.training.advanceTimer) {
      clearTimeout(modState.training.advanceTimer);
      modState.training.advanceTimer = null;
    }

    modState.activeViewType = 'training';
    modState.activeTrainingRoot = container;

    const t = modState.training;
    t.showKeyLabels = getCfgFlag('showKeyLabels', true);
    if (options.initialMode) t.mode = options.initialMode;
    if (options.initialClef) t.clef = options.initialClef;
    if (typeof options.focusErrors === 'boolean') t.focusErrors = options.focusErrors;

    const wrap = document.createElement('div');
    wrap.className = 'treino-wrap';
    wrap.appendChild(buildAudioBarElement());
    wrap.appendChild(buildMidiBarElement());

    const cfgCard = document.createElement('div');
    cfgCard.className = 'treino-config-card';

    // Mode tabs
    const modeTabs = document.createElement('div');
    modeTabs.className = 'treino-mode-tabs';
    [
      { id: 'teclado', label: '🎹 Teclado (Pauta → Tecla)' },
      { id: 'escrita', label: '🎼 Escrita → Pauta' },
      { id: 'armaduras', label: '♯♭ Armaduras de Clave' }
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
    cfgCard.appendChild(modeTabs);

    const grid = document.createElement('div');
    grid.className = 'treino-controls-grid';

    // Clef selector
    const clefField = document.createElement('label');
    clefField.className = 'rotulo-campo';
    clefField.innerHTML = `<span>Clave</span>`;
    const clefSel = document.createElement('select');
    clefSel.className = 'campo';
    clefSel.setAttribute('aria-label', 'Selecionar clave');
    [
      { id: 'treble', label: 'Clave de Sol' },
      { id: 'bass', label: 'Clave de Fá' },
      { id: 'grand', label: 'Ambas em Conjunto (Pauta Dupla)' }
    ].forEach(c => {
      const o = document.createElement('option');
      o.value = c.id;
      o.textContent = c.label;
      clefSel.appendChild(o);
    });
    clefSel.value = t.clef;
    clefSel.addEventListener('change', (e) => {
      t.clef = e.target.value;
      startTrainingSession({ focusErrors: t.focusErrors });
    });
    clefField.appendChild(clefSel);
    grid.appendChild(clefField);

    // Key signature selector (for teclado / escrita)
    const keyField = document.createElement('label');
    keyField.className = 'rotulo-campo';
    keyField.dataset.role = 'cfg-key-field';
    keyField.innerHTML = `<span>Armadura de Clave</span>`;
    const keySel = document.createElement('select');
    keySel.className = 'campo';
    keySel.setAttribute('aria-label', 'Armadura de clave ativa no treino');
    const optRand = document.createElement('option');
    optRand.value = 'random';
    optRand.textContent = 'Aleatória';
    keySel.appendChild(optRand);
    TONALITIES.forEach(k => {
      const o = document.createElement('option');
      o.value = k.id;
      const accTxt = k.accCount === 0 ? '0 acidentes' : `${k.accCount}${k.accType}`;
      o.textContent = `${k.name} (${accTxt})`;
      keySel.appendChild(o);
    });
    keySel.value = t.keySigMode;
    keySel.addEventListener('change', (e) => {
      t.keySigMode = e.target.value;
      startTrainingSession({ focusErrors: t.focusErrors });
    });
    keyField.appendChild(keySel);
    grid.appendChild(keyField);

    // Armadura sub-mode selector
    const armSubField = document.createElement('label');
    armSubField.className = 'rotulo-campo';
    armSubField.dataset.role = 'cfg-arm-sub';
    armSubField.innerHTML = `<span>Vertente de Armaduras</span>`;
    const armSubSel = document.createElement('select');
    armSubSel.className = 'campo';
    armSubSel.setAttribute('aria-label', 'Vertente do treino de armaduras');
    [
      { id: 'armadura_para_tonalidade', label: 'Armadura → Tonalidade' },
      { id: 'tonalidade_para_armadura', label: 'Tonalidade → Armadura' },
      { id: 'contagem', label: 'Contagem de Sustenidos/Bemóis' }
    ].forEach(sm => {
      const o = document.createElement('option');
      o.value = sm.id;
      o.textContent = sm.label;
      armSubSel.appendChild(o);
    });
    armSubSel.value = t.armaduraSubMode;
    armSubSel.addEventListener('change', (e) => {
      t.armaduraSubMode = e.target.value;
      startTrainingSession({ focusErrors: t.focusErrors });
    });
    armSubField.appendChild(armSubSel);
    grid.appendChild(armSubField);

    // Armadura mode filter
    const armFilterField = document.createElement('label');
    armFilterField.className = 'rotulo-campo';
    armFilterField.dataset.role = 'cfg-arm-filter';
    armFilterField.innerHTML = `<span>Filtro de Tonalidades</span>`;
    const armFilterSel = document.createElement('select');
    armFilterSel.className = 'campo';
    armFilterSel.setAttribute('aria-label', 'Filtrar tonalidades maiores ou menores');
    [
      { id: 'all', label: 'Misto (Maiores e Menores)' },
      { id: 'major', label: 'Apenas Maiores' },
      { id: 'minor', label: 'Apenas Menores' }
    ].forEach(f => {
      const o = document.createElement('option');
      o.value = f.id;
      o.textContent = f.label;
      armFilterSel.appendChild(o);
    });
    armFilterSel.value = t.armaduraFilter;
    armFilterSel.addEventListener('change', (e) => {
      t.armaduraFilter = e.target.value;
      startTrainingSession({ focusErrors: t.focusErrors });
    });
    armFilterField.appendChild(armFilterSel);
    grid.appendChild(armFilterField);

    // Session length selector
    const lenField = document.createElement('label');
    lenField.className = 'rotulo-campo';
    lenField.innerHTML = `<span>Quantidade por Sessão</span>`;
    const lenSel = document.createElement('select');
    lenSel.className = 'campo';
    lenSel.setAttribute('aria-label', 'Quantidade de itens na sessão');
    [
      { val: '5', label: '5 notas / itens' },
      { val: '10', label: '10 notas / itens' },
      { val: '20', label: '20 notas / itens' },
      { val: '50', label: '50 notas / itens' },
      { val: '100', label: '100 notas / itens' },
      { val: 'unlimited', label: 'Ilimitada (até Encerrar)' }
    ].forEach(l => {
      const o = document.createElement('option');
      o.value = l.val;
      o.textContent = l.label;
      lenSel.appendChild(o);
    });
    lenSel.value = String(t.sessionLength);
    lenSel.addEventListener('change', (e) => {
      t.sessionLength = e.target.value === 'unlimited' ? 'unlimited' : parseInt(e.target.value, 10);
      startTrainingSession({ focusErrors: t.focusErrors });
    });
    lenField.appendChild(lenSel);
    grid.appendChild(lenField);

    cfgCard.appendChild(grid);

    // Checkboxes row
    const checksRow = document.createElement('div');
    checksRow.style.display = 'flex';
    checksRow.style.flexWrap = 'wrap';
    checksRow.style.gap = '0.6rem 1.2rem';
    checksRow.dataset.role = 'cfg-note-checks';

    const affectsLabel = document.createElement('label');
    affectsLabel.className = 'marcador';
    const affectsCheck = document.createElement('input');
    affectsCheck.type = 'checkbox';
    affectsCheck.id = 'chkKeySigAffectsNotes';
    affectsCheck.checked = t.keySigAffectsNotes;
    affectsCheck.addEventListener('change', (e) => {
      t.keySigAffectsNotes = !!e.target.checked;
      startTrainingSession({ focusErrors: t.focusErrors });
    });
    affectsLabel.appendChild(affectsCheck);
    affectsLabel.appendChild(document.createTextNode('Armadura altera os acidentes das notas'));

    const accLabel = document.createElement('label');
    accLabel.className = 'marcador';
    const accCheck = document.createElement('input');
    accCheck.type = 'checkbox';
    accCheck.id = 'chkIncludeAccidentals';
    accCheck.checked = t.includeAccidentals;
    accCheck.addEventListener('change', (e) => {
      t.includeAccidentals = !!e.target.checked;
      startTrainingSession({ focusErrors: t.focusErrors });
    });
    accLabel.appendChild(accCheck);
    accLabel.appendChild(document.createTextNode('Incluir acidentes cromáticos (♯ / ♭)'));

    checksRow.appendChild(affectsLabel);
    checksRow.appendChild(accLabel);
    cfgCard.appendChild(checksRow);

    // Session Action Buttons
    const actionRow = document.createElement('div');
    actionRow.className = 'linha-botoes';
    actionRow.style.margin = '0';

    const startBtn = document.createElement('button');
    startBtn.type = 'button';
    startBtn.className = 'btn pequeno primario';
    startBtn.textContent = 'Reiniciar Sessão';
    startBtn.addEventListener('click', () => startTrainingSession({ focusErrors: false }));

    const drillBtn = document.createElement('button');
    drillBtn.type = 'button';
    drillBtn.className = 'btn pequeno fantasma';
    drillBtn.textContent = 'Focar nas Mais Erradas';
    drillBtn.addEventListener('click', () => startTrainingSession({ focusErrors: true }));

    actionRow.appendChild(startBtn);
    actionRow.appendChild(drillBtn);
    cfgCard.appendChild(actionRow);

    wrap.appendChild(cfgCard);

    const stage = document.createElement('div');
    stage.dataset.role = 'training-stage';
    wrap.appendChild(stage);

    container.innerHTML = '';
    container.appendChild(wrap);

    const syncConfigVisibility = () => {
      const isArm = t.mode === 'armaduras';
      modeTabs.querySelectorAll('.quiz-mode-btn').forEach(b => b.classList.toggle('active', b.dataset.tmode === t.mode));
      keyField.hidden = isArm;
      checksRow.hidden = isArm;
      armSubField.hidden = !isArm;
      armFilterField.hidden = !isArm || t.armaduraSubMode !== 'armadura_para_tonalidade';
    };

    syncConfigVisibility();
    startTrainingSession({ focusErrors: t.focusErrors });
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
        showKeyLabels: modState.tool.showKeyLabels
      },
      training: {
        mode: t.mode,
        clef: t.clef,
        keySigMode: t.keySigMode,
        keySigAffectsNotes: t.keySigAffectsNotes,
        includeAccidentals: t.includeAccidentals,
        armaduraSubMode: t.armaduraSubMode,
        armaduraFilter: t.armaduraFilter,
        sessionLength: t.sessionLength,
        focusErrors: t.focusErrors,
        respondidas: t.respondidas,
        acertos: t.acertos,
        errosCount: t.errosCount,
        ended: t.ended,
        isAdvancing: t.isAdvancing,
        showKeyLabels: t.showKeyLabels,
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
    initMidi,
    handleMidiMessage,
    getMidiStatus,
    getState,
    cleanup
  };
})();
'''
