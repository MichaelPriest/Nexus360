# Nexus Store — arquitetura e contrato inicial

Estado: especificação inicial; nenhum download residente ou instalação Xbox homologado.

## Escopo
Catálogo unificado para Xbox 360, Xbox Original, XBLA, XBLIG, DLC, TU, homebrew, emuladores e plugins. Somente conteúdo autorizado. Provedores locais e comunitários configuráveis, sem servidor central obrigatório. Avaliar GODSend 360, GODspeed, XboxUnity e ConsoleCrate; verificar licenças e APIs antes de incorporar código. Conversão ISO/GOD/XEX no desktop quando necessária.

## Entregáveis
- Flutter: loja, pesquisa, detalhes, seleção de console, fila, notificações.
- Rust/Tauri: mesmos recursos, conversão e transferência assistida.
- NexusConnect C/C++: serviço residente autônomo, independente da dashboard. Reutilizar autenticação LAN e anunciar capacidades somente quando implementadas.

## Contrato proposto (não ativo)
Manifesto v1: provider_id, item_id, title, kind, title_id opcional, media_id opcional, size_bytes, sha256, source, format. Provedor explícito e confiável; metadados não autorizam instalação.
Rotas propostas: GET /v1/store/catalog, GET /v1/store/jobs, POST /v1/store/jobs, POST /v1/store/jobs/{id}/pause, /resume, /cancel. Revisar contra protocolo existente antes de habilitar. Criação idempotente, sessão autenticada, escopo separado de download e instalação, confirmação de destino. Nunca aceitar caminho arbitrário ou URL não autorizada.
Estados: queued, downloading, paused, verifying, ready, failed, cancelled. Instalação separada com confirmação e rollback. Persistir fila atomicamente; retomar somente com identidade, tamanho e hash compatíveis. Limitar redirects, validar TLS, bloquear destinos internos inesperados, reservar espaço, gravar em arquivo temporário, verificar SHA-256 antes de publicar sem sobrescrita.

## Background
Fila pertence ao console no modo direto; celular e PC são controladores desconectáveis. Worker limitado, buffers pequenos, prioridade reduzida em jogo, backoff de rede/disco, pausa em pressão de recursos. Não modificar arquivos em uso. Modos priorizar jogo, equilibrado, máximo seguro e pausar em jogo. Notificação e desligamento opcional somente após fila concluída e confirmação de segurança; não desligar durante jogo ativo.
Modos assistido e híbrido usam desktop para conversão; não confundir com download direto.

## Aceite
1. Catálogo local validado e testes negativos.
2. Protocolo e simulador autenticados, fila persistente e testes de reconexão.
3. UI Flutter e Rust/Tauri, sem capacidades fictícias.
4. Prova de lifecycle residente, rede e armazenamento em Xbox real.
5. Download durante troca de título e jogo, medir memória/CPU/IO, estabilidade e impacto de desempenho; testar Aurora, FSD, NXE, Infinity360 opcional.
6. Instalação segura e rollback, builds CI e documentação.
Não declarar suporte até testes; não distribuir jogos, chaves ou SDK proprietário.

## Ports de jogos
Categoria `port` independente de homebrew: ports nativos Xbox 360, engines e recriações comunitárias. Registrar plataforma alvo, versão, licença, dependências e requisitos de assets próprios quando aplicável. Distribuir apenas binários e assets autorizados; não incluir ROMs ou dados comerciais sem permissão. Instalação e compatibilidade exigem validação por pacote e hardware.

## Nexus Ports Manager e ecossistema Xenosworks
Referências candidatas, ainda sem auditoria de licença, API ou compatibilidade:
- https://github.com/xenosworks/dusklight-xenon — Twilight Princess, referência de port com assets originais fornecidos pelo usuário.
- https://github.com/xenosworks/homebrew-app-store — experiência de instalação.
- https://github.com/xenosworks/homebrew-app-catalogue — avaliar catálogo e assinatura.
- https://github.com/xenosworks/curl-xenon — avaliar transporte HTTP/TLS no XSDK.
- https://github.com/ghostyshell/GODSend-360 — avaliar conversão e transferência assistida.

