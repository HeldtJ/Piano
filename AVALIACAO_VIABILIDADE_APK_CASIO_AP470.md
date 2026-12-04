# Avaliação Técnica de Viabilidade: Conexão MIDI com o Piano Digital Casio AP-470 no Android (PWA com Web MIDI versus Futuro Aplicativo `.apk`)

## Premissa Fixa de Hardware

Esta avaliação parte de uma premissa técnica fixa e verificada na documentação do fabricante: **o piano digital Casio Celviano AP-470 não possui interface Bluetooth nem Bluetooth Low Energy (BLE)**. Sua única interface física para transmissão e recepção de dados *Musical Instrument Digital Interface (MIDI)* é a conexão cabeada via *Universal Serial Bus (USB)*.

Por esse motivo, soluções baseadas em Bluetooth nativo ou adaptadores sem fio externos ficam **explicitamente descartadas** desta análise, concentrando-se exclusivamente na arquitetura USB cabeada entre o Casio AP-470 e um celular ou tablet Android.

---

## 1. Hardware, Portas do Manual do Casio AP-470 e Cabos OTG no Android

De acordo com o manual oficial do Casio Celviano AP-470, o instrumento dispõe de **duas portas USB físicas distintas**, com funções completamente diferentes que não devem ser confundidas:

| Porta no Casio AP-470 | Formato do Conector | Localização Típica | Função Oficial (Manual) | Serve para MIDI no Android? |
|---|---|---|---|---|
| **`USB TO HOST`** | Conector quadrado **USB Tipo B** (*USB Type-B*) | Painel inferior/traseiro de conexões | Troca bidirecional de dados MIDI com computador ou dispositivo móvel | **Sim** (única porta MIDI do instrumento) |
| **`USB TO DEVICE`** | Conector retangular **USB Tipo A** (*USB Type-A*) | Painel frontal/lateral de acesso ao usuário | Leitura e gravação em pendrives (áudio `.wav` e canções na memória interna) | **Não** (uso exclusivo para unidades flash USB) |

### Cadeia física recomendada para conectar ao Android

Para ligar a porta `USB TO HOST` (USB Tipo B) do Casio AP-470 a um celular ou tablet Android compatível com modo *USB Host*, existem duas montagens válidas:

1. **Cabo padrão USB Tipo B para USB Tipo A + Adaptador *On-The-Go (OTG)* para USB Tipo C** (ou Micro-USB, em aparelhos mais antigos): é a combinação mais comum e fácil de testar, usando um cabo tradicional de impressora com boa blindagem (preferencialmente de até 2 metros) ligado ao adaptador OTG que entra no celular.
2. **Cabo direto USB Tipo B para USB Tipo C**: elimina a emenda intermediária do adaptador OTG, reduzindo pontos de folga mecânica. Deve ser um cabo certificado para **dados** (e não apenas carregamento), compatível com negociação *USB Host/OTG*.

Seguindo a boa prática descrita no manual da Casio, recomenda-se ligar o piano digital após conectar o cabo ao dispositivo móvel (ou abrir o aplicativo/navegador somente depois de o Casio AP-470 estar ligado e inicializado) para garantir a correta enumeração USB.

---

## 2. Reconhecimento como Dispositivo USB-MIDI *Class Compliant*

O Casio AP-470 implementa o padrão **USB-MIDI *Class Compliant*** (compatível nativamente com a especificação universal de classe de áudio e MIDI via USB). Na prática, isso traz três consequências diretas:

- **Sem necessidade de *drivers* proprietários**: não é necessário instalar nenhum arquivo executável ou pacote da Casio no Android (o que sequer seria possível em aparelhos não modificados).
- **Identificação automática pelo sistema**: ao ser conectado, o piano identifica-se no barramento USB como dispositivo padrão **`CASIO USB-MIDI`**.
- **Suporte nativo do sistema operacional**: o Android (a partir da versão 6.0 Marshmallow, *Application Programming Interface (API)* nível 23, com suporte de hardware a modo *USB Host* e subsistema de áudio/MIDI no núcleo Linux) reconhece o instrumento automaticamente por meio do serviço nativo `android.media.midi` (`android.software.midi`).

