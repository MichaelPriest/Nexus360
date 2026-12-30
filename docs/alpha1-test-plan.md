# Nexus360 Alpha 1 — protocolo de teste físico

## Escopo e artefatos

Primeiro marco: validar o worker LAN no console **como título foreground**.
NexusAlphaProbe.xex é distinto do plugin residente pretendido NexusConnect.xex.
O XSDK na revisão fixada produz XEX de título (ELF ET_EXEC, base de imagem de
título e flag MODULE_TITLE); o helper xsdk_add_xex não gera DLL residente.
Fontes consultadas:
- https://github.com/xenosworks/xsdk/blob/74dfcca8d21c5fe83b59079ef0e032e62994c1a2/cmake/xsdk.cmake
- https://github.com/xenosworks/xsdk/blob/74dfcca8d21c5fe83b59079ef0e032e62994c1a2/tools/elf2xex.py
- https://github.com/xenosworks/xsdk/blob/74dfcca8d21c5fe83b59079ef0e032e62994c1a2/docs/PARITY.md

Use o artefato Nexus360-Alpha1-Foreground-Diagnostic do workflow
Nexus360 Alpha lifecycle XEX, **somente quando aprovado**. Contém XEX,
hash, commits e licenças. Os APK/EXE da revisão aprovada anterior são
clientes de laboratório, não comprovam o plugin. NexusLab.xex é outro
título foreground que testa TLS com provisionamento próprio.

## Fase A — diagnóstico isolado (sem alteração de launch.ini)

1. Em PC, conferir SHA-256 do XEX, commit e nomes do pacote; rejeitar
   arquivos de outras fontes ou builds falhos. Console RGH/JTAG e LAN
   privada de teste, sem exposição de portas à Internet.
2. Copiar apenas o título e documentação para uma pasta de teste separada.
   Executar manualmente a partir do explorador da dashboard. **Nunca
   adicionar NexusAlphaProbe.xex a launch.ini ou a um slot de plugin.**
3. No PC ou app, buscar a sonda durante cada janela de 30 segundos.
   Resposta deve ser native-probe, port=0, pairing=false. Não tentar parear.
4. Confirmar log com bind, stop e join em ambos os ciclos. Entre execuções
   verificar que a sonda deixa de responder. Repetir com perda/reconexão
   de rede e novo IP privado; confirmar perda/rebind no log.
5. Confirmar retorno à dashboard e abertura do Guide convencional após
   saída. Se a sonda não encerrar, sair pelo Xbox Home; não fazer boot
   automático com esse título. Interromper em congelamento ou instabilidade.
6. Registrar modelo do console, versão do kernel/dash, meio de rede,
   fonte/commit/hash, ciclo, logs e resultado sem credenciais.

Nenhum teste físico foi executado. Não anunciar que o teste de foreground
comprova presença do serviço durante jogos.

## Fase B — bloqueador residente (não liberada)

- Projeto de DLL/XEX XDK autorizado ou toolchain aberta que documente e teste
  módulos residentes de verdade; não renomear título para NexusConnect.xex.
- Loader controlado: chamar NexusConnectStart e consultar NexusConnectQuery;
  verificar NexusConnectStop antes de descarregar. Nunca iniciar worker em
  DllMain. CI XDK real ou build autorizado com verificação do formato e tipo.
- Confirmar retenção de módulo e de handles em troca de título, lifecycle
  do DashLaunch, rollback, ausência de conflitos e recuperação.
- Somente depois: TLS autenticado, entropia/consentimento local e escopos,
  adaptadores de status e funcionalidade, e distribuição do pacote residente.

A fase A não requer instalação de plugin e não modifica NAND, dashboard
ou configurações de boot. A fase B continua bloqueada até evidência real.


## Pacote unificado
A revisão 747fa4c foi aprovada nos três workflows. Os IDs de run e artefato
estão fixados em release/alpha1-sources.json. O workflow Alpha 1 package
revalida conclusão, evento, commit e vínculo dos artefatos via API GitHub.
O script confere flag XEX foreground, hash, commits XEX/Windows, formato PE32+
x64 e estrutura/CRC do APK. Manifesto SHA-256 e proveniência são incluídos.
Essas verificações não substituem assinatura, execução ou homologação.
O XEX e clientes foram reunidos e verificados localmente; CI do pacote pendente.
