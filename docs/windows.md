# Nexus360 Desktop — Rust / Tauri / React

O aplicativo Windows agora tem implementação própria em Rust + Tauri 2 + React/TypeScript. O objetivo é acesso direto ao NexusConnect.xex via LAN. Não é necessária nuvem, servidor web externo ou telefone. Tauri utiliza a WebView2 do Windows; os comandos nativos são Rust. A base Flutter anterior continua disponível como referência, mas não será o produto desktop principal.

## Implementação inicial (desktop 0.1.0)

- `core/rust`: biblioteca Rust com descoberta UDP v1, janela de dois segundos, limite de pacotes/respostas, parsing estrito, IP obtido do remetente, deduplicação e validação de endereços numéricos. Testes de parsing, destino e UDP loopback.
- `apps/desktop`: interface React/TypeScript, anúncio explicitamente não autenticado, busca executada no processo Rust, validação manual sem conexão e indicação de ausência de sessão. Sem APIs de shell, filesystem ou HTTP expostas à WebView.
- `apps/desktop/src-tauri`: janela e dois comandos IPC, CSP local, sem plugins de recursos privilegiados, sem carregamento de conteúdo remoto.
- Sem TLS, credenciais, pareamento, monitoramento, controle ou transferência na implementação Rust atual. O Flutter móvel e plugin C/C++ não foram alterados.
- FFI para reutilizar o núcleo no Flutter, SQLite, instalação e updates são etapas posteriores.

## Desenvolvimento Windows

Requer Node.js 22 (versão recente), Rust estável, Visual Studio com C++ para desktop, Windows SDK e WebView2. Partindo da raiz:

```powershell
cargo test --manifest-path core/rust/Cargo.toml
Set-Location apps/desktop
npm ci
npm run build
npm run tauri dev
npm run tauri build -- --no-bundle
```

Consulte [Tauri](https://v2.tauri.app/start/prerequisites/). O [workflow Rust Desktop](../.github/workflows/desktop-rust.yml) executa testes e build de EXE sem instalador. O npm lock está no repositório; os locks Cargo iniciais serão obtidos do CI para revisão. O EXE experimental necessita WebView2 e não tem assinatura ou teste de execução física confirmado.

O [workflow Flutter de referência](../.github/workflows/windows.yml) permanece manual; [build anterior](https://github.com/MichaelPriest/Nexus360/actions/runs/52510851072) concluído.

## Critérios de aceite

1. Testes de Rust e build Windows em CI; revisão dos locks Cargo.
2. Executar EXE e validar WebView, IPC, descoberta e acessibilidade em Windows 10/11.
3. Implementar TLS com pin verificado fora de banda e pareamento; testes de falhas, limites, identidade e revogação.
4. Monitoramento e capacidades; arquivos, biblioteca, dashboards e plugins somente com autorização e testes.
5. Repetir com hardware Xbox e dashboard específicos. Sem afirmar compatibilidade até testar.
6. Instalador, assinatura e atualização verificada; Linux e macOS como alvos posteriores.

Estado inicial: frontend TypeScript/Vite compilado localmente; Rust e build nativo aguardam o CI. A interface não representa uma sessão autenticada.
