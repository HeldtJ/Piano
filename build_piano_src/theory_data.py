"""Music Theory Data & Repertoire for Piano Application
Contains:
- 88 piano keys definition with full enharmonics (# and b), C4 = MIDI 60 = Dó central
- 24 Tonalities (12 Major + 12 Minor) with scale notes, solfege, triads, tetrads, harmonic functions, cadences
- Repertoire measures with octave transpositions (Für Elise, Chopin Nocturne, Debussy, Satie, Chopin Prelude)
- 21 enharmonic chord roots x 16 chord qualities + tertian chord builder
- Hardened enharmonic pitch, scale sequence, key signature alteration, and cadence chord resolvers
"""

JS_THEORY_DATA = r'''
  /* ==========================================================================
     1. COMPLETE MUSIC THEORY ENGINE & DICTIONARIES
     ========================================================================== */
  const NOTE_NAMES_SHARP = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  const NOTE_NAMES_FLAT  = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'];

  const SOLFEGE_SHARP = ['Dó', 'Dó#', 'Ré', 'Ré#', 'Mi', 'Fá', 'Fá#', 'Sol', 'Sol#', 'Lá', 'Lá#', 'Si'];
  const SOLFEGE_FLAT  = ['Dó', 'Réb', 'Ré', 'Mib', 'Mi', 'Fá', 'Solb', 'Sol', 'Láb', 'Lá', 'Sib', 'Si'];

  const DIATONIC_OFFSETS = { 'C': 0, 'D': 1, 'E': 2, 'F': 3, 'G': 4, 'A': 5, 'B': 6 };
  const SHARP_ORDER = ['F', 'C', 'G', 'D', 'A', 'E', 'B'];
  const FLAT_ORDER  = ['B', 'E', 'A', 'D', 'G', 'C', 'F'];

  const SEMITONE_MAP = [
    { isBlack: false, sharpLetter: 'C', flatLetter: 'C', sharpOffset: 0, flatOffset: 0, sharpName: 'C',  flatName: 'C',  sharpSolf: 'Dó',  flatSolf: 'Dó' },
    { isBlack: true,  sharpLetter: 'C', flatLetter: 'D', sharpOffset: 0, flatOffset: 1, sharpName: 'C#', flatName: 'Db', sharpSolf: 'Dó#', flatSolf: 'Réb' },
    { isBlack: false, sharpLetter: 'D', flatLetter: 'D', sharpOffset: 1, flatOffset: 1, sharpName: 'D',  flatName: 'D',  sharpSolf: 'Ré',  flatSolf: 'Ré' },
    { isBlack: true,  sharpLetter: 'D', flatLetter: 'E', sharpOffset: 1, flatOffset: 2, sharpName: 'D#', flatName: 'Eb', sharpSolf: 'Ré#', flatSolf: 'Mib' },
    { isBlack: false, sharpLetter: 'E', flatLetter: 'E', sharpOffset: 2, flatOffset: 2, sharpName: 'E',  flatName: 'E',  sharpSolf: 'Mi',  flatSolf: 'Mi' },
    { isBlack: false, sharpLetter: 'F', flatLetter: 'F', sharpOffset: 3, flatOffset: 3, sharpName: 'F',  flatName: 'F',  sharpSolf: 'Fá',  flatSolf: 'Fá' },
    { isBlack: true,  sharpLetter: 'F', flatLetter: 'G', sharpOffset: 3, flatOffset: 4, sharpName: 'F#', flatName: 'Gb', sharpSolf: 'Fá#', flatSolf: 'Solb' },
    { isBlack: false, sharpLetter: 'G', flatLetter: 'G', sharpOffset: 4, flatOffset: 4, sharpName: 'G',  flatName: 'G',  sharpSolf: 'Sol', flatSolf: 'Sol' },
    { isBlack: true,  sharpLetter: 'G', flatLetter: 'A', sharpOffset: 4, flatOffset: 5, sharpName: 'G#', flatName: 'Ab', sharpSolf: 'Sol#', flatSolf: 'Láb' },
    { isBlack: false, sharpLetter: 'A', flatLetter: 'A', sharpOffset: 5, flatOffset: 5, sharpName: 'A',  flatName: 'A',  sharpSolf: 'Lá',  flatSolf: 'Lá' },
    { isBlack: true,  sharpLetter: 'A', flatLetter: 'B', sharpOffset: 5, flatOffset: 6, sharpName: 'A#', flatName: 'Bb', sharpSolf: 'Lá#', flatSolf: 'Sib' },
    { isBlack: false, sharpLetter: 'B', flatLetter: 'B', sharpOffset: 6, flatOffset: 6, sharpName: 'B',  flatName: 'B',  sharpSolf: 'Si',  flatSolf: 'Si' }
  ];

  function build88Keys() {
    const keys = [];
    for (let midi = 21; midi <= 108; midi++) {
      const semitone = midi % 12;
      const octave = Math.floor(midi / 12) - 1;
      const info = SEMITONE_MAP[semitone];
      const freq = 440 * Math.pow(2, (midi - 69) / 12);

      const isMiddleC = midi === 60; // C4 (Dó central)

      keys.push({
        midi,
        octave,
        semitone,
        isBlack: info.isBlack,
        isMiddleC,
        freq,
        sharpName: info.sharpName,
        flatName: info.flatName,
        sharpSolfege: info.sharpSolf,
        flatSolfege: info.flatSolf,
        sharpLetter: info.sharpLetter,
        flatLetter: info.flatLetter,
        sharpOffset: info.sharpOffset,
        flatOffset: info.flatOffset,
        fullNameSharp: `${info.sharpName}${octave}`,
        fullNameFlat: `${info.flatName}${octave}`,
        fullSolfegeSharp: `${info.sharpSolf} ${octave}`,
        fullSolfegeFlat: `${info.flatSolf} ${octave}`,
        // Default step calculation (Middle C = C4 = step 0, C3 = step -7)
        stepSharp: (octave - 4) * 7 + info.sharpOffset,
        stepFlat: (octave - 4) * 7 + info.flatOffset
      });
    }
    return keys;
  }

  const ALL_KEYS = build88Keys();

  /* ==========================================================================
     2. COMPLETE 24 TONALITIES (12 MAJOR + 12 MINOR)
     ========================================================================== */
  const TONALITIES = [
    // --- 12 MAJOR TONALITIES ---
    {
      id: 'c-major', name: 'Dó Maior', nameEn: 'C Major', type: 'major', relId: 'a-minor', relName: 'Lá menor (Am)',
      accCount: 0, accType: 'none', accNotes: [],
      scale: ['C', 'D', 'E', 'F', 'G', 'A', 'B'],
      scaleSolfege: ['Dó', 'Ré', 'Mi', 'Fá', 'Sol', 'Lá', 'Si'],
      triads: ['C', 'Dm', 'Em', 'F', 'G', 'Am', 'Bdim'],
      tetrads: ['Cmaj7', 'Dm7', 'Em7', 'Fmaj7', 'G7', 'Am7', 'Bm7(b5)'],
      cadenceChords: ['C', 'F', 'G', 'C'],
      rule: 'A escala mãe natural sem acidentes. No piano, toca-se exclusivamente nas teclas brancas.'
    },
    {
      id: 'g-major', name: 'Sol Maior', nameEn: 'G Major', type: 'major', relId: 'e-minor', relName: 'Mi menor (Em)',
      accCount: 1, accType: '#', accNotes: ['F#'],
      scale: ['G', 'A', 'B', 'C', 'D', 'E', 'F#'],
      scaleSolfege: ['Sol', 'Lá', 'Si', 'Dó', 'Ré', 'Mi', 'Fá#'],
      triads: ['G', 'Am', 'Bm', 'C', 'D', 'Em', 'F#dim'],
      tetrads: ['Gmaj7', 'Am7', 'Bm7', 'Cmaj7', 'D7', 'Em7', 'F#m7(b5)'],
      cadenceChords: ['G', 'C', 'D', 'G'],
      rule: '1 sustenido (Fá#). Macete dos sustenidos: o último sustenido é a Sensível (meio tom abaixo da tônica Sol).'
    },
    {
      id: 'd-major', name: 'Ré Maior', nameEn: 'D Major', type: 'major', relId: 'b-minor', relName: 'Si menor (Bm)',
      accCount: 2, accType: '#', accNotes: ['F#', 'C#'],
      scale: ['D', 'E', 'F#', 'G', 'A', 'B', 'C#'],
      scaleSolfege: ['Ré', 'Mi', 'Fá#', 'Sol', 'Lá', 'Si', 'Dó#'],
      triads: ['D', 'Em', 'F#m', 'G', 'A', 'Bm', 'C#dim'],
      tetrads: ['Dmaj7', 'Em7', 'F#m7', 'Gmaj7', 'A7', 'Bm7', 'C#m7(b5)'],
      cadenceChords: ['D', 'G', 'A', 'D'],
      rule: '2 sustenidos (Fá#, Dó#). O último sustenido é Dó#; meio tom acima encontramos a tônica Ré.'
    },
    {
      id: 'a-major', name: 'Lá Maior', nameEn: 'A Major', type: 'major', relId: 'f-sharp-minor', relName: 'Fá# menor (F#m)',
      accCount: 3, accType: '#', accNotes: ['F#', 'C#', 'G#'],
      scale: ['A', 'B', 'C#', 'D', 'E', 'F#', 'G#'],
      scaleSolfege: ['Lá', 'Si', 'Dó#', 'Ré', 'Mi', 'Fá#', 'Sol#'],
      triads: ['A', 'Bm', 'C#m', 'D', 'E', 'F#m', 'G#dim'],
      tetrads: ['Amaj7', 'Bm7', 'C#m7', 'Dmaj7', 'E7', 'F#m7', 'G#m7(b5)'],
      cadenceChords: ['A', 'D', 'E', 'A'],
      rule: '3 sustenidos (Fá#, Dó#, Sol#). O último sustenido é Sol#; meio tom acima encontramos a tônica Lá.'
    },
    {
      id: 'e-major', name: 'Mi Maior', nameEn: 'E Major', type: 'major', relId: 'c-sharp-minor', relName: 'Dó# menor (C#m)',
      accCount: 4, accType: '#', accNotes: ['F#', 'C#', 'G#', 'D#'],
      scale: ['E', 'F#', 'G#', 'A', 'B', 'C#', 'D#'],
      scaleSolfege: ['Mi', 'Fá#', 'Sol#', 'Lá', 'Si', 'Dó#', 'Ré#'],
      triads: ['E', 'F#m', 'G#m', 'A', 'B', 'C#m', 'D#dim'],
      tetrads: ['Emaj7', 'F#m7', 'G#m7', 'Amaj7', 'B7', 'C#m7', 'D#m7(b5)'],
      cadenceChords: ['E', 'A', 'B', 'E'],
      rule: '4 sustenidos (Fá#, Dó#, Sol#, Ré#). O último sustenido é Ré#; meio tom acima é Mi.'
    },
    {
      id: 'b-major', name: 'Si Maior', nameEn: 'B Major', type: 'major', relId: 'g-sharp-minor', relName: 'Sol# menor (G#m)',
      accCount: 5, accType: '#', accNotes: ['F#', 'C#', 'G#', 'D#', 'A#'],
      scale: ['B', 'C#', 'D#', 'E', 'F#', 'G#', 'A#'],
      scaleSolfege: ['Si', 'Dó#', 'Ré#', 'Mi', 'Fá#', 'Sol#', 'Lá#'],
      triads: ['B', 'C#m', 'D#m', 'E', 'F#', 'G#m', 'A#dim'],
      tetrads: ['Bmaj7', 'C#m7', 'D#m7', 'Emaj7', 'F#7', 'G#m7', 'A#m7(b5)'],
      cadenceChords: ['B', 'E', 'F#', 'B'],
      rule: '5 sustenidos. Ocupa todas as 5 teclas pretas do piano! Apenas Si e Mi são tocadas nas brancas.'
    },
    {
      id: 'f-sharp-major', name: 'Fá# Maior', nameEn: 'F# Major', type: 'major', relId: 'd-sharp-minor', relName: 'Ré# menor (D#m)',
      accCount: 6, accType: '#', accNotes: ['F#', 'C#', 'G#', 'D#', 'A#', 'E#'],
      scale: ['F#', 'G#', 'A#', 'B', 'C#', 'D#', 'E#'],
      scaleSolfege: ['Fá#', 'Sol#', 'Lá#', 'Si', 'Dó#', 'Ré#', 'Mi#'],
      triads: ['F#', 'G#m', 'A#m', 'B', 'C#', 'D#m', 'E#dim'],
      tetrads: ['F#maj7', 'G#m7', 'A#m7', 'Bmaj7', 'C#7', 'D#m7', 'E#m7(b5)'],
      cadenceChords: ['F#', 'B', 'C#', 'F#'],
      rule: '6 sustenidos (inclui Mi#, que soa no piano na tecla física do Fá). Enarmônica exata de Solb Maior.'
    },
    {
      id: 'd-flat-major', name: 'Réb Maior', nameEn: 'Db Major', type: 'major', relId: 'b-flat-minor', relName: 'Sib menor (Bbm)',
      accCount: 5, accType: 'b', accNotes: ['Bb', 'Eb', 'Ab', 'Db', 'Gb'],
      scale: ['Db', 'Eb', 'F', 'Gb', 'Ab', 'Bb', 'C'],
      scaleSolfege: ['Réb', 'Mib', 'Fá', 'Solb', 'Láb', 'Sib', 'Dó'],
      triads: ['Db', 'Ebm', 'Fm', 'Gb', 'Ab', 'Bbm', 'Cdim'],
      tetrads: ['Dbmaj7', 'Ebm7', 'Fm7', 'Gbmaj7', 'Ab7', 'Bbm7', 'Cm7(b5)'],
      cadenceChords: ['Db', 'Gb', 'Ab', 'Db'],
      rule: '5 bemóis. Macete dos bemóis: o PENÚLTIMO bemol da armadura (Réb) é o nome da tonalidade!'
    },
    {
      id: 'a-flat-major', name: 'Láb Maior', nameEn: 'Ab Major', type: 'major', relId: 'f-minor', relName: 'Fá menor (Fm)',
      accCount: 4, accType: 'b', accNotes: ['Bb', 'Eb', 'Ab', 'Db'],
      scale: ['Ab', 'Bb', 'C', 'Db', 'Eb', 'F', 'G'],
      scaleSolfege: ['Láb', 'Sib', 'Dó', 'Réb', 'Mib', 'Fá', 'Sol'],
      triads: ['Ab', 'Bbm', 'Cm', 'Db', 'Eb', 'Fm', 'Gdim'],
      tetrads: ['Abmaj7', 'Bbm7', 'Cm7', 'Dbmaj7', 'Eb7', 'Fm7', 'Gm7(b5)'],
      cadenceChords: ['Ab', 'Db', 'Eb', 'Ab'],
      rule: '4 bemóis (Sib, Mib, Láb, Réb). O penúltimo bemol é Láb = Tonalidade de Láb Maior!'
    },
    {
      id: 'e-flat-major', name: 'Mib Maior', nameEn: 'Eb Major', type: 'major', relId: 'c-minor', relName: 'Dó menor (Cm)',
      accCount: 3, accType: 'b', accNotes: ['Bb', 'Eb', 'Ab'],
      scale: ['Eb', 'F', 'G', 'Ab', 'Bb', 'C', 'D'],
      scaleSolfege: ['Mib', 'Fá', 'Sol', 'Láb', 'Sib', 'Dó', 'Ré'],
      triads: ['Eb', 'Fm', 'Gm', 'Ab', 'Bb', 'Cm', 'Ddim'],
      tetrads: ['Ebmaj7', 'Fm7', 'Gm7', 'Abmaj7', 'Bb7', 'Cm7', 'Dm7(b5)'],
      cadenceChords: ['Eb', 'Ab', 'Bb', 'Eb'],
      rule: '3 bemóis (Sib, Mib, Láb). O penúltimo bemol é Mib = Tonalidade de Mib Maior!'
    },
    {
      id: 'b-flat-major', name: 'Sib Maior', nameEn: 'Bb Major', type: 'major', relId: 'g-minor', relName: 'Sol menor (Gm)',
      accCount: 2, accType: 'b', accNotes: ['Bb', 'Eb'],
      scale: ['Bb', 'C', 'D', 'Eb', 'F', 'G', 'A'],
      scaleSolfege: ['Sib', 'Dó', 'Ré', 'Mib', 'Fá', 'Sol', 'Lá'],
      triads: ['Bb', 'Cm', 'Dm', 'Eb', 'F', 'Gm', 'Adim'],
      tetrads: ['Bbmaj7', 'Cm7', 'Dm7', 'Ebmaj7', 'F7', 'Gm7', 'Am7(b5)'],
      cadenceChords: ['Bb', 'Eb', 'F', 'Bb'],
      rule: '2 bemóis (Sib, Mib). O penúltimo bemol é Sib = Tonalidade de Sib Maior!'
    },
    {
      id: 'f-major', name: 'Fá Maior', nameEn: 'F Major', type: 'major', relId: 'd-minor', relName: 'Ré menor (Dm)',
      accCount: 1, accType: 'b', accNotes: ['Bb'],
      scale: ['F', 'G', 'A', 'Bb', 'C', 'D', 'E'],
      scaleSolfege: ['Fá', 'Sol', 'Lá', 'Sib', 'Dó', 'Ré', 'Mi'],
      triads: ['F', 'Gm', 'Am', 'Bb', 'C', 'Dm', 'Edim'],
      tetrads: ['Fmaj7', 'Gm7', 'Am7', 'Bbmaj7', 'C7', 'Dm7', 'Em7(b5)'],
      cadenceChords: ['F', 'Bb', 'C', 'F'],
      rule: '1 bemol (Sib). Memorize: Fá Maior é a única tonalidade de bemol que não traz "b" no próprio nome.'
    },

    // --- 12 MINOR TONALITIES (RELATIVAS MENORES) ---
    {
      id: 'a-minor', name: 'Lá menor', nameEn: 'A Minor', type: 'minor', relId: 'c-major', relName: 'Dó Maior (C)',
      accCount: 0, accType: 'none', accNotes: [],
      scale: ['A', 'B', 'C', 'D', 'E', 'F', 'G'],
      scaleHarmonic: ['A', 'B', 'C', 'D', 'E', 'F', 'G#'],
      scaleSolfege: ['Lá', 'Si', 'Dó', 'Ré', 'Mi', 'Fá', 'Sol'],
      triads: ['Am', 'Bdim', 'C', 'Dm', 'E', 'F', 'G#dim'],
      tetrads: ['Am7', 'Bm7(b5)', 'Cmaj7', 'Dm7', 'E7', 'Fmaj7', 'G#dim7'],
      cadenceChords: ['Am', 'Dm', 'E', 'Am'],
      rule: 'Relativa de Dó Maior (mesma armadura, 0 acidentes). Na escala harmônica eleva-se o 7º grau (Sol#) para criar a sensível e o acorde dominante E7.'
    },
    {
      id: 'e-minor', name: 'Mi menor', nameEn: 'E Minor', type: 'minor', relId: 'g-major', relName: 'Sol Maior (G)',
      accCount: 1, accType: '#', accNotes: ['F#'],
      scale: ['E', 'F#', 'G', 'A', 'B', 'C', 'D'],
      scaleHarmonic: ['E', 'F#', 'G', 'A', 'B', 'C', 'D#'],
      scaleSolfege: ['Mi', 'Fá#', 'Sol', 'Lá', 'Si', 'Dó', 'Ré'],
      triads: ['Em', 'F#dim', 'G', 'Am', 'B', 'C', 'D#dim'],
      tetrads: ['Em7', 'F#m7(b5)', 'Gmaj7', 'Am7', 'B7', 'Cmaj7', 'D#dim7'],
      cadenceChords: ['Em', 'Am', 'B', 'Em'],
      rule: 'Relativa de Sol Maior (1 sustenido: Fá#). 7º grau elevado na harmônica: Ré# gerando o dominante B7.'
    },
    {
      id: 'b-minor', name: 'Si menor', nameEn: 'B Minor', type: 'minor', relId: 'd-major', relName: 'Ré Maior (D)',
      accCount: 2, accType: '#', accNotes: ['F#', 'C#'],
      scale: ['B', 'C#', 'D', 'E', 'F#', 'G', 'A'],
      scaleHarmonic: ['B', 'C#', 'D', 'E', 'F#', 'G', 'A#'],
      scaleSolfege: ['Si', 'Dó#', 'Ré', 'Mi', 'Fá#', 'Sol', 'Lá'],
      triads: ['Bm', 'C#dim', 'D', 'Em', 'F#', 'G', 'A#dim'],
      tetrads: ['Bm7', 'C#m7(b5)', 'Dmaj7', 'Em7', 'F#7', 'Gmaj7', 'A#dim7'],
      cadenceChords: ['Bm', 'Em', 'F#', 'Bm'],
      rule: 'Relativa de Ré Maior (2 sustenidos: Fá#, Dó#). Sensível harmônica Lá# gera o dominante F#7.'
    },
    {
      id: 'f-sharp-minor', name: 'Fá# menor', nameEn: 'F# Minor', type: 'minor', relId: 'a-major', relName: 'Lá Maior (A)',
      accCount: 3, accType: '#', accNotes: ['F#', 'C#', 'G#'],
      scale: ['F#', 'G#', 'A', 'B', 'C#', 'D', 'E'],
      scaleHarmonic: ['F#', 'G#', 'A', 'B', 'C#', 'D', 'E#'],
      scaleSolfege: ['Fá#', 'Sol#', 'Lá', 'Si', 'Dó#', 'Ré', 'Mi'],
      triads: ['F#m', 'G#dim', 'A', 'Bm', 'C#', 'D', 'E#dim'],
      tetrads: ['F#m7', 'G#m7(b5)', 'Amaj7', 'Bm7', 'C#7', 'Dmaj7', 'E#dim7'],
      cadenceChords: ['F#m', 'Bm', 'C#', 'F#m'],
      rule: 'Relativa de Lá Maior (3 sustenidos: Fá#, Dó#, Sol#). Sensível Mi# (tecla do Fá) gera o dominante C#7.'
    },
    {
      id: 'c-sharp-minor', name: 'Dó# menor', nameEn: 'C# Minor', type: 'minor', relId: 'e-major', relName: 'Mi Maior (E)',
      accCount: 4, accType: '#', accNotes: ['F#', 'C#', 'G#', 'D#'],
      scale: ['C#', 'D#', 'E', 'F#', 'G#', 'A', 'B'],
      scaleHarmonic: ['C#', 'D#', 'E', 'F#', 'G#', 'A', 'B#'],
      scaleSolfege: ['Dó#', 'Ré#', 'Mi', 'Fá#', 'Sol#', 'Lá', 'Si'],
      triads: ['C#m', 'D#dim', 'E', 'F#m', 'G#', 'A', 'B#dim'],
      tetrads: ['C#m7', 'D#m7(b5)', 'Emaj7', 'F#m7', 'G#7', 'Amaj7', 'B#dim7'],
      cadenceChords: ['C#m', 'F#m', 'G#', 'C#m'],
      rule: 'Famosa pela Sonata ao Luar de Beethoven. 4 sustenidos. Sensível Si# (tecla do Dó natural) gera o dominante G#7.'
    },
    {
      id: 'g-sharp-minor', name: 'Sol# menor', nameEn: 'G# Minor', type: 'minor', relId: 'b-major', relName: 'Si Maior (B)',
      accCount: 5, accType: '#', accNotes: ['F#', 'C#', 'G#', 'D#', 'A#'],
      scale: ['G#', 'A#', 'B', 'C#', 'D#', 'E', 'F#'],
      scaleHarmonic: ['G#', 'A#', 'B', 'C#', 'D#', 'E', 'F##'],
      scaleSolfege: ['Sol#', 'Lá#', 'Si', 'Dó#', 'Ré#', 'Mi', 'Fá#'],
      triads: ['G#m', 'A#dim', 'B', 'C#m', 'D#', 'E', 'F##dim'],
      tetrads: ['G#m7', 'A#m7(b5)', 'Bmaj7', 'C#m7', 'D#7', 'Emaj7', 'F##dim7'],
      cadenceChords: ['G#m', 'C#m', 'D#', 'G#m'],
      rule: 'Relativa de Si Maior (5 sustenidos). Famosa em La Campanella de Liszt. Dominante D#7.'
    },
    {
      id: 'd-sharp-minor', name: 'Ré# menor', nameEn: 'D# Minor', type: 'minor', relId: 'f-sharp-major', relName: 'Fá# Maior (F#)',
      accCount: 6, accType: '#', accNotes: ['F#', 'C#', 'G#', 'D#', 'A#', 'E#'],
      scale: ['D#', 'E#', 'F#', 'G#', 'A#', 'B', 'C#'],
      scaleHarmonic: ['D#', 'E#', 'F#', 'G#', 'A#', 'B', 'C##'],
      scaleSolfege: ['Ré#', 'Mi#', 'Fá#', 'Sol#', 'Lá#', 'Si', 'Dó#'],
      triads: ['D#m', 'E#dim', 'F#', 'G#m', 'A#', 'B', 'C##dim'],
      tetrads: ['D#m7', 'E#m7(b5)', 'F#maj7', 'G#m7', 'A#7', 'Bmaj7', 'C##dim7'],
      cadenceChords: ['D#m', 'G#m', 'A#', 'D#m'],
      rule: 'Relativa de Fá# Maior (6 sustenidos). Famosa no Estudo Op. 8 No. 12 de Scriabin. Enarmônica de Mib menor.'
    },
    {
      id: 'b-flat-minor', name: 'Sib menor', nameEn: 'Bb Minor', type: 'minor', relId: 'd-flat-major', relName: 'Réb Maior (Db)',
      accCount: 5, accType: 'b', accNotes: ['Bb', 'Eb', 'Ab', 'Db', 'Gb'],
      scale: ['Bb', 'C', 'Db', 'Eb', 'F', 'Gb', 'Ab'],
      scaleHarmonic: ['Bb', 'C', 'Db', 'Eb', 'F', 'Gb', 'A'],
      scaleSolfege: ['Sib', 'Dó', 'Réb', 'Mib', 'Fá', 'Solb', 'Láb'],
      triads: ['Bbm', 'Cdim', 'Db', 'Ebm', 'F', 'Gb', 'Adim'],
      tetrads: ['Bbm7', 'Cm7(b5)', 'Dbmaj7', 'Ebm7', 'F7', 'Gbmaj7', 'Adim7'],
      cadenceChords: ['Bbm', 'Ebm', 'F', 'Bbm'],
      rule: 'Famosa pela Marcha Fúnebre e Concerto No. 1 de Tchaikovsky. 5 bemóis. Dominante F7 com sensível Lá natural.'
    },
    {
      id: 'f-minor', name: 'Fá menor', nameEn: 'F Minor', type: 'minor', relId: 'a-flat-major', relName: 'Láb Maior (Ab)',
      accCount: 4, accType: 'b', accNotes: ['Bb', 'Eb', 'Ab', 'Db'],
      scale: ['F', 'G', 'Ab', 'Bb', 'C', 'Db', 'Eb'],
      scaleHarmonic: ['F', 'G', 'Ab', 'Bb', 'C', 'Db', 'E'],
      scaleSolfege: ['Fá', 'Sol', 'Láb', 'Sib', 'Dó', 'Réb', 'Mib'],
      triads: ['Fm', 'Gdim', 'Ab', 'Bbm', 'C', 'Db', 'Edim'],
      tetrads: ['Fm7', 'Gm7(b5)', 'Abmaj7', 'Bbm7', 'C7', 'Dbmaj7', 'Edim7'],
      cadenceChords: ['Fm', 'Bbm', 'C', 'Fm'],
      rule: 'Famosa pela Sonata Appassionata de Beethoven e Inverno de Vivaldi. 4 bemóis. Dominante C7 com sensível Mi natural.'
    },
    {
      id: 'c-minor', name: 'Dó menor', nameEn: 'C Minor', type: 'minor', relId: 'e-flat-major', relName: 'Mib Maior (Eb)',
      accCount: 3, accType: 'b', accNotes: ['Bb', 'Eb', 'Ab'],
      scale: ['C', 'D', 'Eb', 'F', 'G', 'Ab', 'Bb'],
      scaleHarmonic: ['C', 'D', 'Eb', 'F', 'G', 'Ab', 'B'],
      scaleSolfege: ['Dó', 'Ré', 'Mib', 'Fá', 'Sol', 'Láb', 'Sib'],
      triads: ['Cm', 'Ddim', 'Eb', 'Fm', 'G', 'Ab', 'Bdim'],
      tetrads: ['Cm7', 'Dm7(b5)', 'Ebmaj7', 'Fm7', 'G7', 'Abmaj7', 'Bdim7'],
      cadenceChords: ['Cm', 'Fm', 'G', 'Cm'],
      rule: 'A tonalidade trágica de Beethoven (5ª Sinfonia, Sonata Patética). 3 bemóis. Dominante G7 com sensível Si natural.'
    },
    {
      id: 'g-minor', name: 'Sol menor', nameEn: 'G Minor', type: 'minor', relId: 'b-flat-major', relName: 'Sib Maior (Bb)',
      accCount: 2, accType: 'b', accNotes: ['Bb', 'Eb'],
      scale: ['G', 'A', 'Bb', 'C', 'D', 'Eb', 'F'],
      scaleHarmonic: ['G', 'A', 'Bb', 'C', 'D', 'Eb', 'F#'],
      scaleSolfege: ['Sol', 'Lá', 'Sib', 'Dó', 'Ré', 'Mib', 'Fá'],
      triads: ['Gm', 'Adim', 'Bb', 'Cm', 'D', 'Eb', 'F#dim'],
      tetrads: ['Gm7', 'Am7(b5)', 'Bbmaj7', 'Cm7', 'D7', 'Ebmaj7', 'F#dim7'],
      cadenceChords: ['Gm', 'Cm', 'D', 'Gm'],
      rule: 'A tonalidade da melancolia em Mozart (Sinfonia 40, Balada No. 1 de Chopin). 2 bemóis. Dominante D7 com Fá#.'
    },
    {
      id: 'd-minor', name: 'Ré menor', nameEn: 'D Minor', type: 'minor', relId: 'f-major', relName: 'Fá Maior (F)',
      accCount: 1, accType: 'b', accNotes: ['Bb'],
      scale: ['D', 'E', 'F', 'G', 'A', 'Bb', 'C'],
      scaleHarmonic: ['D', 'E', 'F', 'G', 'A', 'Bb', 'C#'],
      scaleSolfege: ['Ré', 'Mi', 'Fá', 'Sol', 'Lá', 'Sib', 'Dó'],
      triads: ['Dm', 'Edim', 'F', 'Gm', 'A', 'Bb', 'C#dim'],
      tetrads: ['Dm7', 'Em7(b5)', 'Fmaj7', 'Gm7', 'A7', 'Bbmaj7', 'C#dim7'],
      cadenceChords: ['Dm', 'Gm', 'A', 'Dm'],
      rule: 'Toccata & Fuga de Bach e Requiem de Mozart. 1 bemol (Sib). Dominante A7 com sensível Dó#.'
    }
  ];

  /* ==========================================================================
     3. REPERTOIRE MEASURES WITH OCTAVE TRANSPOSITIONS (COMPASSOS REAIS)
     ========================================================================== */
  const REPERTOIRE_MEASURES = [
    {
      id: 'furelise',
      title: 'Beethoven — Für Elise (WoO 59)',
      sectionName: 'Seção Aguda Brilhante (Compasso com 8va)',
      description: 'Na reexposição dos arpejos agudos, Beethoven utiliza 8va sobre a clave de sol para evitar 4 linhas suplementares superiores.',
      shift: 1, // 8va
      timeSignature: '3/8',
      clef: 'treble',
      notes: [
        { letter: 'E', octave: 5, accidental: 'natural', solfege: 'Mi 5', duration: '16ª' },
        { letter: 'D', octave: 5, accidental: '#',       solfege: 'Ré# 5', duration: '16ª' },
        { letter: 'E', octave: 5, accidental: 'natural', solfege: 'Mi 5', duration: '16ª' },
        { letter: 'D', octave: 5, accidental: '#',       solfege: 'Ré# 5', duration: '16ª' },
        { letter: 'E', octave: 5, accidental: 'natural', solfege: 'Mi 5', duration: '16ª' },
        { letter: 'B', octave: 4, accidental: 'natural', solfege: 'Si 4', duration: '16ª' }
      ]
    },
    {
      id: 'chopin_nocturne',
      title: 'Chopin — Noturno em Mi Bemol (Op. 9 No. 2)',
      sectionName: 'Compasso 6 — Cadência Florida em 8va',
      description: 'Chopin conduz a melodia cantábile para a região extrema do piano usando a anotação 8va sobre as semicolcheias.',
      shift: 1, // 8va
      timeSignature: '12/8',
      clef: 'treble',
      notes: [
        { letter: 'B', octave: 5, accidental: 'b',       solfege: 'Sib 5', duration: 'colcheia' },
        { letter: 'C', octave: 6, accidental: 'natural', solfege: 'Dó 6', duration: '16ª' },
        { letter: 'D', octave: 6, accidental: 'natural', solfege: 'Ré 6', duration: '16ª' },
        { letter: 'E', octave: 6, accidental: 'b',       solfege: 'Mib 6', duration: 'colcheia' },
        { letter: 'F', octave: 6, accidental: 'natural', solfege: 'Fá 6', duration: '16ª' },
        { letter: 'G', octave: 6, accidental: 'natural', solfege: 'Sol 6', duration: 'colcheia' }
      ]
    },
    {
      id: 'debussy_clair',
      title: 'Debussy — Clair de Lune (Suite Bergamasque)',
      sectionName: 'Compasso 27 — Arpejo Celestial em 8va',
      description: 'Na passagem central pianíssimo, os arpejos impressionistas flutuam no registro superior do teclado indicados por 8va.',
      shift: 1, // 8va
      timeSignature: '9/8',
      clef: 'treble',
      notes: [
        { letter: 'F', octave: 5, accidental: 'natural', solfege: 'Fá 5', duration: 'colcheia' },
        { letter: 'A', octave: 5, accidental: 'b',       solfege: 'Láb 5', duration: 'colcheia' },
        { letter: 'C', octave: 6, accidental: 'natural', solfege: 'Dó 6', duration: 'colcheia' },
        { letter: 'E', octave: 6, accidental: 'b',       solfege: 'Mib 6', duration: 'colcheia' },
        { letter: 'A', octave: 6, accidental: 'b',       solfege: 'Láb 6', duration: 'semínima' }
      ]
    },
    {
      id: 'satie_gymno',
      title: 'Erik Satie — Gymnopédie No. 1',
      sectionName: 'Compassos Iniciais da Mão Esquerda (8vb)',
      description: 'Os baixos profundos e lentos da mão esquerda são indicados com 8vb para evitar acúmulo de linhas suplementares inferiores na clave de Fá.',
      shift: -1, // 8vb
      timeSignature: '3/4',
      clef: 'bass',
      notes: [
        { letter: 'G', octave: 2, accidental: 'natural', solfege: 'Sol 2', duration: 'semínima' },
        { letter: 'D', octave: 3, accidental: 'natural', solfege: 'Ré 3', duration: 'semínima' },
        { letter: 'B', octave: 3, accidental: 'natural', solfege: 'Si 3', duration: 'semínima' },
        { letter: 'D', octave: 2, accidental: 'natural', solfege: 'Ré 2', duration: 'semínima' },
        { letter: 'A', octave: 2, accidental: 'natural', solfege: 'Lá 2', duration: 'semínima' },
        { letter: 'F', octave: 3, accidental: '#',       solfege: 'Fá# 3', duration: 'semínima' }
      ]
    },
    {
      id: 'chopin_prelude20',
      title: 'Chopin — Prelúdio em Dó Menor (Op. 28 No. 20)',
      sectionName: 'Compasso com 8vb Profundo nos Graves',
      description: 'Na marcha fúnebre heroica, Chopin escreve acordes graves com 8vb sob a clave de Fá, exigindo as notas mais ressonantes do piano.',
      shift: -1, // 8vb
      timeSignature: '4/4',
      clef: 'bass',
      notes: [
        { letter: 'C', octave: 2, accidental: 'natural', solfege: 'Dó 2', duration: 'semínima' },
        { letter: 'G', octave: 2, accidental: 'natural', solfege: 'Sol 2', duration: 'semínima' },
        { letter: 'E', octave: 2, accidental: 'b',       solfege: 'Mib 2', duration: 'semínima' },
        { letter: 'C', octave: 3, accidental: 'natural', solfege: 'Dó 3', duration: 'semínima' }
      ]
    }
  ];

  /* ==========================================================================
     4. COMPLETE CHORD DICTIONARY ENGINE (ALL 21 ENHARMONIC ROOTS & QUALITIES)
     ========================================================================== */
  const CHORD_ROOTS = [
    // --- NATURAIS ---
    { id: 'C',  name: 'C',  solf: 'Dó',  letter: 'C', acc: '',   pitchClass: 0,  category: 'natural', defaultOctave: 4 },
    { id: 'D',  name: 'D',  solf: 'Ré',  letter: 'D', acc: '',   pitchClass: 2,  category: 'natural', defaultOctave: 4 },
    { id: 'E',  name: 'E',  solf: 'Mi',  letter: 'E', acc: '',   pitchClass: 4,  category: 'natural', defaultOctave: 4 },
    { id: 'F',  name: 'F',  solf: 'Fá',  letter: 'F', acc: '',   pitchClass: 5,  category: 'natural', defaultOctave: 4 },
    { id: 'G',  name: 'G',  solf: 'Sol', letter: 'G', acc: '',   pitchClass: 7,  category: 'natural', defaultOctave: 4 },
    { id: 'A',  name: 'A',  solf: 'Lá',  letter: 'A', acc: '',   pitchClass: 9,  category: 'natural', defaultOctave: 3 },
    { id: 'B',  name: 'B',  solf: 'Si',  letter: 'B', acc: '',   pitchClass: 11, category: 'natural', defaultOctave: 3 },

    // --- SUSTENIDOS (♯) ---
    { id: 'C#', name: 'C♯', solf: 'Dó♯', letter: 'C', acc: '#',  pitchClass: 1,  category: 'sharp', defaultOctave: 4 },
    { id: 'D#', name: 'D♯', solf: 'Ré♯', letter: 'D', acc: '#',  pitchClass: 3,  category: 'sharp', defaultOctave: 4 },
    { id: 'E#', name: 'E♯', solf: 'Mi♯', letter: 'E', acc: '#',  pitchClass: 5,  category: 'sharp', defaultOctave: 4 },
    { id: 'F#', name: 'F♯', solf: 'Fá♯', letter: 'F', acc: '#',  pitchClass: 6,  category: 'sharp', defaultOctave: 4 },
    { id: 'G#', name: 'G♯', solf: 'Sol♯',letter: 'G', acc: '#',  pitchClass: 8,  category: 'sharp', defaultOctave: 3 },
    { id: 'A#', name: 'A♯', solf: 'Lá♯', letter: 'A', acc: '#',  pitchClass: 10, category: 'sharp', defaultOctave: 3 },
    { id: 'B#', name: 'B♯', solf: 'Si♯', letter: 'B', acc: '#',  pitchClass: 0,  category: 'sharp', defaultOctave: 3 },

    // --- BEMÓIS (♭) ---
    { id: 'Cb', name: 'C♭', solf: 'Dó♭', letter: 'C', acc: 'b',  pitchClass: 11, category: 'flat', defaultOctave: 4 },
    { id: 'Db', name: 'D♭', solf: 'Ré♭', letter: 'D', acc: 'b',  pitchClass: 1,  category: 'flat', defaultOctave: 4 },
    { id: 'Eb', name: 'E♭', solf: 'Mi♭', letter: 'E', acc: 'b',  pitchClass: 3,  category: 'flat', defaultOctave: 4 },
    { id: 'Fb', name: 'F♭', solf: 'Fá♭', letter: 'F', acc: 'b',  pitchClass: 4,  category: 'flat', defaultOctave: 4 },
    { id: 'Gb', name: 'G♭', solf: 'Sol♭',letter: 'G', acc: 'b',  pitchClass: 6,  category: 'flat', defaultOctave: 4 },
    { id: 'Ab', name: 'A♭', solf: 'Lá♭', letter: 'A', acc: 'b',  pitchClass: 8,  category: 'flat', defaultOctave: 3 },
    { id: 'Bb', name: 'B♭', solf: 'Si♭', letter: 'B', acc: 'b',  pitchClass: 10, category: 'flat', defaultOctave: 3 }
  ];

  const CHORD_TYPES = [
    // --- TRÍADES BÁSICAS ---
    {
      id: 'major',
      symbol: '',
      displaySymbol: '',
      namePt: 'Maior',
      nameEn: 'Major',
      category: 'triad',
      formulaPt: '1 (Tônica) • 3M (Terça Maior) • 5J (Quinta Justa)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 4, label: '3M', name: 'Terça Maior' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' }
      ]
    },
    {
      id: 'minor',
      symbol: 'm',
      displaySymbol: 'm',
      namePt: 'Menor',
      nameEn: 'Minor',
      category: 'triad',
      formulaPt: '1 (Tônica) • 3m (Terça Menor) • 5J (Quinta Justa)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 3, label: '3m', name: 'Terça Menor' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' }
      ]
    },
    {
      id: 'diminished',
      symbol: 'dim',
      displaySymbol: 'dim',
      namePt: 'Diminuto',
      nameEn: 'Diminished',
      category: 'triad',
      formulaPt: '1 (Tônica) • 3m (Terça Menor) • 5dim (Quinta Diminuta)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 3, label: '3m', name: 'Terça Menor' },
        { degreeOffset: 4, semitones: 6, label: '5dim', name: 'Quinta Diminuta' }
      ]
    },
    {
      id: 'augmented',
      symbol: 'aug',
      displaySymbol: 'aug',
      namePt: 'Aumentado',
      nameEn: 'Augmented',
      category: 'triad',
      formulaPt: '1 (Tônica) • 3M (Terça Maior) • 5aum (Quinta Aumentada)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 4, label: '3M', name: 'Terça Maior' },
        { degreeOffset: 4, semitones: 8, label: '5aum', name: 'Quinta Aumentada' }
      ]
    },
    {
      id: 'sus4',
      symbol: 'sus4',
      displaySymbol: 'sus4',
      namePt: 'Suspenso 4',
      nameEn: 'Suspended 4th',
      category: 'triad',
      formulaPt: '1 (Tônica) • 4J (Quarta Justa) • 5J (Quinta Justa)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 3, semitones: 5, label: '4J', name: 'Quarta Justa' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' }
      ]
    },
    {
      id: 'sus2',
      symbol: 'sus2',
      displaySymbol: 'sus2',
      namePt: 'Suspenso 2',
      nameEn: 'Suspended 2nd',
      category: 'triad',
      formulaPt: '1 (Tônica) • 2M (Segunda Maior) • 5J (Quinta Justa)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 1, semitones: 2, label: '2M', name: 'Segunda Maior' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' }
      ]
    },

    // --- TÉTRADES COM 7ª ---
    {
      id: 'dom7',
      symbol: '7',
      displaySymbol: '7',
      namePt: '7ª Dominante',
      nameEn: 'Dominant 7th',
      category: 'seventh',
      formulaPt: '1 • 3M • 5J • 7m (Sétima Menor)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 4, label: '3M', name: 'Terça Maior' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' },
        { degreeOffset: 6, semitones: 10, label: '7m', name: 'Sétima Menor' }
      ]
    },
    {
      id: 'maj7',
      symbol: 'maj7',
      displaySymbol: 'maj7',
      namePt: '7ª Maior (7M)',
      nameEn: 'Major 7th',
      category: 'seventh',
      formulaPt: '1 • 3M • 5J • 7M (Sétima Maior)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 4, label: '3M', name: 'Terça Maior' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' },
        { degreeOffset: 6, semitones: 11, label: '7M', name: 'Sétima Maior' }
      ]
    },
    {
      id: 'min7',
      symbol: 'm7',
      displaySymbol: 'm7',
      namePt: 'Menor com 7ª',
      nameEn: 'Minor 7th',
      category: 'seventh',
      formulaPt: '1 • 3m • 5J • 7m (Sétima Menor)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 3, label: '3m', name: 'Terça Menor' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' },
        { degreeOffset: 6, semitones: 10, label: '7m', name: 'Sétima Menor' }
      ]
    },
    {
      id: 'minMaj7',
      symbol: 'm(maj7)',
      displaySymbol: 'm(maj7)',
      namePt: 'Menor com 7ª Maior',
      nameEn: 'Minor Major 7th',
      category: 'seventh',
      formulaPt: '1 • 3m • 5J • 7M (Sétima Maior)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 3, label: '3m', name: 'Terça Menor' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' },
        { degreeOffset: 6, semitones: 11, label: '7M', name: 'Sétima Maior' }
      ]
    },
    {
      id: 'halfDim7',
      symbol: 'm7(b5)',
      displaySymbol: 'm7(♭5)',
      namePt: 'Meio-Diminuto (ø)',
      nameEn: 'Half-Diminished 7th',
      category: 'seventh',
      formulaPt: '1 • 3m • 5dim • 7m (Sétima Menor)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 3, label: '3m', name: 'Terça Menor' },
        { degreeOffset: 4, semitones: 6, label: '5dim', name: 'Quinta Diminuta' },
        { degreeOffset: 6, semitones: 10, label: '7m', name: 'Sétima Menor' }
      ]
    },
    {
      id: 'dim7',
      symbol: 'dim7',
      displaySymbol: 'dim7',
      namePt: 'Diminuto com 7ª (°7)',
      nameEn: 'Diminished 7th',
      category: 'seventh',
      formulaPt: '1 • 3m • 5dim • 7dim (Sétima Diminuta)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 3, label: '3m', name: 'Terça Menor' },
        { degreeOffset: 4, semitones: 6, label: '5dim', name: 'Quinta Diminuta' },
        { degreeOffset: 6, semitones: 9, label: '7dim', name: 'Sétima Diminuta' }
      ]
    },
    {
      id: '7sus4',
      symbol: '7sus4',
      displaySymbol: '7sus4',
      namePt: '7ª com Suspenso 4',
      nameEn: '7th Suspended 4th',
      category: 'seventh',
      formulaPt: '1 • 4J • 5J • 7m (Sétima Menor)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 3, semitones: 5, label: '4J', name: 'Quarta Justa' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' },
        { degreeOffset: 6, semitones: 10, label: '7m', name: 'Sétima Menor' }
      ]
    },

    // --- SEXTAS & EXTENSÕES ---
    {
      id: '6th',
      symbol: '6',
      displaySymbol: '6',
      namePt: 'Sexta Maior',
      nameEn: 'Major 6th',
      category: 'extension',
      formulaPt: '1 • 3M • 5J • 6M (Sexta Maior)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 4, label: '3M', name: 'Terça Maior' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' },
        { degreeOffset: 5, semitones: 9, label: '6M', name: 'Sexta Maior' }
      ]
    },
    {
      id: 'm6th',
      symbol: 'm6',
      displaySymbol: 'm6',
      namePt: 'Sexta Menor',
      nameEn: 'Minor 6th',
      category: 'extension',
      formulaPt: '1 • 3m • 5J • 6M (Sexta Maior)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 3, label: '3m', name: 'Terça Menor' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' },
        { degreeOffset: 5, semitones: 9, label: '6M', name: 'Sexta Maior' }
      ]
    },
    {
      id: 'add9',
      symbol: 'add9',
      displaySymbol: 'add9',
      namePt: 'Nona Adicionada',
      nameEn: 'Added 9th',
      category: 'extension',
      formulaPt: '1 • 3M • 5J • 9M (Nona Maior)',
      intervals: [
        { degreeOffset: 0, semitones: 0, label: 'T', name: 'Tônica' },
        { degreeOffset: 2, semitones: 4, label: '3M', name: 'Terça Maior' },
        { degreeOffset: 4, semitones: 7, label: '5J', name: 'Quinta Justa' },
        { degreeOffset: 1, semitones: 14, label: '9M', name: 'Nona Maior' }
      ]
    }
  ];

  const LETTERS = ['C', 'D', 'E', 'F', 'G', 'A', 'B'];
  const NATURAL_SEMITONES = { 'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11 };
  const LETTER_SOLFEGE = { 'C': 'Dó', 'D': 'Ré', 'E': 'Mi', 'F': 'Fá', 'G': 'Sol', 'A': 'Lá', 'B': 'Si' };

  function buildChordData(rootId, typeId, inversion = 0, customOctave = null) {
    const rootInfo = CHORD_ROOTS.find(r => r.id === rootId) || CHORD_ROOTS[0];
    const typeInfo = CHORD_TYPES.find(t => t.id === typeId) || CHORD_TYPES[0];

    const baseOctave = customOctave !== null ? customOctave : rootInfo.defaultOctave;

    const standardSymbol = `${rootInfo.id}${typeInfo.symbol}`;
    const prettySymbol = `${rootInfo.name}${typeInfo.displaySymbol}`;

    const rootLetterIndex = LETTERS.indexOf(rootInfo.letter);

    const naturalRootMidi = (baseOctave + 1) * 12 + NATURAL_SEMITONES[rootInfo.letter];
    let rootAccShift = 0;
    if (rootInfo.acc === '#') rootAccShift = 1;
    else if (rootInfo.acc === '##') rootAccShift = 2;
    else if (rootInfo.acc === 'b') rootAccShift = -1;
    else if (rootInfo.acc === 'bb') rootAccShift = -2;
    const rootMidi = naturalRootMidi + rootAccShift;

    let chordNotes = typeInfo.intervals.map((inv, idx) => {
      const noteMidi = rootMidi + inv.semitones;
      const isCompound = inv.semitones >= 12;
      const diatonicDegree = inv.degreeOffset + (isCompound ? 7 : 0);
      const totalLetterSteps = rootLetterIndex + diatonicDegree;

      const letter = LETTERS[totalLetterSteps % 7];
      const noteOctave = baseOctave + Math.floor(totalLetterSteps / 7);

      const naturalMidi = (noteOctave + 1) * 12 + NATURAL_SEMITONES[letter];
      const diff = noteMidi - naturalMidi;

      let accidental = 'natural';
      let accGlyph = '';
      if (diff === 1) { accidental = '#'; accGlyph = '♯'; }
      else if (diff === 2) { accidental = '##'; accGlyph = '𝄪'; }
      else if (diff === 3) { accidental = '###'; accGlyph = '♯𝄪'; }
      else if (diff === -1) { accidental = 'b'; accGlyph = '♭'; }
      else if (diff === -2) { accidental = 'bb'; accGlyph = '𝄫'; }
      else if (diff === -3) { accidental = 'bbb'; accGlyph = '♭𝄫'; }

      const step = (noteOctave - 4) * 7 + DIATONIC_OFFSETS[letter];
      const freq = 440 * Math.pow(2, (noteMidi - 69) / 12);

      const solfBase = LETTER_SOLFEGE[letter];
      const solfegeName = `${solfBase}${accGlyph} ${noteOctave}`;

      return {
        degreeIndex: idx,
        degreeLabel: inv.label,
        degreeName: inv.name,
        letter,
        accidental,
        accGlyph,
        octave: noteOctave,
        step,
        midi: noteMidi,
        freq,
        solfege: solfegeName,
        fullName: `${letter}${accGlyph}${noteOctave}`,
        shortName: `${letter}${accGlyph}`
      };
    });

    const maxInversion = chordNotes.length - 1;
    const effectiveInversion = Math.max(0, Math.min(inversion, maxInversion));

    if (effectiveInversion > 0) {
      for (let i = 0; i < effectiveInversion; i++) {
        const bottomNote = chordNotes[i];
        bottomNote.octave += 1;
        bottomNote.midi += 12;
        bottomNote.step += 7;
        bottomNote.freq = 440 * Math.pow(2, (bottomNote.midi - 69) / 12);
        bottomNote.solfege = `${LETTER_SOLFEGE[bottomNote.letter]}${bottomNote.accGlyph} ${bottomNote.octave}`;
        bottomNote.fullName = `${bottomNote.letter}${bottomNote.accGlyph}${bottomNote.octave}`;
      }
      chordNotes = [...chordNotes].sort((a, b) => a.midi - b.midi);
    }

    const inversionNames = ['Posição Fundamental (Baixo na Fundamental)', '1ª Inversão (Baixo na 3ª)', '2ª Inversão (Baixo na 5ª)', '3ª Inversão (Baixo na 7ª)'];

    return {
      rootInfo,
      typeInfo,
      standardSymbol,
      prettySymbol,
      inversion: effectiveInversion,
      inversionName: inversionNames[effectiveInversion] || 'Inversão',
      baseOctave,
      notes: chordNotes,
      fullNamePt: `${rootInfo.solf} ${typeInfo.namePt}`,
      fullNameEn: `${rootInfo.name} ${typeInfo.nameEn}`
    };
  }

  /* ==========================================================================
     5. ENHARMONIC PITCH, KEY SIGNATURE, SCALE & CADENCE HELPERS
     ========================================================================== */
  function parsePitchName(noteStr) {
    if (!noteStr) return null;
    const clean = String(noteStr).trim().replace(/♯/g, '#').replace(/♭/g, 'b');
    const m = clean.match(/^([A-Ga-g])(#{1,2}|b{1,2})?$/);
    if (!m) return null;
    const letter = m[1].toUpperCase();
    const acc = m[2] || '';
    const base = NATURAL_SEMITONES[letter];
    if (base === undefined) return null;
    let shift = 0;
    if (acc === '#') shift = 1;
    else if (acc === '##') shift = 2;
    else if (acc === 'b') shift = -1;
    else if (acc === 'bb') shift = -2;
    const pitchClass = ((base + shift) % 12 + 12) % 12;
    return {
      letter,
      acc,
      shift,
      pitchClass,
      letterIndex: LETTERS.indexOf(letter)
    };
  }

  function noteNameToPitchClass(noteStr) {
    const parsed = parsePitchName(noteStr);
    return parsed ? parsed.pitchClass : null;
  }

  function getKeySignatureAlterations(keySigId) {
    const map = { C: 0, D: 0, E: 0, F: 0, G: 0, A: 0, B: 0 };
    const tonality = TONALITIES.find(t => t.id === keySigId);
    if (!tonality || tonality.accCount === 0) return map;
    if (tonality.accType === '#') {
      for (let i = 0; i < tonality.accCount && i < SHARP_ORDER.length; i++) {
        map[SHARP_ORDER[i]] = 1;
      }
    } else if (tonality.accType === 'b') {
      for (let i = 0; i < tonality.accCount && i < FLAT_ORDER.length; i++) {
        map[FLAT_ORDER[i]] = -1;
      }
    }
    return map;
  }

  function formatNoteAscii(letter, acc, octave) {
    const a = (acc === '#' || acc === 'b') ? acc : '';
    return `${letter}${a}${octave}`;
  }

  function formatNotePretty(letter, acc, octave) {
    const a = acc === '#' ? '♯' : (acc === 'b' ? '♭' : '');
    return `${letter}${a}${octave}`;
  }

  function formatSolfegeNote(letter, acc, octave) {
    const base = LETTER_SOLFEGE[letter] || letter;
    const a = acc === '#' ? '#' : (acc === 'b' ? 'b' : '');
    return `${base}${a} ${octave}`;
  }

  function resolveNoteFromStepAndKey(step, accMode = 'natural', keySigId = 'c-major', keySigAffectsNotes = false) {
    const clampedStep = Math.max(-23, Math.min(28, Math.round(step)));
    const stepInOctave = ((clampedStep % 7) + 7) % 7;
    const octave = 4 + Math.floor(clampedStep / 7);
    const letter = LETTERS[stepInOctave];

    let effectiveAcc = 'natural';
    if (accMode === 'key') {
      if (keySigAffectsNotes) {
        const alt = getKeySignatureAlterations(keySigId)[letter] || 0;
        effectiveAcc = alt === 1 ? '#' : (alt === -1 ? 'b' : 'natural');
      } else {
        effectiveAcc = 'natural';
      }
    } else if (accMode === '#' || accMode === 'b' || accMode === 'natural') {
      effectiveAcc = accMode;
    }

    let midi = (octave + 1) * 12 + NATURAL_SEMITONES[letter];
    if (effectiveAcc === '#') midi += 1;
    else if (effectiveAcc === 'b') midi -= 1;
    midi = Math.max(21, Math.min(108, midi));

    const keyObj = ALL_KEYS.find(k => k.midi === midi);
    const freq = keyObj ? keyObj.freq : 440 * Math.pow(2, (midi - 69) / 12);

    return {
      midi,
      octave,
      letter,
      accidental: accMode,
      effectiveAccidental: effectiveAcc,
      solfege: formatSolfegeNote(letter, effectiveAcc, octave).replace(/\s+\d+$/, ''),
      fullSolfege: formatSolfegeNote(letter, effectiveAcc, octave),
      asciiName: formatNoteAscii(letter, effectiveAcc, octave),
      fullName: formatNotePretty(letter, effectiveAcc, octave),
      step: clampedStep,
      freq
    };
  }

  function buildScaleMidiSequence(tonality, startOctave = 4) {
    if (!tonality || !Array.isArray(tonality.scale) || !tonality.scale.length) return [];
    const sequence = [];
    let currentOctave = startOctave;
    let prevMidi = -1;

    const scaleWithOctave = [...tonality.scale, tonality.scale[0]];
    scaleWithOctave.forEach((noteName, idx) => {
      const parsed = parsePitchName(noteName);
      if (!parsed) return;
      if (idx > 0) {
        const prevParsed = parsePitchName(scaleWithOctave[idx - 1]);
        if (prevParsed && parsed.letterIndex < prevParsed.letterIndex) {
          currentOctave += 1;
        }
      }
      let midi = (currentOctave + 1) * 12 + NATURAL_SEMITONES[parsed.letter] + parsed.shift;
      while (midi <= prevMidi) {
        currentOctave += 1;
        midi += 12;
      }
      prevMidi = midi;
      const clampedMidi = Math.max(21, Math.min(108, midi));
      const keyObj = ALL_KEYS.find(k => k.midi === clampedMidi);
      if (keyObj) {
        sequence.push({
          midi: clampedMidi,
          freq: keyObj.freq,
          noteName,
          octave: currentOctave
        });
      }
    });
    return sequence;
  }

  function parseChordSymbol(chordStr) {
    if (!chordStr) return { rootId: 'C', typeId: 'major' };
    const clean = String(chordStr).trim().replace(/♯/g, '#').replace(/♭/g, 'b');
    const m = clean.match(/^([A-Ga-g])(#{1,2}|b{1,2})?(.*)$/);
    if (!m) return { rootId: 'C', typeId: 'major' };

    const letter = m[1].toUpperCase();
    const acc = m[2] || '';
    const suffix = (m[3] || '').trim();

    let rootId = `${letter}${acc}`;
    if (!CHORD_ROOTS.some(r => r.id === rootId)) {
      const parsed = parsePitchName(`${letter}${acc}`);
      if (parsed) {
        const fallback = CHORD_ROOTS.find(r => r.pitchClass === parsed.pitchClass);
        if (fallback) rootId = fallback.id;
      } else {
        rootId = 'C';
      }
    }

    let typeId = 'major';
    if (suffix === 'm') typeId = 'minor';
    else if (suffix === 'dim') typeId = 'diminished';
    else if (suffix === 'aug') typeId = 'augmented';
    else if (suffix === 'sus4') typeId = 'sus4';
    else if (suffix === 'sus2') typeId = 'sus2';
    else if (suffix === '7') typeId = 'dom7';
    else if (suffix === 'maj7') typeId = 'maj7';
    else if (suffix === 'm7') typeId = 'min7';
    else if (suffix === 'm(maj7)') typeId = 'minMaj7';
    else if (suffix === 'm7(b5)') typeId = 'halfDim7';
    else if (suffix === 'dim7') typeId = 'dim7';
    else if (suffix === '7sus4') typeId = '7sus4';
    else if (suffix === '6') typeId = '6th';
    else if (suffix === 'm6') typeId = 'm6th';
    else if (suffix === 'add9') typeId = 'add9';

    return { rootId, typeId };
  }
'''
