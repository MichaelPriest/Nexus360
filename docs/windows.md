# Nexus360 Desktop — Rust / Tauri / React

O aplicativo Windows agora tem implementação própria em Rust + Tauri 2 + React/TypeScript. O objetivo é acesso direto ao NexusConnect.xex via LAN. Não é necessária nuvem, servidor web externo ou telefone. Tauri utiliza a WebView2 do Windows; os comandos nativos são Rust. A base Flutter anterior continua disponível como referência, mas não será o produto desktop principal.

## Implementação inicial (desktop 0.1.0 — histórico)

- `core/rust`: biblioteca Rust com descoberta UDP v1, janela de dois segundos, limite de pacotes/respostas, parsing estrito, IP obtido do remetente, deduplicação e validação de endereços numéricos. Testes de parsing, destino e UDP loopback.
- `apps/desktop`: interface React/TypeScript, anúncio explicitamente não autenticado, busca executada no processo Rust, validação manual sem conexão e indicação de ausência de sessão. Sem APIs de shell, filesystem ou HTTP expostas à WebView.
- `apps/desktop/src-tauri`: janela e dois comandos IPC, CSP local, sem plugins de recursos privilegiados, sem carregamento de conteúdo remoto.
- Sem TLS, credenciais, pareamento, monitoramento, controle ou transferência na implementação Rust atual. O Flutter móvel e plugin C/C++ não foram alterados.
- FFI para reutilizar o núcleo no Flutter, SQLite, instalação e updates são etapas posteriores.

## Desenvolvimento Windows

Requer Node.js 22 (versão recente), Rust estável, Visual Studio com C++ para desktop, Windows SDK e WebView2. Partindo da raiz:

```powershell
cargo test --locked --manifest-path core/rust/Cargo.toml
Set-Location apps/desktop
npm ci
npm run build
npm run tauri dev
npm run tauri build -- --no-bundle
```

