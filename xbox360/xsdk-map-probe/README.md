# NexusMapProbe — diagnóstico independente de endereço

**Somente build e revisão inicialmente.** Não é NexusConnect.xex, não é
plugin residente e não deve ser inserido no launch.ini. O binário precisa
passar no CI e ser revisado antes de qualquer teste físico. A sonda não
retira o bloqueio de instalação do módulo residente.

O alvo é um título foreground XEX2 (flag 1) para o XSDK aberto fixado em
6fc921789543ca47eb869419dfef9fac35912999. No kernel 2.0.17559.0 consulta
MmIsAddressValid para 32 páginas espaçadas de 4 KiB, cobrindo somente a
faixa experimental de 128 KiB do candidato NexusConnect
(0x91440000–0x9145FFFF). Não lê o conteúdo dos endereços, não grava neles,
não altera proteção nem carrega módulo. Nenhum socket ou comunicação
remota é implementado pela sonda. A API está declarada em
https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/include/xsdk/kernel.h.

A sonda salva um relatório textual pequeno em game:\NexusMapProbe-report.txt
usando criação exclusiva FILE_CREATE; se existir, recusa a gravação.
Sem fallback para outra unidade. Só escreve esse arquivo próprio; o
runtime do título continua sujeito ao comportamento do SDK. Retorna
imediatamente após a coleta. Não modifica launch.ini, NAND, dashboard,
perfis ou jogos. Kernel divergente é rejeitado antes das consultas.

O parser Python 3 no PC, read_map_probe.py, aceita as 32 linhas esperadas
em ordem exata, cabeçalho, resumo e contagem coerente. Exemplo após uma
coleta autorizada:

```powershell
python read_map_probe.py NexusMapProbe-report.txt --output page-review.json
```

Exit code 0: nenhuma página reportada como mapeada; 1: ao menos uma
página reportada como mapeada; 2: relatório/saída inválidos. O JSON
registra SHA-256 do texto, páginas positivas e installation_authorized=false.
Não sobrescreve relatório existente. Não envia dados.

Uma página não mapeada no contexto do título pode ser reservada,
mapeada em outro contexto ou mudar imediatamente. O resultado não
identifica módulos, não representa mapa completo e não prova
exclusividade, origem física ou disponibilidade da base. Não usar o
resultado como autorização para carregar NexusConnect. O kernel gate
também não certifica que os imports funcionem no console.

CI dedicado usa o mesmo pin e cache do compilador residente; aguarda a
conclusão do run inicial para não lançar dois builds frios em paralelo.
O alvo não modifica o XEX residente nem o Alpha 1 anterior. A coleta
real, a auditoria do loader e a validação de unload seguem pendentes.
