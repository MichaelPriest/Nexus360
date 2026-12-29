# Consulta de arquivos — 0.1.5
O servidor de laboratório C++ para Linux pode listar metadados reais de uma pasta de compartilhamento dedicada, **explicitamente escolhida pelo operador local**. Não disponibilize pasta de perfil, disco inteiro, arquivos de identidade TLS, saves privados ou diretórios de sistema. Todas as sessões pareadas do host podem consultar essa pasta; controle granular por dispositivo é uma etapa futura. O modo padrão não habilita arquivos.
```sh
mkdir share
nexus-tls 127.0.0.1 47360 cert.pem key.pem --share share
```
Também funciona após os argumentos opcionais de descoberta e catálogo. O host retém um descritor da pasta escolhida: trocar o caminho por outro diretório não redireciona a consulta. O endpoint autenticado GET /v1/files não aceita caminhos, parâmetros, comandos, navegação ou corpo. Apenas primeiro nível: nome, tipo, tamanho; nenhum conteúdo. Exclui links simbólicos, arquivos regulares com múltiplos hardlinks, entradas ocultas, tipos especiais e nomes inválidos. Limita a 128 entradas e 512 entradas examinadas, sinalizando truncamento. Ordem: pastas primeiro, depois nomes. Trata alterações concorrentes como inventário não atômico. Não expõe caminho absoluto. Não utilizar com volumes de rede ou não confiáveis; o limite de itens não garante latência máxima do sistema de arquivos. O adaptador é POSIX, **não Xbox**.
Resposta inclui source=local_share, hardware_verified=false, truncated e items. Sem configuração, 501; falha de listagem 503; sem autenticação 401. Escrita, transferência e exclusão não implementadas.

## 0.2.6 — Interface
Em telas largas, o painel de metadados da pasta autorizada e o painel de histórico de transferências ficam lado a lado; em celulares, empilhados. A consulta local é explícita e usa apenas TransferStore.history; não expõe caminhos de arquivos do app. A seleção não executa comandos e o digest exibido não representa uma nova verificação de integridade. Downloads continuam separados e dependem das ofertas do host. Testes de widgets desktop e mobile aprovados no CI 52506947820 (dados de exemplo).