**Atenção ao modo USB no Android**: em alguns smartphones, ao conectar um periférico via OTG, a barra de notificações exibe uma opção de uso da porta USB (frequentemente definida por padrão como *Transferência de arquivos* ou *Apenas carregamento*). Caso o navegador ou aplicativo não liste o piano imediatamente, basta abrir a notificação USB do sistema e selecionar o modo **MIDI**.

---

## 3. Leitura via API MIDI Nativa do Android (`MidiManager`) versus Web MIDI no Google Chrome para Android (PWA)

Existem dois caminhos principais de software para ler as notas tocadas no Casio AP-470 a partir de um celular Android:

| Critério Técnico | Caminho A: *Web MIDI API* no Google Chrome para Android (PWA em HTTPS) | Caminho B: Aplicativo Android `.apk` Nativo (ou *WebView* + Ponte `MidiManager`) |
|---|---|---|
| **Interface de leitura MIDI** | `navigator.requestMIDIAccess({ sysex: false })` diretamente em *JavaScript* na plataforma `Guia_Piano_Partituras.html`. | `android.media.midi.MidiManager` em Kotlin ou Java (recebendo pacotes em `MidiReceiver` conectado à `MidiOutputPort` do piano). |
| **Exigência de contexto seguro (`HTTPS`)** | **Obrigatória.** No Chrome para Android, a *Web MIDI API* funciona apenas em origens seguras (`https://...` ou `http://localhost`). Não funciona ao abrir o arquivo diretamente por `file://`. | **Dispensada.** Um `.apk` nativo ou *WebView* empacotando o HTML em pasta local (`file:///android_asset/`) acessa o hardware MIDI de forma 100% offline, sem servidor externo. |
| **Funcionamento offline** | **Possível via *Progressive Web App (PWA)***: após o primeiro carregamento em HTTPS, um *Service Worker* armazena o arquivo localmente em cache para uso sem internet. | **Nativo desde a instalação:** o código e os dados já ficam dentro do pacote `.apk`, funcionando offline mesmo no primeiro uso sem nunca ter acessado a internet. |
| **Manutenção e base de código** | **Base única:** o mesmo arquivo HTML atende computador e celular sem compilação Android, Gradle ou assinatura de pacote. | **Projeto adicional:** exige manter código nativo Android, ponte *JavaScript* (`@JavascriptInterface` ou `WebMessagePort`), atualizações e geração de novo `.apk` a cada mudança. |
| **Observação de arquitetura no `MidiManager`** | Não se aplica (a API web já separa claramente `inputs` e `outputs`). | Na API nativa do Android, a nomenclatura é invertida em relação ao ponto de vista do piano: o fluxo de notas que **sai** do Casio AP-470 rumo ao celular chega por uma **`MidiOutputPort`** aberta no objeto `MidiDevice`. |

---

## 4. Permissões de USB nos Dois Cenários

O comportamento de permissões varia conforme a camada utilizada no Android:

1. **API MIDI Nativa do Android (`android.media.midi.MidiManager`)**:
   - Quando o teclado é *USB-MIDI class compliant*, o próprio serviço de sistema do Android assume o acesso ao barramento USB e expõe o instrumento via `MidiManager`.
   - Em geral, **não aparece janela pop-up de permissão USB** para o usuário a cada conexão, bastando declarar o recurso no manifesto do aplicativo (`<uses-feature android:name="android.hardware.midi" android:required="false" />`), sem permissões sensíveis em tempo de execução.
2. **API USB de Baixo Nível do Android (`android.hardware.usb.UsbManager`)**:
   - Só seria necessária caso o aplicativo precisasse conversar diretamente com interfaces USB fora do padrão *class compliant* (o que **não** é o caso do Casio AP-470).
   - Nesse modo bruto, o Android exibe um diálogo modal do sistema (*"Permitir que o aplicativo acesse o dispositivo USB?"*) sempre que o cabo é desconectado e reconectado (a menos que haja associação explícita por filtro de dispositivo).
