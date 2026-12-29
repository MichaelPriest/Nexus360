# Protocolo Nexus LAN v1 (experimental)

Flutter -> referência HTTPS -> adaptador de plataforma. O núcleo C++ de sessão, autorização e descoberta UDP diagnóstica existe e foi testado em host. O laboratório C++ Linux integra OpenSSL TLS e o mesmo núcleo de sessões. TLS para XDK e adaptadores reais ainda não estão implementados.
Cada console terá sua própria identidade. Plugin futuro deve usar biblioteca TLS mantida e revisada, sem criptografia caseira.

## Descoberta
Datagrama ASCII NEXUS360_DISCOVER_V1 em UDP 47361. Resposta JSON protocol=1, name, mode, port. Endereço vem do remetente; metadados não são confiáveis. Não há segredo na descoberta. Entrada manual continua disponível. Descoberta simulada não equivale a descoberta de Xbox. O probe C++ responde com mode=native-probe, port=0 e pairing=false. O app deve indicar diagnóstico e nunca permitir pareamento nesse resultado. A sonda limita respostas a 5/s e não anuncia nenhum endpoint de controle.

## Segurança
- HTTPS TCP 47360; referência usa TLS >=1.2, certificado efêmero RSA 2048 e pin SHA-256 DER conferido fora de banda.
- Código aleatório de 128 bits apresentado localmente (não PIN curto); único uso, 5 minutos, no máximo 5 tentativas globais por execução. Produção deverá oferecer consentimento local, janela explicitamente aberta, identidade persistente protegida, revogação local e limites por cliente.
- POST /v1/pair recebe {"code":"..."}; sucesso retorna token aleatório 256 bits e expires_in=3600. Token residente em memória; Authorization: Bearer token; expira ou é revogado pelo logout. Sem envio de segredo por UDP, sem redirecionamento, sem cloud.
- Limite 4 KiB de corpo, 8 conexões concorrentes, timeout de 5 segundos. Referência para ambiente controlado, não auditada, não publicável na internet. Sem persistência de arquivos ou comandos privilegiados.
- Protocolo futuro: escopos distintos (consulta, controle, arquivos, administração), quotas, confirmação local para desligar/instalar, log sem segredos. Nunca aceitar path arbitrário; resolver paths em raízes permitidas e bloquear traversal. Atualizações com assinatura verificável, backup e rollback. Downloads apenas URLs/repositórios autorizados com hash e licença.

## Endpoints implementados na referência
| Método | Rota | Retorno |
| --- | --- | --- |
| POST | /v1/pair | token temporário |
| GET | /v1/status | hardware indisponível, modo simulator |
| GET | /v1/library | catálogo de exemplo |
| GET | /v1/files | listagem virtual somente leitura |
| GET | /v1/dashboards | lista vazia |
| GET | /v1/plugins | lista vazia |
| GET | /v1/downloads | lista vazia |
| POST | /v1/input | button enum, pulso registrado somente no simulador |
| POST | /v1/logout | revogação da sessão |
Somente pair é anônimo; endpoints GET não suportados retornam 404 depois da autorização.
O cliente desabilita redirecionamentos. A descoberta não libera comandos.

## Laboratório C++ (0.1.2)
Modo cpp-host, apenas status e logout; hardware_verified=false. A descoberta UDP opcional anuncia a porta HTTPS apenas depois de bind/listen e certificado carregado. pairing=false quando a janela local estiver fechada. Flutter usa capacidades explícitas e não envia comandos de recursos indisponíveis.
Uma conexão por vez, deadline total de 5 s, cabeçalhos até 8 KiB, corpo até 4 KiB, HTTP/1.1 de uma requisição com Content-Length explícito; rejeita cabeçalhos duplicados, chunked, caminhos ambíguos e JSON fora da gramática estreita. Sem suporte a upload ou conexão persistente. OpenSSL RAND_bytes gera códigos/tokens; pin verificado pelo cliente antes do envio de segredo. A implementação é laboratório Linux, não substitui auditoria nem um port TLS/XDK.

## Candidato XSDK lab 0.1.3
Modo xsdk-lab com endpoint status/logout, hardware_verified=false. Adaptador consulta link, idioma, presença de controles e capacidade do HDD via API XSDK; valores ausentes ficam null. Somente após sessão autenticada o adaptador será consultado. Candidato Mbed TLS 1.2, não compilado ainda: identidade privada criada no PC e bootstrap de uso único consumido antes de abrir sockets. Nenhum dado pessoal do console enviado. O módulo é título foreground de teste, não NexusConnect residente; sem driver de controle, perfis, downloads ou edição de arquivos.

### Inventário 0.1.4
Quando um manifesto local válido é configurado, o status anuncia library, dashboards e plugins. GET autenticado retorna somente metadados com source=owner_manifest e hardware_verified=false. Sem manifesto, 501. Ver [catálogo](catalog.md).