Consulte [Tauri](https://v2.tauri.app/start/prerequisites/). O [workflow Rust Desktop](../.github/workflows/desktop-rust.yml) executa testes e build de EXE sem instalador. O npm lock e os locks Cargo estão no repositório a partir da 0.1.1. O EXE experimental necessita WebView2 e não tem assinatura ou teste de execução física confirmado.

O [workflow Flutter de referência](../.github/workflows/windows.yml) permanece manual; [build anterior](https://github.com/MichaelPriest/Nexus360/actions/runs/52510851072) concluído.

## Critérios de aceite

1. Testes de Rust e build Windows em CI; revisão dos locks Cargo.
2. Executar EXE e validar WebView, IPC, descoberta e acessibilidade em Windows 10/11.
3. Implementar TLS com pin verificado fora de banda e pareamento; testes de falhas, limites, identidade e revogação.
4. Monitoramento e capacidades; arquivos, biblioteca, dashboards e plugins somente com autorização e testes.
5. Repetir com hardware Xbox e dashboard específicos. Sem afirmar compatibilidade até testar.
6. Instalador, assinatura e atualização verificada; Linux e macOS como alvos posteriores.

Estado 0.1.0: testes e [build EXE aprovados no CI](https://github.com/MichaelPriest/Nexus360/actions/runs/52514535105); execução física Windows não verificada.

## 0.1.1 — sessão de laboratório

Cliente Rust com TLS 1.2/1.3, pin SHA-256 exato do certificado DER conferido fora de banda e assinatura de handshake verificada pelo Rustls. O pin é a única âncora de identidade: não há validação CA/nome/expiração, apropriado apenas para a identidade efêmera de laboratório; sem fallback, proxy ou redirects. O fornecedor Ring apresenta aviso de depreciação por não oferecer algoritmos pós-quânticos; revisão criptográfica de produção permanece pendente. IP privado/loopback, corpo de resposta limitado, timeout, sessão única em memória, não persistida. Se revogação remota falhar, a sessão local é descartada e a UI informa falha; encerramento abrupto deixa a expiração remota como proteção. Somente pareamento, status e logout.

Oito testes Rust, testes reais contra simulador Python e host C++, React typecheck/build e [CI Windows 0.1.1](https://github.com/MichaelPriest/Nexus360/actions/runs/52516040396) aprovados. Os locks Cargo estão no repo, o CI usa --locked. UI física e plugin Xbox não testados. FFI e gerenciamento avançado permanecem planejados.

## 0.1.2 — inventários de leitura
Rotas fixas e tipadas para biblioteca, arquivos, dashboards, plugins e índice de ofertas/downloads. Cada leitura consulta status autenticado para revalidar a capacidade; omissão bloqueia a rota. Origens distintas (manifesto do proprietário, pasta autorizada, ofertas do PC, simulador); limites de 128 entradas ou 8 ofertas; validação de nomes, IDs, tipos, tamanhos e SHA-256. Pesquisa e ordenação somente na memória da interface, sem persistir inventário. Sem abrir arquivos, executar jogos, instalar plugins, iniciar transferências ou operar o console. Testes Rust, smoke Python/C++, inclusive rota omitida não solicitada, e frontend local aprovados. CI Windows 0.1.2 pendente.

## 0.1.3 — downloads
Na tela de ofertas do PC, confirme a seleção. O backend reconsulta a capacidade e o manifesto: ID, nome, tamanho e digest devem coincidir. Um download por vez; progresso e cancelamento cooperativo (a chamada em andamento pode levar até o timeout). O destino é app_local_data_dir/verified-downloads, nome SHA-256.bin, nunca o nome remoto; 32 MiB por arquivo, 512 MiB acumulados, 128 entradas. Temporário único, checksum de rede e releitura do disco, publicação sem substituir. Se o processo for encerrado abruptamente, pode sobrar arquivo temporário; sem retomada automática. Sem abrir, instalar, executar ou transferir para o Xbox. Recibos ficam na sessão da UI, não constituem histórico persistente. Testes locais com serviço C++ (640000 bytes, cancelamento, oferta alterada, tentativa de sobrescrita) e Python aprovados; Windows/Tauri IPC aguarda novo CI/execução real.


## Segunda tela — revisão incremental de 0.1.3

A seção Segunda tela usa o contrato do simulador Python `--companion-demo` via Rust e IPC fixo. O núcleo verifica o modo simulator e a capacidade companion_controls_simulated antes de acessar cada rota; enum estrito para mídia, validação de posição/duração, teclado aberto e UTF-8 de 1–256 bytes sem caracteres de controle. A confirmação de texto verifica o tamanho anunciado e não ecoa o conteúdo. Não há registro ou persistência de texto; a interface limpa o campo após sucesso ou saída. Nenhuma reprodução real, injeção no Xbox, envio a jogos ou comando arbitrário.

O workflow Desktop inclui testes unitários do contrato, smoke TLS real com simulador (incluindo ausência de capacidade) e testes de interface em Chromium com IPC explicitamente simulado. Os dois PNGs esperados são windows-companion.png e windows-companion-compact.png, publicados no artefato Nexus360-Desktop-UI-Previews após aprovação. A captura não é uma execução em WebView2/Windows físico. Build e capturas pendentes nesta revisão.


## Central de Atividades
A tela Atividades consulta a rota autenticada de eventos sintéticos com a capacidade explícita activity_simulated e modo simulator. Rust valida paginação, enum, sequência, lacunas e limite de precisão numérica do JavaScript; IPC não aceita rota arbitrária. React mantém contador de não lidas e até 128 eventos voláteis, atualização a cada oito segundos somente na tela visível, reinício manual em caso de falha. A [captura windows-activity.png](images/desktop-activity/windows-activity.png) (1440×900) foi gerada com IPC simulado pelo workflow visual, aprovado no CI 52618671498, commit 7150711; testes Rust e React aprovados. Compilação do EXE e execução em Windows físico são verificações separadas. Não são notificações nativas nem histórico de jogos.

## Jogador
Consulta autenticada fixa /v1/player, revalidação de modo simulador e capacidade player_simulated pelo Rust, campos e limites estritos, IPC somente leitura e tela React com atualização manual. Dados sintéticos, não são informações do console ou Xbox Live. Testes unitários, smoke TLS, capturas Chromium e compilação EXE aprovados no CI 52621154217; execução física pendente.
