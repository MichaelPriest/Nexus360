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

## Adaptador real POSIX — laboratório Linux

`core/native_host/resident_local_backend.h` implementa o contrato de backend
com **arquivos reais locais autorizados**, não rede ou Xbox. O operador fornece
dois diretórios separados; a raiz de destino é privada (proprietário atual,
sem permissão de grupo/outros). A entrada do manifesto é cadastrada somente
pelo operador. O arquivo de origem usa `<id>.src`, staging
`<id>.<sha256>.part`, e destino `<id>.bin`. Nenhum caminho é recebido pela API.
O backend recusa links simbólicos, arquivos não regulares, tamanhos divergentes,
raízes iguais e destinos existentes. O laboratório pressupõe controle exclusivo
da raiz privada pelo operador/worker; não é uma sandbox contra outros processos
da mesma conta nem contra alteração concorrente do hardware.

O tamanho parcial é recuperado somente após o operador recadastrar a mesma
identidade no novo processo, usando a mesma raiz privada e a origem autorizada.
A fila recomeça em Paused (retomada explícita); um staging do tamanho final
vai diretamente para Verifying. A identidade inclui ID e SHA-256 no nome
privado, e o conteúdo completo sempre é verificado antes de publicação; não
há restauração automática da lista de trabalhos, estado de cancelamento,
metadados de origem ou credenciais. IDs não podem ser reaproveitados para novos
trabalhos. O backend suporta oito registros por instância.

Cada bloco é escrito no offset esperado e sincronizado antes de ser confirmado.
A verificação SHA-256 é incremental com OpenSSL e exige tamanho exato; a
publicação usa hard link local sem sobrescrita, sincronização e remoção do
staging. Se houver falha após criar o link final, o arquivo verificado é
preservado para auditoria; não há limpeza destrutiva automática. Um reinício
que já encontra o destino não o sobrescreve. Cancelamento remove apenas o
staging vinculado. Falhas deixam arquivos não publicados para revisão manual.
Este mecanismo foi testado para recriação normal do processo, não perda de
energia, armazenamento FATX ou falhas de disco de Xbox.

Testes `tests/guide_resident_local_backend_test.cpp`: transferência em blocos,
retomada após recriação, verificação de SHA divergente, publicação sem
sobrescrita, troca de staging após verificação, symlinks, cancelamento,
recuperação de arquivo completo e recusa de raiz não privada. O backend ainda
precisa de adaptadores de I/O, hash, publicação e rede específicos do Xbox.
Sem alterações no Guide visual ou capturas novas nesta etapa.

## Modelo de apresentação e mailbox do Guide (host)

`core/guide/guide_panel.h` é a nova ponte portátil entre a futura cena
original do Nexus360 e o worker. Não chama APIs do sistema, não instala
hooks e não apresenta uma cena real no Xbox. O adaptador de plataforma
deve fornecer evidências de build exato testado, cena nativa testada,
lifecycle testado, ausência de conflito, Guide nativo visível e consentimento
local. Todas começam falsas; nenhuma é inferida do número do kernel nem
aceita de um cliente remoto.

- Frames por valor, até oito linhas e uma solicitação pendente, sem alocação
  dinâmica, I/O ou espera ativa. IDs, nomes, progresso, estados, duplicidade
  e limites são conferidos antes de publicar; o futuro renderer deverá também
  validar a conversão do texto para a codificação nativa. Frame inválido
  fecha o painel.
- Revisão monotônica identifica cada frame; um índice de uma tela antiga
  não pode escolher outro trabalho. Ações de pausa, retomada e cancelamento
  exigem o mesmo frame e estado permitido. Worker confere novamente o
  estado real e posta à fila existente; a fila revalida no processamento.
- Fechar o Guide, trocar de título, unload, revogar consentimento ou
  detectar conflito exige fechar/inutilizar a cena e limpar solicitações
  ainda não aceitas pelo worker. Ações já aceitas pelo worker continuam
  na fila; fechar a interface não cancela automaticamente os downloads.
- O adaptador deve serializar todos os métodos (sem manter lock durante I/O),
  atualizar evidências em toda interação e chamar close nas transições.
  O modelo não comprova que o runtime chamou essas operações.
- `test_core.cpp` usa evidências e backend fictícios: bloqueios independentes,
  cópia de snapshots, revisão obsoleta, backpressure, revogação, reabertura,
  mudança concorrente de estado e snapshots inválidos. Teste local C++03
  aprovado. CI 52623025013 aprovado. Nenhum novo XEX ou screenshot nativo foi gerado.

Próximo bloqueador: adaptador de eventos e renderer XUI original, vinculado a
uma versão de hardware/SDK validada, e medição de coexistência com outras
extensões sem alterar o Guide original. Nenhuma capacidade nova anunciada
pelo NexusConnect residente.
