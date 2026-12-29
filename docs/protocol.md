# Protocolo Nexus LAN v1 (experimental)

Flutter -> referência HTTPS -> adaptador de plataforma. A versão C++ do transporte não está implementada.
Cada console terá sua própria identidade. Plugin futuro deve usar biblioteca TLS mantida e revisada, sem criptografia caseira.

## Descoberta
Datagrama ASCII NEXUS360_DISCOVER_V1 em UDP 47361. Resposta JSON protocol=1, name, mode, port. Endereço vem do remetente; metadados não são confiáveis. Não há segredo na descoberta. Entrada manual continua disponível. Descoberta simulada não equivale a descoberta de Xbox.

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
