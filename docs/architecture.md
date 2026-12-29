# Arquitetura do produto Nexus360

O Xbox 360 é o centro do produto. O Nexus360 não é um dashboard, emulador, serviço de nuvem ou extensão obrigatória do Infinity360. Há três entregáveis complementares:

| Componente | Destino | Entrega pretendida | Estado |
| --- | --- | --- | --- |
| NexusConnect | Xbox 360 modificado RGH/JTAG | NexusConnect.xex residente C/C++ | núcleo em testes host; sonda e laboratório foreground compilados, plugin não validado |
| Nexus360 Mobile | Android e iOS, celulares e tablets | APK e aplicativo iOS | APK de debug confirmado; iOS não compilado |
| Nexus360 Desktop | Windows x64 (alvo prioritário); Linux/macOS posteriores | aplicativo Windows nativo com EXE, DLLs e recursos; instalador posterior | scaffold e CI Windows configurados, validação pendente |

## Comunicação

```mermaid
flowchart LR
  M["Nexus360 Mobile — Flutter"]
  W["Nexus360 Desktop — Flutter Windows"]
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
- **Windows:** aplicativo autônomo para acesso direto ao console; interfaces de teclado/mouse, tela ampla, gerenciamento de arquivos, biblioteca, transferências, plugins e diagnóstico. Compartilha código Dart/protocolo com o mobile, sem exigir celular ou servidor intermediário. Operações avançadas permanecem planejadas onde não há implementação console.
- **Desenvolvimento:** referências Python/C++ para regressão, CI e diagnóstico; não confundir seu sucesso com compatibilidade Xbox.

## Distribuição e qualidade

Prioridade: APK Android, pacote Windows x64 e XEX residente. O pipeline Windows compila a aplicação e empacota a pasta de release, incluindo DLLs e recursos necessários; não é ainda instalador, assinatura ou teste de execução real. iOS, Linux e macOS seguem como alvos, com testes específicos antes de qualquer divulgação de suporte.

Preservar custo operacional zero na rede local: nenhuma conta obrigatória, assinatura, backend ou nuvem. GitHub Actions e distribuição por lojas podem ter cotas, requisitos ou custos próprios. Não usar servidores pagos como requisito do produto. Consulte [protocolo](protocol.md), [roadmap](roadmap.md) e [plugin](../xbox360/plugin/README.md).
