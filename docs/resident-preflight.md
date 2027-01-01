# NexusConnect — verificação offline e coleta de evidências

**Nenhuma autorização de instalação ou de carga.** O CI de system DLL
gera um binário para revisão. O utilitário não conecta ao Xbox, não
enumera processos remotamente, não carrega XEX, não modifica launch.ini e
não prova mapas completos, o estado atual da memória ou descarregamento.
O primeiro ensaio físico só poderá ser planejado após auditoria do runtime
e do loader; não tente gerar os mapas durante/after executando o candidato
atual sem essa etapa.

## Inspeção local de um artefato existente

Use o artefato aprovado do workflow experimental (se e quando disponível),
extraído em diretório separado. Confirme no GitHub o run e o SHA do commit,
e o pin do XSDK. Com Python 3.9+ no PC, a partir do repositório:

```powershell
python scripts/resident_preflight.py C:\Nexus360\resident-review --build SHA_COMPLETO_DO_RUN --map mapa-antes.json --output revisao.json
```

Substitua o caminho e SHA pelos valores reais. O script revalida os arquivos listados no manifesto (quatro no
primeiro build e seis na variante com política de runtime), identidade declarada da fonte e SDK, e
estrutura XEX inclusive hashes de cabeçalho e das páginas. O manifesto
não é uma assinatura e a conferência de identidade do run é independente.

## Formato do mapa

O mapa deve vir de um mecanismo de inspeção de XEX previamente validado,
com inventário de módulos carregados e reservas conhecidas. Nenhum
coletor de mapa físico foi homologado. Não converta exemplos do SDK em
mapas de seu próprio console. A estrutura do JSON é:

- schema: nexus-module-map-v1
- kernel: 2.0.17559.0 (único kernel previsto para a investigação inicial)
- captured_utc: instante ISO 8601 no formato UTC, terminado por Z
- scope: all-loaded-modules-and-known-reservations
- modules: lista não vazia de registros com name, base (hexadecimal
  0x seguido de oito dígitos), size_bytes (inteiro positivo)

O utilitário usa intervalos semiabertos, recusa entradas duplicadas,
sobrepostas, incompletas, fora do espaço de 32 bits e kernel divergente.
Uma ausência de sobreposição significa somente que os dados fornecidos
não relatam colisões. Não é certificado de endereço livre. O mapa pode
ficar desatualizado imediatamente.

## Evidência de lifecycle (somente após autorização de ensaio separado)

Se houver posteriormente três mapas reais (antes, durante e depois), passe
também --during mapa-durante.json e --after mapa-depois.json. O relatório
compara o intervalo exato do candidato, o nome NexusConnect.xex e a ordem
dos horários declarados. Aparição e desaparecimento são consistência de
registros, não prova de identidade ou unload.

Opcionalmente, --log resident.log verifica uma captura nova e íntegra do
texto do diagnóstico: BEGIN, 24 heartbeats na ordem, retorno ou erro de
delay, sem misturar execuções. O logger do SDK não inclui horário por
linha, portanto não se infere duração, origem ou troca de título pelo
texto. Correlacionar posteriormente com observação física, SHA e mapas.

Exit code 0: relatório estrutural sem inconsistências detectadas;
1: inconsistência/colisão/falha de log; 2: entrada ou saída rejeitada.
Todos os relatórios incluem installation_authorized=false. Arquivos
existentes não são sobrescritos. Não há transmissão de dados.

## Auditoria de ownership do SDK

Fonte fixada:
https://github.com/xenosworks/xsdk/blob/6fc921789543ca47eb869419dfef9fac35912999/src/plugin.c

O entrypoint cria uma thread de sistema, usa globals para o handle e
inicializa um lock. Ao retornar de plugin_main, o runtime interpreta o
handle como uma entrada do loader, redefine load_count para 1 quando a
base corresponde e chama XexUnloadImageAndExitThread. Isso pode invalidar
a suposição de que outros consumidores possuam referências independentes.
A igualdade da base não prova exclusividade. A função também é executada
após o carregamento; não protege contra colisão anterior à entrada.

A aprovação de um loader controlado deve exigir:

