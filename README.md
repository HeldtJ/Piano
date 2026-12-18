# PianoPractice

Aplicativo offline (Progressive Web App) para estudo de partituras e piano: leitura nas claves de Sol e Fá, armaduras de clave, acordes, flashcards com repetição espaçada, treino prático e entrada de piano via Web MIDI USB. Funciona no Windows e no Android pelo navegador Chrome e pode ser instalado como aplicativo autônomo.

## Cópia de segurança da versão anterior

Antes de qualquer alteração nesta atualização, uma cópia integral e exata do estado anterior do repositório foi criada e preservada em:

`C:\Users\recjv\Documents\Projects\PianoPractice\BackupClone_1`

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `src/shell.html` | Esqueleto HTML (topo, navegação lateral e inferior, definições de ícones SVG) |
| `src/css/*.css` | Folhas de estilo concatenadas em ordem alfabética |
| `src/js/*.js` | Scripts JavaScript concatenados em ordem alfabética (o prefixo numérico define a ordem) |
| `build_piano_src/content_data.py` | Conteúdo didático, glossário e flashcards embutidos na aplicação |
| `manifest.webmanifest`, `sw.js`, `icons/` | Manifesto de instalação como aplicativo, Service Worker e ícones para modo offline |
| `index.html` | **Gerado** pelo script de build; não edite manualmente |

## Build e testes

```bash
python scripts/build_piano_app.py      # gera index.html (e valida a sintaxe do JavaScript se o Node estiver instalado)
python scripts/test_platform_v2.py     # executa a suíte automatizada de aceitação com Playwright
```

Ao publicar uma nova versão, incremente `CACHE_VERSION` em `sw.js` para que o aplicativo instalado reconheça e atualize o cache offline.

---

## Registro de Erros Encontrados e Soluções Aplicadas

Esta seção documenta todos os problemas diagnosticados na auditoria do código (motor de áudio, comportamento do teclado, limpeza visual, desempenho, estabilidade da pauta e responsividade em telas móveis) e as respectivas soluções implementadas.

### 1. Motor de áudio, latência de toque e entrada MIDI (`A1`–`A9`)

