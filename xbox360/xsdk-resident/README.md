# NexusConnect — primeiro candidato de system DLL (build apenas)

**NÃO INSTALAR.** Não é uma release, não adicionar ao DashLaunch/launch.ini,
não carregar em um console. O pipeline gera um candidato ao formato XEX de
módulo residente, não comprova execução, estabilidade ou duração residente.

## SDK e escopo

- XSDK aberto fixado em 6fc921789543ca47eb869419dfef9fac35912999, separado
  do pin do título Alpha 1. O novo helper xsdk_add_plugin usa um runtime
  próprio, sem libc de título; compila sem ponto flutuante/VMX.
- NexusConnect.xex é gerado por esse helper, que usa elf2xex --dll, não
  por renomeação de um título. A CI exige flags 0xA, páginas 4 KB,
  base/entry do XEX e PE32 PowerPC BE, cadeia de hashes das páginas,
  integridade do cabeçalho, comprimentos e ausência de metadados de título.
- Base experimental 0x91440000, limite de imagem 128 KiB. O SDK documenta
  uma região no kernel 17559; nenhum mapa de módulos do console do usuário
  foi recebido. Conflitos com outros plugins são possíveis. A checagem
  de kernel dentro do módulo ocorre **depois** do load e não previne
  colisões; o endereço precisa ser verificado antes de qualquer carga.
- Log do começo, 24 heartbeats separados por 5 s e retorno do worker,
  sem solicitação de descarregamento. Falha do delay retorna
  antecipadamente. O diagnóstico v1 lê uma vez por heartbeat o slot
  volátil de handle do título documentado em kernel.h e compara valores
  opacos, sem acessar a estrutura apontada. Registra apenas baseline,
  same, changed ou unavailable, nunca o valor do handle ou nome do jogo.
  Uma ausência invalida a comparação seguinte; mesma amostra não
  garante continuidade e mudanças entre amostras podem passar despercebidas.
  Sem sockets, TLS, hook, persistência, comandos, alteração de NAND,
  boot, Guide ou download. O path de log proposto é
  \\Device\\Harddisk0\\Partition1\\Nexus360-Test\\resident.log;
  a pasta precisaria existir em um futuro ensaio controlado.
- O primeiro build do SDK usava uma thread de sistema e, ao retornar,
  forçava load_count=1. A variante nova aplica uma transformação fixada
  ao hash exato do fonte do SDK: termina apenas a thread via
  ExTerminateThread, não invoca auto-unload nem altera load_count, e
  impede a criação repetida de worker no mesmo módulo. O loader deverá
  adquirir e liberar sua própria referência após comprovar o encerramento.
  O módulo pode continuar carregado após a janela de diagnóstico; não
  descarregar externamente ou usar boot automático. A primeira variante corrigida passou no cross-build 52751559120;
  a observação de título requer novo cross-build e validação física; nunca usar o primeiro build
  para carga.
- XNet no SDK está documentado com XNCALLER_TITLE; não delegar chamadas
  de rede de título a uma thread de sistema sem comprovação de contrato e
  ownership. O teste LAN foreground e o pacote Alpha 1 permanecem separados.

## Critérios antes de qualquer teste físico

1. CI cross-build concluído, XEX real e inspeção ELF/assembly aprovados;
   SHA-256, fonte e SDK reproduzíveis.
2. Revisão da implementação de entrada/saída e do comportamento do
   runtime (incluindo load_count), sem assumirmos que retornar prova unload.
3. Loader de laboratório separado, leitura de mapa de módulos e política
   de endereço, iniciar apenas após confirmação local e nunca em boot.
4. Primeiro console isolado: kernel 2.0.17559.0, procedimento de recuperação
   e captura de logs. Verificar primeiro carga e saída sem troca de título,
   depois troca de dashboard e jogo durante a janela de heartbeat.
5. Registrar hash, kernel, modelo, dashboards, conflitos, logs e
   desaparecimento do módulo. Só então discutir startup e rede residente.

A aprovação de CI não satisfaz os itens 2–5. Não publicar como definitivo.
Não houve teste físico. O XDK autorizado continua sendo alternativa.

## Referências ao código fixado

- https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/cmake/xsdk.cmake
- https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/include/xsdk/plugin.h
- https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/src/plugin.c
- https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/tools/elf2xex.py
- https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/docs/GUIDE.md
- https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/docs/scope/69-usb-ethernet.md

## Identificação de build

O CMake exige `NEXUS_BUILD_COMMIT` de 40 dígitos hexadecimais minúsculos.
O CI usa GITHUB_SHA e valida o marcador na imagem expandida antes de
publicar o artefato. O diagnóstico registra esse SHA depois de BEGIN;
o preflight compara com o pacote, evitando misturas entre revisões.
Não é autenticação do log, nem prova de execução física. O build
continua experimental e NÃO DEVE SER INSTALADO.

## Observação de memória (v1)

Usa `MmQueryStatistics` conforme [kernel.h do SDK fixado](https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/include/xsdk/kernel.h).
O buffer é inicializado e o tamanho informado antes da chamada; erro de
retorno, tamanho inesperado ou valores incoerentes geram `unavailable`.
Não aloca memória física, nem inicia rede ou transferências; a classificação
é observacional. Testes C de limites e parser no host; cross-build pendente.
Consulte [preflight](../../docs/resident-preflight.md). NÃO INSTALAR.

## Sondagem LAN v1

Usa apenas `XexGetModuleHandle` e `XexGetProcedureAddress`.
Os 12 ordinais de UDP e lifecycle vêm de
[imports/imports.txt do pin XSDK](https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/imports/imports.txt).
Os sockets de [src/socket.c](https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/src/socket.c)
são de contexto de título e não foram incorporados. Cada amostra registra
apenas disponibilidade do módulo e número de exportações resolvidas.
Não presume que o handle seja válido além da consulta, nem utiliza
os endereços obtidos. A compatibilidade do loader durante transições
continua não validada. Sem chamadas NetDll, rede ou comandos ativos.
NÃO INSTALAR. Ver [preflight](../../docs/resident-preflight.md).