3. **Google Chrome para Android (*Web MIDI API*)**:
   - Por segurança de navegador, ao chamar `navigator.requestMIDIAccess()`, o Chrome exibe um aviso discreto solicitando autorização para o site acessar dispositivos MIDI (*"Permitir"* ou *"Bloquear"*).
   - Uma vez concedida a permissão para o endereço `https://` da plataforma, o navegador memoriza a escolha para sessões futuras (podendo ser redefinida nas configurações do site caso o usuário toque em *Bloquear* acidentalmente).

---

## 5. Latência e Impacto na Experiência de Estudo

Do ponto de vista temporal, o enlace USB-MIDI apresenta desempenho excelente para fins pedagógicos:

- **Latência do barramento USB-MIDI**: o tráfego ocorre em *USB Full Speed* (12 megabits por segundo) com pacotes curtos de 4 bytes no protocolo USB-MIDI, resultando tipicamente em **1 a 4 milissegundos** de atraso físico entre o pressionamento da tecla no Casio AP-470 e a chegada do evento ao sistema operacional Android.
- **Latência até a interface de treino**: o processamento no evento `onmidimessage` do navegador (ou ponte `MidiManager` → *WebView*) e a atualização visual da nota na tela adicionam, em aparelhos modernos, cerca de **5 a 15 milissegundos**.
- **Fator decisivo para o Casio AP-470 (áudio próprio do piano)**: durante a prática de leitura de partituras, **quem gera o som para os ouvidos do estudante é o próprio Casio AP-470** (nos seus alto-falantes integrados ou fones de ouvido), com resposta sonora interna praticamente instantânea. Como o celular atua apenas como **validador visual, marcador de acerto/erro e registrador estatístico** (podendo manter desligado o eco de áudio sintetizado do navegador), uma eventual variação de 10 a 20 milissegundos na tela é **totalmente imperceptível** para o aprendizado. A latência só seria um problema se o usuário tentasse usar o celular como sintetizador principal de áudio via alto-falantes ou fones Bluetooth.

---

## 6. Limitação de Porta Única no Celular e Carregamento Simultâneo via Hub

Um ponto prático importante no uso prolongado é a alimentação elétrica do celular ou tablet:

- **A porta `USB TO HOST` do Casio AP-470 não carrega o celular**: o piano possui fonte de alimentação própria ligada à tomada e atua apenas como *periférico USB (device)*; é o celular, no papel de *USB Host (OTG)*, que fornece a pequena corrente de referência para a interface lógica do cabo.
- **Limitação da porta única**: em aparelhos Android com apenas uma entrada USB Tipo C, conectar um adaptador OTG simples ocupa fisicamente a única porta disponível, impedindo conectar o carregador de parede ao mesmo tempo.
- **Uso de *Hub* USB-C com *Power Delivery (PD) pass-through***: para estudar por longos períodos carregando o celular simultaneamente, é necessário um **hub USB-C ativo com suporte simultâneo a dados OTG e entrada *Power Delivery (PD)*** (onde o carregador entra na porta PD do hub e o cabo do Casio AP-470 entra em uma porta USB Tipo A de dados do hub).
- **Ressalvas reais de compatibilidade**:
  - Cabos divisores passivos em formato "Y" de baixo custo frequentemente falham: ou carregam sem passar dados MIDI, ou reconhecem o piano sem carregar o aparelho.
  - Alguns modelos de celulares Android intermediários possuem controladores USB Tipo C que não realizam troca simultânea de papel de energia (*Power Role Swap* em modo *Dual Role Data/Power*) com todos os hubs do mercado.
  - Em sessões normais de estudo (20 a 60 minutos), o consumo elétrico apenas para ler eventos MIDI é baixo; quando o hub com *Power Delivery* não for compatível com determinado modelo de telefone, a conexão OTG direta com a bateria carregada resolve o uso sem dificuldades.

