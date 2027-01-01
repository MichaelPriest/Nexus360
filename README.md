# Nexus360

Companion independente para consoles Xbox 360 modificados, inspirado na ideia de segunda tela. Não é afiliado à Microsoft, nem depende do Infinity360 ou da Xbox Live.

**0.2.8 — prévia de desenvolvimento da interface; plugin residente ainda não validado.**

## Três entregáveis independentes

- **NexusConnect.xex:** plugin residente C/C++ para Xbox 360 modificado, agnóstico de dashboard como meta, ainda não validado.
- **Nexus360 Mobile:** aplicativo Flutter para Android, iOS, celulares e tablets. APK Android de debug validado no CI.
- **Nexus360 Desktop:** aplicativo Windows x64 em Rust + Tauri + React, com núcleo Rust e fluxo de build próprio. Desktop Rust 0.1.3 com loja de descoberta compilado; execução em Windows físico pendente. Linux/macOS são alvos posteriores.

Todos se comunicam diretamente por LAN, sem exigir Infinity360, Xbox Live, computador intermediário ou nuvem. Essa é a arquitetura alvo; a comunicação com o plugin residente não está comprovada. [Arquitetura](docs/architecture.md) · [Windows](docs/windows.md).

## Builds e validação mais recentes

Base de desenvolvimento: commit [`69b3312`](https://github.com/MichaelPriest/Nexus360/commit/69b3312b8c3d2ef7afa85bc7dcbe20aafe9d2408).

| Entregável | CI / artefato |
| --- | --- |
| Android Flutter (APK debug) | [Build aprovado](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027817) · [APK](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027817/artifacts/18163768850) |
| Windows Rust/Tauri (EXE experimental) | [Build aprovado](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027840) · [EXE](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027840/artifacts/18165587335) |
| Sonda XSDK foreground | [Build aprovado](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027847) · [XEX experimental](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027847/artifacts/18163872994) |
| Núcleo de fila e Guide | [Testes de host aprovados](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027859) |

O NexusConnect residente, a extensão nativa do Guide e transferências durante jogos ainda não foram homologados em hardware.

## Interface atual — Nexus Store e downloads

Capturas reais dos testes Flutter do [CI 52569027817](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027817), com dados fictícios, sem conexão a um console. A loja é somente consulta e a central de downloads mostra ofertas autorizadas de laboratório.

<img src="docs/images/flutter-store-preview/phone-store-discovery.png" alt="Nexus Store no celular — busca, categorias e metadados de ports/homebrew" width="300"> <img src="docs/images/flutter-store-preview/phone-downloads.png" alt="Central de downloads no celular — ofertas locais de teste" width="300">

![Visão geral Flutter em tela ampla, incluindo o menu Loja](docs/images/flutter-store-preview/desktop-overview.png)

A captura em tela ampla é Flutter, não a interface Rust/Tauri. O [artefato completo de 14 capturas](https://github.com/MichaelPriest/Nexus360/actions/runs/52569027817/artifacts/18163269627) contém os demais cenários. Capturas anteriores e conceitos abaixo são históricos.

**Manutenção visual:** cada alteração de interface deve atualizar README e [documentação de interface](docs/interface.md), com capturas reais revisadas do CI quando disponíveis, origem/commit e indicação explícita de dados fictícios. Conceitos visuais não substituem screenshots ou validação física.

## Paridade com Xbox 360 SmartGlass

A paridade ainda não é completa. A referência histórica e o estado de cada recurso estão em [SmartGlass: matriz de paridade](docs/smartglass-parity.md). O simulador opt-in `--companion-demo` oferece teclado remoto de teste e comandos de mídia sintética (sem reprodução real). O Flutter e a nova implementação Rust/Tauri incluem a seção **Segunda tela**, habilitada somente quando o simulador anuncia a capacidade. A revisão Windows passou no [CI 52591502823](https://github.com/MichaelPriest/Nexus360/actions/runs/52591502823). As capturas Desktop foram geradas em Chromium com IPC simulado, sem representar a execução do EXE em hardware. Captura real do cenário Flutter 390×844, gerada pelo [CI 52588724200](https://github.com/MichaelPriest/Nexus360/actions/runs/52588724200) no commit [466b0e2](https://github.com/MichaelPriest/Nexus360/commit/466b0e282a356a4938401f21292ff22cbcb6c6d0). Dados fictícios, controles desabilitados na prévia. As outras galerias são históricas.

<img src="docs/images/flutter-companion/phone-companion.png" alt="Segunda tela do Nexus360: mídia sintética e teclado remoto de teste" width="300">

[Artefato com 15 capturas de widgets](https://github.com/MichaelPriest/Nexus360/actions/runs/52588724200/artifacts/18173985571).

### Segunda tela — Desktop Windows

![Captura do cenário React em janela ampla 1440×900](docs/images/desktop-companion/windows-companion.png)

[Janela compacta 900×1000](docs/images/desktop-companion/windows-companion-compact.png) · [Artefato de capturas](https://github.com/MichaelPriest/Nexus360/actions/runs/52591502823/artifacts/18174309393) · [EXE experimental aprovado](https://github.com/MichaelPriest/Nexus360/actions/runs/52591502823/artifacts/18174382618). Capturas de testes com dados fictícios (commit 8ff8d60), não de hardware.

## Identidade visual

![Nexus360 — conceito para celular, tablet e desktop](docs/images/nexus360-hero.jpg)

![Nexus360 — conceitos de conexão, controle e downloads](docs/images/nexus360-mobile.jpg)

*Artes conceituais: não são capturas do Flutter nem de um Xbox. Indicadores, dispositivos e conteúdo ilustrados são fictícios; não representam funcionalidades homologadas. A interface implementada é inspirada nessas artes, não uma reprodução literal.*

[Design e navegação adaptativa](docs/interface.md) · [CI e capturas Flutter](https://github.com/MichaelPriest/Nexus360/actions) — o workflow gera PNGs de testes de widgets com dados fictícios, no artefato `Nexus360-Flutter-UI-Previews`, condicionado à aprovação dos testes.


## Capturas reais da interface Flutter (0.2.2)

Geradas por testes de widgets no [CI 52428895182](https://github.com/MichaelPriest/Nexus360/actions/runs/52428895182), com dispositivos e dados fictícios; nenhuma conexão ao console foi executada durante a captura. Não são fotos de um dispositivo físico.

![Desktop — visão geral](docs/images/flutter-0.2.2/desktop-overview.png)

![Tablet — biblioteca em grade](docs/images/flutter-0.2.2/tablet-library.png)

[Tablet — biblioteca em lista](docs/images/flutter-0.2.2/tablet-library-list.png)

<img src="docs/images/flutter-0.2.2/phone-control.png" alt="Celular — controle remoto de demonstração" width="280">

![Paisagem — controle remoto de demonstração](docs/images/flutter-0.2.2/landscape-control.png)

As duas capturas complementares abaixo foram obtidas na 0.2.3, após correção da fonte dos botões, com [CI e APK aprovados](https://github.com/MichaelPriest/Nexus360/actions/runs/52429210444).

<img src="docs/images/flutter-0.2.3/phone-pairing.png" alt="Celular — pareamento" width="280"> <img src="docs/images/flutter-0.2.3/phone-downloads.png" alt="Celular — downloads de demonstração" width="280">

### Agenda de consoles (0.2.6)

<img src="docs/images/flutter-0.2.6/phone-profiles.png" alt="Captura de teste da agenda de consoles com IPs de exemplo" width="280">

Captura original do [CI 52506947820](https://github.com/MichaelPriest/Nexus360/actions/runs/52506947820), com perfis fictícios e endereços reservados para documentação.

### Arquivos e detalhes de jogos (0.2.6)

![Desktop — dois painéis, metadados do PC e histórico privado](docs/images/flutter-0.2.6/desktop-files.png)

<img src="docs/images/flutter-0.2.6/phone-files.png" alt="Celular — painéis empilhados" width="280">

![Tablet — detalhes do jogo informado pelo proprietário](docs/images/flutter-0.2.6/tablet-game-details.png)

As três capturas usam fixtures identificados, sem conexão, acesso a arquivos reais ou comandos no Xbox.

### Personalização local (0.2.8)

![Desktop — destaque azul](docs/images/flutter-0.2.8/desktop-blue.png)

<img src="docs/images/flutter-0.2.8/phone-appearance.png" alt="Celular — preferências de aparência e cores de destaque" width="280">

Capturas originais revisadas, obtidas no [CI 52509068725](https://github.com/MichaelPriest/Nexus360/actions/runs/52509068725), com dados fictícios.

## O que existe
- Referência LAN em Python: descoberta UDP, HTTPS com certificado efêmero e pin SHA-256, pareamento de uso único, sessão temporária, consultas de módulos simulados e pulso de botão simulado.
- Interface Flutter adaptável: IP/discovery, pareamento, monitor, controle, jogos, arquivos, dashboards, plugins, downloads. Dados de hardware reais não estão disponíveis.
- Núcleo C++03 de pareamento/sessões, permissões e roteamento (testado em host).
- Laboratório C++ com OpenSSL TLS 1.2+, RNG criptográfico, descoberta UDP opcional, consultas de estado, catálogo, arquivos e transferências locais opcionais, além de logout; sem hardware real.
- Sonda UDP em C++ testada no Linux, detectável no app sem permitir pareamento.
- Código inicial XDK de diagnóstico com entradas explícitas Start/Stop; não compilado, não instalável no DashLaunch.
- Planejador offline de launch.ini: preserva arquivo original, calcula slot e gera prévia separada.
- Testes Python e C++; CI para testes e APK de debug (a verificar no GitHub). Build XEX manual bloqueado até existir projeto nativo e XDK autorizado.

## Rodar referência local
```sh
python3 core/simulator/server.py
python3 -m unittest discover -s tests -v
g++ -std=c++03 -Wall -Wextra -Werror xbox360/plugin/test_core.cpp -o /tmp/nexus-core && /tmp/nexus-core
```
OpenSSL precisa estar instalado. Por padrão só loopback. Para um celular na mesma rede confiável, execute com `--bind 0.0.0.0`, informe o IP LAN do PC e restrinja as portas TCP 47360 e UDP 47361 à LAN. Nunca exponha à internet. Confira a impressão digital no terminal antes de digitar o código. Reinicie o simulador para novo pareamento; a identidade muda a cada execução.

Com Flutter 3.50.4 instalado (versão fixada no CI):
```sh
bash scripts/prepare_flutter.sh
cd build/flutter
flutter pub get
flutter run
```
Emulador Android: use 10.0.2.2 para acessar o simulador local; descoberta broadcast pode não funcionar. Em iOS físico, broadcast pode exigir entitlement da Apple; use IP manual. Android é o primeiro alvo de CI. Windows tem [referência Flutter compilada](https://github.com/MichaelPriest/Nexus360/actions/runs/52510851072) e [novo workflow Rust/Tauri](.github/workflows/desktop-rust.yml), em validação; iOS, Linux e macOS não foram compilados; web fica para um gateway seguro separado.

Laboratório TLS C++ para testar o cliente no PC Linux (OpenSSL e headers instalados):
```sh
g++ -std=c++03 -Wall -Wextra -Werror core/native_host/server.cpp -o /tmp/nexus-tls $(pkg-config --cflags --libs openssl)
mkdir -m 700 "$HOME/nexus-lab"
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=Nexus360 Lab' -keyout "$HOME/nexus-lab/key.pem" -out "$HOME/nexus-lab/cert.pem"
/tmp/nexus-tls 127.0.0.1 47360 "$HOME/nexus-lab/cert.pem" "$HOME/nexus-lab/key.pem" 47361
```
Use o IP LAN do PC somente em rede confiável, sem exposição à internet. Copie a impressão SHA-256 e o código exibidos no terminal diretamente para o cliente; não compartilhe o código. Reinicie o laboratório para reabrir o pareamento. A descoberta indica janela fechada após uso único. O serviço C++ oferece status e logout por padrão, com módulos locais opcionais de catálogo, arquivos e transferências; não controla hardware. Pare o simulador Python antes de usar as mesmas portas.

Diagnóstico C++ independente (não executar em um Xbox):

```sh
g++ -std=c++03 -Wall -Wextra -Werror xbox360/plugin/probe_host.cpp -o /tmp/nexus-probe
/tmp/nexus-probe 127.0.0.1 47361
```
Pare o simulador antes de usar a mesma porta. No app, o diagnóstico é detectado, porém não permite conectar. Em rede confiável, use IP LAN do PC em vez de loopback.

Planejar instalação sem alterar o original:
```sh
python3 xbox360/installer/plan_launch_ini.py launch.ini --output launch.preview.ini
```
**Não aplique a prévia ao console:** nenhum XEX foi validado.

### XEX experimental por XSDK
Workflow separado [.github/workflows/xsdk-probe.yml](.github/workflows/xsdk-probe.yml), com SDK aberto xenosworks fixado no commit usado para builds independentes. O alvo NexusProbe.xex é um título de diagnóstico de 60 s, não um plugin residente. O pacote inclui licenças e hashes. Não há dependência de código ou binários do Infinity360. O [build da sonda](https://github.com/MichaelPriest/Nexus360/actions/runs/52424641667) concluiu e publicou o artefato experimental. Execução em Xenia/hardware permanece pendente.
 
### Candidato a laboratório autenticado no Xbox
Em [xbox360/xsdk-lab](xbox360/xsdk-lab/README.md) existe um segundo alvo foreground, NexusLab.xex, [cross-build concluído](https://github.com/MichaelPriest/Nexus360/actions/runs/52428683626), XEX2 e SHA-256 conferidos, sem execução física. Usa a variante Mbed TLS 3.6.7 do XSDK, identidade efêmera gerada num PC e status de rede, armazenamento, idioma e presença de controles via APIs proporcionadas pelo SDK. Sem controle de jogos, serial, perfis ou arquivos. O workflow reaproveitou o cache do compilador XSDK e publicou o pacote experimental. Não instala nem substitui o plugin residente.
 
Veja [arquitetura e protocolo](docs/protocol.md), [roadmap e compatibilidade](docs/roadmap.md) e [plugin](xbox360/plugin/README.md).

MIT. Não inclui XDK, firmware, jogos, chaves ou conteúdo proprietário.

## Inventário 0.1.4
Jogos, dashboards e plugins podem ser consultados por manifesto local opcional, sem detectar nem alterar instalações. Consulte [formato e testes](docs/catalog.md). Host validado; NexusLab ainda depende de compilação e hardware.

## 0.1.5 — Consulta de arquivos e verificação de pacotes
[Compartilhamento local opcional](docs/files.md) testado no host Linux; sem operação de escrita ou transferência. [Revisão offline de candidato XEX](docs/packages.md), sem autorização de instalação. O adaptador Xbox permanece pendente.

## 0.1.6 — Downloads locais
[Ofertas autenticadas do PC](docs/downloads.md) por arquivo escolhido, blocos limitados e hash integral. Cliente salva na área privada do aplicativo sem executar ou instalar. Testes host executados; Android e hardware pendentes.

## 0.1.7 — Fila, pausa e retomada
Seleção múltipla, fila sequencial, histórico privado e retomada de blocos por identidade TLS e hash. Testes de recuperação e integração real adicionados ao CI. Ver [downloads](docs/downloads.md).

## 0.1.8 — Envio opt-in
[Caixa de entrada local](docs/uploads.md) no host Linux, transferência autenticada e publicação sem sobrescrita após verificação integral. Flutter com seletor e confirmação, CI pendente. Não habilitado no Xbox.

## 0.2.0 — Interface Nexus360
Tema próprio escuro com destaque lima, painel responsivo, navegação lateral e móvel, controle do simulador, biblioteca, arquivos e downloads. A interface respeita capacidades anunciadas pelo serviço; hardware não verificado continua identificado. O primeiro CI 0.2.0 passou no host, mas falhou na análise Flutter por erro de fechamento na navegação; corrigido na 0.2.1, novo CI pendente.

## 0.2.1 — Biblioteca e controle adaptativos
Biblioteca em grade/lista com ilustração genérica, controle em retrato/paisagem, resumo de ofertas e progresso da fila. A seleção de visualização é local durante a sessão. Nenhuma capa externa, execução de jogos, novos comandos ou operações de Xbox foram adicionados. Análise Flutter, host e sete cenários visuais aprovados; inspeção encontrou fonte de ícones ausente nas capturas.

## 0.2.2 — Refinamento de capturas
Pareamento móvel mais compacto e carregamento explícito da fonte Material Icons nos testes de captura. Novo CI pendente.

## 0.2.3 — Galeria real e ajuste de fonte
Cinco PNGs diretamente do CI 0.2.2 publicados após revisão visual; fonte dos botões FilledButton explicitada no tema para os dois cenários restantes. Novo CI pendente.

## 0.2.4 — Identidade e agenda de consoles
Perfis locais de nome, IP e porta (até 32), com inclusão, edição, remoção e seleção somente sem sessão ativa. Ao selecionar, o PIN SHA-256 e o código anteriores são apagados; novo pareamento obrigatório. Sem descoberta automática nem armazenamento de credenciais. Entrada animada curta, respeitando preferência de redução de movimento; ícone Android próprio no projeto gerado. CI 0.2.4: análise e host aprovados, 21 testes Flutter aprovados e um teste visual de perfis falhou por camada de Material. Corrigido na 0.2.5; novo CI pendente. Outras plataformas não foram compiladas.

## 0.2.5 — Correção visual de perfis
Camada Material separada para feedback de toque na lista e proteção contra abertura repetida da tela de configurações. Host, análise Flutter e 22 testes aprovados, oito capturas geradas, smoke LAN e APK concluídos no [CI 52431558080](https://github.com/MichaelPriest/Nexus360/actions/runs/52431558080).

## 0.2.6 — Arquivos e detalhes de jogos
Dois painéis responsivos: metadados da pasta autorizada do PC e histórico privado de transferências do aplicativo. Seleção mostra nome, tipo, tamanho ou SHA-256 registrado; sem navegação em subpastas, cópia direta, abertura, instalação ou exclusão. Biblioteca abre detalhes de manifesto (nome e ID), sem execução/capas externas. Análise Flutter e 25 testes aprovados; onze capturas geradas, três novas layouts/ações revisadas. APK aprovado no [CI 52506947820](https://github.com/MichaelPriest/Nexus360/actions/runs/52506947820).

## 0.2.7 — Personalização local
Três cores de destaque do tema escuro (Lima, Azul, Âmbar) gravadas localmente. Capas escolhidas pelo proprietário na ficha de jogos com ID hexadecimal válido, PNG/JPEG estático até 4 MiB, dimensões limitadas e conversão para miniatura PNG de até 320×440. Até 48 capas guardadas na área privada; sem busca remota, envio ao Xbox ou instalação. CI 0.2.7 passou no host, porém análise Flutter interrompida por aviso de variável não utilizada; corrigido na 0.2.8.

## 0.2.8 — Refinamento de importação
Contagem de capas válidas e varredura limitada a 128 entradas, bloqueio de fechamento durante importação, correção do aviso de análise. Host, análise Flutter, testes de widgets e persistência, 13 capturas e smoke LAN aprovados no [CI 52509068725](https://github.com/MichaelPriest/Nexus360/actions/runs/52509068725). Compilação APK concluída e [artefato de debug disponível](https://github.com/MichaelPriest/Nexus360/actions/runs/52509068725/artifacts/18139971037). Seletor de arquivos em dispositivo físico e execução no Xbox não testados.

## Desktop Rust 0.1.0 — transição arquitetural

Cliente Windows separado, React/TypeScript com Tauri e descoberta LAN no núcleo Rust. Validação local de endereço IP e porta, resultados UDP não autenticados, sem pareamento ou operação do console. Frontend passou no typecheck/build local; testes Rust e EXE dependem do CI. Flutter móvel e código Xbox preservados. [Guia desktop](docs/windows.md).

## Desktop Rust 0.1.1 — pareamento de laboratório e monitor

TLS com pin SHA-256 exato informado fora de banda, sem CA/proxy/redirecionamento, IP privado/loopback, prazo de requisição e resposta limitada. Código e token de sessão não persistidos. Monitor somente leitura e logout; nenhuma operação privilegiada ou controle. 8 testes Rust, smoke HTTPS com simulador Python e host C++ e frontend aprovados localmente. Locks Cargo incluídos; CI Windows e laboratório TLS 0.1.1 aprovados; [EXE 0.1.1](https://github.com/MichaelPriest/Nexus360/actions/runs/52516040396/artifacts/18143235758). Primeiro [EXE experimental 0.1.0](https://github.com/MichaelPriest/Nexus360/actions/runs/52514535105/artifacts/18142525852) compilado, não executado em Windows físico. O plugin residente e compatibilidade de dashboards continuam sem validação.

## Desktop Rust 0.1.2 — inventários autenticados

Cinco módulos somente leitura: biblioteca, arquivos, dashboards, plugins e ofertas de download. A cada consulta, o núcleo revalida as capacidades por status autenticado e solicita apenas rotas fixas. Campos normalizados e limites de itens, IDs, tipos, tamanhos e SHA-256; pesquisa/ordenação local na interface. Simulador anuncia explicitamente suas capacidades. Sem ler conteúdo de arquivo, transferência, instalação, execução, ou controle. Dados do PC/simulador não provam inventário Xbox. 12 testes Rust locais e smoke TLS Python/C++ com verificação negativa de capacidade aprovados; frontend compilado. Novo Windows CI pendente.

## Desktop Rust 0.1.3 — transferência verificada

Uma oferta local por vez, selecionada explicitamente; índice autenticado é conferido novamente antes da leitura em blocos de 32 KiB (até 32 MiB por oferta). Validação de ID, offset, tamanho, hex e SHA-256 integral (inclusive releitura local). Gravação temporária e publicação sem sobrescrever, nome final pelo digest + .bin na pasta privada de dados da aplicação, cota de 512 MiB e 128 entradas. Progresso, cancelamento cooperativo e recibos desta execução. 16 testes Rust, smoke TLS Python/C++ com 640000 bytes em blocos, oferta alterada, cancelamento e não sobrescrita, frontend compilado. CI Windows 0.1.3 pendente. Sem retomada, fila, histórico persistente, envio ou execução. Não testado no Xbox.

## Nexus Store — descoberta de ports e homebrew

O simulador Python pode ler o `featured.json` real do Omni360 como metadados
de descoberta, com filtros, paginação e indicação de dependência de arquivos
originais. A rota autenticada é separada dos pacotes autorizados da fila de
downloads. [Configuração e limites](docs/store-discovery.md). Tela de consulta
Flutter e Rust/Windows com CI aprovado na revisão da tabela acima.
Testes no Xbox 360 permanecem pendentes.

## NexusConnect — coordenador de fila residente (prova de host)

Fila C++03 de até oito trabalhos com política de atividade, ritmo limitado,
snapshots para Guide e ações de pausa/retomada/cancelamento revalidadas.
Há ponte tipada com autorização independente de controle remoto. O adaptador
POSIX de laboratório agora transfere arquivos locais autorizados e recupera
parciais por identidade; transporte, persistência integral da fila e backend
Xbox permanecem pendentes.
[Validação e limites do Guide](docs/xbox-guide-validation.md).

### Adaptador local de armazenamento e retomada (host)

Novo backend C++03/POSIX com arquivos de origem autorizados, staging privado,
I/O em blocos, recuperação de offset com retomada explícita após recriar o
serviço, verificação incremental SHA-256 (OpenSSL) e publicação sem sobrescrita.
Testado com arquivos reais no Linux, incluindo falhas por divergência e troca
indevida do staging, symlinks e cancelamento. Não há rede ou XEX novo nesta
etapa; as [capturas atuais](#interface-atual--nexus-store-e-downloads) permanecem
as do CI Flutter já revisado, pois não houve alteração visual.

### Central de atividades experimental

O simulador anuncia `activity_simulated` e expõe a rota autenticada `GET /v1/activity?after=0&limit=50`. O histórico mantém até 128 eventos em memória, sinaliza perdas por retenção e não guarda texto digitado. A seção Flutter **Atividades** revalida a capacidade e consulta novas páginas a cada oito segundos enquanto aberta e em primeiro plano; contador e leitura são locais à tela, sem persistência. Captura Flutter aprovada no [CI 52615344804](https://github.com/MichaelPriest/Nexus360/actions/runs/52615344804), commit e776445; A Central de Atividades também foi implementada no Desktop Rust/Tauri; testes Rust, React e Chromium com IPC simulado aprovados no [CI 52618671498](https://github.com/MichaelPriest/Nexus360/actions/runs/52618671498), commit 7150711. A compilação do EXE e a execução física são verificações separadas. A integração residente ainda está pendente. Não equivale a notificações do sistema Xbox.

<img src="docs/images/flutter-activity/phone-activity.png" alt="Central de atividades Flutter com quatro eventos fictícios" width="300">

![Central de atividades Desktop, captura de teste com IPC simulado](docs/images/desktop-activity/windows-activity.png)

[Artefato visual do CI](https://github.com/MichaelPriest/Nexus360/actions/runs/52618671498/artifacts/18186745649).

### Perfil do jogador experimental

Ative `--player-demo` no simulador Python para anunciar `player_simulated`. A nova seção **Jogador** no Flutter apresenta Gamerscore, jogos recentes e totais de conquistas, exclusivamente com dados fictícios e sem operações de escrita. A consulta autenticada revalida a capacidade e limita a resposta. Não acessa contas Xbox Live, não altera conquistas e não lê o console físico. Teste visual `phone-player.png` (390×844) e APK aprovados no [CI 52619925657](https://github.com/MichaelPriest/Nexus360/actions/runs/52619925657), commit b268ca3. O cliente Windows Rust/Tauri implementa a mesma consulta e validação de perfil; testes Rust, interface, EXE e capturas Desktop aprovados no [CI 52621154217](https://github.com/MichaelPriest/Nexus360/actions/runs/52621154217), commit 7e2ed81. Adaptador residente ainda pendente.

<img src="docs/images/flutter-player/phone-player.png" alt="Perfil fictício e progresso agregado de conquistas no Flutter" width="300">

![Perfil fictício no Desktop, janela ampla](docs/images/desktop-player/windows-player.png)

[Captura compacta](docs/images/desktop-player/windows-player-compact.png) · [Artefato visual](https://github.com/MichaelPriest/Nexus360/actions/runs/52621154217/artifacts/18185888864).

### Integração Guide — modelo de apresentação residente

Ponte C++03 para a futura cena Nexus360: snapshots de até oito downloads,
revisões de frame, uma ação local pendente e revalidação pelo worker.
Compatibilidade desabilitada por padrão até evidências de build, cena,
lifecycle, coexistência, visibilidade do Guide e consentimento local.
Testes C++03 de host e CI 52623025013 aprovados. Não instala hooks, não
altera o Guide nativo, não gera XEX e não comprova downloads durante jogo.
[Contrato e critérios](docs/xbox-guide-validation.md).


### Alpha 1 — prioridade nativa

O novo candidato `NexusAlphaProbe.xex` é um título foreground independente,
com dois ciclos de worker LAN, bind em IPv4 privado, reconexão e parada/join,
sem pareamento ou comandos remotos. O workflow [Alpha lifecycle XEX](.github/workflows/xsdk-alpha.yml)
reaproveita o XSDK fixado e exige XEX2 com flag de título; cross-build aprovado no [CI 52737437457](https://github.com/MichaelPriest/Nexus360/actions/runs/52737437457). Não renomear ou instalar como NexusConnect.xex. A fonte residente
XDK compartilha o modelo de worker e expõe Start/Query/Stop para loader
controlado; ainda não compilada. [Plano de teste Alpha 1](docs/alpha1-test-plan.md).
Nenhuma alteração visual nesta revisão.


### Alpha 1 — pacote de testes foreground

A revisão 747fa4c tem [XEX](https://github.com/MichaelPriest/Nexus360/actions/runs/52737437457/artifacts/18234683119),
[APK debug](https://github.com/MichaelPriest/Nexus360/actions/runs/52737437585/artifacts/18234707930) e
[EXE Windows](https://github.com/MichaelPriest/Nexus360/actions/runs/52737437397/artifacts/18236245326)
aprovados no CI. O workflow [Alpha 1 package](.github/workflows/alpha1-package.yml)
valida os três runs/artefatos fixados em release/alpha1-sources.json, origem,
formatos e hashes, e empacota instruções e licenças. A montagem local dos
artefatos reais passou; [pacote unificado aprovado e publicado](https://github.com/MichaelPriest/Nexus360/actions/runs/52739330255/artifacts/18236850390) (artefato temporário do Actions).
Não contém módulo residente; executar o XEX manualmente como título de
diagnóstico, nunca em launch.ini. Hardware físico ainda não homologado.


### Alpha 1 — observação LAN no PC

O utilitário [alpha_lan_check.py](scripts/alpha_lan_check.py) usa somente
Python 3 e envia uma consulta UDP por segundo ao IPv4 privado informado
pelo operador. Valida o contrato exato native-probe, registra contagem,
tempos e erros em JSON local, sem IP no relatório e sem payload bruto.
Não procura dispositivos ou autentica identidade; ausência de resposta
não comprova parada do worker. [Procedimento e limites](docs/alpha1-test-plan.md#diagnóstico-lan-no-pc).
Sem mudanças visuais.

### NexusConnect — novo caminho de build residente

O [pacote Alpha 1 com diagnóstico LAN](https://github.com/MichaelPriest/Nexus360/actions/runs/52740096013/artifacts/18234494979)
foi aprovado e integrado à main na revisão 118fbfd. Continua foreground.
Um novo pin do XSDK aberto dispõe de xsdk_add_plugin, diferente do pin
dos títulos anteriores. [Candidato a DLL de sistema](xbox360/xsdk-resident/README.md)
com heartbeat limitado, log e retorno controlado, sem rede ou hooks,
será compilado por [workflow dedicado](.github/workflows/xsdk-resident.yml).
A verificação estrutural exige XEX2 system DLL, PE PowerPC BE,
base/entrada, compressão, cadeia de hashes e rejeita títulos foreground.
O primeiro build nativo foi aprovado; execução física ainda não verificada.
Não instalar, carregar ou adicionar ao launch.ini; a auditoria do runtime
e de colisões de endereço é obrigatória. Nenhuma alteração visual.

### NexusConnect — preflight offline de segurança

[Verificador de evidências](scripts/resident_preflight.py) e
[procedimento](docs/resident-preflight.md): confere manifestos e hashes,
mapa de módulos/reservas, colisões de intervalos e logs de lifecycle.
Mapas antes/durante/depois opcionais, sempre de uma investigação
autorizada à parte. Nenhum relatório autoriza instalação, nem comprova
descarregamento ou origem física. Auditoria do runtime e loader continuam
obrigatórias; sem mudanças visuais.

### NexusMapProbe — sonda foreground de páginas

[Novo alvo nativo](xbox360/xsdk-map-probe/README.md) observa, via
MmIsAddressValid, somente as 32 páginas da faixa proposta para
NexusConnect no kernel 17559. Gera relatório local de criação exclusiva,
sem carregar módulos ou ler/escrever conteúdo da faixa. Parser
[read_map_probe.py](scripts/read_map_probe.py) rejeita capturas incompletas,
ordem/contagens inválidas. [CI independente](.github/workflows/xsdk-map-probe.yml)
compila como título, reutilizando o pin e cache do residente. Nenhuma
página não mapeada certifica endereço livre; o loader e a execução física
continuam bloqueados. Não houve alterações visuais.


### NexusConnect — primeira DLL de sistema compilada

[Build residente aprovado](https://github.com/MichaelPriest/Nexus360/actions/runs/52743046998/artifacts/18238124090):
XEX2 flag 0xA, 16 KiB, entrada e ELF PowerPC big-endian conferidos.
SHA-256: 3ac9b752335524c97c71e5e2f0cb41cd12d1989f43e55012fc864d3989b95c03.
[Build NexusMapProbe aprovado](https://github.com/MichaelPriest/Nexus360/actions/runs/52746703458/artifacts/18239266503):
título foreground, 397312 bytes. Os ZIPs, hashes, origem e formatos
foram conferidos; revisões integradas à main em 437771f. Não instalar
o módulo residente: a auditoria confirmou a escrita forçada no contador
de referências do runtime original. Nova política de término do worker
sem auto-unload, com gate de attach repetido e diff de SDK verificado,
está em CI. A carga e a liberação pelo loader ainda não são autorizadas.
Nenhuma alteração visual.

### Comunidade e diagnóstico do loader

[Revisão contínua de projetos](docs/community-watch.md) com CI que compara
heads públicos em cada push sem executar dependências externas. XSDK
permanece no pin revisado; bibliotecas de rede e projetos de loja estão
em avaliação. O [importador offline de inventário](scripts/review_module_inventory.py)
compara a listagem verbose de módulos do ModuleLoader com o XEX real,
sem instalar ou invocar o utilitário. O formato de listagem é parcial,
não substitui mapa de reservas nem autoriza carga/unload.
[Variante residente corrigida aprovada](https://github.com/MichaelPriest/Nexus360/actions/runs/52751559120/artifacts/18241831031),
16 KiB, SHA-256 8972177fc1885dbaf38af9c1d6259c86beb807cb0ea1584448712b4484846146.
Main integrada em c4ba6b0. Hardware e loader permanecem bloqueados.
Sem mudanças visuais.

### Diagnóstico de troca de título (candidato)

O monitoramento comunitário integrou à main a revisão c13ebc4, após
Nexus CI 52805955982 e Community Watch 52805956040 aprovados. Os sete
heads anteriores não mudaram; [x360 Controller](docs/community-watch.md)
é o oitavo projeto observado (referência, sem adoção do plugin fechado).
O candidato residente acrescenta uma amostra de mudança do handle do
título a cada heartbeat, sem capturar nomes, IDs ou endereços. O preflight
valida a cadência e os estados, preservando leitura de logs legados.
Cast de handle opaco, sem acesso à estrutura apontada. Testes locais de
lifecycle e parser aprovados; cross-build e teste físico são independentes.
Não instalar: base, loader e liberação continuam sem verificação física.
Nenhuma alteração visual; imagens existentes preservadas.

### Candidato residente — rastreabilidade e ports

A variante de observação de títulos foi integrada à main em 8ad1e51
após aprovação dos três workflows. [Artefato real verificado](https://github.com/MichaelPriest/Nexus360/actions/runs/52807454115/artifacts/18264645969):
imagem de 16 KiB, SHA-256 21cb2a60e823c30eab8fe8e89450e73fec624e5c41c503ab5359704be27cca37.
A nova revisão incorpora o SHA completo de build na imagem e no log;
CI e preflight vinculam essas declarações, sem autenticar a execução.
Cross-build da nova revisão pendente. Oito fontes permaneceram inalteradas
no CI comunitário 52807454117; o nono monitorado é Dusklight Xbox 360.
[Manifesto de descoberta opt-in](release/community-ports-discovery.json)
permite consultar esse port (requires_assets, não instalável) pela loja
existente, sem distribuir arquivos protegidos. Veja [docs](docs/store-discovery.md).
Não houve mudanças visuais; imagens preservadas. Hardware não testado.

### Nexus Store — download independente no PC e celular

A revisão 511f1d1 foi integrada à main após três workflows aprovados;
[artefato residente conferido](https://github.com/MichaelPriest/Nexus360/actions/runs/52808771561/artifacts/18263224495),
imagem 16 KiB, SHA-256 022421019ecfb1e11566f2ff8273702887088db899d15f8480ada18cefd514f5,
marcador de build conferido. Sem teste físico.

A nova revisão permite abrir a loja sem console em Flutter e Rust/Windows.
Um manifesto público embutido fixa origem, tamanho e SHA-256 do ZIP
Dusklight 0.1.2.0 publicado pelo autor (requer arquivos originais separados).
Os aplicativos baixam sob ação explícita, mostram progresso, verificam
integridade e guardam arquivos localmente; não executam ou transferem ao
Xbox. Catálogos externos de descoberta mantêm somente consulta.
[Limites e segurança](docs/store-discovery.md). CI Android e Desktop
com novas capturas `phone-store-public.png` e `windows-store-public.png`
pendente; imagens anteriores representam a interface anterior até a
validação das novas capturas. Exportação móvel, histórico e retomada
de downloads públicos ainda pendentes. Nenhum download protegido incluído.

### Loja independente — capturas aprovadas e novas fontes

A revisão 4ed2bef foi integrada à main após Nexus CI, Rust Desktop e
Community Watch aprovados. As capturas reais de CI abaixo são da revisão
anterior (Flutter com catálogo público, Desktop com IPC de demonstração).

<img src="docs/images/store-public/phone-store-public.png" alt="Nexus Store Android sem sessão" width="280">

![Nexus Store Windows, captura do teste de interface anterior](docs/images/store-public/windows-store-public.png)

A nova revisão acrescenta Omni360 (46 metadados de ports/homebrew) e
GODSend (importação de manifesto derivado de content.db do Aurora).
As fontes não incluem downloads de jogos comerciais nem habilitam
instalação. O download direto autorizado permanece separado. A imagem
abaixo é uma **prévia de layout**, não captura da nova build.

![Prévia de layout da Nexus Store com Omni360 e GODSend no PC e smartphone](docs/images/store-public/store-providers-concept.png)

[Testes da versão anterior: Android](https://github.com/MichaelPriest/Nexus360/actions/runs/52810725958) ·
[Windows](https://github.com/MichaelPriest/Nexus360/actions/runs/52810725993).
Os novos testes e capturas de interface aguardam CI. Veja
[importação e limites](docs/store-discovery.md).

### Nexus Store — capas e XboxUnity

A nova revisão mostra capas em proporção 2:3 nas áreas de downloads públicos,
Omni360/GODSend e descoberta LAN, em Flutter e React/Tauri. O usuário pode
selecionar PNG/JPEG local autorizado; os clientes redimensionam e armazenam
a imagem localmente, por origem e ID. No Flutter, um item GODSend também
reutiliza a capa da biblioteca quando o Title ID corresponde. Sem imagem,
a loja exibe um placeholder, não arte de jogo inventada. As capturas acima
são da revisão anterior; as novas serão publicadas após CI e revisão.

[XboxUnity / LiNK](https://www.xboxunity.net/) foi incluído na avaliação
de fontes para capas, metadados, Title Updates e multiplayer. System Link
é a função de jogo em rede; a fonte de metadados e atualizações é distinta.
O [Aurora Asset Editor](https://github.com/XboxUnity/AuroraAssetEditor)
passa a ser monitorado. Importação local de capas disponível em fonte;
API remota do XboxUnity, consulta e instalação de TUs ainda não integradas.
[Contrato e próximos testes](docs/xboxunity.md).

A revisão anterior do Android falhou em um teste visual por timeout;
a nova revisão ajusta o carregamento do catálogo no teste. A integração
à main depende dos novos checks. Nenhuma alteração do XEX ou validação física.

### Capas — capturas Windows revisadas

Capturas reais do teste React em Chromium com IPC simulado, no commit
[b8d68c6](https://github.com/MichaelPriest/Nexus360/commit/b8d68c6b86b68d71074f7ef796579c293e5d09f5)
e [CI Desktop 52818581157 aprovado](https://github.com/MichaelPriest/Nexus360/actions/runs/52818581157).
A imagem colorida é uma fixture abstrata importada no teste, não uma capa
oficial; demais títulos mostram placeholder. Não são capturas do EXE em
hardware ou de um console.

![Nexus Store Windows com grade Omni360 e capa local de demonstração](docs/images/store-covers/windows-store-public.png)

[Captura GODSend](docs/images/store-covers/windows-store-godsend.png) ·
[Galeria de CI](https://github.com/MichaelPriest/Nexus360/actions/runs/52818581157/artifacts/18267474915) ·
[EXE experimental](https://github.com/MichaelPriest/Nexus360/actions/runs/52818581157/artifacts/18269976316).
Android ainda em validação no momento da revisão.

### Title Updates — revisão offline

Nova ferramenta de importação local de metadados compatível com os campos
observados no script TUDownloader publicado por XboxUnity/AuroraScripts.
A revisão recebe Title ID, BaseVersion e Media ID opcional, remove URLs e
marca todos os candidatos como não verificados. Não consulta a internet,
não baixa TUs e não instala nada no Xbox. 34 testes locais Python aprovados.
[Uso e limites](docs/xboxunity.md). Community Watch ampliado a 12 fontes.

### XboxUnity — central de Title Updates

A Nexus Store passa a ter painel de revisão offline no celular e Windows:
importe o relatório JSON criado por `scripts/review_title_updates.py`,
consulte o contexto (Title ID, BaseVersion e Media ID) e os candidatos de
TU com versão e tamanho. Não exige console; não consulta API nem instala
atualizações. Validação local restringe o schema e rejeita relatórios que
aleguem compatibilidade ou instalação. [Documentação](docs/xboxunity.md).

A revisão de UI prevê novas capturas `phone-title-updates.png` e
`windows-title-updates.png` com dados fictícios; serão publicadas após
aprovação e inspeção. As imagens anteriores continuam identificadas
pelo respectivo commit de origem.

O CI Android 52818581219 falhou por bloqueio de runAsync no teste visual
de comunidade e falhas em cascata (45 aprovados, 6 falharam). Removida a
preparação de asset dentro de runAsync; o cenário usa agora uma fixture
de catálogo explícita e o indicador de carregamento público não anima
indefinidamente. Limite de tempo no job e etapa de testes previne execução
sem limite operacional. Novo CI pendente; nenhuma compatibilidade física
declarada.

### Central de TUs — revisão aprovada e integrada à main

O commit [90bc26f](https://github.com/MichaelPriest/Nexus360/commit/90bc26f692660e52cb78f3e46e6b9ee838b1aac6)
foi integrado à main após aprovação dos três workflows, com 53 testes
Flutter aprovados e APK compilado. Windows Rust/Tauri também aprovado.
As capturas abaixo são obtidas dos artefatos reais de CI e revisadas;
dados de TU e do cenário comunitário são fictícios. Nenhum Xbox físico
foi usado; as capas ainda dependem de importação local.

<img src="docs/images/store-tu/phone-store-public.png" alt="Loja Android sem console, com catálogo público" width="280"> <img src="docs/images/store-tu/phone-title-updates.png" alt="Painel offline de revisão de TUs no celular" width="280">

![Painel XboxUnity Title Updates na interface React/Tauri simulada](docs/images/store-tu/windows-title-updates.png)

[Grade comunitária Flutter com fixture](docs/images/store-tu/phone-store-community.png) ·
[APK experimental](https://github.com/MichaelPriest/Nexus360/actions/runs/52829484499/artifacts/18272948173) ·
[EXE experimental](https://github.com/MichaelPriest/Nexus360/actions/runs/52829484496/artifacts/18273947143) ·
[CI Android](https://github.com/MichaelPriest/Nexus360/actions/runs/52829484499) ·
[CI Windows](https://github.com/MichaelPriest/Nexus360/actions/runs/52829484496).

### Fila persistente — barreira de manutenção

A fila de laboratório passa a persistir uma barreira transacional de
manutenção. Trabalhos aguardando ou pausados permanecem no banco; a
barreira só é obtida sem trabalhos ativos ou desconhecidos e impede
novas reivindicações de trabalho até liberação explícita. A reabertura
do banco não libera a barreira. Testes locais de corrida, persistência,
estados e recuperação aprovados. Não reinicia console, não atualiza
plugin, não modifica arquivos de jogo; controle exclusivo da operação
e integração residente ainda pendentes. Referência comunitária:
[Omni360 7194186](https://github.com/JustGillin/omni360/commit/7194186ff1f37937e9acbc72a1e729a4160da58a).
Implementação independente no modelo de host, sem incorporar código
externo. CI desta revisão pendente.

### Nexus Store — fontes automáticas

Omni360 continua embarcado, disponível sem console. GODSend e GODStix
foram incorporados ao seletor de fontes: ao abrir a loja com uma sessão
Nexus autenticada que anuncie `store_discovery`, os clientes consultam
automaticamente os provedores `godsend-local` e `godstix`, sem importação
manual na interface. O estado "—" indica ausência de resposta/integração;
zero indica que o serviço não anunciou registros. São metadados de
descoberta, nunca ofertas instaláveis.

No serviço Python, `--store-godsend-db` lê uma cópia local autorizada do
content.db do Aurora diretamente e publica sua biblioteca, sem gerar
manifesto intermediário. A opção de importação manual existe apenas
como fallback avançado. GODStix ainda não tem uma API direta verificada;
não se inclui catálogo de downloads comerciais ou credenciais.
[Documentação](docs/store-discovery.md).

CI da nova interface pendente; captura Windows prevista
`windows-store-sources.png` com metadados de teste. Capturas anteriores
permanecem identificadas pelo commit de origem. As capas e as TUs
automáticas de serviços externos ainda dependem de contratos autorizados.

### Fontes integradas — capturas reais da revisão anterior

Capturas dos testes de UI do commit [1fcf6c4](https://github.com/MichaelPriest/Nexus360/commit/1fcf6c446afcebc52aa611e859c70057b2cd064f).
O Android e o cenário visual Windows passaram; o cenário Windows usa
sessão IPC simulada e registros fictícios de GODSend/GODStix, não
consultas aos serviços reais.

<img src="docs/images/store-sources/phone-store-community.png" alt="Nexus Store Flutter com três fontes, fixture de catálogo" width="280">

![Catálogos Windows com consulta automática simulada de GODStix](docs/images/store-sources/windows-store-sources.png)

[Android CI](https://github.com/MichaelPriest/Nexus360/actions/runs/52835625341) ·
[APK experimental](https://github.com/MichaelPriest/Nexus360/actions/runs/52835625341/artifacts/18275312757) ·
[Windows CI](https://github.com/MichaelPriest/Nexus360/actions/runs/52835625316).

### Capas automáticas por sessão LAN

O serviço host pode anunciar miniaturas PNG de uma biblioteca local
autorizada pelo proprietário. A loja consulta automaticamente as capas
dos cards comunitários visíveis no Flutter e React/Tauri quando a sessão
anuncia `store_artwork`. São validadas identidade, tamanho, dimensões e
SHA-256; capas escolhidas localmente continuam prioritárias, e as remotas
não persistem entre sessões. O serviço não busca imagens na internet.
[Configuração e limites](docs/store-discovery.md). Testes host locais e CI Rust/Flutter aprovados no commit 8e1d713;
teste físico pendente.

![Captura real do teste visual Windows com capa automática de sessão](docs/images/store-sources/windows-store-artwork.png)

Captura do [CI Windows 52836845223](https://github.com/MichaelPriest/Nexus360/actions/runs/52836845223);
a capa abstrata e o item GODStix são fixtures de teste, não conteúdo real.
[CI Android/host](https://github.com/MichaelPriest/Nexus360/actions/runs/52836845313).

### Diagnóstico residente de pressão de memória

O candidato XSDK consulta estatísticas do kernel a cada heartbeat (5 s)
e registra páginas físicas totais e páginas disponíveis de sistema e título,
com estados provisórios `low`, `watch`, `observed` ou `unavailable`.
O preflight valida ordem, limites e consistência das amostras. A coleta
não inicia transferências, não altera prioridades e não autoriza cargas.
Testes locais e [compilação cruzada XEX](https://github.com/MichaelPriest/Nexus360/actions/runs/52885828916)
aprovados para a revisão 89f8aa6. O XEX real de 16 KiB e o manifesto
foram conferidos por SHA-256; o disassembly contém a chamada para
`MmQueryStatistics`. O artefato é **BUILD-ONLY: não instalar**.
Execução física e disponibilidade do endereço de carga não verificadas.

### Sondagem LAN do residente (somente diagnóstico)

O candidato seguinte consulta a presença do módulo XAM e de 12 exportações
necessárias para um futuro transporte UDP não bloqueante, sem invocar essas
funções. Registra somente estado e contagem, não endereços. O preflight
exige o protocolo de log anunciado no XEX; CI verifica a presença das
consultas ao loader e ausência de imports NetDll no assembly.
O XSDK atual documenta sockets no contexto de título, não estabelece o
contrato de rede de uma thread de sistema. Não há descoberta, pareamento,
TLS ou download residente ativo. Testes locais e [cross-build XEX](https://github.com/MichaelPriest/Nexus360/actions/runs/53176504105)
aprovados na revisão 0458241. Artefato de 16 KiB conferido por SHA-256:
o assembly contém consultas ao loader, sem símbolos NetDll; manifesto e
marcador de rede conferidos. **BUILD-ONLY: não instalar.** Validação física
pendente. [Detalhes](docs/resident-preflight.md).
