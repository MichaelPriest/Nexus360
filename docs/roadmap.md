# Roadmap e critérios de aceite

| Fase | Entregas | Estado |
| --- | --- | --- |
| 0.1 | Repositório, protocolo de referência, UI adaptativa e política C++ | inicial |
| 0.1.1 | Núcleo C++ de sessões/roteamento, sonda UDP, prévia de instalador | em validação de host |
| 0.1.2 | TLS/HTTP C++ em Linux, descoberta do serviço, testes de integração Dart | laboratório |
| 0.1.3 (experimento) | XEX de diagnóstico standalone e laboratório XSDK autenticado, metadados de consulta | workflow da sonda em execução; laboratório fonte não compilada |
| 0.2 | Prova nativa XDK: entrada/saída, lifecycle, Winsock, TLS e autenticação local | fonte diagnóstica inicial; XDK e hardware pendentes |
| 0.3 | Monitoramento e leitura de title ID, biblioteca, armazenamento | pendente |
| 0.4 | Controle dashboard, teclado, perfis, arquivos com escopos | pendente |
| 0.5 | Gerenciar dashboards, launch.ini, plugins, downloads autorizados e rollback | pendente |
| 1.0 | Hardware real, testes de compatibilidade e distribuição assinada | pendente |
| 1.x | Conquistas locais, avatar, saves, mídia, notificações, múltiplos consoles | pendente |
| 2.x | Segunda tela e adaptadores por jogo, capturas, controle avançado | pesquisa |
| 3.x | Remote Play e gravação | pesquisa, sem promessa |

## Plugin
Objetivo: serviço residente NexusConnect.xex, agnóstico de dashboard, carregado por DashLaunch em slot livre. Nunca sobrescrever launch.ini; instalador deverá oferecer backup verificado, detecção de slot, desinstalação e instruções de recuperação. Antes de adicionar hooks validar assinatura/versionamento do kernel, descarregamento seguro, coexistência com outros plugins e recuperação de falhas. Desativar recursos não reconhecidos. Não distribuir XDK ou arquivos proprietários.
Metas de investigação: memória < 4 MiB e CPU ociosa < 1%, medir em hardware (não resultados).

## Matriz obrigatória (nenhuma linha certificada)
| Ambiente | Status |
| --- | --- |
| Aurora | não testado |
| FSD 3 | não testado |
| NXE / Metro | não testado |
| XeXMenu | não testado |
| Infinity360 | não testado, integração opcional |
| Jogos em execução | não testado |
| Xenia | não testado, não substitui console |
| Xbox 360 retail sem modificação | fora do escopo inicial |
| RGH/JTAG | alvo, não testado |

Testar boot/reboot, troca de dashboard, jogo, retorno à dash, coexistência de plugins, uso de CPU/RAM e rede, autenticação inválida, perda de rede, reconexão, falhas do HDD, vários dispositivos, revogação, recuperação e rollback. Não liberar XEX até validar hardware. Entregas prioritárias independentes: plugin residente Xbox, APK Android e aplicativo Windows x64. iOS e demais desktops são alvos posteriores. O progresso de UI não substitui a validação nativa. Navegador exigirá gateway seguro por falta de sockets UDP no browser. Custo operacional LAN sem servidor obrigatório; distribuição iOS e runners privados podem ter custos externos.

### 0.1.4
Inventário de jogos, dashboards e plugins por manifesto do proprietário: integrado e testado no host; adaptação XSDK não compilada. Busca local no Flutter; CI pendente. Descoberta real do disco permanece pendente.

### 0.1.5
Listagem autenticada real via pasta local POSIX, testes TLS e limites; formato portátil para futuro adaptador Xbox, não habilitado no console. Verificador SHA-256 offline preliminar de candidato XEX, nunca instala nem comprova assinatura.

### Investigação de build XSDK
O CI anterior compilou GCC e libxsdk.a, mas o título falhou por inet_addr não declarado. Substituído por parser IPv4 estrito e htonl; cache do compilador será salvo antes do título. Novo cross-build pendente.

### 0.1.6
Transferência PC → aplicativo via TLS, catálogo local explícito, blocos e hash, cancelamento e armazenamento privado. Testes host aprovados; smoke Dart e APK em CI. Não é loja pública, upload, instalação ou transferência Xbox.

### 0.1.7
Fila sequencial e histórico persistente, retomada local por certificado/digest/tamanho, truncamento de bloco parcial e revalidação integral. Testes Dart e smoke real adicionados; CI 0.1.7 pendente. Sem exportação pública ou upload Xbox.

### 0.1.8
Envio autenticado a inbox privada opt-in no PC, limite de 1 MiB, hash e publicação atômica sem sobrescrita. Testes host e smoke Flutter adicionados. Adaptador console pendente.

### 0.2.0 — Marco da interface
Tema Nexus360, navegação responsiva, painéis e conceitos visuais no README. Testes de widgets e captura automatizada no CI pendentes; o marco de prova nativa continua independente do número de versão do app.

