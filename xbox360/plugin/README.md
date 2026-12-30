# NexusConnect.xex — laboratório nativo

## Implementação de 0.1.1
- core.h: política de comandos, adaptador desabilitado por padrão.
- session.h: janela de pareamento local, código 128 bits, token 256 bits, 4 sessões, duração e revogação; exige Entropy criptográfica fornecida pelo platform adapter. Testes usam RNG fictício somente em test_service.cpp. Serializar acesso ao estado antes de integrar TLS.
- service.h: roteamento exato, escopos, rejeição de comandos não suportados. Não há HTTP/TLS XDK ainda. O laboratório Linux em core/native_host usa OpenSSL e o mesmo núcleo, sem dependência da dashboard.
- probe_socket.h: UDP de diagnóstico, porta 47361, retorna pairing=false, port=0, sem controle. O mesmo código de socket/protocolo foi testado no Linux.
- xdk_entry.cpp: candidato a módulo XDK, Winsock/XNet e worker Start/Query/Stop explícitos. NÃO foi compilado contra o SDK; DllMain não inicia thread nem faz rede. DashLaunch não vai chamar os exports automaticamente. Nunca carregar o diagnóstico como plugin residente. O loader de laboratório deve chamar Start e Stop serialmente e só descarregar depois de Stop retornar TRUE.

## Próxima etapa nativa
Configurar uma estação Windows com instalação licenciada do XDK e projeto de DLL/XEX correspondente à versão do Visual Studio/XDK disponível. Incluir xdk_entry.cpp, headers e definir NEXUS_XDK. Confirmar nomes/assinaturas/imports do SDK, bibliotecas XNet/Winsock e exports. Não distribuir SDK, chaves, firmware ou bibliotecas proprietárias. Usar scripts/build-xex.ps1 somente com projeto autorizado. O script não gera um XEX falso e não habilita instalação automática.

Testes a executar: compilação e inspeção XEX, carregamento por loader diagnóstico, Start/Stop, duração do shutdown, UDP local e troca de título; medir estabilidade e recursos. Com esses resultados, implementar TLS revisado, geração criptográfica de sessão, armazenamento protegido, consentimento local e um lifecycle compatível com DashLaunch. Não usar flags de bypass de segurança de rede.

Não há suporte certificado para qualquer dashboard. O artefato host não é um XEX.


## Fila residente — modelo C++03 (host)

Coordenador de downloads autorizados, snapshots de fila para o Guide,
comandos assíncronos e ponte tipada autenticada com escopo específico estão
em [core/guide](../../core/guide) e `resident_download_api.h`. A política
reduz orçamento durante jogo opt-in e adia verificação/publicação para o
dashboard. Testes de host não comprovam execução no console.
O diagnóstico XDK continua inalterado: não anuncia essa capacidade e não
faz transferências. Veja [contrato e critérios de validação](../../docs/xbox-guide-validation.md).

### Laboratório de armazenamento local

O backend em `core/native_host/resident_local_backend.h` (POSIX/OpenSSL)
foi testado com dados reais no PC, incluindo recuperação do offset após
recriar o serviço. Não é código XDK instalável. O protocolo remoto do
NexusConnect continua sem anunciar essa fila; migração para I/O e rede Xbox,
persistência integral da fila e validação física são próximas etapas.

### Ponte de apresentação do Guide

O modelo C++03 `core/guide/guide_panel.h` adiciona frames revisados por
valor, validação de evidências locais, mailbox de uma ação e verificação
worker-side do estado da fila. Fecha por padrão sem confirmação de build,
cena, lifecycle, ausência de conflito, Guide visível e consentimento.
Testado no host em `test_core.cpp`; não é um hook, cena XUI ou XEX executável.
O adaptador real deverá serializar eventos sem bloquear em I/O e invalidar
o painel em transições e unload. Veja [contrato](../../docs/xbox-guide-validation.md).


### Alpha 1 — inicialização e diagnóstico

`probe_runtime.h` concentra o estado do worker, intervalos de rebind,
validação de IPv4 privado, perda de endereço, limpeza e estatísticas. Um
worker único possui o socket. A fonte XDK integra o mesmo contrato e
NexusConnectQuery retorna 0 parado, 1 iniciando, 2 aguardando LAN,
3 escutando, 4 falha ou 5 parada ainda não confirmada. Start confirma apenas
criação do worker; Stop confirma join antes de liberar o módulo. Nenhuma
criação de worker em DllMain. O loader precisa serializar Start/Stop; fonte
XDK e assinatura de APIs ainda não validadas no SDK autorizado.
O XSDK aberto somente produz títulos neste pin; o workflow Alpha gera
`NexusAlphaProbe.xex`, não uma DLL residente. Testes host de lifecycle
e UDP aprovados. [Plano de teste](../../docs/alpha1-test-plan.md).

### Atualização: XSDK aberto com alvo para system DLL

O bloqueador descrito acima refere-se ao pin antigo. O XSDK na revisão
6fc921789543ca47eb869419dfef9fac35912999 oferece um alvo system DLL
dedicado; o novo laboratório separado está em
[../xsdk-resident](../xsdk-resident/README.md). O código XDK anterior
permanece alternativa independente. Rede de título não foi migrada
para o novo módulo, e a execução física não está comprovada.
