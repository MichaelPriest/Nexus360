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
