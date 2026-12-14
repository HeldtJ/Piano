"""Conteudo didatico completo, glossario musical e flashcards categorizados
para o Guia de Partituras e Teclado para Piano.
Redacao integralmente em portugues brasileiro natural, fluido e didatico,
em conformidade com as diretrizes de GEMINI.md e o esquema da skill de referencia.
"""

APP_DATA = {
    "meta": {
        "titulo": "Guia de Partituras e Teclado para Piano",
        "subtitulo": "Leitura nas claves de Sol e Fá, oitavas, armaduras de clave e harmonia",
        "disciplina": "Música · Piano",
        "nivel": "completo",
        "cor": "azul",
        "chaveArmazenamento": "guia_piano_partituras_v2",
        "aviso": "Plataforma offline para estudo progressivo de partituras, leitura nas duas claves, armaduras de clave, formação de acordes e treino prático com teclado interativo e conexão por interface digital de instrumentos musicais (MIDI).",
        "siglas": {
            "MIDI": "interface digital de instrumentos musicais"
        }
    },
    "topicos": [
        {
            "id": "leitura-claves",
            "curto": "Leitura nas claves",
            "numero": 1,
            "titulo": "Leitura nas Claves de Sol e Fá e o Dó Central (C4)",
            "resumo": "Compreenda a anatomia da pauta dupla, os pontos de referência das duas claves, a ponte do Dó central e a notação inglesa com oitava.",
            "ferramenta": "partitura",
            "treinoInicial": {"mode": "teclado", "clef": "grand"},
            "enfases": [
                {
                    "titulo": "Dó central é sempre C4",
                    "detalhe": "Na notação científica inglesa adotada em pianos digitais e partituras modernas, o **Dó central** corresponde exatamente à nota `C4` (tecla 40 do piano de 88 teclas e número 60 na interface digital de instrumentos musicais (MIDI)). Ele jamais deve ser confundido com `C3` (número 48), que soa uma oitava inteira abaixo."
                },
                {
                    "titulo": "Pontos de referência antes da contagem",
                    "detalhe": "Em vez de contar todas as linhas a partir de baixo sempre que vê uma nota, memorize o **Sol 4 (`G4`)** na segunda linha da clave de Sol e o **Fá 3 (`F3`)** na quarta linha da clave de Fá. Toda leitura veloz nasce da distância curta a partir dessas duas âncoras."
                },
                {
                    "titulo": "A mesma nota em duas claves",
                    "detalhe": "O `C4` aparece abaixo do pentagrama superior (primeira linha suplementar inferior da clave de Sol) e também acima do pentagrama inferior (primeira linha suplementar superior da clave de Fá). Ambas as escritas representam exatamente a mesma tecla física."
                }
            ],
            "secoes": [
                {
                    "id": "pauta-dupla",
                    "titulo": "Anatomia da pauta dupla e ponte do Dó central",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "A partitura de piano organiza-se em uma **pauta dupla** (também chamada de *grand staff* ou sistema pianístico), formada por dois pentagramas ligados à esquerda por uma chave vertical. O pentagrama superior recebe a **clave de Sol**, geralmente destinada à mão direita e às regiões média e aguda; o pentagrama inferior recebe a **clave de Fá**, destinada à mão esquerda e às regiões média e grave."
                        },
                        {
                            "t": "p",
                            "x": "Entre os dois pentagramas existe uma linha invisível que só é desenhada quando aparece uma nota sobre ela: é a **linha suplementar do Dó central (`C4`)**. Quando olhamos para as onze linhas contínuas imaginárias que formam esse grande sistema (cinco linhas da clave de Fá, a linha central de `C4` e cinco linhas da clave de Sol), percebemos que as duas claves não são dois mundos separados, mas sim uma escada contínua de alturas."
                        },
                        {
                            "t": "svg",
                            "titulo": "Mapa das referências principais na pauta dupla",
                            "legenda": "A linha tracejada central indica o Dó central (C4), conectando a quarta linha da clave de Fá (F3) e a segunda linha da clave de Sol (G4).",
                            "svg": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 380 190' width='380' height='190'><g stroke='currentColor' stroke-width='1.3' fill='none' opacity='0.85'><line x1='45' y1='26' x2='350' y2='26'/><line x1='45' y1='38' x2='350' y2='38'/><line x1='45' y1='50' x2='350' y2='50'/><line x1='45' y1='62' x2='350' y2='62'/><line x1='45' y1='74' x2='350' y2='74'/><line x1='45' y1='114' x2='350' y2='114'/><line x1='45' y1='126' x2='350' y2='126'/><line x1='45' y1='138' x2='350' y2='138'/><line x1='45' y1='150' x2='350' y2='150'/><line x1='45' y1='162' x2='350' y2='162'/><line x1='45' y1='26' x2='45' y2='162' stroke-width='2'/></g><path d='M36 26 C24 62 24 62 18 94 C24 126 24 126 36 162' stroke='currentColor' stroke-width='2.2' fill='none'/><line x1='65' y1='94' x2='350' y2='94' stroke='var(--warn)' stroke-width='1.4' stroke-dasharray='4,4'/><text x='62' y='66' font-size='26' fill='var(--ac)' font-family='serif'>𝄞</text><text x='62' y='146' font-size='24' fill='var(--warn)' font-family='serif'>𝄢</text><circle cx='145' cy='126' r='6' fill='var(--warn)'/><text x='158' y='130' font-size='13' font-weight='700' fill='currentColor'>F3 (4ª linha da clave de Fá)</text><line x1='128' y1='94' x2='162' y2='94' stroke='var(--warn)' stroke-width='2'/><circle cx='145' cy='94' r='6' fill='var(--warn)'/><text x='158' y='98' font-size='13' font-weight='700' fill='var(--warn)'>C4 (Dó central · ponte)</text><circle cx='145' cy='62' r='6' fill='var(--ac)'/><text x='158' y='66' font-size='13' font-weight='700' fill='var(--ac)'>G4 (2ª linha da clave de Sol)</text></svg>"
                        },
                        {
                            "t": "destaque",
                            "tipo": "atencao",
                            "rotulo": "Atenção ao número da oitava",
                            "x": "No piano completo de 88 teclas (de `A0` a `C8`), cada novo Dó inicia uma nova numeração de oitava. Assim, `B3` é imediatamente vizinho à esquerda de `C4`. O `C3` fica uma oitava abaixo do Dó central e é escrito no segundo espaço da clave de Fá, bem distante do centro da pauta dupla."
                        }
                    ]
                },
                {
                    "id": "clave-de-sol",
                    "titulo": "Clave de Sol: referência, linhas e espaços",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "A **clave de Sol** (ou clave de G) desenha sua espiral inicial exatamente ao redor da **segunda linha** do pentagrama, contando de baixo para cima. Essa marcação determina que qualquer nota colocada na segunda linha é o **Sol 4 (`G4`)**, localizado cinco teclas brancas acima do Dó central."
                        },
                        {
                            "t": "tabela",
                            "titulo": "Posições dentro do pentagrama na clave de Sol (de baixo para cima)",
                            "colunas": ["Posição na pauta", "Nota em notação inglesa", "Solfejo correspondente", "Referência prática no teclado"],
                            "linhas": [
                                ["1ª linha (inferior)", "`E4`", "Mi 4", "Duas teclas brancas acima de C4"],
                                ["1º espaço", "`F4`", "Fá 4", "Logo abaixo da espiral de G4"],
                                ["2ª linha (âncora)", "`G4`", "Sol 4", "Centro da espiral da clave de Sol"],
                                ["2º espaço", "`A4`", "Lá 4", "Referência de afinação em 440 hertz"],
                                ["3ª linha (central)", "`B4`", "Si 4", "Uma tecla branca abaixo de C5"],
                                ["3º espaço", "`C5`", "Dó 5", "Uma oitava acima do Dó central"],
                                ["4ª linha", "`D5`", "Ré 5", "Logo acima de C5"],
                                ["4º espaço", "`E5`", "Mi 5", "Uma oitava acima de E4"],
                                ["5ª linha (superior)", "`F5`", "Fá 5", "Topo do pentagrama sem linhas extras"]
                            ]
                        },
                        {
                            "t": "destaque",
                            "tipo": "macete",
                            "rotulo": "Para lembrar",
                            "x": "Os quatro espaços da clave de Sol, de baixo para cima, formam a palavra inglesa **F - A - C - E** (`F4`, `A4`, `C5`, `E5`). Já as cinco linhas formam a sequência **E - G - B - D - F** (`E4`, `G4`, `B4`, `D5`, `F5`)."
                        }
                    ]
                },
                {
                    "id": "clave-de-fa",
                    "titulo": "Clave de Fá: referência, linhas e espaços",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "A **clave de Fá** (ou clave de F) possui dois pontos que abraçam a **quarta linha** do pentagrama inferior, contando de baixo para cima. Isso define que a quarta linha é o **Fá 3 (`F3`)**, situado cinco teclas brancas abaixo do Dó central (`C4`)."
                        },
                        {
                            "t": "tabela",
                            "titulo": "Posições dentro do pentagrama na clave de Fá (de baixo para cima)",
                            "colunas": ["Posição na pauta", "Nota em notação inglesa", "Solfejo correspondente", "Referência prática no teclado"],
                            "linhas": [
                                ["1ª linha (inferior)", "`G2`", "Sol 2", "Base grave dentro do pentagrama"],
                                ["1º espaço", "`A2`", "Lá 2", "Uma oitava abaixo de A3"],
                                ["2ª linha", "`B2`", "Si 2", "Vizinha esquerda de C3"],
                                ["2º espaço", "`C3`", "Dó 3", "Uma oitava abaixo do Dó central"],
                                ["3ª linha (central)", "`D3`", "Ré 3", "Entre C3 e E3"],
                                ["3º espaço", "`E3`", "Mi 3", "Logo abaixo da linha âncora F3"],
                                ["4ª linha (âncora)", "`F3`", "Fá 3", "Linha abraçada pelos dois pontos da clave"],
                                ["4º espaço", "`G3`", "Sol 3", "Quinta justa acima de C3"],
                                ["5ª linha (superior)", "`A3`", "Lá 3", "Duas teclas brancas abaixo de C4"]
                            ]
                        },
                        {
                            "t": "p",
                            "x": "Um hábito eficiente é ler a clave de Fá por **simetria com a clave de Sol**: na clave de Sol, a âncora `G4` está na segunda linha a partir de baixo; na clave de Fá, a âncora `F3` está na segunda linha a partir de cima (quarta linha). Além disso, `C4` mora logo acima da quinta linha (`A3`) passando pelo espaço `B3`."
                        }
                    ]
                },
                {
                    "id": "linhas-suplementares-notacao",
                    "titulo": "Linhas suplementares, acidentes e notação científica",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "Quando a melodia ou o acompanhamento ultrapassam os limites das cinco linhas, acrescentamos pequenos traços horizontais chamados **linhas suplementares**. Acima da clave de Sol, o primeiro espaço acima de `F5` é `G5`, a primeira linha suplementar é `A5`, o espaço seguinte é `B5` e a segunda linha suplementar é `C6`. Abaixo da clave de Fá, o espaço abaixo de `G2` é `F2`, a primeira linha suplementar é `E2` e a segunda linha suplementar é `C2` (passando pelo espaço `D2`)."
                        },
                        {
                            "t": "lista",
                            "itens": [
                                "**Sustenido (`#`)**: eleva a altura natural da nota escrita em exatamente 1 semitom (uma tecla imediatamente à direita, seja ela preta ou branca, como no caso de `E#` ou `B#`).",
                                "**Bemol (`b`)**: abaixa a altura natural da nota escrita em exatamente 1 semitom (uma tecla imediatamente à esquerda).",
                                "**Bequadro (`♮`)**: anula um sustenido ou bemol anterior (seja da armadura de clave ou de um acidente prévio no mesmo compasso), devolvendo a nota ao seu som natural.",
                                "**Notação inglesa com oitava**: une a letra da nota (`C`, `D`, `E`, `F`, `G`, `A`, `B`), o acidente opcional (`#` ou `b`) e o número da oitava (`0` a `8`), como em `C4`, `F#3` ou `Bb4`."
                            ]
                        }
                    ]
                }
            ],
            "pegadinhas": [
                {
                    "armadilha": "Ler as notas da clave de Fá usando os mesmos nomes das linhas e espaços da clave de Sol.",
                    "verdade": "Na clave de Fá, todas as posições deslocam-se uma terça acima em nome visual (por exemplo, a primeira linha é `G2` em vez de `E4`). Use sempre a quarta linha (`F3`) e o segundo espaço (`C3`) como âncoras reais."
                },
                {
                    "armadilha": "Confundir o Dó do segundo espaço da clave de Fá (`C3`) com o Dó central (`C4`).",
                    "verdade": "O Dó do segundo espaço da clave de Fá é `C3` (uma oitava abaixo do centro). O Dó central (`C4`) fica fora do pentagrama da clave de Fá, na primeira linha suplementar superior."
                },
                {
                    "armadilha": "Achar que todo sustenido ou bemol obrigatoriamente cai em uma tecla preta.",
                    "verdade": "Entre `E` e `F` e entre `B` e `C` não existe tecla preta. Por isso, `E#` soa na tecla branca de `F`, `Fb` soa na tecla branca de `E`, `B#` soa na tecla branca de `C` e `Cb` soa na tecla branca de `B`."
                }
            ]
        },
        {
            "id": "oitavas-transposicao",
            "curto": "Oitavas e transposição",
            "numero": 2,
            "titulo": "Transposição de Oitava (8va, 8vb, 15ma, 15mb) e Semitons",
            "resumo": "Aprenda a interpretar colchetes de oitava na partitura, diferenciar a nota escrita da tecla real no piano e transpor passagens por semitons.",
            "ferramenta": "transposicao",
            "treinoInicial": {"mode": "teclado", "clef": "treble"},
            "enfases": [
                {
                    "titulo": "Nota escrita versus tecla real",
                    "detalhe": "O sinal de oitava nunca muda o nome da letra que você lê na pauta: um `C5` sob o colchete `8va` continua sendo lido visualmente na posição de `C5`, mas deve ser tocado uma oitava acima, na tecla `C6`."
                },
                {
                    "titulo": "Direção do sinal no pentagrama",
                    "detalhe": "A indicação `8va` (*ottava alta*) aparece **acima** da pauta e desloca o som para o agudo (+12 semitons). A indicação `8vb` (*ottava bassa*) aparece **abaixo** da pauta e desloca o som para o grave (-12 semitons)."
                },
                {
                    "titulo": "O retorno ao normal (`loco`)",
                    "detalhe": "Quando o colchete tracejado termina ou aparece a palavra italiana `loco`, o pianista volta imediatamente a tocar exatamente na oitava em que as notas estão escritas."
                }
            ],
            "secoes": [
                {
                    "id": "por-que-transpor-oitavas",
                    "titulo": "Por que compositores usam colchetes de oitava",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "O teclado padrão de piano abrange sete oitavas e uma terça menor (88 teclas, de `A0` a `C8`), mas os dois pentagramas juntos cobrem com conforto apenas cerca de três oitavas. Para registrar regiões muito agudas ou muito graves sem empilhar quatro, cinco ou seis linhas suplementares difíceis de contar durante a leitura à primeira vista, os compositores mantêm a escrita dentro do pentagrama e aplicam um **colchete de oitava**."
                        },
                        {
                            "t": "svg",
                            "titulo": "Comparação visual: escrita sem 8va versus escrita com 8va",
                            "legenda": "A nota C6 exige duas linhas suplementares acima da clave de Sol; com a marcação 8va, ela é escrita no terceiro espaço (C5) e tocada uma oitava acima.",
                            "svg": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 380 145' width='380' height='145'><g stroke='currentColor' stroke-width='1.2' fill='none' opacity='0.85'><line x1='20' y1='48' x2='175' y2='48'/><line x1='20' y1='60' x2='175' y2='60'/><line x1='20' y1='72' x2='175' y2='72'/><line x1='20' y1='84' x2='175' y2='84'/><line x1='20' y1='96' x2='175' y2='96'/><line x1='205' y1='48' x2='360' y2='48'/><line x1='205' y1='60' x2='360' y2='60'/><line x1='205' y1='72' x2='360' y2='72'/><line x1='205' y1='84' x2='360' y2='84'/><line x1='205' y1='96' x2='360' y2='96'/></g><line x1='86' y1='36' x2='118' y2='36' stroke='currentColor' stroke-width='1.5'/><line x1='86' y1='24' x2='118' y2='24' stroke='currentColor' stroke-width='1.5'/><circle cx='102' cy='24' r='5.5' fill='var(--no)'/><text x='98' y='128' text-anchor='middle' font-size='13' font-weight='700' fill='var(--no)'>Sem 8va: C6 (2 linhas extras)</text><path d='M255 30 L328 30 L328 40' stroke='var(--ac)' stroke-width='1.6' stroke-dasharray='4,3' fill='none'/><text x='232' y='34' font-size='13' font-style='italic' font-weight='800' fill='var(--ac)'>8va</text><circle cx='286' cy='66' r='5.5' fill='var(--ok)'/><text x='282' y='128' text-anchor='middle' font-size='13' font-weight='700' fill='var(--ok)'>Com 8va: lê C5, toca C6</text></svg>"
                        }
                    ]
                },
                {
                    "id": "quatro-indicacoes",
                    "titulo": "As quatro indicações de oitava e o retorno ao normal",
                    "blocos": [
                        {
                            "t": "tabela",
                            "titulo": "Resumo comparativo das marcações de transposição de oitava",
                            "colunas": ["Marcação", "Significado em italiano", "Deslocamento real", "Exemplo prático"],
                            "linhas": [
                                ["`8va`", "*Ottava alta*", "+1 oitava (+12 semitons acima)", "Escrito `C5` na clave de Sol; toca-se `C6` no teclado"],
                                ["`8vb`", "*Ottava bassa*", "-1 oitava (-12 semitons abaixo)", "Escrito `C3` na clave de Fá; toca-se `C2` no teclado"],
                                ["`15ma`", "*Quindicesima alta*", "+2 oitavas (+24 semitons acima)", "Escrito `C5` na clave de Sol; toca-se `C7` no teclado"],
                                ["`15mb`", "*Quindicesima bassa*", "-2 oitavas (-24 semitons abaixo)", "Escrito `C3` na clave de Fá; toca-se `C1` no teclado"],
                                ["`loco`", "No lugar escrito", "0 oitavas (sem deslocamento)", "Cancela a oitava anterior e restaura a altura literal"]
                            ]
                        },
                        {
                            "t": "p",
                            "x": "Observe por que a segunda oitava recebe o número **15** (`15ma` e `15mb`) e não 16: na contagem diatônica inclusiva da música, uma oitava vai do 1º ao 8º grau (por exemplo, de `C` até `C`), e a segunda oitava parte desse 8º grau somando mais sete passos, chegando ao 15º grau."
                        }
                    ]
                },
                {
                    "id": "exemplos-repertorio-semitons",
                    "titulo": "Aplicação no repertório pianístico e transposição por semitons",
                    "blocos": [
                        {
                            "t": "lista",
                            "itens": [
                                "**Beethoven (Für Elise)**: na seção brilhante aguda, a mão direita lê notas confortáveis em torno de `E5` e `D#5` com `8va` acima da clave de Sol, soando em `E6` e `D#6`.",
                                "**Chopin (Noturno em Mi bemol Maior, Op. 9 nº 2)** e **Debussy (Clair de Lune)**: trechos ornamentados e arpejos celestiais usam `8va` para manter a leitura fluida sem saturar a parte superior da página.",
                                "**Erik Satie (Gymnopédie nº 1)** e **Chopin (Prelúdio em Dó menor, Op. 28 nº 20)**: notas graves profundas da mão esquerda utilizam `8vb` abaixo da clave de Fá para alcançar os bordões do piano.",
                                "**Transposição cromática por semitons**: além do deslocamento de oitavas inteiras (`±12` ou `±24` semitons), músicos frequentemente transpõem uma peça inteira em passos de 1 semitom para adequá-la à tessitura de um cantor ou instrumento acompanhador."
                            ]
                        }
                    ]
                }
            ],
            "pegadinhas": [
                {
                    "armadilha": "Tocar duas oitavas acima quando aparece `15ma` achando que significa 15 teclas.",
                    "verdade": "O número `15` refere-se ao intervalo diatônico de décima quinta (duas oitavas), o que equivale exatamente a **24 semitons** (24 teclas cromáticas à direita no teclado)."
                },
                {
                    "armadilha": "Ignorar o fim da linha tracejada de `8va` ou continuar transpondo no compasso seguinte.",
                    "verdade": "O efeito de `8va`, `8vb`, `15ma` ou `15mb` vale exclusivamente enquanto durar o colchete tracejado (ou até a indicação `loco`). Assim que o colchete termina com o gancho vertical, a leitura volta ao normal."
                }
            ]
        },
        {
            "id": "tonalidades-armaduras",
            "curto": "Armaduras e tonalidades",
            "numero": 3,
            "titulo": "Armaduras de Clave e Círculo de Quintas (24 Tonalidades)",
            "resumo": "Domine a ordem fixa dos sustenidos e bemóis, as regras práticas para identificar tonalidades maiores e menores relativas e o efeito da armadura sobre a leitura.",
            "ferramenta": "tonalidades",
            "treinoInicial": {"mode": "armaduras", "clef": "treble"},
            "enfases": [
                {
                    "titulo": "Ordem imutável dos acidentes",
                    "detalhe": "Os sustenidos surgem sempre na ordem **Fá - Dó - Sol - Ré - Lá - Mi - Si** (`F#, C#, G#, D#, A#, E#, B#`). Os bemóis surgem exatamente na ordem inversa: **Si - Mi - Lá - Ré - Sol - Dó - Fá** (`Bb, Eb, Ab, Db, Gb, Cb, Fb`)."
                },
                {
                    "titulo": "Regras de ouro para tonalidades maiores",
                    "detalhe": "Em armaduras com **sustenidos**, o último sustenido à direita é a sensível: suba **1 semitom** (meio tom) para encontrar a tônica maior. Em armaduras com **bemóis** (a partir de 2 bemóis), o **penúltimo bemol** dá diretamente o nome da tonalidade maior."
                },
                {
                    "titulo": "A armadura vale para todas as oitavas",
                    "detalhe": "Um sustenido ou bemol na armadura de clave altera aquela nota em **todas as oitavas** da pauta durante a música inteira, até que um bequadro apareça no compasso ou a armadura mude."
                }
            ],
            "secoes": [
                {
                    "id": "ordem-acidentes",
                    "titulo": "Ordem dos sustenidos, ordem dos bemóis e círculo de quintas",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "A **armadura de clave** é o conjunto de sustenidos ou bemóis posicionado logo após a clave, no início de cada pauta. Sua função é evitar a repetição constante de acidentes ao longo da partitura e declarar imediatamente em qual escala diatônica a música está construída."
                        },
                        {
                            "t": "p",
                            "x": "No **círculo de quintas**, caminhar no sentido horário avança de quinta em quinta justa (`C`, `G`, `D`, `A`, `E`, `B`, `F#`), acrescentando um sustenido a cada passo. Caminhar no sentido anti-horário avança de quarta em quarta justa (`C`, `F`, `Bb`, `Eb`, `Ab`, `Db`, `Gb`), acrescentando um bemol a cada passo."
                        },
                        {
                            "t": "tabela",
                            "titulo": "As 12 tonalidades maiores e suas relativas menores mais utilizadas",
                            "colunas": ["Armadura", "Acidentes alterados", "Tonalidade Maior", "Relativa menor"],
                            "linhas": [
                                ["0 acidentes", "Nenhum", "Dó Maior (`C Major`)", "Lá menor (`A minor`)"],
                                ["1 sustenido (`1#`)", "`F#`", "Sol Maior (`G Major`)", "Mi menor (`E minor`)"],
                                ["2 sustenidos (`2#`)", "`F#, C#`", "Ré Maior (`D Major`)", "Si menor (`B minor`)"],
                                ["3 sustenidos (`3#`)", "`F#, C#, G#`", "Lá Maior (`A Major`)", "Fá# menor (`F# minor`)"],
                                ["4 sustenidos (`4#`)", "`F#, C#, G#, D#`", "Mi Maior (`E Major`)", "Dó# menor (`C# minor`)"],
                                ["5 sustenidos (`5#`)", "`F#, C#, G#, D#, A#`", "Si Maior (`B Major`)", "Sol# menor (`G# minor`)"],
                                ["6 sustenidos (`6#`)", "`F#, C#, G#, D#, A#, E#`", "Fá# Maior (`F# Major`)", "Ré# menor (`D# minor`)"],
                                ["1 bemol (`1b`)", "`Bb`", "Fá Maior (`F Major`)", "Ré menor (`D minor`)"],
                                ["2 bemóis (`2b`)", "`Bb, Eb`", "Sib Maior (`Bb Major`)", "Sol menor (`G minor`)"],
                                ["3 bemóis (`3b`)", "`Bb, Eb, Ab`", "Mib Maior (`Eb Major`)", "Dó menor (`C minor`)"],
                                ["4 bemóis (`4b`)", "`Bb, Eb, Ab, Db`", "Láb Maior (`Ab Major`)", "Fá menor (`F minor`)"],
                                ["5 bemóis (`5b`)", "`Bb, Eb, Ab, Db, Gb`", "Réb Maior (`Db Major`)", "Sib menor (`Bb minor`)"]
                            ]
                        }
                    ]
                },
                {
                    "id": "identificar-tonalidade-maior",
                    "titulo": "Como identificar tonalidades maiores a partir da armadura",
                    "blocos": [
                        {
                            "t": "lista",
                            "itens": [
                                "**Zero acidentes**: corresponde a **Dó Maior** (ou à sua relativa **Lá menor**). No piano, a escala de Dó Maior usa apenas teclas brancas.",
                                "**Um bemol (`Bb`)**: corresponde a **Fá Maior** (ou à relativa **Ré menor**). Como não há um penúltimo bemol antes de `Bb`, essa é a única tonalidade com bemóis cujo nome não traz o símbolo `b`.",
                                "**Dois ou mais bemóis**: leia o **penúltimo bemol** da esquerda para a direita. Por exemplo, com 3 bemóis (`Bb, Eb, Ab`), o penúltimo é `Eb`, logo a tonalidade maior é **Mib Maior**.",
                                "**Qualquer quantidade de sustenidos**: observe o **último sustenido** à direita e suba meio tom diatônico. Por exemplo, com 3 sustenidos (`F#, C#, G#`), o último é `G#`; meio tom acima está `A`, portanto a tonalidade é **Lá Maior**."
                            ]
                        }
                    ]
                },
                {
                    "id": "relativas-menores-armadura-ativa",
                    "titulo": "Tonalidades relativas menores e leitura com armadura ativa",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "Cada armadura de clave pertence simultaneamente a uma tonalidade maior e à sua **relativa menor**. Para encontrar a relativa menor partindo da tônica maior, desça **3 semitons** (uma terça menor) ou procure o sexto grau da escala maior. Assim, a relativa de Dó Maior é **Lá menor**, e a relativa de Sol Maior é **Mi menor**."
                        },
                        {
                            "t": "p",
                            "x": "Na prática ao piano, a armadura altera silenciosamente todas as notas daquela letra em qualquer oitava, **sem precisar desenhar um acidente ao lado de cada cabeça de nota**. Por exemplo, se a peça está em Sol Maior (`1#`: `F#`), toda vez que você vê uma nota escrita na linha ou espaço de Fá (`F3`, `F4` ou `F5`) sem um bequadro explícito, deve tocar `F#3`, `F#4` ou `F#5`."
                        },
                        {
                            "t": "destaque",
                            "tipo": "info",
                            "rotulo": "Escala menor natural versus harmônica",
                            "x": "A armadura exibe as notas da **escala menor natural**. Contudo, no repertório clássico e popular é muito frequente elevar o 7º grau em 1 semitom por meio de um acidente ocorrente no compasso (criando a **escala menor harmônica** e o acorde dominante maior com sétima, como `E7` em Lá menor)."
                        }
                    ]
                }
            ],
            "pegadinhas": [
                {
                    "armadilha": "Esquecer o acidente da armadura ao ler uma nota em outra oitava (por exemplo, ver `F4` no primeiro espaço de Sol Maior e tocar `F4` natural).",
                    "verdade": "Embora o sustenido da armadura de Sol Maior seja desenhado na quinta linha (`F5`), ele transforma **todos** os Fás da pauta (`F2`, `F3`, `F4`, `F5`) em Fá sustenido, salvo indicação de bequadro."
                },
                {
                    "armadilha": "Confundir Fá Maior (1 bemol) aplicando a regra de subir meio tom usada para sustenidos.",
                    "verdade": "A regra de subir meio tom do último acidente vale **apenas para sustenidos**. Para bemóis, memoriza-se Fá Maior (1 bemol) e usa-se o **penúltimo bemol** a partir de 2 bemóis."
                }
            ]
        },
        {
            "id": "acordes-harmonia",
            "curto": "Acordes e harmonia",
            "numero": 4,
            "titulo": "Formação de Acordes, Inversões e Campo Harmônico",
            "resumo": "Entenda a construção de tríades e tétrades por empilhamento de terças, a grafia enarmônica correta, as inversões no teclado e as funções harmônicas.",
            "ferramenta": "acordes",
            "treinoInicial": {"mode": "teclado", "clef": "grand"},
            "enfases": [
                {
                    "titulo": "Acordes são construídos em terças",
                    "detalhe": "A grafia correta de um acorde respeita o **empilhamento de letras alternadas** (fundamental, terça, quinta, sétima). Por isso, o acorde de Fá sustenido maior (`F#`) escreve-se com `F# - A# - C#`, e nunca `F# - Bb - C#`, mesmo que `A#` e `Bb` acionem a mesma tecla física."
                },
                {
                    "titulo": "Inversões mudam o baixo, não a identidade",
                    "detalhe": "Quando transportamos a fundamental uma oitava acima para deixar a terça no baixo (**1ª inversão**) ou a quinta no baixo (**2ª inversão**), as notas do acorde permanecem as mesmas, mas a sonoridade e a fluidez de encadeamento de mãos no piano melhoram muito."
                },
                {
                    "titulo": "Tônica, subdominante e dominante",
                    "detalhe": "Todo campo harmônico organiza a narrativa musical em três pilares funcionais: **Tônica** (repouso e chegada), **Subdominante** (afastamento e preparação) e **Dominante** (tensão máxima que pede resolução de volta à tônica)."
                }
            ],
            "secoes": [
                {
                    "id": "triades-tetrades",
                    "titulo": "Tríades, tétrades e fórmulas intervalares",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "Um **acorde** nasce quando soam três ou mais notas distintas simultaneamente. A estrutura mais elementar é a **tríade**, formada pela **Fundamental (Tônica)**, sua **Terça** e sua **Quinta**. Ao empilhar mais uma terça acima da quinta, obtemos uma **tétrade** (acorde com sétima)."
                        },
                        {
                            "t": "tabela",
                            "titulo": "Principais qualidades de acordes e suas fórmulas a partir da fundamental",
                            "colunas": ["Qualidade do acorde", "Exemplo em Dó", "Estrutura de intervalos", "Distância em semitons"],
                            "linhas": [
                                ["Tríade Maior", "`C` (`C - E - G`)", "Tônica, 3ª Maior, 5ª Justa", "0, +4, +7"],
                                ["Tríade Menor", "`Cm` (`C - Eb - G`)", "Tônica, 3ª menor, 5ª Justa", "0, +3, +7"],
                                ["Tríade Diminuta", "`Cdim` (`C - Eb - Gb`)", "Tônica, 3ª menor, 5ª diminuta", "0, +3, +6"],
                                ["Tríade Aumentada", "`Caug` (`C - E - G#`)", "Tônica, 3ª Maior, 5ª aumentada", "0, +4, +8"],
                                ["7ª Dominante", "`C7` (`C - E - G - Bb`)", "Tônica, 3ª Maior, 5ª Justa, 7ª menor", "0, +4, +7, +10"],
                                ["7ª Maior", "`Cmaj7` (`C - E - G - B`)", "Tônica, 3ª Maior, 5ª Justa, 7ª Maior", "0, +4, +7, +11"],
                                ["Menor com 7ª", "`Cm7` (`C - Eb - G - Bb`)", "Tônica, 3ª menor, 5ª Justa, 7ª menor", "0, +3, +7, +10"],
                                ["Meio-diminuto", "`Cm7(b5)` (`C - Eb - Gb - Bb`)", "Tônica, 3ª menor, 5ª dim., 7ª menor", "0, +3, +6, +10"]
                            ]
                        }
                    ]
                },
                {
                    "id": "enarmonia-inversoes",
                    "titulo": "Grafia enarmônica na partitura e inversões no piano",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "No piano, `F#` e `Gb` correspondem à mesma tecla física (**enarmonia**), mas na partitura a escolha da letra correta mantém o desenho visual de empilhamento simétrico (linha sobre linha sobre linha, ou espaço sobre espaço sobre espaço). Em `C#m`, por exemplo, a terça menor de `C#` precisa ser alguma nota `E` (no caso, `E` natural), jamais `Fb`."
                        },
                        {
                            "t": "lista",
                            "itens": [
                                "**Posição fundamental**: a nota mais grave (o baixo) é a fundamental do acorde (exemplo em `C`: `C4 - E4 - G4`).",
                                "**1ª inversão**: a terça passa a ser a nota mais grave (`E4 - G4 - C5`). Gera sonoridade mais leve e melódica.",
                                "**2ª inversão**: a quinta passa a ser a nota mais grave (`G4 - C5 - E5`). Muito usada em cadências clássicas.",
                                "**3ª inversão (exclusiva de tétrades)**: a sétima assume o baixo (`Bb4 - C5 - E5 - G5` em `C7`), criando forte impulso de movimento."
                            ]
                        }
                    ]
                },
                {
                    "id": "campo-harmonico-funcoes",
                    "titulo": "Campo harmônico e funções na prática pianística",
                    "blocos": [
                        {
                            "t": "p",
                            "x": "Quando construímos tríades ou tétrades usando apenas as sete notas de uma tonalidade, geramos o **campo harmônico** dessa tonalidade. Em qualquer tonalidade maior, os acordes seguem sempre a mesma ordem de qualidades: `I` Maior, `II` menor, `III` menor, `IV` Maior, `V` Maior (ou `V7` dominante), `VI` menor e `VII` diminuto."
                        },
                        {
                            "t": "tabela",
                            "titulo": "Funções harmônicas clássicas exemplificadas em Dó Maior",
                            "colunas": ["Função harmônica", "Graus principais", "Exemplos em Dó Maior", "Sensação sonora na música"],
                            "linhas": [
                                ["Tônica", "`I`, `VI`, `III`", "`C`, `Am`, `Em`", "Estabilidade, repouso e sensação de conclusão"],
                                ["Subdominante", "`IV`, `II`", "`F`, `Dm`", "Afastamento suave da casa e preparação de caminho"],
                                ["Dominante", "`V`, `V7`, `VII`", "`G`, `G7`, `Bdim`", "Tensão e expectativa que pedem resolução na Tônica"]
                            ]
                        }
                    ]
                }
            ],
            "pegadinhas": [
                {
                    "armadilha": "Confundir o símbolo `C7` com acorde de Dó com sétima maior.",
                    "verdade": "Na cifra universal, o número `7` sozinho significa **sétima menor** (`Bb` em Dó), formando o acorde dominante (`C - E - G - Bb`). Para indicar a sétima maior (`B` natural), usa-se `Cmaj7` ou `C7M`."
                },
                {
                    "armadilha": "Achar que o acorde invertido muda de nome para o nome da nota do baixo.",
                    "verdade": "As notas `E - G - C` continuam formando o acorde de **Dó Maior (`C`) em 1ª inversão** (cifrado como `C/E`), e não um acorde de Mi menor."
                }
            ]
        }
    ],
    "glossario": [
        {
            "termo": "Acidente",
            "definicao": "Sinal gráfico (`#` sustenido, `b` bemol ou `♮` bequadro) que altera a altura natural de uma nota em um semitom ou cancela uma alteração prévia."
        },
        {
            "termo": "Armadura de clave",
            "definicao": "Conjunto de sustenidos ou bemóis colocado logo após a clave no início da pauta, definindo a tonalidade da obra e alterando aquelas notas em todas as oitavas."
        },
        {
            "termo": "Bequadro",
            "definicao": "Sinal (`♮`) que anula o efeito de um sustenido ou bemol da armadura de clave ou de um acidente anterior dentro do mesmo compasso."
        },
        {
            "termo": "Cadência",
            "definicao": "Progressão de acordes que cria pontuação musical de repouso ou suspensão, como a cadência autêntica clássica formada pelos graus `I - IV - V - I`."
        },
        {
            "termo": "Círculo de quintas",
            "definicao": "Diagrama circular que organiza as 12 tonalidades maiores e suas 12 relativas menores de acordo com a quantidade de sustenidos (sentido horário) e bemóis (sentido anti-horário)."
        },
        {
            "termo": "Clave de Fá",
            "definicao": "Símbolo posicionado no pentagrama inferior que fixa a quarta linha na nota `F3` (Fá 3), orientando a leitura das regiões média e grave."
        },
        {
            "termo": "Clave de Sol",
            "definicao": "Símbolo posicionado no pentagrama superior cuja espiral envolve a segunda linha, fixando-a na nota `G4` (Sol 4) para leitura das regiões média e aguda."
        },
        {
            "termo": "Dó central (C4)",
            "definicao": "Nota de referência central do piano, correspondente à tecla 40 de 88, frequência aproximada de 261,63 hertz e número 60 na interface digital de instrumentos musicais (MIDI). Escreve-se na linha suplementar central entre as duas claves."
        },
        {
            "termo": "Enarmonia",
            "definicao": "Relação entre duas notas ou acordes escritos com nomes diferentes que produzem exatamente a mesma altura sonora no piano (como `F#3` e `Gb3`, ou `E#4` e `F4`)."
        },
        {
            "termo": "Inversão de acorde",
            "definicao": "Disposição de um acorde em que a nota mais grave (o baixo) não é a fundamental, mas sim a terça (1ª inversão), a quinta (2ª inversão) ou a sétima (3ª inversão)."
        },
        {
            "termo": "Linha suplementar",
            "definicao": "Pequeno traço horizontal desenhado acima ou abaixo do pentagrama para escrever notas que ultrapassam o limite das cinco linhas principais."
        },
        {
            "termo": "Loco",
            "definicao": "Indicação usada após um colchete de oitava (`8va`, `8vb`, `15ma` ou `15mb`) para avisar ao pianista que as notas voltam a soar exatamente na altura escrita."
        },
        {
            "termo": "Notação científica inglesa",
            "definicao": "Sistema padronizado que combina a letra da nota (`C` a `B`), o acidente (`#` ou `b`) e o número da oitava (`0` a `8`), identificando cada tecla de forma inequívoca (por exemplo, `C4`, `F#3`, `Bb4`)."
        },
        {
            "termo": "Oitava (8va / 8vb / 15ma / 15mb)",
            "definicao": "Indicação de transposição em oitavas inteiras na partitura: `8va` sobe 12 semitons, `8vb` desce 12 semitons, `15ma` sobe 24 semitons e `15mb` desce 24 semitons."
        },
        {
            "termo": "Pauta dupla",
            "definicao": "Conjunto de dois pentagramas unidos por uma chave à esquerda (clave de Sol em cima e clave de Fá embaixo), padrão para partituras de piano."
        },
        {
            "termo": "Sensível",
            "definicao": "Sétimo grau da escala maior (ou menor harmônica), situado a apenas 1 semitom abaixo da tônica, com forte tendência melódica de resolução ascendente."
        },
        {
            "termo": "Tétrade",
            "definicao": "Acorde de quatro notas distintas formado por empilhamento de terças: fundamental, terça, quinta e sétima."
        },
        {
            "termo": "Tonalidade relativa",
            "definicao": "Par formado por uma tonalidade maior e uma tonalidade menor que compartilham exatamente a mesma armadura de clave e as mesmas sete notas naturais da escala (por exemplo, Dó Maior e Lá menor)."
        },
        {
            "termo": "Tríade",
            "definicao": "Acorde básico de três notas formado por fundamental, terça e quinta."
        }
    ],
    "flashcards": [
        # --- CATEGORIA: nota-na-clave (14 cartas com staffNote visual) ---
        {
            "id": "fc-n01",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Identifique esta nota na pauta em notação inglesa com oitava:",
            "staffNote": {"clef": "treble", "letter": "C", "accidental": "natural", "octave": 4},
            "verso": "**C4** (Dó 4 — Dó central)\n\nFica na primeira linha suplementar inferior da clave de Sol, formando a ponte central para a clave de Fá. Corresponde à tecla 40 de 88 e ao número MIDI 60.",
            "dica": "É o único Dó situado bem no meio entre os dois pentagramas da pauta dupla."
        },
        {
            "id": "fc-n02",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Qual é esta nota exibida na clave de Sol (com oitava)?",
            "staffNote": {"clef": "treble", "letter": "G", "accidental": "natural", "octave": 4},
            "verso": "**G4** (Sol 4)\n\nSegunda linha da clave de Sol, contando de baixo para cima.",
            "dica": "A espiral central da clave de Sol nasce exatamente abraçando esta segunda linha."
        },
        {
            "id": "fc-n03",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Identifique a nota mostrada na clave de Sol (notação inglesa com oitava):",
            "staffNote": {"clef": "treble", "letter": "E", "accidental": "natural", "octave": 5},
            "verso": "**E5** (Mi 5)\n\nQuarto espaço da clave de Sol (de baixo para cima).",
            "dica": "Nos espaços da clave de Sol (F - A - C - E), o quarto espaço é a letra E."
        },
        {
            "id": "fc-n04",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Qual é esta nota com acidente na clave de Sol?",
            "staffNote": {"clef": "treble", "letter": "B", "accidental": "b", "octave": 4},
            "verso": "**Bb4** (Sib 4)\n\nTerceira linha da clave de Sol (`B4`) rebaixada em 1 semitom pelo bemol.",
            "dica": "A linha do meio na clave de Sol é sempre Si 4 (`B4`). Com bemol, toca-se a tecla preta imediatamente à esquerda."
        },
        {
            "id": "fc-n05",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Identifique esta nota acima do pentagrama da clave de Sol:",
            "staffNote": {"clef": "treble", "letter": "A", "accidental": "natural", "octave": 5},
            "verso": "**A5** (Lá 5)\n\nPrimeira linha suplementar superior da clave de Sol.",
            "dica": "A quinta linha é `F5`, o espaço acima dela é `G5`, e o primeiro traço suplementar acima é `A5`."
        },
        {
            "id": "fc-n06",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Qual é esta nota na clave de Sol (notação inglesa com oitava)?",
            "staffNote": {"clef": "treble", "letter": "F", "accidental": "natural", "octave": 4},
            "verso": "**F4** (Fá 4)\n\nPrimeiro espaço da clave de Sol.",
            "dica": "Fica imediatamente abaixo da linha âncora `G4` e inicia a sequência F - A - C - E."
        },
        {
            "id": "fc-n07",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Identifique esta nota alterada na clave de Sol:",
            "staffNote": {"clef": "treble", "letter": "C", "accidental": "#", "octave": 5},
            "verso": "**C#5** (Dó# 5)\n\nTerceiro espaço da clave de Sol (`C5`) elevado em 1 semitom pelo sustenido.",
            "dica": "Terceiro espaço da palavra F - A - C - E é `C5`, uma oitava acima do Dó central."
        },
        {
            "id": "fc-n08",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Qual é esta nota exibida na clave de Fá (notação inglesa com oitava)?",
            "staffNote": {"clef": "bass", "letter": "F", "accidental": "natural", "octave": 3},
            "verso": "**F3** (Fá 3)\n\nQuarta linha da clave de Fá, exatamente entre os dois pontos da clave.",
            "dica": "É a âncora principal da clave de Fá, cinco teclas brancas abaixo do Dó central (`C4`)."
        },
        {
            "id": "fc-n09",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Identifique esta nota na clave de Fá (atenção à oitava!):",
            "staffNote": {"clef": "bass", "letter": "C", "accidental": "natural", "octave": 3},
            "verso": "**C3** (Dó 3)\n\nSegundo espaço da clave de Fá. Soa uma oitava inteira abaixo do Dó central (`C4`).",
            "dica": "Nunca confunda o segundo espaço (`C3`, MIDI 48) com o Dó central (`C4`, MIDI 60)."
        },
        {
            "id": "fc-n10",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Qual é esta nota com acidente na clave de Fá?",
            "staffNote": {"clef": "bass", "letter": "F", "accidental": "#", "octave": 3},
            "verso": "**F#3** (Fá# 3)\n\nQuarta linha da clave de Fá (`F3`) elevada em 1 semitom pelo sustenido.",
            "dica": "Localize a linha dos dois pontos (`F3`) e desloque um semitom à direita para `F#3`."
        },
        {
            "id": "fc-n11",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Identifique esta nota grave na primeira linha da clave de Fá:",
            "staffNote": {"clef": "bass", "letter": "G", "accidental": "natural", "octave": 2},
            "verso": "**G2** (Sol 2)\n\nPrimeira linha (inferior) da clave de Fá.",
            "dica": "A base do pentagrama na clave de Fá é `G2` (uma oitava abaixo de `G3`, quarto espaço)."
        },
        {
            "id": "fc-n12",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Qual é esta nota na linha suplementar superior da clave de Fá?",
            "staffNote": {"clef": "bass", "letter": "C", "accidental": "natural", "octave": 4},
            "verso": "**C4** (Dó 4 — Dó central)\n\nPrimeira linha suplementar superior da clave de Fá.",
            "dica": "Mesma tecla do `C4` escrito abaixo da clave de Sol: a quinta linha é `A3`, o espaço acima é `B3`, e a linha seguinte é `C4`."
        },
        {
            "id": "fc-n13",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Identifique esta nota na linha suplementar inferior da clave de Fá:",
            "staffNote": {"clef": "bass", "letter": "E", "accidental": "natural", "octave": 2},
            "verso": "**E2** (Mi 2)\n\nPrimeira linha suplementar inferior da clave de Fá.",
            "dica": "A primeira linha é `G2`, o espaço logo abaixo é `F2`, e o primeiro traço suplementar abaixo é `E2`."
        },
        {
            "id": "fc-n14",
            "topico": "leitura-claves",
            "categoria": "nota-na-clave",
            "frente": "Qual é esta nota com bemol na clave de Fá?",
            "staffNote": {"clef": "bass", "letter": "E", "accidental": "b", "octave": 3},
            "verso": "**Eb3** (Mib 3)\n\nTerceiro espaço da clave de Fá (`E3`) rebaixado em 1 semitom.",
            "dica": "Fica imediatamente abaixo da linha âncora `F3` (quarta linha)."
        },

        # --- CATEGORIA: claves-referencias (6 cartas) ---
        {
            "id": "fc-r01",
            "topico": "leitura-claves",
            "categoria": "claves-referencias",
            "frente": "Qual é a notação inglesa, o número da tecla (de 1 a 88) e o número MIDI do Dó central?",
            "verso": "**C4** · **Tecla 40 de 88** · **Número MIDI 60**\n\nFrequência aproximada de 261,63 hertz.",
            "dica": "Não confunda `C4` (MIDI 60) com `C3` (MIDI 48, uma oitava abaixo)."
        },
        {
            "id": "fc-r02",
            "topico": "leitura-claves",
            "categoria": "claves-referencias",
            "frente": "Qual linha e qual nota servem de âncora para a clave de Sol?",
            "verso": "**2ª linha (de baixo para cima) = `G4` (Sol 4)**\n\nA espiral da clave de Sol circunda essa segunda linha.",
            "dica": "A clave de Sol também é chamada de clave de G."
        },
        {
            "id": "fc-r03",
            "topico": "leitura-claves",
            "categoria": "claves-referencias",
            "frente": "Qual linha e qual nota servem de âncora para a clave de Fá?",
            "verso": "**4ª linha (de baixo para cima) = `F3` (Fá 3)**\n\nOs dois pontos da clave ficam exatamente acima e abaixo dessa quarta linha.",
            "dica": "Entre `F3` e `C4` há cinco teclas brancas de subida (`F3 - G3 - A3 - B3 - C4`)."
        },
        {
            "id": "fc-r04",
            "topico": "leitura-claves",
            "categoria": "claves-referencias",
            "frente": "Na notação inglesa, qual nota está imediatamente à esquerda de `C4` no teclado?",
            "verso": "**`B3` (Si 3)**\n\nA numeração de oitava muda sempre na nota Dó (`C`). Portanto, todas as notas de `C3` até `B3` pertencem à oitava 3.",
            "dica": "A ordem é `A3`, `B3`, e então o salto para `C4`."
        },
        {
            "id": "fc-r05",
            "topico": "leitura-claves",
            "categoria": "claves-referencias",
            "frente": "Qual tecla física acionamos ao ler `E#4` ou `Cb4` na partitura?",
            "verso": "**`E#4` aciona a tecla de `F4`** e **`Cb4` aciona a tecla de `B3`**.\n\nPor não existir tecla preta entre Mi e Fá nem entre Si e Dó, o deslocamento de 1 semitom cai sobre a tecla branca vizinha.",
            "dica": "Sustenido significa sempre 1 semitom à direita; bemol significa 1 semitom à esquerda."
        },
        {
            "id": "fc-r06",
            "topico": "leitura-claves",
            "categoria": "claves-referencias",
            "frente": "Qual é a diferença de altura entre o segundo espaço da clave de Fá e o terceiro espaço da clave de Sol?",
            "verso": "**Duas oitavas exatas (24 semitons)**.\n\nO segundo espaço da clave de Fá é `C3` e o terceiro espaço da clave de Sol é `C5`, estando `C4` exatamente no meio entre os dois.",
            "dica": "`C3`, `C4` (ponte) e `C5` formam uma simetria perfeita na pauta dupla."
        },

        # --- CATEGORIA: oitavas-transposicao (6 cartas) ---
        {
            "id": "fc-o01",
            "topico": "oitavas-transposicao",
            "categoria": "oitavas-transposicao",
            "frente": "Se a partitura exibe `C5` na clave de Sol com a indicação `8va` acima da pauta, qual tecla real você deve tocar?",
            "verso": "**`C6`** (Dó 6)\n\nA marcação `8va` (*ottava alta*) desloca a execução **1 oitava acima (+12 semitons)**.",
            "dica": "`8va` sempre aparece acima do pentagrama para regiões agudas."
        },
        {
            "id": "fc-o02",
            "topico": "oitavas-transposicao",
            "categoria": "oitavas-transposicao",
            "frente": "Se a partitura exibe `G2` na clave de Fá com a indicação `8vb` abaixo da pauta, qual tecla real você deve tocar?",
            "verso": "**`G1`** (Sol 1)\n\nA marcação `8vb` (*ottava bassa*) desloca a execução **1 oitava abaixo (-12 semitons)**.",
            "dica": "O `b` de `8vb` lembra *bassa* (baixo/grave)."
        },
        {
            "id": "fc-o03",
            "topico": "oitavas-transposicao",
            "categoria": "oitavas-transposicao",
            "frente": "Quantos semitons e quantas oitavas a indicação `15ma` desloca na execução ao piano?",
            "verso": "**+2 oitavas (+24 semitons acima)**.\n\nSe a nota escrita for `E5`, você tocará `E7`.",
            "dica": "Na contagem inclusiva diatônica, a primeira oitava vai até 8 e a segunda oitava vai até 15."
        },
        {
            "id": "fc-o04",
            "topico": "oitavas-transposicao",
            "categoria": "oitavas-transposicao",
            "frente": "Qual é a nota real tocada quando um trecho na clave de Fá traz `C3` sob a indicação `15mb`?",
            "verso": "**`C1`** (Dó 1)\n\n`15mb` (*quindicesima bassa*) desloca a execução **2 oitavas abaixo (-24 semitons)**.",
            "dica": "Muito usada para alcançar os extremos graves próximos à nota `A0`."
        },
        {
            "id": "fc-o05",
            "topico": "oitavas-transposicao",
            "categoria": "oitavas-transposicao",
            "frente": "O que significa a palavra `loco` escrita após um colchete de `8va` ou `8vb`?",
            "verso": "**Retornar à altura escrita (0 oitavas de deslocamento)**.\n\nCancela a transposição de oitava e instrui a tocar exatamente na posição literal da pauta.",
            "dica": "Do italiano, literalmente 'no lugar'."
        },
        {
            "id": "fc-o06",
            "topico": "oitavas-transposicao",
            "categoria": "oitavas-transposicao",
            "frente": "Ao transpor uma melodia que começa em `C4` em `+3 semitons`, qual é a nova nota de partida?",
            "verso": "**`Eb4` ou `D#4`** (MIDI 63).\n\nSubir 3 semitons a partir de `C4` (MIDI 60) leva à altura equivalente a uma terça menor acima.",
            "dica": "Contando tecla a tecla a partir de `C4`: `C#4` (+1), `D4` (+2), `D#4 / Eb4` (+3)."
        },

        # --- CATEGORIA: armaduras-clave (6 cartas) ---
        {
            "id": "fc-a01",
            "topico": "tonalidades-armaduras",
            "categoria": "armaduras-clave",
            "frente": "Qual é a ordem fixa de entrada dos sustenidos nas armaduras de clave?",
            "verso": "**`F#` - `C#` - `G#` - `D#` - `A#` - `E#` - `B#`**\n\n(Fá, Dó, Sol, Ré, Lá, Mi, Si).",
            "dica": "A ordem dos bemóis é exatamente a leitura de trás para frente."
        },
        {
            "id": "fc-a02",
            "topico": "tonalidades-armaduras",
            "categoria": "armaduras-clave",
            "frente": "Qual é a ordem fixa de entrada dos bemóis nas armaduras de clave?",
            "verso": "**`Bb` - `Eb` - `Ab` - `Db` - `Gb` - `Cb` - `Fb`**\n\n(Si, Mi, Lá, Ré, Sol, Dó, Fá).",
            "dica": "Memorize a sequência inversa dos sustenidos."
        },
        {
            "id": "fc-a03",
            "topico": "tonalidades-armaduras",
            "categoria": "armaduras-clave",
            "frente": "Uma partitura exibe 3 sustenidos (`F#, C#, G#`) na armadura. Quais são a tonalidade maior e sua relativa menor?",
            "verso": "**Lá Maior (`A Major`)** e sua relativa **Fá# menor (`F# minor`)**.\n\nO último sustenido é `G#`; subindo 1 semitom chegamos a `A`.",
            "dica": "Para achar a relativa menor a partir de Lá Maior, desça 3 semitons: `F#`."
        },
        {
            "id": "fc-a04",
            "topico": "tonalidades-armaduras",
            "categoria": "armaduras-clave",
            "frente": "Uma partitura exibe 3 bemóis (`Bb, Eb, Ab`) na armadura. Quais são a tonalidade maior e sua relativa menor?",
            "verso": "**Mib Maior (`Eb Major`)** e sua relativa **Dó menor (`C minor`)**.\n\nO penúltimo bemol é `Eb`, dando diretamente a tonalidade maior.",
            "dica": "Dó menor (relativa de Mib Maior) é a tonalidade da 5ª Sinfonia de Beethoven."
        },
        {
            "id": "fc-a05",
            "topico": "tonalidades-armaduras",
            "categoria": "armaduras-clave",
            "frente": "Quais acidentes compõem a armadura de **Mi Maior (`E Major`)** e qual é sua relativa menor?",
            "verso": "**4 sustenidos (`F#, C#, G#, D#`)** · Relativa menor: **Dó# menor (`C# minor`)**.",
            "dica": "A sensível de Mi Maior é `D#`; conte na ordem até chegar a `D#`: Fá, Dó, Sol, Ré."
        },
        {
            "id": "fc-a06",
            "topico": "tonalidades-armaduras",
            "categoria": "armaduras-clave",
            "frente": "Se a armadura ativa está em **Fá Maior (`1b`: `Bb`)**, qual tecla devemos tocar ao ler a terceira linha da clave de Sol (`B4`) sem bequadro?",
            "verso": "**`Bb4` (Sib 4)**.\n\nA armadura aplica o bemol automaticamente a todas as notas da letra `B` em qualquer oitava, salvo quando cancelada por um bequadro (`♮`).",
            "dica": "Lembre sempre de conferir a armadura no início da linha antes de tocar notas naturais."
        },

        # --- CATEGORIA: acordes-harmonia (4 cartas) ---
        {
            "id": "fc-h01",
            "topico": "acordes-harmonia",
            "categoria": "acordes-harmonia",
            "frente": "Qual é a diferença estrutural entre uma tríade maior (`C`) e uma tríade menor (`Cm`)?",
            "verso": "A **terça**: na tríade maior a terça está a **4 semitons** da fundamental (`C - E - G`), enquanto na tríade menor ela é abaixada em 1 semitom, ficando a **3 semitons** (`C - Eb - G`).",
            "dica": "Ambas mantêm a quinta justa (+7 semitons)."
        },
        {
            "id": "fc-h02",
            "topico": "acordes-harmonia",
            "categoria": "acordes-harmonia",
            "frente": "Quais notas compõem os acordes `G7` e `Gmaj7`, e qual é a diferença entre eles?",
            "verso": "**`G7`** (7ª dominante): `G - B - D - F` (sétima menor, +10 semitons).\n**`Gmaj7`** (7ª maior): `G - B - D - F#` (sétima maior, +11 semitons).",
            "dica": "O símbolo `7` isolado indica sempre sétima menor; `maj7` indica sétima maior."
        },
        {
            "id": "fc-h03",
            "topico": "acordes-harmonia",
            "categoria": "acordes-harmonia",
            "frente": "Por que o acorde de `F#` Maior é grafado como `F# - A# - C#` e não como `F# - Bb - C#`?",
            "verso": "Pelo **empilhamento de terças (letras alternadas)**: a terça de Fá é sempre algum tipo de **Lá (`A`)**, nunca Si (`B`). Na partitura, `F# - A# - C#` preserva o desenho limpo de terças consecutivas.",
            "dica": "Para conferir a grafia de uma tríade, pule sempre uma letra do alfabeto musical: de `F`, pule `G` para chegar a `A`, e pule `B` para chegar a `C`."
        },
        {
            "id": "fc-h04",
            "topico": "acordes-harmonia",
            "categoria": "acordes-harmonia",
            "frente": "Qual nota ocupa o baixo na **1ª inversão** e na **2ª inversão** de uma tríade?",
            "verso": "**1ª inversão**: a **terça** fica no baixo.\n**2ª inversão**: a **quinta** fica no baixo.\n\nPor exemplo, em `F` (`F - A - C`): `A - C - F` é 1ª inversão (`F/A`) e `C - F - A` é 2ª inversão (`F/C`).",
            "dica": "A 3ª inversão só existe a partir de tétrades, colocando a sétima no baixo."
        }
    ]
}


def get_app_data():
    """Retorna o dicionario de dados didaticos e flashcards da plataforma."""
    return APP_DATA
