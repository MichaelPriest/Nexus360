# Xbox Guide validation

Reference: https://github.com/xenosworks/xsdk/blob/main/docs/PARITY.md
XSDK documents Guide presentation and partial system UI detection for titles, not arbitrary resident Guide extensions. Evaluate xsdk_system_ui_open and XN_SYS_UI in a standalone probe before resident integration. XUIHelper (https://github.com/SGCSam/XUIHelper) is a candidate resource authoring tool, not proof of runtime injection compatibility.

Default: native Guide unchanged, remote controls available. Custom Guide entry disabled until verified. Never patch NAND or assume offsets across kernel versions. No network or disk operations on UI callbacks. Read immutable queue snapshots and dispatch commands asynchronously.

## Acceptance matrix
- Kernel 17559 RGH/JTAG: native Guide opens and closes repeatedly; original navigation intact.
- NXE, Aurora, FSD, Infinity360, Omni360: test independently, including title transitions.
- Active game: measure frame time, memory, transfer rate and controller responsiveness with Guide open/closed.
- Failure: disconnect network, remove destination storage, cancel transfer, unload plugin; native Guide remains usable.
- Unknown kernel or conflicting plugin: disable extension, retain remote API.
- Verify persistence after reboot and ensure no writes to system flash.

All cases pending hardware validation. Standalone title support does not establish resident plugin support.

## Additional UI references
- https://liveemulation.com/wiki.html — documents resident plugin and Guide/overlay depending on build. Study UI behavior only; no stealth dependencies.
- https://www.dekazeta.net/foro/files/file/909-xuiworkshop/ — TeamFSD describes XUI/XURv8 conversion for F3Plugin HUD and warns about limited HUD memory.
- https://github.com/SGCSam/XUIHelper — resource tooling candidate.
Use original lightweight scenes, bounded text-only queue snapshots, asynchronous commands, native back navigation and fail-closed compatibility detection. Review licenses before copying any source. Test coexistence with LiveEmulation separately; no claim of compatibility yet. Xenia is not sufficient for native Guide validation.


## Núcleo de fila residente — prova de host

`core/guide/resident_downloads.h` implementa o coordenador C++03 para até oito
trabalhos autorizados. A entrada contém apenas ID exclusivo do trabalho, título,
tamanho (até 1 TiB) e SHA-256; o adaptador deve conferir a identidade contra
manifesto local autorizado e nunca reutilizar IDs. Nenhuma URL, caminho de
destino ou execução é aceita pela fila.

- Um worker serializa fila, comandos e sessões. O Guide recebe cópias de
  snapshots; comandos de pausa, retomada e cancelamento são postados para o
  worker e revalidados contra o estado atual (inclusive snapshots obsoletos).
- Durante jogo identificado com opção explícita, a transferência usa blocos
  de até 16 KiB; no dashboard, até 64 KiB. `ResidentPump` limita a cadência
  respectivamente a 50 ms e 10 ms por passo, sem rajada de recuperação.
  São limites de tentativa do modelo, não benchmarks de desempenho do console.
  Atividade desconhecida, ausência de rede ou armazenamento bloqueiam a
  transferência. O adaptador deve ceder CPU entre chamadas.
- A fila pode avançar outros downloads enquanto aguarda verificação em jogo.
  Verificação incremental, publicação sem sobrescrita e limpeza de cancelados
  são reservadas ao dashboard. 100% só após verificação de tamanho/hash e
  publicação; cancelamento tem estado intermediário `Cancelling`. Retry
  pausa preservando offset; erro não é tratado como conclusão. Não há
  persistência/reconciliação após reinício neste núcleo C++.
- `xbox360/plugin/resident_download_api.h` é uma ponte tipada ainda sem
  transporte: leitura exige TLS autenticado e escopo ReadOnly; comandos exigem
  consentimento local adicional DownloadControl. O escopo Control (controle
  remoto) não concede esse privilégio. Não há rota HTTP nova anunciada.
- O adaptador de transporte, staging real, hash incremental, publicação
  atômica, persistência e detecção confiável de atividade ainda precisam ser
  implementados para Xbox; os testes usam backend fictício. Não é um XEX
  residente, não instala jogos nem altera o Guide nativo.

Testes: `tests/guide_resident_downloads_test.cpp` exercita ritmo, troca de atividade,
centro de fila, falhas, comandos obsoletos e verificação/publicação;
`tests/guide_download_api_test.cpp` exercita escopos, expiração, revogação e
ausência de I/O em chamadas de interface. O workflow NexusGuide usa C++03 com
warnings como erros. Medições em jogo, coexistência e extensão nativa seguem
pendentes.