### 0.2.1
Correção da análise Flutter; grade/lista de jogos, controle paisagem e cartões de progresso da fila. Testes de orientação e alternância de biblioteca adicionados; CI pendente.

### 0.2.2–0.2.3
Builds XSDK da sonda e laboratório autenticado concluídos, artefatos disponíveis, XEX2 e SHA-256 do laboratório conferidos; nenhum teste em hardware. Sete cenários de UI 0.2.2 passaram e cinco capturas revisadas publicadas; refinamento de fonte 0.2.3 aguarda CI.

### 0.2.4
Agenda de consoles local, entrada animada e ícone Android próprio. Novos testes de persistência, validação e widgets aguardam CI. Sem sessões simultâneas, sincronização externa, auto-conexão ou alteração nativa.

### 0.2.6
Gerenciador visual de metadados/histórico e detalhes de jogos; nenhuma ampliação do protocolo ou suporte de hardware. CI pendente.

### 0.2.7
Capas locais selecionadas pelo usuário e cores de destaque personalizáveis. Testes de persistência, normalização de imagem e aparência adicionados; CI pendente.

### 0.2.8
Correção da análise e limites de importação de capas. Sucesso no host, análise Flutter, testes e smoke LAN; 13 capturas geradas. Duas capturas originais revisadas e publicadas no README. [CI](https://github.com/MichaelPriest/Nexus360/actions/runs/52509068725). Seletor físico e Xbox não testados.

## Prioridade do produto — três entregáveis

1. NexusConnect.xex residente: lifecycle, TLS, consentimento local, APIs Xbox e testes de coexistência e dashboards. Bloqueador do produto final.
2. Nexus360 Mobile: Android (CI APK aprovado), iOS posterior.
3. Nexus360 Desktop: Windows x64 autônomo em Rust/Tauri/React. Build Flutter de referência confirmado; novo CI Rust em validação. Testes específicos em [Windows](windows.md).

Ver [arquitetura do produto](architecture.md).

### Desktop Rust 0.1.0
Núcleo Rust separado e UI Tauri/React: descoberta UDP limitada e validação numérica sem conexão. Testes Rust de parsing, destino e UDP loopback no CI; UI compilada localmente. Próximas etapas: lock Cargo revisado, TLS com pin, pareamento, capacidades, monitor, transferências e FFI Flutter. Não altera o plugin residente nem anuncia compatibilidade de hardware.

### Desktop Rust 0.1.1
O EXE 0.1.0 foi compilado. 0.1.1 acrescenta sessão TLS, status de laboratório, logout e testes reais Python/C++; 8 testes locais e UI compilada. CI Windows 0.1.1 aprovado, sem teste de execução física. Próximo: capacidades explicitamente autorizadas, leitura de biblioteca, integração FFI e validação do plugin residente.

### Desktop Rust 0.1.2
Leitura autenticada de biblioteca, arquivos, dashboards, plugins e índice de ofertas. 12 testes Rust, smoke Python/C++ com capacidades omitidas verificadas e UI compilada. CI Windows pendente. Próximos: transferências verificadas com confirmação local e FFI, sem confundir laboratório e plugin residente.

### Desktop Rust 0.1.3
Download unitário verificado, progressos/cancelamento e recibos em memória. 16 testes Rust, smoke Python/C++ com 640000 bytes reais de laboratório e UI compilada. Windows CI pendente. Próxima etapa: fila e retomada com integridade, histórico persistente, integração FFI; prioridade independente do plugin residente Xbox.

## Nexus Store — expansão do escopo

Ver [arquitetura e critérios de aceite](nexus-store.md). Priorizar catálogo e simulador, interfaces mobile/desktop, serviço residente e validação de downloads durante jogos. Estado: especificação inicial; hardware e integrações externas pendentes.

### Guide: ponte de apresentação
Modelo de painel C++03 com gate de evidências, snapshots por valor, mailbox de uma ação e validação no worker. Testes host locais e CI aprovados; integração XUI/hardware pendentes. Nenhuma extensão residente liberada.


### Alpha 1 — gate nativo
Modelo portátil de lifecycle LAN, reconexão e shutdown aprovado no host;
fonte XDK candidata com Start/Query/Stop e workflow XSDK para título
foreground NexusAlphaProbe.xex. Cross-build aprovado (CI 52737437457). O bloqueador do pacote
residente é um build real de módulo XDK/aberto compatível, com loader,
consentimento/TLS e validação física. Ver [plano de teste](alpha1-test-plan.md).

Pacote Alpha 1 foreground: APK, EXE e XEX aprovados na mesma revisão, manifesto de origem e SHA-256; montagem e CI de embalagem aprovadas; artefato atualizado na revisão 118fbfd. Não substitui o módulo residente.

## Marco de entrega residente

A versão definitiva exige evidências, não apenas a extensão XEX:
- [x] Pacote Alpha 1 foreground integrado com diagnóstico LAN.
- [x] Identificar XSDK aberto com helper dedicado a system DLL.
- [x] Primeiro cross-build do candidato residente e inspeção dos binários.
- [x] Cross-build da variante sem auto-unload e sem escrita em load_count (CI 52751559120).
- [ ] Revisar ownership de módulo, base, unload e loader de teste.
- [ ] Confirmar carga e saída no Xbox físico, sem boot automático.
- [ ] Confirmar permanência na troca de jogo/dashboard; validar rede de sistema.
- [ ] Integrar pareamento e TLS com consentimento local.
- [ ] Adaptar Guide e downloads durante jogos, testar concorrência e recuperação.
- [ ] Validar apps Android/Windows e dashboards em hardware e publicar release.

O novo candidato não deve ser carregado até verificação de base e lifecycle;
a documentação completa de riscos está em [xsdk-resident](../xbox360/xsdk-resident/README.md).

Preflight offline de manifesto, mapa de intervalos e logs implementado;
[critérios de revisão do loader](resident-preflight.md). Não é um loader nem
autorização de instalação.

Monitoramento de projetos externos e importação offline de inventário parcial
implementados; ver [revisão da comunidade](community-watch.md).

Diagnóstico v1 de mudança de handle do título implementado em fonte, com
teste de host e validação offline de logs. Cross-build e permanência real
em hardware não comprovados nesta revisão de fonte. Registro comunitário
ampliado para oito fontes, sem instalação de dependências.

A observação de títulos passou no cross-build 52807454115 e segue sem
ensaio físico. Rastreabilidade do build no XEX e no log implementada,
CI da nova revisão pendente. Registro comunitário com nove fontes e
manifesto opt-in de descoberta de port, sem pacotes instaláveis.

Loja pública Android/Windows independente do console: catálogo fixado,
transferência HTTPS verificada e progresso implementados em fonte;
aguardando análise, builds e capturas de CI. Exportação móvel, fila
persistente e retomada pública a implementar. Não equivale à fila Xbox.

Downloads públicos sem console: APK e EXE compilados, CI aprovado
(4ed2bef). Catálogos locais Omni360 e GODSend implementados em fonte,
com importação offline de metadata e sem ofertas de terceiros, CI
da nova revisão pendente. Exportação móvel e fila persistente pendentes.

Capas locais da loja em grade implementadas em Flutter e React/Tauri;
CI e capturas atualizadas pendentes. XboxUnity/LiNK incluído na avaliação:
capas automáticas, catálogo de TU por Title ID + Media ID, aplicação
controlada e integração multiplayer são etapas distintas (não ativas).
[Aceite e limitações](xboxunity.md).

Revisão offline de metadata de TUs por contexto Title ID, BaseVersion,
Media ID opcional, com validação e relatório sem permissões de instalação.
Testes locais aprovados; ainda sem integração a APIs, UI ou hardware.

Painel offline XboxUnity/TUs em Flutter e React/Tauri implementado em
fonte com paginação, relatório local e estado não verificado, sem
downloads. Compilação e capturas de CI pendentes; nenhum avanço de
homologação do residente.

Painel offline e capturas validados no CI 52829484499 e 52829484496,
integrados à main. Barreira persistente de manutenção da fila host
implementada e testada localmente; nenhum update/restart real é efetuado.
Faltam integrar ownership exclusivo e protocolo, além de prova de
lifecycle, transferências e Guide em hardware.

Integração automática das três fontes: CI Android e teste visual Windows
aprovados na revisão 1fcf6c4. Capas por sessão autenticada no modelo host
implementadas em fonte, com validação e testes locais; APIs remotas
XboxUnity/GODStix e homologação física seguem pendentes.

CI 52836845223 e 52836845313 aprovados: capas LAN do host e captura
Windows com fixture. Próximo estágio residente: consulta experimental de
memória a cada heartbeat com parser de evidência e testes locais.
Build XEX da revisão 89f8aa6 aprovado no CI 52885828916, artefato
18296667608 conferido por SHA-256. Testes físicos e aprovação de carga
pendentes; a fila em jogo permanece desabilitada.

Próxima etapa LAN residente: sondagem observacional XAM/12 exportações UDP,
com teste host, marcador verificado no XEX e parser de cadência. Não
transporta dados: contrato de contexto e ownership da rede de sistema
ainda é um bloqueio antes de descoberta, TLS e transferências.

Sondagem LAN aprovada no CI 53176504105 (revisão 0458241); artefato
18415733849 verificado por SHA-256, estrutura e disassembly. Sem NetDll
estático. Não há aprovação física. Avaliar novo publicador de catálogo
homebrew XboxUnity e arquitetura do GuidePlugin Omni360, sem dependência
automática nem alteração de dashboard.
