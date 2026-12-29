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