- exclusividade de carga e ausência de outro NexusConnect ativo;
- verificação imediatamente anterior à carga de layout/endereço/kernel;
- contrato comprovado de referência adquirida, retenção durante execução,
  teardown e liberação sem redefinir referências de terceiros;
- saída após falha de criação, falha de logging e erro de delay;
- coleta independente de mapa e estado após retorno;
- recuperação sem persistência automática e sem alteração da NAND.

Não existe ainda implementação verificada desses contratos na plataforma.
Não habilitar rede, hooks, autoload ou downloads enquanto estiverem abertos.

## Observação complementar de páginas

[NexusMapProbe](../xbox360/xsdk-map-probe/README.md) é um novo título
foreground de diagnóstico separado, não um loader. O relatório de
MmIsAddressValid não substitui o inventário de módulos/reservas usado
pelo preflight. Somente observa 32 endereços da faixa proposta no
contexto do título; nunca interpreta uma resposta negativa como endereço
livre. A compilação e revisão precisam ser aprovadas antes de qualquer
coleta física. Se houver páginas mapeadas, investigar a origem e não
carregar o candidato nessa faixa.


## Revisão do runtime após o primeiro build aprovado

A inspeção do artefato 18238124090 confirmou a escrita no campo de
referências do loader dentro do worker. Esse primeiro XEX real é só
evidência de compilação, não deve ser instalado. A nova transformação
[patch_resident_runtime.py](../scripts/patch_resident_runtime.py) exige
SHA-256 dba4b152b2e76af04c529ec2c6e05f0103ce0c9ed3547c3815e07b7d1eeda295
do fonte exato antes de alterá-lo. Remove a interpretação do handle
como entrada privada de loader e a auto-liberação. A thread recebe seu
próprio contexto, gate atômico impede duplicar worker e, ao retornar,
chama ExTerminateThread. O módulo pode permanecer carregado e isso é
deliberado, não uma falha de contagem. Um futuro loader controlado deve
comprovar sua própria referência, a conclusão da thread e a liberação.
Não usar o candidato para ensaio antes da auditoria do loader.

O novo workflow guarda diff, política e hashes e verifica o símbolo run
no assembly ligado. O preflight diferencia explicitamente o build
legado e a variante worker-exit-no-self-unload-v1. A validação estrutural
não certifica que ExTerminateThread tenha o comportamento esperado no
console.

## Listagem de módulos da comunidade — importação offline

