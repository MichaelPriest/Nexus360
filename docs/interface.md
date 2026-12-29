# Interface Nexus360

Identidade própria: fundo #091510, superfícies #11231C, contornos #19332A, destaque #C0F66B, tipografia do sistema. Sem dependência de tema, assets ou serviços do Infinity360.

- Celular: navegação inferior para os destinos principais e menu Mais.
- Telas largas: navegação lateral e painel de conteúdo; cartões de indicadores reorganizados pelo espaço disponível.
- Conexão: descoberta local, IP manual e pareamento autenticado; certifique-se da impressão digital.
- Painel: valores ausentes são indisponíveis, não estimados. Ações dependem das capacidades anunciadas.
- Controle: apenas simulador, sem alegação de injeção de input no Xbox.
- Biblioteca, arquivos, dashboards, plugins e downloads: dados do serviço autorizado; sem instalação automática.

## Verificação

`apps/client/test/visual_preview_test.dart` exercita sete cenários de captura em 390×844, 844×390, 1024×768 e 1440×960. As capturas são opcionais e executadas no GitHub Actions, com dados fictícios identificados. O modo de prévia não inicia conexões nem executa comandos. O artefato se chama Nexus360-Flutter-UI-Previews. São capturas de widgets, não fotos de dispositivo físico.

As duas imagens JPEG do README são artes conceituais originais, não capturas nem demonstração de compatibilidade. Os alvos desktop e iOS não foram compilados nesta etapa. A compilação Android e os testes visuais aguardam CI; nenhuma compatibilidade de dashboard ou console é declarada.

## 0.2.1
Biblioteca em grade ou lista (alternância local durante a sessão), com placeholder gráfico sem capas licenciadas. Controle em paisagem reorganiza os botões existentes; não adiciona comandos. Resumo de transferências usa a fila já implementada. Corrigido erro sintático do CI 0.2.0; novos testes e APK aguardam o CI.

### 0.2.2
As sete capturas 0.2.1 foram geradas, porém com ícones quadrados (fonte Material Icons não carregada no ambiente de testes). O workflow agora exige a fonte real do cache Flutter. Pareamento compacto no celular; novo CI pendente.

### 0.2.3
Sete cenários 0.2.2 passaram; cinco capturas originais publicadas em docs/images/flutter-0.2.2. Dois PNGs omitidos por fonte Ahem nos botões preenchidos; tema ajustado para respeitar a fonte de captura, a confirmar no CI.

### 0.2.4
Agenda de consoles persistida localmente com nome, IP numérico e porta; limite 32, rejeição de duplicados, gravação por arquivo temporário. Não é autenticação persistente. O seletor exige desconexão e limpa credenciais anteriores. Entrada animada de 800 ms, ignorada quando o sistema solicita redução de movimento. Ícone vetorial Android original; iOS e desktop permanecem pendentes. Capturas restantes da 0.2.3 revisadas e incluídas no README.

### 0.2.5
Componente interativo de perfil usa Material transparente para desenhar feedback de toque. Abertura de configurações protegida contra duplo toque. A versão 0.2.4 passou na análise e 21 testes Flutter, mas falhou no novo teste visual, corrigido no código; CI 0.2.5 pendente.

Validação 0.2.5: host, análise e 22 testes Flutter aprovados, oito capturas geradas; agenda publicada com dados de exemplo e faixa debug do fixture.

### 0.2.6
Gerenciador de arquivos somente leitura em dois painéis, detalhes dos jogos, novos cenários desktop e mobile. Captura de perfis sem faixa debug do fixture. 0.2.5 APK e CI aprovados; 0.2.6 pendente.

Validação 0.2.6: host, análise, 25 testes Flutter e onze capturas aprovados. Capturas de arquivos desktop/mobile e detalhe de jogo publicadas, além de atualização da agenda sem faixa debug.

### 0.2.7
Destaques Lima/Azul/Âmbar persistidos no dispositivo, mantendo a base escura e as cores semânticas do controle. Seleção manual de capas PNG/JPEG com ID hexadecimal do manifesto, validação de formato/dimensões, resize local e remoção explícita. Nada é enviado ao servidor. CI pendente.

