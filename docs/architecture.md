# Arquitetura do produto Nexus360

O Xbox 360 é o centro do produto. O Nexus360 não é um dashboard, emulador, serviço de nuvem ou extensão obrigatória do Infinity360. Há três entregáveis complementares:

| Componente | Destino | Entrega pretendida | Estado |
| --- | --- | --- | --- |
| NexusConnect | Xbox 360 modificado RGH/JTAG | NexusConnect.xex residente C/C++ | núcleo em testes host; sonda e laboratório foreground compilados, plugin não validado |
| Nexus360 Mobile | Android e iOS, celulares e tablets | APK e aplicativo iOS | APK de debug confirmado; iOS não compilado |
| Nexus360 Desktop | Windows x64 (alvo prioritário); Linux/macOS posteriores | aplicativo Rust/Tauri/React com EXE; instalador posterior | referência Flutter compilada; novo núcleo Rust e workflow Tauri em validação |

## Comunicação

```mermaid
flowchart LR
  M["Nexus360 Mobile — Flutter"]
  W["Nexus360 Desktop — Rust/Tauri/React"]
  P["NexusConnect.xex — C/C++"]
  X["Xbox 360 — adaptadores de hardware e dashboard"]
  M <-->|"LAN: descoberta UDP e HTTPS autenticado"| P
  W <-->|"LAN: descoberta UDP e HTTPS autenticado"| P
  P <-->|"Interfaces nativas verificadas"| X
```

Diagrama de arquitetura alvo: as setas para o plugin residente não representam comunicação comprovada em hardware. Os simuladores e o laboratório PC são recursos de desenvolvimento, nunca dependências obrigatórias para o usuário final.

## Responsabilidades

- **Console:** hospedar o serviço LAN; publicar capacidades reais; autenticar e revogar sessões; consultar status, jogos e armazenamento; executar somente operações suportadas e autorizadas. O plugin precisa sobreviver às trocas de dashboard e título sem exigir modificação em cada dashboard. Suporte a Aurora, FSD, NXE/Metro, XeXMenu, Infinity360 e demais ambientes será publicado individualmente após testes.
- **Mobile:** controle de segunda tela, monitoramento, biblioteca, alertas, downloads e gerenciamento remoto autorizado, com layout adaptado a toque e orientação.
- **Windows:** aplicativo autônomo para acesso direto ao console; interfaces de teclado/mouse, tela ampla, gerenciamento de arquivos, biblioteca, transferências, plugins e diagnóstico. Compartilha o protocolo LAN com o mobile. O núcleo Rust será reutilizado em Flutter via FFI depois de validar a paridade e os testes; não há integração FFI agora. Não exige celular ou servidor intermediário. Operações avançadas permanecem planejadas onde não há implementação console.
- **Desenvolvimento:** referências Python/C++ para regressão, CI e diagnóstico; não confundir seu sucesso com compatibilidade Xbox.

## Distribuição e qualidade

Prioridade: APK Android, pacote Windows x64 e XEX residente. A referência Windows Flutter já compilou. O novo pipeline Rust/Tauri prepara um EXE experimental com frontend incorporado; ainda sem instalador, assinatura ou teste de execução real. O Windows precisa do runtime WebView2. iOS, Linux e macOS seguem como alvos, com testes específicos antes de qualquer divulgação de suporte.

Preservar custo operacional zero na rede local: nenhuma conta obrigatória, assinatura, backend ou nuvem. GitHub Actions e distribuição por lojas podem ter cotas, requisitos ou custos próprios. Não usar servidores pagos como requisito do produto. Consulte [protocolo](protocol.md), [roadmap](roadmap.md) e [plugin](../xbox360/plugin/README.md).

## Decisão arquitetural: desktop Rust

Aprovada a migração Desktop para Rust + Tauri + React/TypeScript. O Flutter móvel e o plugin C/C++ são preservados. O primeiro núcleo Rust implementa descoberta UDP limitada e validação numérica de endereço; não contém TLS, sessão ou comandos. A próxima etapa é portar HTTPS com pin SHA-256, validar segurança e paridade, e só depois conectar via FFI. Nenhuma dependência de Infinity360.

### Desktop 0.1.1
O núcleo Rust agora oferece sessão TLS experimental com pin SHA-256 fora de banda, status somente leitura e logout. Testado localmente com Python e C++ host; não transmite comandos de controle. Flutter móvel ainda usa seu cliente Dart; FFI não integrado. O primeiro EXE Rust 0.1.0 foi compilado no CI.

### Desktop 0.1.2
O cliente Rust consulta inventários tipados por capacidades autenticadas, com interface de pesquisa/ordenação e sem escrita ou ações no console. O build Windows 0.1.1 passou. Conexão com hardware e plugin residente continuam bloqueadores independentes.