| Código | Erro diagnosticado | Solução aplicada |
|---|---|---|
| **A1** | **Atraso artificial e bloqueio de desbloqueio em dispositivos móveis (`wireGestureKeys`)**: as constantes `KEY_SOUND_DELAY_MS = 40` e `KEY_HOLD_COMMIT_MS = 160` adiavam o som e o registro da resposta via `setTimeout`, somando 40 a 160 milissegundos de latência e quebrando a ativação síncrona do `AudioContext` exigida no gesto do usuário (causando primeiros toques mudos em celulares). | Removidos `KEY_SOUND_DELAY_MS` e `KEY_HOLD_COMMIT_MS`. O disparo sonoro (`audio.playNote`) e a avaliação da nota (`evaluateKeyboardAnswer`) agora ocorrem de forma **síncrona dentro de `pointerdown`**. Aplicado `touch-action: pan-y` em `.tk-board .piano-keys-track` e `.tk-board .piano-key` para evitar que microdeslizes horizontais nas teclas disparem `pointercancel` ou rolagem acidental após o disparo imediato. |
| **A2** | **Desbloqueio incompleto de áudio e ausência de rearmamento (`PianoAudioEngine.installUnlock`)**: o ouvinte registrava apenas `pointerdown` e `keydown` e removia ambos permanentemente após o primeiro sucesso, falhando em navegadores que exigem `touchend` ou `click` (como WebKit no iOS) e deixando o áudio travado caso o contexto passasse a `suspended` ou `interrupted` após ir para segundo plano. | Passou a escutar `pointerdown`, `touchend`, `click` e `keydown` na fase de captura (`_armUnlock()` / `_disarmUnlock()`), monitorando os eventos `statechange` do `AudioContext` e `visibilitychange` do documento para rearmar automaticamente os ouvintes sempre que `ctx.state !== 'running'`. |
| **A3** | **Estado `handle.pending` nunca limpo ao retomar o contexto (`PianoAudioEngine.playNote`)**: quando `ctx.state !== 'running'`, `handle.pending` era inicializado como `true` e jamais voltava para `false` quando a promessa de `this.resume()` resolvia, mantendo o controle em estado pendente obsoleto. | Quando `ctx.state === 'running'`, `_voice()` executa de forma síncrona em 0 milissegundos. Quando o contexto está suspenso, `this.resume()` é chamado sincronamente dentro do evento de toque, e `handle.pending = false` é atualizado antes de verificar `!handle.cancelled` dentro de `resume().then(...)`. |
| **A4** | **Estalos ao soltar notas ou roubar vozes (`releaseNote` e limite `maxVoices`)**: `cancelScheduledValues(now)` era chamado sem reter o valor instantâneo de ganho, causando descontinuidades bruscas (cliques/estalos). Além disso, ao atingir o limite de polifonia (`maxVoices`), o motor roubava notas ainda sustentadas mesmo havendo vozes já liberadas na fila. | Criado o auxiliar `_holdAndFadeVoice()`, que retém o ganho instantâneo via `cancelAndHoldAtTime(now)` (com alternativa segura `setValueAtTime(Math.max(0.0001, g.value), now)`) antes de aplicar `setTargetAtTime(0.0001, now, ...)`. As vozes liberadas recebem `voice.released = true` e têm prioridade de descarte antes das notas ainda ativas. |
| **A5** | **Corte abrupto ao final de notas curtas (`PianoAudioEngine._voice`)**: `osc.stop(now + dur + 0.3)` interrompia os osciladores enquanto a curva exponencial `setTargetAtTime` ainda possuía amplitude residual audível em notas curtas (0,35 a 0,55 segundos). | Adicionada rampa linear explícita `linearRampToValueAtTime(0.0001, stopTime - 0.015)` antes de `osc.stop(stopTime)` e suporte ao parâmetro opcional `startOffset` (padrão `0`) para agendamento preciso no relógio de áudio. |
| **A6** | **Ruído em degraus ao ajustar o volume (`PianoAudioEngine.setVolume`)**: o uso direto de `setValueAtTime` durante o arraste do controle deslizante gerava ruído de quantização (efeito zíper). | Passou a aplicar `setTargetAtTime(this.volume, now, 0.01)` quando o contexto está em execução (`ctx.state === 'running'`), mantendo `setValueAtTime` apenas como alternativa inicial. |
| **A7** | **Oscilação de temporizadores em acordes e sequências sem cancelamento (`playChord`, `playArpeggio`, `play-scale`, `play-cadence` e `cleanup()`)**: `playChord` utilizava `setTimeout(..., idx * 4)` (sujeito a variação de temporização e múltiplas chamadas concorrentes de `resume()`), enquanto arpejos, escalas e cadências encadeavam `setTimeout` sem rastreamento, gerando sobreposição sonora e mutações em elementos desconectados ao trocar de tela ou reiniciar a reprodução. | `playChord` agora chama `resume()` uma única vez e agenda cada voz no relógio do Web Audio por meio de `startOffset` (`idx * 0.008`). Adicionados `scheduleSequence()` e `cancelSequences()` com a fila `_seqTimers` em `PianoAudioEngine`, cancelando sequências anteriores ao iniciar novos arpejos, escalas ou cadências e ao sair da tela em `cleanup()`. |
| **A8** | **Ordem invertida na entrada MIDI (`handleMidiMessage`)**: `revealMidiKey(activeRoot, midi)` — que pode reconstruir todas as 88 teclas, recriar a régua de oitavas, forçar recálculo de layout e rolar o contêiner — era executada antes de `audio.playNote(keyObj.freq)`. | Reordenado o tratamento de `isNoteOn` para disparar `audio.playNote(keyObj.freq)` primeiro, antes de `revealMidiKey()`, atualizações visuais de tecla ou avaliação da resposta (`evaluateKeyboardAnswer()`). |
| **A9** | **Atraso na retomada do áudio e limiar rígido de toque nas ferramentas (`wireKeyboardScrollAndPointer`)**: nos teclados das ferramentas de exploração, `audio.resume()` não era chamado em `pointerdown` e movimentos de apenas 6 pixels já cancelavam o toque. | Adicionada chamada imediata de `audio.resume()` no `pointerdown` e ampliada a tolerância de microdeslize de `6 px` para `14 px` antes de considerar o gesto como arraste. |

### 2. Remoção da rolagem automática do teclado e régua de oitavas

