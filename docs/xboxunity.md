# XboxUnity / LiNK — integração proposta

Estado em 30/12/2026: pesquisa inicial, suporte de capas locais na loja em
fonte, integração remota pendente. Nenhuma capacidade física homologada.

## Serviços separados

- **XboxUnity**: avaliar catálogo de títulos, capas e metadados de Title
  Updates (TU), infraestrutura de comunidade associada ao Aurora.
- **LiNK / System Link**: multiplayer em rede. LiNK é um serviço comunitário
  associado ao System Link, não um protocolo de consulta de capas ou TUs.
- **Aurora Asset Editor**: ferramenta comunitária para assets locais do
  Aurora, candidata a interoperabilidade; monitorada no Community Watch.
- **Nexus Store**: interface independente da dashboard, disponível sem Xbox
  conectado. A disponibilidade de um metadado não autoriza sua distribuição.

Referências consultadas:
- https://github.com/XboxUnity — organização Phoenix e perfil LiNK.
- https://github.com/XboxUnity/AuroraAssetEditor — editor de assets.
- https://consolemods.org/wiki/Xbox_360:Aurora — documentação comunitária
  sobre capas, updates e multiplayer LiNK.
- https://www.xboxunity.net/ — portal do projeto.

Não foi confirmado um contrato público de API, autenticação, limites ou
licença de redistribuição; antes de habilitar acesso remoto, confirmar com
o mantenedor os endpoints suportados e os termos aplicáveis.

## Implementado nesta revisão de fonte

Cards de capa nos clientes Flutter e Rust/Tauri, com seleção de PNG/JPEG
pelo usuário, miniatura local e placeholder. Identidade inclui origem e
ID do item para evitar mistura de títulos. Flutter também reaproveita
uma capa da biblioteca local para um item GODSend com Title ID idêntico.
Remover uma capa específica pode voltar a mostrar a capa da biblioteca.
As imagens não são transmitidas ao Xbox ou sincronizadas entre dispositivos.
Não inclui imagens de jogos, login Unity, chamada de API, download TU
ou instalação.

## Próximas etapas (não ativas)

1. Confirmar autorização para API oficial, limites, autenticação e cache.
2. Implementar adaptador independente de metadata com origem, Title ID,
   Media ID, versão e data de atualização; validar identificadores e
   tratar indisponibilidade sem bloquear biblioteca ou gameplay.
3. Resolver capas autorizadas por título, com cache limitado, atribuição,
   validação MIME/dimensões/tamanho, TLS e preferências offline.
4. Exibir TUs disponíveis e instaladas apenas quando informadas por fonte
   confiável; confrontar Title ID, Media ID, região/edição quando
   aplicável e versão do executável. Não escolher apenas pelo nome.
5. Transferir somente conteúdo autorizado e verificar integridade.
   Aplicação separada, confirmação, backup/rollback, nenhuma escrita
   em título em execução. A fila residente precisa passar primeiro
   pelos testes de lifecycle, memória e armazenamento.
6. Avaliar integração de salas LiNK via interface suportada, sem
   capturar credenciais, alterar tráfego de jogo ou exigir a dashboard
   Aurora. Validar no Xbox 360 físico separadamente.

## Aceite

Casos de identificadores divergentes, TU incompatível, arte ausente,
metadados inválidos, rede indisponível, cache cheio, alteração de fontes,
desconexão, cancelamento e retomada. Testar no PC e celular sem console;
testar console real com título autorizado e registrar logs antes de
declarar instalação de TUs, coexistência com Guide ou download durante jogo.

## Revisão do contrato de TU — ferramenta offline

O [TUDownloader do repositório XboxUnity/AuroraScripts](https://github.com/XboxUnity/AuroraScripts/blob/ce50c7e9eb3bc065cd94dfeaa7d07033657894c8/UtilityScripts/TUDownloader/Main.lua)
é referência dos mantenedores para uma versão do Aurora. Consulta a lista
por Title ID **e BaseVersion**, preserva Media ID do inventário do jogo e
usa ID de atualização, versão e tamanho. A referência usa HTTP e MD5;
não adotar esse transporte/verificação como garantia de segurança, nem
copiar suas rotinas de escrita. O suporte HTTPS, autorização e contrato
remoto ainda precisam ser confirmados.

O Nexus360 implementa uma normalização independente da lista JSON local
fornecida pelo operador, sem consultar o serviço:

```sh
python3 scripts/review_title_updates.py resposta-local.json revisao-tu.json \
  --title-id 1234ABCD --base-version 00010002 --media-id ABCDEF12
```

Os identificadores acima são fictícios. A resposta é uma lista de
objetos com campos `TitleUpdateID`, `version` e `filesize`. O comando
limita tamanho, número de linhas e inteiros, rejeita IDs repetidos e
JSON ambíguo, descarta URLs, nomes de arquivo e campos não utilizados.
Não sobrescreve relatórios existentes. O contexto informado pelo
operador não autentica a resposta, nem confirma o Media ID do pacote:
todos os resultados são sempre não verificados e não instaláveis.
Não lê ou modifica bancos do Aurora, não baixa nem processa binários.
Próxima etapa: conferir identidade do pacote por um parser autorizado,
integrar consulta à UI e validar o contrato oficial e TLS.

## Painel de revisão na Nexus Store

Flutter e React/Tauri agora leem o relatório local `nexus-tu-review-v1`
produzido pelo utilitário Python, sem conexão a um Xbox. O painel XboxUnity
Title Updates exibe Title ID, BaseVersion, Media ID, versão, tamanho e
identificador de cada atualização, com paginação e limpeza. Arquivo
limitado a 512 KiB e 256 registros, schema estrito e estados fixos de
não verificação e não instalação. Relatório fica apenas na sessão do
painel. Dados fornecidos pelo operador não comprovam compatibilidade.
Relatórios falsamente marcados como instaláveis ou verificados são
rejeitados; nenhuma URL, download, chamada Unity ou operação no console.
CI dos dois clientes e novas capturas ainda pendentes.