O adaptador de releases deve usar lista explícita de repositórios revisados, cache local, limites de resposta, versão e hash, validação de assinatura quando disponível e confirmação de dependências. Não executar scripts de release nem instalar automaticamente conteúdo não revisado. Separar binários redistribuíveis de assets comerciais fornecidos pelo proprietário. Preservar saves, oferecer rollback e compartilhar fila entre mobile, desktop e serviço residente. Descoberta de novos projetos gera candidatos para revisão, não publicação automática. Testar TLS, memória, lifecycle e desempenho em jogo no hardware antes de habilitar downloads residentes.

## Omni360 — fonte adicional candidata
- Repositório: https://github.com/JustGillin/omni360
- Avaliar catálogo de ports, homebrews, metadados, releases e fluxo de instalação, conforme recursos efetivamente disponíveis.
- Implementar adaptador independente após verificar licença, formato do catálogo e permissões de distribuição. Normalizar IDs, versões, dependências e origem; deduplicar com Xenosworks e releases oficiais. Preferir binários autorizados do mantenedor original e exigir assets próprios quando necessário.
- Integrar à fila persistente compartilhada entre Flutter, desktop Rust e NexusConnect.xex. Não habilitar instalação automática antes de testes de integridade e hardware. Status: planejado, não implementado.

### Sincronização do catálogo Omni360
Requisito: importar metadados do catálogo, não apenas usar a dashboard como referência. Investigar branch https://github.com/JustGillin/omni360/tree/store-data e formatos de releases, cache e atualização incremental. Incluir estados port disponível, requer PC, requer assets próprios e sem release. Preservar atribuição, deduplicar por identidade de projeto e título. Omni360 usa AGPL-3.0; revisar licença de código e dados antes de reutilização, mantendo adaptador independente. Não importar URLs de cópias comerciais não autorizadas; downloads somente de fontes autorizadas ou arquivos do proprietário. Catálogo e instalação são capacidades distintas. Status: requisito documentado, adaptador pendente.

## Integração com Xbox Guide
Requisito: coexistir com o guia nativo durante jogos e dashboards; não substituir o botão Guide nem interceptar funções originais. Avaliar extensão de interface compatível com versões de kernel e recursos XUI, com fallback para notificações e controle remoto quando indisponível. Exibir fila, progresso, pausa, retomada e cancelamento, espaço e notificações de conclusão. Manter operações de rede e disco fora da thread de UI, limitar recursos e preservar saves. Detectar conflitos com plugins e desabilitar integração incompatível. Não instalar hooks ou offsets não validados; exigir testes em hardware com NXE, Aurora e FSD, abertura/fechamento do guia durante jogos, troca de títulos e recuperação de falhas. Status: requisito planejado, sem implementação ou homologação.

## Capas e XboxUnity / LiNK

A loja passa a exibir cards 2:3 com título, origem/categoria e estado,
incluindo downloads públicos, Omni360/GODSend e descoberta LAN.
A seleção local PNG/JPEG armazena miniaturas limitadas por origem e ID;
no Flutter, a biblioteca pode fornecer a capa de um item GODSend pelo
Title ID. Nenhuma capa oficial é embutida. O placeholder sinaliza ausência
de imagem. Veja [XboxUnity: avaliação e contrato](xboxunity.md), que separa
capas, consulta de Title Updates, transferência autorizada e System Link.

## Barreira de manutenção (modelo host)

`JobQueue.begin_maintenance()` usa a mesma transação de escrita imediata
que a reivindicação de novo trabalho. Recusa se houver atividade
(transferring, verifying, installing ou estado desconhecido), ou se
uma barreira já estiver ativa. A barreira fica persistida em SQLite
e impede `claim_next()` inclusive após reinício do processo.
Jobs queued/paused não são descartados; edição da fila continua local.
`end_maintenance()` libera explicitamente; não há liberação automática
na recuperação. O componente é modelo de host, não API remota,
e não autoriza operação de manutenção do Xbox. Um futuro coordenador
deverá garantir ownership exclusivo e validar segurança de desligamento,
integridade e recuperação. Sem execução, reinício ou atualização de XEX.