| Erro diagnosticado | Solução aplicada |
|---|---|
| **Rolagem automática indesejada para a nota pedida ou errada**: em `updateTecladoStage` e `evaluateKeyboardAnswer`, chamadas a `revealKeyHorizontally(...)` deslocavam horizontalmente o teclado até a nota sorteada ou até o gabarito após um erro, entregando a posição da resposta e desorientando o estudante. | Removidas ambas as chamadas a `revealKeyHorizontally` em `updateTecladoStage` e `evaluateKeyboardAnswer`. A centralização inicial permanece apenas na montagem do palco (`fitTrainerKeyboard(tk, t, true)`), preservando `ΔscrollLeft === 0 px` durante a troca de notas, acertos, erros ou pulos. O botão explícito `Centralizar C4` foi mantido exclusivamente nas ferramentas de exploração. |
| **Régua de oitavas ausente nas ferramentas, estreita demais, sem subdivisões e com risco de duplo arraste**: `.tk-oct-strip` existia apenas no treino com `24 px` de altura (abaixo do mínimo tátil de `44 px`), faltava nos quatro teclados das ferramentas (`buildToolPianoDock`), não possuía marcações intermediárias, destacava `C4` mesmo com a marcação desligada e competia com os ouvintes de ponteiro da faixa de teclas. | Implementada `.tk-oct-strip` tanto no palco do treino (`mountTecladoStage`) quanto nos quatro módulos de ferramentas (`buildToolPianoDock`, com sincronização da variável `--wk` e atualização automática em `_afterRender`). Adicionadas marcas de oitava em todo `Dó` (`midi % 12 === 0`) e marcações intermediárias de meia oitava em `Fá` (`midi % 12 === 5`), respeitando o formato (`C1`–`C8` ou `Dó1`–`Dó8`) e aplicando `.tk-oct-c4` somente quando `showMiddleC === true`. A faixa recebeu `min-height: 44px`, `touch-action: pan-x`, cursor de arraste, `aria-label` descritivo e isolamento via `wireOctaveStripScroll` com `e.stopPropagation()` (e filtro `!e.target.closest('.tk-oct-strip')` em `wireGestureKeys` e `wireKeyboardScrollAndPointer`) para rolar o teclado sem conflito nem disparo acidental de notas. |

### 3. Redução de poluição visual, padrões iniciais e ícones redundantes

| Erro diagnosticado | Solução aplicada |
|---|---|
| **Rótulos nas teclas e destaque de Dó central (`C4`) ativados por padrão**: em um estado limpo sem preferências salvas, o aplicativo iniciava exibindo nomes sobre todas as teclas e a marcação fixa do Dó central (`C4`), reduzindo o desafio de leitura no teclado. | Alterado o estado padrão (`estadoVazio().cfg`, `modState.tool`, `modState.training`, `applyStoredPrefs()` e `renderTraining()`) para `showKeyLabels: false` e `showMiddleCMarker: false`. O controle `cfgShowMiddleC` (*Marcar Dó central (C4) no teclado*) foi adicionado na seção de Teclado das Configurações (`openSettingsDialog`), junto a `cfgShowKeyLabels`. Quando desativado, o aplicativo omite `.is-middle-c`, `.middle-c-marker`, `.middle-c-tag`, `.tk-oct-c4` e o indicador correspondente na legenda. |
| **Botão de configurações redundante e símbolos SVG ociosos**: a barra superior do treino exibia `#btnSessionCfg`, duplicando a engrenagem global `#btn-config` presente no cabeçalho `.topo`. Além disso, `src/shell.html` carregava 9 definições `<symbol>` nunca referenciadas pela interface. | Removido `#btnSessionCfg` do modo normal de `#/treino` e removidos os 9 símbolos não utilizados em `src/shell.html` (`i-cronometro`, `i-bandeira`, `i-lua`, `i-video`, `i-link`, `i-doc`, `i-externo`, `i-ampliar` e `i-imagem`). |

### 4. Persistência não bloqueante por nota (`registrarTreinoResultado`)

| Erro diagnosticado | Solução aplicada |
|---|---|
| **Serialização síncrona e atualização completa da interface a cada nota respondida**: `registrarTreinoResultado()` em `src/js/20-engine-shell.js` executava `salvar()`, `atualizarNav()` e `atualizarPaineis()` de forma síncrona a cada nota tocada, bloqueando o fio principal logo após o `pointerdown`. | `registrarTreinoResultado()` passou a atualizar `S.treino` apenas em memória de forma síncrona e agendar `salvar()`, `atualizarNav()` e `atualizarPaineis()` de modo agrupado e assíncrono (`scheduleTreinoPersist()`, com temporizador coalescido de `32 ms`). Criados `flushTreinoPersist()` — acionado imediatamente ao concluir sessão (`registrarSessaoTreino()`), exportar dados (`exportarProgresso()`), navegar (`rota()` / `hashchange`), ocultar ou fechar a página (`pagehide` / `visibilitychange`) — e `cancelTreinoPersist()`, que descarta gravações pendentes sem sobrescrever dados recém-apagados ou importados em `limparTodosDados()` e `importarProgresso()`. |

### 5. Estabilidade vertical da pauta em erros de oitava