---

## 7. Validação da Nota Tocada (`noteOn`, `C4 = 60`, Enarmonia e Filtragem)

Independentemente de os bytes chegarem pela *Web MIDI API* ou pelo `MidiManager` nativo, a lógica de validação pedagógica no protocolo **MIDI 1.0** segue regras exatas e determinísticas:

1. **Identificação do comando de nota pressionada (`Note On`)**:
   - Extrai-se o tipo de mensagem ignorando o canal MIDI (`status = data[0] & 0xF0`).
   - Uma tecla pressionada corresponde a `status === 0x90` **com `velocity > 0`** (`data[2] > 0`).
2. **Tratamento obrigatório de `velocity === 0` como `Note Off`**:
   - Pela especificação oficial MIDI 1.0 (especialmente quando instrumentos utilizam *running status*), diversos pianos digitais enviam `0x90` com **`velocity === 0`** ao soltar a tecla, em vez da mensagem explícita `0x80`.
   - Portanto, eventos com `status === 0x80` ou `status === 0x90 && velocity === 0` **nunca devem ser avaliados como tentativa de resposta nem incrementar erros**; eles servem apenas para remover o destaque visual da tecla na tela.
3. **Validação pelo número MIDI absoluto (`C4 = 60`)**:
   - As 88 teclas do Casio AP-470 cobrem o intervalo padronizado de **`21` (`A0`, tecla 1) até `108` (`C8`, tecla 88)**, calculado por `oitava = Math.floor(midi / 12) - 1`.
   - O **Dó central (`C4`) corresponde exatamente ao número MIDI `60`** (tecla 40 de 88). Validar diretamente `pressedMidi === targetMidi` garante rigor de oitava (rejeitando `C3 = 48` quando `C4 = 60` é solicitado e permitindo orientar o estudante sobre o erro de uma oitava).
4. **Equivalência enarmônica automática no teclado**:
   - Como o piano físico possui uma única tecla para alturas enarmônicas, a comparação pelo número MIDI aceita naturalmente equivalentes como `F#3` e `Gb3` (ambos MIDI `54`) ou `Bb4` e `A#4` (ambos MIDI `70`), sem exigir tratamento especial de ortografia no teclado.
5. **Filtragem limpa de mensagens auxiliares**:
   - Mensagens de controle contínuo dos pedais do AP-470 (`0xB0`, como o *Control Change 64* do pedal de sustentação), mensagens de sistema em tempo real (`0xF8`, *Active Sensing* `0xFE`) e mensagens *System Exclusive* (`0xF0`) devem ser ignoradas silenciosamente pelo validador de notas.

---

## 8. Matriz de Capacidades: O que é Possível vs O que Não é Possível

| Recurso / Cenário de Uso | Viabilidade | Explicação Técnica |
|---|---|---|
| Ler todas as **88 teclas** do Casio AP-470 (`21..108`) em tempo real no Android via cabo USB + OTG | **Possível** | O AP-470 é *USB-MIDI class compliant* e envia eventos de tecla completos pelo conector `USB TO HOST`. |
| Validar exatamente o **Dó central (`C4 = 60`)**, oitavas e enarmônicas no treino prático | **Possível** | Tanto *Web MIDI* quanto `MidiManager` entregam o byte bruto do número da nota MIDI com precisão absoluta. |
| Detectar intensidade do toque (*velocity*) e estado dos três pedais (sustentação, sostenuto, una corda) | **Possível** | Disponível nos bytes `data[2]` de `0x90` e nas mensagens de controle contínuo (`0xB0`), útil caso se queira expandir treinos futuros. |
| Usar o navegador **Google Chrome no Android com Web MIDI** mantendo o áudio nativo nos alto-falantes do piano | **Possível** | Basta desativar o eco sonoro do navegador (*Web Audio*) na plataforma e manter o som direto do AP-470. |
| Abrir o arquivo HTML diretamente pelo armazenamento interno (`file://`) no Chrome Android **com Web MIDI ativo** | **Não é possível** | O Google Chrome bloqueia `navigator.requestMIDIAccess` fora de contextos seguros (`https://` ou `http://localhost`). |
| Conectar o Casio AP-470 ao celular **sem fio via Bluetooth ou Bluetooth Low Energy (BLE) nativo** | **Não é possível** | Premissa física de hardware: o Casio AP-470 não possui rádio Bluetooth/BLE embutido. |
| Transmitir o **áudio digital** do piano pelo mesmo cabo USB (`USB TO HOST`) para gravar ou processar som no celular | **Não é possível** | A porta `USB TO HOST` do AP-470 trafega exclusivamente dados MIDI, não atuando como interface de áudio USB. |
| Usar a porta frontal **`USB TO DEVICE`** (retangular Tipo A) para ligar o piano ao celular ou computador | **Não é possível** | Essa porta é exclusiva para leitura e gravação em pendrives USB. |
| **Carregar o celular** diretamente pela porta `USB TO HOST` do piano | **Não é possível** | O piano atua como dispositivo USB passivo em energia; carregamento simultâneo depende de hub USB-C com *Power Delivery* compatível com o telefone. |