### 0.2.8
Correção da análise e limites de importação de capas. Sucesso no host, análise Flutter, testes e smoke LAN; 13 capturas geradas. Duas capturas originais revisadas e publicadas no README. [CI](https://github.com/MichaelPriest/Nexus360/actions/runs/52509068725). Seletor físico e Xbox não testados.


### Nexus Store — revisão visual do CI 52569027817
Interface de consulta do catálogo com busca, categorias e paginação. Foram
geradas 14 capturas Flutter; a loja, os downloads e a visão geral foram
revisados e publicados sem editar as imagens em
`docs/images/flutter-store-preview/`. O cenário da loja usa metadados
fictícios e os controles desabilitados são intencionais no modo de captura.
A captura de tela ampla é Flutter; a aplicação Windows Rust/Tauri foi
compilada, mas não tem screenshot revisada nesta revisão.

## Regra de manutenção
- Toda mudança visual deve atualizar o README e este histórico no mesmo ciclo de desenvolvimento.
- Adicionar ou atualizar o cenário de captura com dados de demonstração, executar o CI e revisar o PNG original.
- Publicar as imagens no repositório com caminhos estáveis por revisão e citar o run/commit.
- Distinguir capturas de widget, conceitos visuais, capturas de Windows e testes físicos do Xbox; não simular homologação.
- Mudanças sem interface (por exemplo, núcleo residente) atualizam status e limites no README; não inventar capturas de hardware.


## Segunda tela (laboratório)
A nova seção **Segunda tela**, no menu Mais do celular e na navegação lateral de telas largas, apresenta mídia sintética, comandos de reprodução/pausa/parada/avanço/retorno e campo de teclado remoto. Ações somente com a capacidade explícita `companion_controls_simulated` e modo `simulator`. Prévia visual sem comandos: `phone-companion.png` foi capturada pelo workflow Flutter [52588724200](https://github.com/MichaelPriest/Nexus360/actions/runs/52588724200), commit 466b0e2, 390×844. A imagem revisada está em [docs/images/flutter-companion/phone-companion.png](images/flutter-companion/phone-companion.png). O conteúdo digitado não é persistido nem retornado pelo servidor. Não é integração com jogos, Guide ou Xbox físico.


## Central de atividades Flutter
Menu Mais > Atividades ou navegação lateral; mostra eventos sintéticos, contador de não lidas, marcação local e aviso de lacunas. Atualização por consulta autenticada a cada oito segundos enquanto a tela está aberta e em primeiro plano; falhas suspendem atualização automática até nova ação. Histórico/leituras não persistidos e não são notificações nativas. [Captura phone-activity.png](images/flutter-activity/phone-activity.png) aprovada no CI 52615344804, commit e776445, 390×844, dados fictícios. As capturas Windows da segunda tela (IPC simulado) aprovadas no CI 52591502823 estão em [janela ampla](images/desktop-companion/windows-companion.png) e [janela compacta](images/desktop-companion/windows-companion-compact.png).


### Central de atividades Windows
A seção Atividades utiliza o mesmo feed sintético, contador local e atualização periódica enquanto visível. O teste Chromium verifica ausência de capacidade, marcação de leitura e atualização sem duplicação; a [captura windows-activity.png](images/desktop-activity/windows-activity.png), 1440×900, foi obtida no job visual aprovado do CI 52618671498, commit 7150711, com IPC simulado. Não há notificações do Xbox real.

## Jogador (Flutter)
Menu Mais > Jogador ou navegação lateral. Perfil de demonstração com Gamerscore, jogos recentes e progresso agregado de conquistas. Disponível somente em sessão de simulador com `player_simulated`. Atualização manual e dados voláteis; não acessa Xbox Live nem perfis reais. [Captura phone-player.png](images/flutter-player/phone-player.png) obtida no teste visual 390×844 aprovado no CI 52619925657 (b268ca3).

### Jogador (Windows)
Menu Jogador, perfil somente leitura, Gamerscore e progresso por título. Atualização manual, dados voláteis, sem conta online. O teste Chromium com IPC simulado gera `windows-player.png` (1440×900) e `windows-player-compact.png` (900×1000); [janela ampla](images/desktop-player/windows-player.png) e [compacta](images/desktop-player/windows-player-compact.png), CI 52621154217 aprovado.
