# Inventário local (0.1.4)
O proprietário pode criar um arquivo UTF-8 chamado `nexus-catalog.tsv` no diretório dedicado do NexusLab. Ele não é obrigatório e **não é enviado ao GitHub**. Cada campo é separado por um TAB real:
```text
NEXUS-CATALOG-1
game	ABCDEF01	Jogo de exemplo
dashboard	painel-local	Painel próprio
plugin	modulo-local	Plugin de exemplo
```
Os exemplos são fictícios. O ID de jogo deve conter oito caracteres hexadecimais maiúsculos. Os demais IDs aceitam letras ASCII, números, hífen e underscore (1–32 caracteres). Nomes UTF-8 válidos de até 128 bytes; máximo 128 entradas e 24 KiB. ID único por tipo. Sem caminhos, comandos, URLs, credenciais, ou estado declarado de instalação. Manifesto inválido: nenhuma seção é publicada. Vazio com cabeçalho válido: seções vazias.
- Host: `nexus-tls 127.0.0.1 47360 cert.pem key.pem 47361 nexus-catalog.tsv`.
- NexusLab: arquivo opcional `game:/nexus-catalog.tsv`, carregado no início (adaptação fonte, ainda não compilada/testada no console).
- GET autenticado /v1/library, /v1/dashboards, /v1/plugins, quando anunciados pelo status. A resposta marca `source: owner_manifest` e `hardware_verified: false`. Não é inventário detectado automaticamente; não comprova que os itens estejam instalados.
- Nenhum arquivo do Xbox pode ser aberto, transferido ou executado pela API. Instalação, desinstalação, downloads e controle continuam desativados no host/lab.
