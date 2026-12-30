# Matriz de paridade — Xbox 360 SmartGlass

Referência: [Microsoft, lançamento em 2012](https://blogs.microsoft.com/blog/2012/10/22/introducing-the-new-entertainment-experience-from-xbox/),
[guia de entretenimento de 2012](https://blogs.windows.com/devices/2012/12/07/xbox-smartglass-your-entertainment-companion/) e
[comparação Xbox 360 / Xbox One de 2014](https://blogs.windows.com/devices/2014/05/06/lumia-xbox-smartglass-best-buds/).
O objetivo é equivalência funcional local, sem depender de serviços legados ou reproduzir a interface proprietária.

| Função | Estado Nexus360 | Próximo passo |
| --- | --- | --- |
| Conexão e pareamento | HTTPS/UDP de laboratório | Plugin residente e consentimento local |
| Navegação de dashboard | Botões no simulador | Adaptador nativo por dashboard |
| Atividade atual e recente | Status, inventário e feed sintético Flutter (CI aprovado) e Windows (CI aprovado) | Histórico local e eventos nativos |
| Teclado remoto | Opt-in Python + Flutter e Rust/Tauri (CI aprovado) | Foco real, consentimento e integração XDK |
| Controle de mídia | Estado sintético Python + Flutter e Rust/Tauri (CI aprovado) | Adaptador de player e confirmação de estado |
| Busca e lançamento de mídia/jogos | Catálogo e biblioteca para consulta | Lançamento autorizado e integração local |
| Browser, gestos, zoom e transferência de URL | Pendente | Adaptador opcional e seguro |
| Segunda tela contextual (mapas, estatísticas, conteúdo) | Pendente | API extensível por título; somente integrações autorizadas |
| Perfil, conquistas, amigos, mensagens | Perfil e totais de conquistas sintéticos no Flutter (CI aprovado) e Windows (CI aprovado). Amigos e mensagens pendentes | Adaptador nativo e equivalentes locais; sem prometer Xbox Live |
| Windows | Rust/Tauri experimental; teclado, mídia e atividades com CI aprovado | Validar CI e Windows físico |
| Guide, loja e downloads em segundo plano | Fila e modelo de apresentação Guide C++03 testados em host; CI do painel aprovado | Renderer/eventos nativos e validação física |

SmartGlass para Xbox 360 não substituía o controle durante gameplay. Recursos do Xbox One não são requisitos automáticos da paridade Xbox 360. Nenhuma funcionalidade nativa está homologada em console físico nesta revisão.

## Prioridade de implementação
1. Segunda tela de laboratório, mídia e teclado com capacidades explícitas (esta revisão).
2. Cliente Windows com o mesmo contrato (CI aprovado); feed de atividades Flutter e Windows aprovados.
3. Adaptadores nativos de dashboard, mídia e teclado, com confirmação em hardware.
4. Integrações por título, navegação por gestos, perfis e equivalentes locais.
5. Validação de Guide, downloads concorrentes, compatibilidade e regressões em consoles reais.