O projeto [ModuleLoader](https://github.com/ClementDreptin/ModuleLoader/blob/5d30106be7a2049cd5d4584d4a208b6366ef5667/src/Modules.c)
fornece uma listagem verbose (opção de listagem -S). A ferramenta original
depende de um ambiente XDK/Neighborhood autorizado e, para outros
comandos, pode depender de XDRPC. O Nexus360 não instala, executa, conecta
ou envia comandos a essa ferramenta. Não utilizar suas rotinas de
load/unload para o NexusConnect; seu código de unload redefine load_count.

Se já houver uma captura textual da listagem verbose, o script
[review_module_inventory.py](../scripts/review_module_inventory.py)
reconhece os campos do formato fixado, inclusive redirecionamento UTF-16
com BOM do Windows PowerShell, e cruza os intervalos com um pacote XEX
verificado. Exemplo exclusivamente offline:

```powershell
python scripts/review_module_inventory.py C:\Nexus360\resident-review --build SHA_COMPLETO_DO_RUN --listing inventario.txt --output inventario-revisado.json
```

Recusa resultados truncados, erros misturados à saída, duplicatas,
endereços fora de 32 bits e intervalos inválidos/ambíguos. O resultado
contém hash da captura e do XEX e os nomes das colisões. Sem colisão
relatada não significa base livre. O inventário não inclui reservas
nem certifica a origem física; não pode ser convertido automaticamente
em mapa completo e nunca autoriza carregamento. Testes locais usam
capturas artificiais, não um Xbox.

## Diagnóstico de permanência em troca de título

O candidato v1 acrescenta o marcador `NexusConnect title observation v1`
após BEGIN e uma amostra por heartbeat, com número correspondente e
estado `baseline`, `same`, `changed` ou `unavailable`. O slot exportado
`XexExecutableModuleHandle` é lido uma vez por heartbeat; nunca acessamos
a estrutura do handle. Zero interrompe a continuidade e a próxima amostra
válida vira baseline. O parser aceita logs legados sem marcador nem
amostras; em v1 rejeita amostra duplicada, fora de ordem, estado impossível
ou ausência antes do próximo evento. Um log truncado permanece incompleto.

O relatório inclui contadores de amostras, mudanças e indisponibilidade.
Não registra nomes, IDs nem endereços de títulos. Mesmo uma mudança
observada não comprova a identidade do título, a duração residente ou a
execução física. Handles podem ser reciclados ou mudar entre amostras;
uma futura coleta deve cruzar eventos e mapas independentes. Ausência de
mudanças não é prova de continuidade. Nenhuma autorização de carga é
alterada por esse diagnóstico.

## Identidade declarada do build no binário e no log

A compilação CI passa o SHA completo de Git para o CMake. O candidato imprime
`NexusConnect build SHA` após BEGIN, antes do marcador de observação v1.
O inspetor exige marcador único terminado em NUL no conteúdo expandido,
já conferido pelos hashes das páginas; o CI exige igualdade com GITHUB_SHA.
O pacote compara o marcador com BUILD-COMMIT.txt e a revisão solicitada.
Se o artefato contém marcador, o preflight recusa log de outro SHA, ausente,
duplicado ou malformado. Artefatos legados sem marcador ainda são analisados
com seu relatório original, sem aceitar logs marcados de outros builds.

O vínculo é somente uma declaração de versão, não uma assinatura,
atestação de origem, identificador exclusivo de uma execução ou prova de
coleta física. A identidade do run de CI e a origem do log continuam
precisando de confirmação independente. A regra de instalação não muda.

## Observação de memória v1 (experimental)

Após o marcador de título, o candidato emite `NexusConnect memory observation v1`.
Cada heartbeat, após a amostra de título, deve conter exatamente uma amostra
de memória com o mesmo tick:

- `NexusConnect memory sample tick=1 state=unavailable` se a consulta falhar ou os dados forem inválidos.
- `NexusConnect memory sample tick=1 state=watch total=131072 system=2048 title=100` (exemplo sintético).

As unidades são páginas de 4096 bytes conforme o SDK fixado, não bytes.
O sistema classifica menos de 2048 páginas disponíveis como low, de 2048
a 4095 como watch, e a partir de 4096 como observed. Esses cortes experimentais
são apenas indicadores, nunca autorização de operação. O total precisa ser
positivo e não superior a 1048576, e os valores disponíveis não podem
ultrapassar o total. A semântica das seções precisa ser validada no hardware.

O parser verifica cadência e consistência, contabiliza amostras indisponíveis,
low/watch e menor valor disponível do sistema. Logs antigos sem o marcador
continuam aceitos como observação legada, sem evidência de memória. Logs
truncados não contam como completos. Nenhum dado de memória de jogos,
endereços ou IDs é coletado. Não há prova de segurança para downloads em
segundo plano, nem aprovação de carga física.

## Observação de rede v1 (experimental)

O marcador `NexusConnect network observation v1` segue o de memória.
Cada heartbeat inclui uma amostra imediatamente após a de memória. Exemplo
sintético: `NexusConnect network sample tick=1 state=exports-observed exports=12`.

| Estado | Contagem |
|---|---|
| module-unavailable | 0 |
| exports-incomplete | 0–11 |
| exports-observed | 12 |

O código consulta XAM pelo loader e tenta resolver 12 ordinais do inventário
do XSDK fixado. Não chama exportações, não retém ou imprime seus endereços,
não inicializa a rede, não abre sockets e não manipula o contexto do título.
Não prova que o XAM permaneça carregado entre consultas, que o ABI seja
válido, que a rede esteja disponível, ou que o uso por uma thread de
sistema seja suportado. A validade do handle e o comportamento do loader
continuam dependendo de revisão e ensaio físico.

O inspetor detecta o marcador na imagem expandida e protegida pela cadeia
de hashes; o CLI de preflight exige correspondência exata entre presença
no binário e no log. Logs antigos de binários sem o marcador continuam
aceitos, sem evidência de rede. O CI exige o marcador e recusa símbolos
NetDll no disassembly deste candidato. Esses controles não aprovam carga,
não autenticam o log e não habilitam transferências.
