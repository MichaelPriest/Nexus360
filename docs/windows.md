# Nexus360 Desktop — Windows

Aplicativo desktop nativo baseado no cliente Flutter comum, não um site empacotado e não apenas um simulador. O destino final é comunicar diretamente com NexusConnect.xex na LAN. Enquanto o plugin residente não estiver validado, use somente os serviços de laboratório explicitamente identificados.

## Desenvolvimento

Em Windows, com Flutter 3.50.4, Visual Studio com ferramentas C++ para desktop e Windows SDK instalados, partindo da raiz do repositório em PowerShell:

```powershell
./scripts/prepare_windows.ps1
Set-Location build/flutter-windows
flutter pub get
flutter analyze
flutter test
flutter run -d windows
# Build de distribuição experimental:
flutter build windows --release
```

O script exige destino novo. A pasta gerada fica fora do versionamento. O [workflow Windows](../.github/workflows/windows.yml) usa o mesmo cliente e executa análise, testes e build; o pacote inclui a pasta completa de release, não apenas o EXE. Não remova DLLs nem a pasta data. O runtime Visual C++ pode ser necessário. Em caso de firewall, use IP manual e rede local confiável; não desabilite o firewall nem exponha a porta na internet.

## Aceite específico

- Build Windows x64 e widget tests no runner.
- Executar EXE em Windows 10/11 x64, verificar recursos e escala, teclado/mouse e seletor de arquivos.
- Descoberta/IP manual, confirmação da identidade, pareamento, reconexão, revogação e transferências com laboratório.
- Repetir com NexusConnect em Xbox físico: status, biblioteca, controle e recursos administrativos, conforme capacidades autorizadas.
- Só então publicar os resultados por versão de Windows, console e dashboard; investigar instalador, atualização assinada e rollback.

Estado inicial: workflow e documentação adicionados; não há build ou execução Windows confirmados nesta etapa.
