# Revisão contínua da comunidade Xbox 360

Última revisão: 30/12/2026. Cada ciclo de desenvolvimento deve pesquisar
novas iniciativas, revisar mudanças nos projetos monitorados e registrar
o motivo de adoção ou rejeição. O [registro](../release/community-watch.json)
fixa os heads observados, não versões aprovadas de dependências.

O [CI Community Watch](../.github/workflows/community-watch.yml) consulta
somente metadados públicos dos commits em cada push das branches main e
feat/nexus-core (ou manualmente). HEAD novo é review-required; falha de
consulta é lookup-failed, nunca "sem mudanças". O relatório não aprova
licença, segurança, hardware nem muda pins, instala ou executa código
externo. A pesquisa humana continua necessária para novos repositórios
fora desta lista. Sem agendamento independente ou serviços pagos.

## Decisões desta revisão

| Projeto | Revisão observada | Uso decidido |
| --- | --- | --- |
| [XSDK](https://github.com/xenosworks/xsdk/tree/6fc921789543ca47eb869419dfef9fac35912999) | 6fc92178, igual ao pin atual | Manter. API de plugins ainda não comprovada fisicamente para NexusConnect. |
| [ModuleLoader](https://github.com/ClementDreptin/ModuleLoader/tree/5d30106be7a2049cd5d4584d4a208b6366ef5667) | 5d30106b | Aproveitar somente o formato de inventário verbose. Apache-2.0; requer XDK/Neighborhood autorizados para uso do utilitário original. A descarga original redefine load_count, incompatível com nossa política. |
| [curl-xenon](https://github.com/xenosworks/curl-xenon/tree/a6b70bd06820e1c625f47fe0e592e08c5daaa6b4) | a6b70bd0 | Candidato HTTP/HTTPS para títulos e transferências; não comprova sockets residentes. |
| [mbedtls-xenon](https://github.com/xenosworks/mbedtls-xenon/tree/591b04adbec4bc5582649601f4407506a610162b) | 591b04ad | Avaliar integração criptográfica residente após ownership e rede. O laboratório TLS permanece separado. |
| [PPLoader](https://github.com/proferabg/pploader/tree/3568d92d3327b397ec64997568de4cb9ae80b631) | 3568d92d | Referência de outro modelo de carregamento; não incorporar instalador, hooks ou alterações de boot; escopo RGH/JTAG permanece. |
| [Omni360](https://github.com/JustGillin/omni360/tree/602c9802da583726269abecbe3c2c6477b2df778) | 602c9802, 0.47.1-beta | Referência de arquitetura e UX, AGPL-3.0. Não copiar código sem revisão da licença; não importar credenciais, links de distribuição não autorizada ou conteúdo protegido. |
| [GODSend-360](https://github.com/ghostyshell/GODSend-360/tree/5390c553a98ed7d7e76be0997768a32bdc0483ec) | 5390c553, referência 2.14.5 | Avaliar interop com biblioteca local e conversão de arquivos autorizados; não integrar fontes de downloads não autorizados. |

| [x360 Controller](https://github.com/xecli/x360controller/tree/1a38dd4751fda2861ccb06d4f1e1b5599af4aec0) | 1a38dd47, novo na lista | Referência de controle remoto via WebSocket LAN. O [protocolo](https://github.com/xecli/x360controller/blob/1a38dd4751fda2861ccb06d4f1e1b5599af4aec0/docs/protocol.md) não documenta autenticação; a [release](https://github.com/xecli/x360controller/blob/1a38dd4751fda2861ccb06d4f1e1b5599af4aec0/docs/RELEASE.md) informa que o plugin Xbox não tem fonte disponível. Não incorporar binário, protocolo sem autenticação ou código sem revisão. |
| [Dusklight Xbox 360](https://github.com/xenosworks/dusklight-xenon/tree/5c3953c97a1dcb73f552e689b2f3e84d2b5ffac3) | 5c3953c9, branch xenon | Port beta baseado em Aurora/vulkan4xenon. Projeto exige cópia original do usuário, relata limites de desempenho e congelamento com desbloqueio de FPS. Incluído como metadado requires_assets, sem pacote ou instalação. |

Os sete repositórios anteriores mantiveram os heads registrados; o CI
52805956040 concluiu com sucesso. O novo oitavo projeto foi encontrado
por pesquisa externa, não por mudança de head de um projeto já monitorado.


O CI 52807454117 observou os oito heads anteriores inalterados. A pesquisa
adicionou Dusklight à lista e também localizou
[X360PluginManager](https://github.com/ClementDreptin/X360PluginManager/tree/61922952f5c5c5692710d309fb44a9f80c5d9c12),
arquivado pelo proprietário em setembro de 2026. Não adotar como loader:
não há evidência de contrato de referência compatível com o nosso runtime;
o projeto original recomenda outras ferramentas. Nenhum binário ou código
externo foi incorporado.

## Regra de adoção

Pin reproduzível, licença e atribuição, comportamento verificado no
ambiente pretendido (título não equivale a residente), regressão e
verificação de integridade. Para módulos, preservar ownership de
referências e nunca iniciar automaticamente sem teste físico. Para
catálogo, aceitar somente homebrew, ports autorizados e dados/arquivos
cuja distribuição é permitida; nenhuma integração ativa nesta revisão.

## Revisão complementar — 30/12/2026

[Revive360 devkit](https://github.com/revive360/devkit/tree/6e2cda595a3bb465fcd4a833ce3093ed178aab68)
é a décima fonte monitorada. O projeto declara código próprio MIT,
template SDL/Vulkan e teste de um XEX específico em um console. Não
publica release binária nem valida o nosso residente; avaliar ferramentas
de desenvolvimento sem incorporar código nesta etapa.

A release [Dusklight xenon-0.1.2.0](https://github.com/xenosworks/dusklight-xenon/releases/tag/xenon-0.1.2.0)
publica o ZIP separado dos arquivos originais exigidos pelo port.
O manifesto direto referencia exclusivamente essa distribuição do autor,
com o tamanho e digest publicados no GitHub; o Nexus360 não hospeda
nem incorpora o ZIP, não executa e não reivindica direitos sobre a obra.
Metadados de release não são auditoria do conteúdo nem homologação.

## Catálogos visíveis nos clientes

Omni360 master 602c9802 e GODSend main 5390c553 não mudaram na conferência
de 30/12/2026. O primeiro publicou 46 entradas no featured.json atual;
aproveitamento somente de metadados factuais com atribuição.
O [serviço de biblioteca do GODSend](https://github.com/ghostyshell/GODSend-360/blob/5390c553a98ed7d7e76be0997768a32bdc0483ec/src/electron-app/services/auroraLibraryService.ts)
consulta TitleId e TitleName de ContentItems no content.db. A integração
independente lê somente esses campos de uma cópia exportada, sem adotar
o servidor, importadores de fontes comerciais ou rotinas FTP. Nenhuma
dependência externa ou pacote fechado foi incorporado.

## XboxUnity / Aurora Asset Editor — 30/12/2026

Décima primeira fonte monitorada:
[XboxUnity/AuroraAssetEditor](https://github.com/XboxUnity/AuroraAssetEditor/tree/3e7dc1e0de5878b5b755980cdf7d367759024ac9),
branch rust-cross-platform. A organização Phoenix mantém Aurora e LiNK.
O editor trabalha com assets do Aurora, incluindo capas. Avaliar
interoperabilidade com arquivos locais e a API oficial do XboxUnity;
não incorporar credenciais, código, imagens ou atualizações protegidas
sem permissões confirmadas. [Escopo e critérios](xboxunity.md).

A décima segunda fonte monitorada é
[XboxUnity/AuroraScripts](https://github.com/XboxUnity/AuroraScripts/tree/ce50c7e9eb3bc065cd94dfeaa7d07033657894c8),
incluindo TUDownloader como referência de contrato de metadados.
O Nexus360 não adota suas rotinas de download, MD5, HTTP ou alterações
em bancos de dados. Implementação independente e offline, ver
[xboxunity.md](xboxunity.md).

Pesquisa complementar localizou
[Aurora Batch TU Downloader](https://github.com/lihaifeng-dev/Aurora-Batch-TU-Downloader),
um projeto que automatiza busca e instalação dentro do Aurora.
Não adotar sua instalação em lote: Nexus360 precisa manter independência
da dashboard e verificar identidade e integridade antes de qualquer
transferência. A revisão atual limita-se a metadados offline; nenhuma
dependência, pacote ou rotina desse repositório foi incorporada.

## Revisão do CI 52829484513

Onze fontes inalteradas, Omni360 avançou de 602c9802 para
[7194186](https://github.com/JustGillin/omni360/commit/7194186ff1f37937e9acbc72a1e729a4160da58a).
A mudança trata a atualização da dashboard quando trabalhos estão
pausados versus em execução e ajusta traduções. Não há alteração do
catálogo entre esses commits. Referência de comportamento revisada,
registro atualizado; nenhuma dependência/código externo incorporado.
A fila de laboratório do Nexus usa uma barreira transacional própria,
persistida, que impede novas reivindicações até liberação explícita.

Pesquisa de fontes adicionais: GODStix anuncia versão de script e XEX,
catálogo, biblioteca de favoritos e funcionalidades de controle.
Não foi localizada API pública documentada nem confirmada autorização
de distribuição de conteúdo comercial; manter somente como candidato
de interoperabilidade de metadados. GODSend possui documentação de
API no repositório do autor, mas o Nexus360 usa somente a cópia local
autorizada do inventário Aurora e não ativa os endpoints de download.

CI 52835625301: onze fontes inalteradas e Omni360 avançou de 7194186
para c79406e4cd2969eaf277e76d3cfb01caadccca9d (quatro commits).
A comparação indica alterações em interface de biblioteca, marcações,
cache e documentação; revisão técnica completa permanece pendente,
sem adoção de código ou mudança automática do catálogo.

CI [52836845355](https://github.com/MichaelPriest/Nexus360/actions/runs/52836845355):
artefato conferido por SHA-256. Onze das doze fontes continuam inalteradas;
Omni360 permanece em c79406e4cd2969eaf277e76d3cfb01caadccca9d, ainda
aguardando revisão completa. Nenhuma atualização automática de dependências.
Para diagnóstico residente, revisada a declaração de `MmQueryStatistics`
no mesmo pin XSDK 6fc92178; uso experimental sem validação física.

CI [52885828911](https://github.com/MichaelPriest/Nexus360/actions/runs/52885828911):
artefato validado por SHA-256. Onze fontes continuam inalteradas.
Omni360 avançou mais cinco commits de c79406e4 para
[4177f23](https://github.com/JustGillin/omni360/commit/4177f23ac67b2f0a2a6c23e3ad8068b304ea3535).
A comparação de arquivos aponta mudanças em catálogo, descompactação,
instalação, traduções e documentação. Somente revisão de escopo;
nenhum código, catálogo novo ou dependência foi incorporado. Revisão
de autorização, segurança e compatibilidade permanece pendente.

CI [52886059154](https://github.com/MichaelPriest/Nexus360/actions/runs/52886059154):
relatório conferido por SHA-256; mesmas 11 fontes inalteradas e Omni360
em 4177f23; não há adoção automática. Revisados também `src/socket.c`,
`include/xsdk/kernel.h` e `imports/imports.txt` do XSDK 6fc92178:
o transporte disponibilizado utiliza XNCALLER_TITLE. A sondagem de
rede do Nexus360 é código independente, apenas resolução via loader.

CI [53176504009](https://github.com/MichaelPriest/Nexus360/actions/runs/53176504009)
(01/01/2027): artefato conferido por SHA-256. Dez fontes sem alteração.
Omni360 avançou 34 commits desde 4177f23 para
[9f7204d](https://github.com/JustGillin/omni360/commit/9f7204dbbf9c68383fcfa164283b4219a4d35f60):
GuidePlugin, capas, fila, FTP, instalação e outras alterações. O README
descreve recursos do Guide com DashLaunch e assistência de PC; não são
evidência de compatibilidade do Nexus360. O GuidePlugin usa XDK/xkelib,
portanto não é substituto direto para o runtime XSDK. Avaliar isolamento
de contexto e compatibilidade antes de qualquer adoção, sem importar hooks,
recursos proprietários, música ou conteúdo de jogos.

XboxUnity/AuroraScripts avançou 15 commits para
[97409da](https://github.com/XboxUnity/AuroraScripts/commit/97409da8f6991b1c9fd69452c102529890ec0a59):
publicador de repositório, HomebrewStore, LanguagePackDownloader e
SkinDownloader. O README indica geração automática de metadados em site
público. Candidato prioritário para catálogo autorizado de homebrews;
avaliar contrato, licenças, integridade e origem dos pacotes antes de
integrar. Nenhum catálogo novo ou download foi habilitado nesta revisão.