---

## 9. Recomendação Final

### Veredito Principal: PWA + Web MIDI em HTTPS já basta para a imensa maioria dos casos
Para o objetivo deste projeto — estudar teoria musical, revisar flashcards com repetição espaçada, treinar leitura nas claves de Sol e Fá, praticar armaduras de clave e validar notas tocadas no Casio AP-470 em tempo real — **uma Aplicação Web Progressiva (*Progressive Web App — PWA*) servida via HTTPS com *Web MIDI API* no Google Chrome para Android já é plenamente suficiente e tecnicamente mais vantajosa** do que construir e manter um `.apk` dedicado.

Os motivos são objetivos:
- A plataforma `Guia_Piano_Partituras.html` **já implementa o motor completo da *Web MIDI API*** compatível com o protocolo *class compliant* do Casio AP-470 (`C4 = 60`, `noteOn` com `velocity === 0` tratado como `noteOff`, aceitação enarmônica e silenciamento opcional do áudio do navegador).
- Hospedando o arquivo único em qualquer servidor HTTPS estático (com manifesto e *Service Worker* opcionais para instalação como PWA), o estudante acessa pelo Chrome no Android, concede a permissão MIDI uma única vez e passa a usar o sistema inclusive offline, mantendo **uma única base de código** idêntica no computador e no celular.

### Quando um futuro `.apk` nativo (ou *WebView* + Ponte `MidiManager`) se justificaria
A criação de um aplicativo Android empacotado em `.apk` só passa a valer o esforço adicional de engenharia se surgir pelo menos um dos seguintes cenários específicos:

1. **Uso 100% offline sem servidor HTTPS desde o primeiro segundo**: caso seja indispensável copiar um instalador para o celular e abrir a plataforma com suporte MIDI local sem jamais depender de hospedagem HTTPS ou de um primeiro carregamento online para cachear a PWA (nesse caso, um `.apk` leve com *WebView* carregando o HTML local e injetando eventos de `android.media.midi.MidiManager` resolve a restrição de `file://` do Chrome).
2. **Controle nativo avançado de sessão de estudo**: necessidade de impedir que a tela apague durante partituras longas sem depender de APIs do navegador, execução em aparelhos/navegadores Android alternativos sem suporte à *Web MIDI API*, ou remoção de qualquer barra de endereço do navegador sem fluxo de instalação de PWA.
3. **Distribuição institucional ou comercial**: necessidade de publicar o sistema diretamente na loja oficial (*Google Play Store*) com identidade própria de aplicativo nativo.

Em síntese: **mantenha a arquitetura atual em arquivo único + PWA via HTTPS com *Web MIDI* para uso imediato com o Casio AP-470**, reservando um eventual invólucro `.apk` (*WebView* + ponte `MidiManager`) apenas para o caso de exigir distribuição offline sem servidor HTTPS ou publicação em loja de aplicativos.