| Erro diagnosticado | Solução aplicada |
|---|---|
| **Salto vertical da pauta e deslocamento do teclado em erros de oitava (`390×844`)**: quando o usuário tocava uma nota fora da janela corrente (`outOfWindow`), `paintTrainerStaff` recalculava a geometria e expandia o `viewBox` da pauta (por exemplo, de `150.0` para `202.5`), empurrando o teclado para baixo durante o feedback de erro. | `computeTrainerGeometry(t, p)` passou a travar a janela vertical `win` estritamente por `(clef, pianoRange)` na criação do palco, mantendo o `viewBox` imutável durante toda a sessão (`ΔkbTop === 0 px` em `390×844`). Em erros extremos de oitava, a nota tocada em vermelho tem seu degrau diatônico limitado a um valor **inteiro** dentro de `[geo.win.lo + 2, geo.win.hi - 2]` e exibe um indicador direcional discreto (`↑` ou `↓`) ao lado da cabeça da nota. |

### 6. Modo foco (`body.modo-foco`), alvos de toque, impressão e limpeza técnica

| Erro diagnosticado | Solução aplicada |
|---|---|
| **Ausência de acesso às Configurações no modo tela cheia (`body.modo-foco`) e quebra da engrenagem em telas estreitas**: ao ocultar `.topo` no modo foco, o usuário ficava sem acesso à engrenagem de configurações; além disso, em celulares em retrato (`390×844`), a quebra em linha flexível empurrava a engrenagem para o canto esquerdo da segunda linha. | Adicionado o botão `#btnFocusCfg` (`.tk-cfg`) em `.tk-hud`, oculto no modo normal e visível com `44×44 px` exclusivamente em `body.modo-foco`, abrindo a seção de teclado em `openSettingsDialog('teclado')`. Em `@media (max-width: 560px)`, aplicado grid de duas linhas em `body.modo-foco .tk-hud` mantendo o botão de sair no canto superior esquerdo e a engrenagem sempre ancorada no canto superior direito. |
| **Perda do identificador `#btnConnectMidi` ao reabrir as Configurações**: ao abrir o diálogo de Configurações pela segunda vez, `openSettingsDialog` consultava `document.getElementById('btnConnectMidi')` antes de limpar o conteúdo antigo de `#dialogo`, removendo indevidamente o atributo `id` do novo botão de conexão MIDI. | Atualizada a verificação em `openSettingsDialog` (`src/js/30-piano-modules.js`) para só remover o `id` duplicado quando o elemento já existente estiver fora de `#dialogo` (`existingMidiBtn && !dlg.contains(existingMidiBtn)`). |
| **Alvos de toque inferiores a `44×44 px`, falta de respiro em `.tk-hint` e risco de estouro horizontal em `390×844`**: botões da barra e do palco de treino (`.quiz-mode-btn`, `.btn-mini`, `.tk-end`, `.tk-skip`, `.tk-exit`, `.tk-oct-strip`) possuíam dimensões menores que `44 px` em regras base e em `@media (max-width: 640px)` / `@media (orientation: landscape) and (max-height: 520px)`. Em `body.modo-foco`, `.tk-hint` ficava colada ao teclado sem margem inferior. | Padronizado `min-width: 44px; min-height: 44px` para todos os controles interativos da barra e do palco de treino (incluindo quebras responsivas de `390×844` com `flex-wrap: wrap` e `min-width: 0` sem transbordamento horizontal, além das regras de retrato e paisagem) e adicionada `margin-bottom: .5rem` em `body.modo-foco .tk-hint`. |
| **Falta de folha de estilo para impressão e código/CSS morto residual**: `src/css/styles.css` não possuía bloco `@media print` e mantinha classes e ramificações de código não utilizadas (como `.midi-pill-btn`, `.btn-dock`, `.device-strip`, `.tool-audio-controls`, `.midi-more`, `.midi-more-body`, `.treino-settings-drawer`, `.oct-jump-btn`, `buildMidiBarElement(false)` e callbacks obsoletos). | Restaurado `@media print` em `src/css/styles.css` adaptado aos seletores do PianoPractice e removidas todas as regras CSS e ramificações JavaScript mortas identificadas na auditoria, preservando integralmente a paleta claro/escuro de referência, a tipografia Sans dos títulos e o design do teclado e da pauta. |

### 7. Refinamentos visuais adicionais (aprovados)