### Arquivos (0.1.5)
GET /v1/files autenticado, somente se o host habilitar uma pasta local de metadados. Ver [restrições e formato](files.md). Não anuncia suporte no XSDK.

### Downloads (0.1.6)
GET /v1/downloads e GET /v1/downloads/ID/OFFSET, somente se o operador tiver ofertas explícitas. Blocos de 32 KiB com SHA-256 final no cliente. Ver [protocolo de transferências](downloads.md). O adaptador XSDK não anuncia downloads.

### Uploads (0.1.8)
POST /v1/uploads/start, chunk/OFFSET, finish, abort. Somente host opt-in via --inbox. Ver [contrato e limites](uploads.md).

### Cliente Rust desktop 0.1.1
Descoberta não autenticada; TLS com pin do certificado DER conferido fora de banda e verificação de assinatura de handshake, sem CAs ou fallback, restrito a IPs privados/locais. Sem redirects, proxy, persistência de token ou HTTP genérico. Apenas pair/status/logout, teste negativo de pin e smoke em Python e C++ host. Não é auditoria de produção nem teste Xbox.

### Cliente Rust desktop 0.1.2
O status autenticado anuncia capacidades explícitas; o simulador passou a publicar as mesmas capacidades que já possuía. O cliente Rust só permite cinco rotas GET de inventário, rechecando status em cada leitura. Nenhuma rota arbitrária ou nome de arquivo entra na URL. Listas tipadas limitadas; metadados não autorizam instalação, execução ou transferência.

### Cliente Rust desktop 0.1.3
Download exclusivo por oferta anunciada de local_offers, com rechecagem autenticada de status e índice, confirmação do usuário e comparação de id/nome/tamanho/digest. GET /v1/downloads/{id}/{offset} gerado somente com inteiros validados; blocos de 32768 bytes, validação de campos e SHA-256 integral. Área privada, nome pelo digest, sem sobrescrita, cancelamento e limites. Sem uploads ou instalação.


## Segunda tela: demonstração opt-in
Ativar com `python -m core.simulator.server --companion-demo`. Somente a referência Python anuncia `companion_controls_simulated` com modo `simulator`. Todas as rotas abaixo requerem token; sem opção ativa não existem.
| Método | Rota | Contrato |
| --- | --- | --- |
| GET | /v1/companion | mode, keyboard_open, media (state, position_seconds, duration_seconds) |
| POST | /v1/companion/media | {"command":"play\|pause\|stop\|forward\|rewind"} — um único enum; retorna snapshot |
| POST | /v1/companion/text | {"text":"Olá"} — 1 a 256 bytes UTF-8 sem controles; retorna mode e accepted_bytes |
A mídia é um estado de teste de 900 s, sem relógio de reprodução, arquivo ou player. Avanço/retorno de 15 s, limitado ao intervalo. Teclado de teste aberto pelo operador ao habilitar a opção; se fechado, HTTP 409. Texto não é registrado, armazenado nem ecoado. Sem execução, pesquisa, URL ou integração nativa. Cliente revalida status antes de mutações.


## Atividades simuladas
GET /v1/activity?after=0&limit=50, autenticada e anunciada por activity_simulated exclusivamente no simulador. Retorna mode, items (sequence e kind), next_cursor e gap. Cursor inteiro não negativo, nunca maior que a sequência atual; limite 1–100; o Flutter solicita 50 por página. Tipos: input_received, media_changed, keyboard_submitted, download_changed (alteração de fila, não conclusão de transferência). Histórico volátil de 128 registros; gap sinaliza retenção perdida e reinício invalida cursores antigos. Não contém conteúdo de texto, credenciais nem dados pessoais. Sem push nativo.

## Jogador simulado
Somente com `--player-demo`, o servidor anuncia `player_simulated` e oferece `GET /v1/player` autenticado e sem parâmetros. Retorna `mode: simulator`, `player: {name, gamerscore}` e `recent_games: [{id, name, earned_score, total_score, unlocked, total}]`. Dados inteiramente fictícios, sem conta online, identificador de conta ou informações pessoais. Não há mutação, ajuste de conquistas nem lançamento de jogo. O Flutter revalida a capacidade e o modo a cada atualização; limita a lista a 20 títulos com identificadores únicos, nomes de até 80 unidades UTF-16 sem controles C0/C1, pontuações inteiras não negativas (até 100 milhões no perfil e 100 mil por jogo) e conquistas até 1000 por jogo. Valores obtidos nunca podem ultrapassar totais; somatório dos títulos recentes não pode exceder o Gamerscore. A ordem é demonstrativa, não contém horários reais. O cliente Windows revalida as mesmas capacidades e limites, rejeita campos desconhecidos e expõe somente a consulta IPC read_player; CI 52621154217 aprovado. A integração nativa está pendente.
