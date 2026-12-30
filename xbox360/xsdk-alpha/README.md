# NexusAlphaProbe.xex — Alpha 1, etapa de diagnóstico foreground

**Não é NexusConnect.xex nem plugin de DashLaunch.** Cross-build com XSDK fixado
em 74dfcca8d21c5fe83b59079ef0e032e62994c1a2; aguarda execução em hardware.
O ciclo abre somente UDP 47361 em endereço LAN privado, sem HTTPS,
pareamento, acesso a arquivos, hooks, comando remoto, Guide ou Xbox Live.
Executa dois ciclos de 30 segundos com fechamento do socket e join do
worker entre eles; em erro de join mantém o contexto vivo para evitar
descarregamento inseguro e exige que o operador saia do título.

O log local do XSDK contém transições de estado, contadores de bind e
perdas, conclusão do join e resultado do teste. Não contém credenciais.
Verifique SHA256SUMS.txt, BUILD-COMMIT.txt e XSDK-COMMIT.txt na embalagem.
Leia alpha1-test-plan.md antes de executar em Xbox 360 modificado.