| Item | Alteração aplicada |
|---|---|
| **Ícones SVG uniformes nas ferramentas** | Substituídos os emojis decorativos (`⭐`, `🎹`, `🎶` e `🔁`) em `#/x-partitura`, `#/x-acordes` e `#/x-tonalidades` por ícones SVG do conjunto `#i-*` (`#i-musica`, `#i-oitava`, `#i-acorde`) ou texto limpo (`C4 (Dó central)`). |
| **Botão `Centralizar C4` no treino prático** | Adicionado o botão discreto `[data-role="tk-center-c4"]` (`≥ 44×44 px`) ao lado de `Pular` em `.tk-actions` para centralizar manualmente o teclado no Dó central (`C4`) sem disparar áudio nem registrar resposta. |
| **Cartão inicial sem ícone ornamental de fundo** | Removido o bloco decorativo `.hero-arte` (HTML e CSS) do cartão principal da página inicial. |
| **Sombreado de extensão da clave na régua de oitavas** | Adicionada a faixa sutil `.tk-oct-range` dentro de `.tk-oct-strip` no treino prático indicando a região de leitura da clave ativa (Sol, Fá ou pauta dupla), sem revelar a posição da nota sorteada. |

### 8. Linhas suplementares opcionais no treino prático

| Item | Funcionalidade implementada |
|---|---|
| **Opção *Incluir linhas suplementares* em Configurações → Treino prático** | Adicionado o controle persistido `chkIncludeLedgerLines` (desativado por padrão) exclusivamente no diálogo de configurações (`#dialogo`), sob a seção de leitura de notas dos modos Teclado e Escrita. Quando desativada, preserva integralmente a extensão padrão anterior (`C4` a `A5` na clave de Sol, `E2` a `C4` na clave de Fá e `E2` a `A5` na pauta dupla). Quando ativada, amplia a extensão em até três linhas suplementares acima e abaixo de cada clave (clave de Sol de `F3` a `E6`, clave de Fá de `A1` a `G4` e pauta dupla de `A1` a `E6`, respeitando a extensão de teclado selecionada) e aplica sorteio estratificado em duas etapas (50% de probabilidade para notas em linhas suplementares e 50% para notas normais da pauta), mantendo o `viewBox` da pauta travado e a guarda de limites musicais no teclado. |

### 9. Sorteio equilibrado, caderno de erros por clave e revisão (seção 14 dos testes)

| Item | Funcionalidade implementada |
|---|---|
| **Primeira nota sorteada** | A sessão não começa mais sempre no Dó central (C4), que acumulava acertos fáceis e enviesava a precisão. |
| **Saco embaralhado** | `drawStepFromBag` usa um saco por categoria (dentro da pauta, suplementares abaixo, suplementares acima): todas as alturas aparecem antes de repetir, e a mesma nota nunca vem duas vezes seguidas. A proporção de suplementares segue um acumulador exato (25%, 50% ou 75%) e alterna abaixo/acima. As notas mais fracas do caderno ganham uma cópia extra no saco. |
| **Novas opções em Configurações → Treino** | *Notas em linhas suplementares* (25/50/75%), *Frequência dos acidentes* (10/25/50%), *Evitar Mi♯, Si♯, Fá♭ e Dó♭* (ligado por padrão) e *Movimento entre notas* (livre, graus conjuntos e terças, saltos de quarta a oitava). |
| **Caderno de erros por clave** | A chave do registro inclui a clave de leitura (`sol:A3`, `fa:A3`). Cada registro guarda as últimas 10 tentativas (`recent`), a sequência de acertos (`streak`) e o tempo médio de resposta (`avgMs`). Registros antigos sem clave continuam válidos. |
| **Fraqueza = precisão recente + tempo** | `treinoErrosOrdenados` ordena pela taxa de erro recente e pela lentidão (média acima de 3 s). Um item sai do caderno depois de 3 acertos seguidos; uma nota certa mas lenta entra como fraca. |
| **Revisão na clave original** | A revisão escolhe a clave dos itens mais fracos (registros antigos: abaixo de C4 contam como Fá) e volta à clave escolhida ao sair. O botão *Treinar* de cada item revisa só aquele item (`#/treino?focus=errors&item=...`). |
| **Mapa de fraquezas** | O caderno e o início mostram as notas fracas desenhadas na pauta (`renderNoteRow`), em vermelho (menos de 50% de acerto recente) ou âmbar (acerta pouco ou demora). |
| **Fim de sessão** | As notas erradas e as 3 mais lentas aparecem na pauta, com o botão *Treinar estas agora* que revisa só essas notas. |
| **Interface do treino** | Cabeçalho único nos três modos (progresso, acertos, erros, sequência, Encerrar), abas curtas (*Teclado, Escrita, Armaduras*), pauta da Escrita maior com toque e arraste para posicionar, teclas mais altas no celular, alternativas de armadura em grade 2×2 com o nome no formato escolhido, seta acima da nota atual (sinal além da cor) e abas das configurações com esmaecimento na borda. |
