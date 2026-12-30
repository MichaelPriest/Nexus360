# Nexus Store: catálogos de descoberta

O laboratório Python aceita catálogos locais de descoberta separados do catálogo
de pacotes instaláveis. Não é um componente do XEX e não executa downloads.

## Omni360

Entrada: arquivo `featured.json` da branch `master` do projeto
[JustGillin/omni360](https://github.com/JustGillin/omni360/blob/master/featured.json).
O importador foi escrito independentemente para interpretar as listas públicas
`homebrew` e `ports`. Os dados upstream não são redistribuídos neste repositório.
Use um arquivo local obtido do projeto correspondente.

```sh
python -m core.simulator.server --store-omni-featured /caminho/featured.json
```

A versão consultada (blob `148e14606d25113de88a44c001c4737e2959742f`) continha
36 ports e 4 homebrews; o teste local com esse arquivo importou 40 metadados,
22 com dependências de arquivos do jogo e 18 não verificados. Esses números não
são constantes nem indicam compatibilidade de execução.

- Cada registro contém somente identidade, título, categoria, estado e `installable: false`.
- Um campo `game` não vazio (objeto ou lista de objetos) sinaliza `requires_assets`.
  Use somente arquivos originais fornecidos pelo usuário quando autorizados.
- URLs, instruções de instalação, arquivos, checksums e descrições do catálogo
  externo nunca são retornados ou usados para iniciar transferências.
- A identidade por categoria e nome normalizado sobrevive à reordenação e a
  mudanças de release; nomes duplicados são rejeitados, renomear cria novo ID.
- Eventos e listas de rotação de jogos comerciais não são importados. Não há
  integração nesta etapa com a branch de releases `store-data`.

Outros provedores podem fornecer manifestos Nexus de descoberta v1 via
`--store-discovery-manifest /caminho/manifesto.json`, com `provider_id` e
`items` contendo `item_id`, `title`, `kind` e `state`. O processo não faz
sincronização automática; reinicie o simulador para ler um arquivo atualizado.

## API LAN de referência

Após pareamento e pin SHA-256 do certificado conforme o README, consulte
`GET /v1/status`. Quando o registro estiver configurado, a capacidade
`store_discovery` estará presente.

```text
GET /v1/store/discovery?provider=omni360&kind=port&q=zelda&offset=0&limit=50
```

A rota exige token Bearer, responde com `items`, `total` e `next_offset`,
ordena por provedor/título/ID e suporta filtros opcionais. Limites: 16 fontes,
4.096 registros, 2 MiB por arquivo, até 100 itens por página. A fila existente
continua aceitando exclusivamente registros do catálogo validado de pacotes
(`/v1/store/catalog`), nunca itens de descoberta.

O cliente Flutter inclui a Loja (menu Mais e atalho da visão geral em sessão
com a capacidade anunciada), com busca, filtros, paginação e estados de
descoberta somente leitura. O [CI Flutter](https://github.com/MichaelPriest/Nexus360/actions/runs/52561723741) foi aprovado.

O cliente Rust/Windows também possui uma página Nexus Store com pesquisa por
título, categoria, ID do provedor e paginação de 50 itens. A consulta passa
por um comando IPC específico que revalida a capacidade autenticada antes
de acessar a rota fixa. A resposta tipada rejeita itens instaláveis,
duplicidades, filtros incorretos e paginação inconsistente; não retorna URLs
ou caminhos externos. Os testes Rust e o build Windows dependem do CI.
Execução no Xbox, Guide e transferências residentes dependem de validação
em hardware.

## Ports comunitários revisados

O manifesto opt-in [community-ports-discovery.json](../release/community-ports-discovery.json)
inclui o metadado Dusklight, port de Twilight Princess para Xbox 360,
a partir da [branch xenon](https://github.com/xenosworks/dusklight-xenon/tree/5c3953c97a1dcb73f552e689b2f3e84d2b5ffac3).
O projeto informa que exige cópia original do jogo e que a versão Xbox 360
é beta; não há verificação física pelo Nexus360. A entrada não carrega
código, imagens, áudio, jogo, binários, URL de download nem assets.

```sh
python -m core.simulator.server --store-discovery-manifest release/community-ports-discovery.json
```

O manifesto usa o mesmo adaptador de descoberta do aplicativo, com
`state=requires_assets`, sempre `installable=false`. Pode ser consultado
isoladamente ou junto de outras fontes conforme os parâmetros existentes.
Se Omni360 também listar o port, as entradas mantêm provedores distintos,
sem deduplicação entre fontes. Não oferece arquivos e não entra na fila
de downloads; o teste confirma que o parser de pacotes instaláveis rejeita
este manifesto. Nenhuma mudança de interface ou instalação de terceiros.

## Loja pública independente da conexão

Android/Flutter e Windows/Rust podem abrir a Nexus Store sem pareamento.
A lista pública é embutida a partir de `release/direct-store.json`,
separada dos metadados Omni360 e da fila Xbox. O primeiro item é o
ZIP oficial do port Dusklight 0.1.2.0, anunciado pelo autor sem os
arquivos originais exigidos pelo jogo. Não hospedamos nem baixamos
ISOs, ROMs ou assets e não automaticamente importamos URLs de catálogos
externos. O usuário inicia a transferência do port na origem.

- HTTPS público com validação normal de certificado, sem usar identidade
  ou token da LAN; origem GitHub e até um redirect para
  release-assets.githubusercontent.com, tamanho e SHA-256 fixados.
- Limite de 32 MiB por item, uma transferência por UI, progresso,
  cancelamento cooperativo, arquivo parcial removido em falha.
- Android grava ZIP em uma pasta privada única por transferência
  (até 16 entradas, inclusive parciais abandonados). Windows reutiliza
  a publicação sem sobrescrita e cota de 512 MiB em Downloads/Nexus360, com nome pelo digest.
- O caminho é mostrado no recibo. Exportação para armazenamento
  compartilhado do celular, persistência de histórico público,
  retomada e downloads com o app fechado ainda não estão implementados.
- Não extrai, instala, executa ou envia arquivos ao console; os
  catálogos LAN continuam sujeitos a capacidade e pareamento.
- Testes usam bytes sintéticos e IPC simulado. Não foi feito download
  da release de terceiros pelo agente nem testada em hardware.

O manifesto é de distribuição por origem, não autorização para redistribuir
o port, nem prova de que o ZIP é seguro. O estado de descoberta original
continua não instalável e exige os assets próprios.

## Omni360 e GODSend sem console (clientes)

O snapshot embutido [omni360-discovery.json](../release/omni360-discovery.json)
foi normalizado do featured.json público do Omni360, revisão
602c9802da583726269abecbe3c2c6477b2df778, blob ee55512d0147df315fd42e616b4bbb99898b2aa0.
São 46 entradas: 40 ports e 6 homebrews, 25 exigem arquivos originais e
21 aguardam verificação. Somente título, ID estável, categoria e estado.
Não inclui URLs, capas, binários ou arquivos do jogo. O download direto
revisado permanece separado; a contagem pode mudar em revisão futura.

O GODSend 2.14.5 oferece exportação de DBs do Aurora. O utilitário independente
`scripts/import_godsend_library.py` lê somente uma cópia local de `content.db`
com `ContentItems(TitleId, TitleName)`. Não precisa de FTP, servidor GODSend,
settings.db, caminhos do console ou contas. Exemplo no PC:

```powershell
python scripts/import_godsend_library.py C:\Exports\content.db C:\Exports\godsend-local.json
```

O manifesto JSON gerado pode ser escolhido na aba GODSend em Windows e
Flutter, sem parear o Xbox. Copie-o para o celular por um meio autorizado.
Os títulos duplicados por TitleId são condensados; o resultado é metadata
local (requires_pc), não oferta de jogo. Arquivos, links de arquivos
comerciais, imagens, descrição e credenciais não são importados.
Nenhum conteúdo é enviado ao Nexus360 ou ao GODSend. A lista fica em
memória enquanto a tela está aberta; importação direta de SQLite no
aplicativo, sincronização automática, downloads de pacotes do GODSend e
envio ao console não estão implementados. Os testes usam bancos sintéticos,
não uma biblioteca real. A navegação independente e a importação são
verificadas em CI; compatibilidade física continua pendente.

## Fontes automáticas no aplicativo

O seletor Omni360, GODSend e GODStix consulta automaticamente o
serviço Nexus pareado, quando este anuncia a capacidade de descoberta.
Omni360 é embarcado e independente do console. As outras duas fontes
usam os filtros fixos `godsend-local` e `godstix` da API LAN e nenhum
endereço externo fornecido pelo catálogo. O usuário não precisa importar
manifesto nos clientes. Sem uma sessão/serviço que publique uma fonte,
essa fonte permanece indisponível; não há resultados inventados.

Para o operador do serviço de laboratório, em uma cópia autorizada,
imutável, do banco content.db exportado do Aurora:

```sh
python -m core.simulator.server --store-godsend-db /caminho/content.db
```

A biblioteca é lida ao iniciar o serviço, sem gerar arquivo JSON
intermediário; reinício necessário para novo snapshot. Não acessa FTP
do console automaticamente, não consulta Minerva, Internet Archive ou
fontes de jogos comerciais. Não usa os endpoints de operação do GODSend.
A configuração do serviço em rede continua necessária.

GODStix pode ser anunciado como fonte de metadados via contrato Nexus
existente quando houver integração autorizada. A página do projeto GODStix anuncia script e homebrew,
mas não estabelece API pública ou direitos de distribuição de jogos.
Não foi incorporado seu catálogo de downloads. Não há alerta de
disponibilidade ou download fictício.

## Capas por sessão autenticada

O operador pode disponibilizar miniaturas PNG já autorizadas, em uma
pasta local dedicada, com o layout `<provider_id>/<item_id>.png`.
Cada imagem deve ter até 96 KiB e dimensões máximas de 320×440.
A fonte deve existir no registro de descoberta. Exemplo de laboratório:

```sh
python -m core.simulator.server \
  --store-discovery-manifest release/omni360-discovery.json \
  --store-artwork-dir /pasta/de/capas-autorizadas
```

O simulador anuncia `store_artwork` e atende
`GET /v1/store/artwork?provider=omni360&item=<id>` apenas após
pareamento, com identidade, SHA-256 e bytes PNG em hexadecimal
(preserva o limite de resposta JSON de 256 KiB). Identificadores
estritos, registros conhecidos, arquivos regulares, rejeição de
symlinks, leitura limitada e validação de cabeçalho. Na plataforma
com openat/O_NOFOLLOW os componentes são abertos sem seguir symlinks;
a pasta configurada é confiável e não deve ser compartilhada com
usuários não autorizados. Não retorna caminhos e não aceita URL.
Os clientes verificam novamente identidade, SHA-256 e dimensões antes
de renderizar; erro ou imagem ausente mantém placeholder.

A grade comunitária carrega automaticamente até seis cards por página.
A grade LAN geral não dispara dezenas de consultas de imagens de uma vez.
Capas remotas são efêmeras e descartadas ao mudar a sessão; capas locais
escolhidas pelo usuário têm prioridade. Sem configuração de uma fonte
de imagens autorizada não haverá arte remota; o mecanismo não substitui
consulta oficial ao XboxUnity, não faz scraping, nem transfere imagens
a partir de serviços não autorizados. Hardware físico não testado.
