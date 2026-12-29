# Nexus360

Companion independente para consoles Xbox 360 modificados, inspirado na ideia de segunda tela. Não é afiliado à Microsoft, nem depende do Infinity360 ou da Xbox Live.

**0.1.0 — prévia de desenvolvimento, não instalável no console.**

## O que existe
- Referência LAN em Python: descoberta UDP, HTTPS com certificado efêmero e pin SHA-256, pareamento de uso único, sessão temporária, consultas de módulos simulados e pulso de botão simulado.
- Interface Flutter adaptável: IP/discovery, pareamento, monitor, controle, jogos, arquivos, dashboards, plugins, downloads. Dados de hardware reais não estão disponíveis.
- Núcleo portátil C++03 de autorização de comandos, sem hooks nativos.
- Testes Python e C++; CI para testes e APK de debug (a verificar no GitHub). Build XEX manual bloqueado até existir projeto nativo e XDK autorizado.

## Rodar referência local
```sh
python3 core/simulator/server.py
python3 -m unittest discover -s tests -v
g++ -std=c++03 -Wall -Wextra -Werror xbox360/plugin/test_core.cpp -o /tmp/nexus-core && /tmp/nexus-core
```
OpenSSL precisa estar instalado. Por padrão só loopback. Para um celular na mesma rede confiável, execute com `--bind 0.0.0.0`, informe o IP LAN do PC e restrinja as portas TCP 47360 e UDP 47361 à LAN. Nunca exponha à internet. Confira a impressão digital no terminal antes de digitar o código. Reinicie o simulador para novo pareamento; a identidade muda a cada execução.

Com Flutter 3.50.4 instalado (versão fixada no CI):
```sh
bash scripts/prepare_flutter.sh
cd build/flutter
flutter pub get
flutter run
```
Emulador Android: use 10.0.2.2 para acessar o simulador local; descoberta broadcast pode não funcionar. Em iOS físico, broadcast pode exigir entitlement da Apple; use IP manual. Android é o primeiro alvo de CI. Desktop e iOS têm scaffold gerado, mas não foram compilados; web fica para um gateway seguro separado.

Veja [arquitetura e protocolo](docs/protocol.md), [roadmap e compatibilidade](docs/roadmap.md) e [plugin](xbox360/plugin/README.md).

MIT. Não inclui XDK, firmware, jogos, chaves ou conteúdo proprietário.
