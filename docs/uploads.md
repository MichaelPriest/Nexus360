# Envio controlado de arquivos — 0.1.8
Laboratório Linux **não Xbox**. O operador habilita explicitamente uma caixa de entrada privada local, de sua propriedade, sem permissões de grupo/outros:
```sh
mkdir -m 700 inbox
nexus-tls 127.0.0.1 47360 cert.pem key.pem --inbox inbox
```
Não escolha diretório de sistema, jogos, plugins, dashboard, saves ou arquivos de identidade. O modo padrão não permite envio. A opção concede a qualquer sessão pareada do host o direito limitado de enviar à caixa; escopos separados por dispositivo ainda não existem. A pasta de metadados e ofertas de download não concede escrita.
- Uma transferência ativa por processo, máximo 1 MiB por arquivo e oito conclusões por execução; não há quota persistente entre reinicializações. Limite de bloco 1536 bytes devido ao contrato HTTP pequeno. O nome original **não é transmitido**; arquivo final `SHA256.bin`, modo privado. Não abre, descompacta, carrega ou executa conteúdo.
- POST /v1/uploads/start com manifest no formato sha256-tamanho decimal; POST /v1/uploads/chunk/OFFSET com data hexadecimal minúscula; POST /v1/uploads/finish com objeto vazio; POST /v1/uploads/abort com objeto vazio. Todos autenticados via TLS; ativação anunciada em capabilities=uploads. Chunks fora de ordem, tamanho inválido, hash divergente, destinos existentes ou falhas de IO são recusados.
- O host retém descritor da pasta, grava em arquivo temporário exclusivo e verifica hash e tamanho. Publicação por hardlink atômico sem sobrescrever destino, seguida de remoção da parcial. Aborto, logout e expiração limpam a parcial; 60 segundos de ociosidade e 10 minutos totais. Interrupção abrupta (energia/SIGKILL) pode deixar arquivos ocultos de staging: revisar manualmente no PC após parar serviço. Não promete durabilidade após perda abrupta de energia.
- O app abre o seletor de arquivos, mostra nome/tamanho/destino e solicita confirmação antes do envio. Se a confirmação final da rede se perder após a publicação, o estado pode ser incerto: conferir SHA256.bin na caixa local. Não há retomada de upload nem envio ao Xbox.
- Testes host reais cobrem transferência, acesso não autorizado, ordem/tamanho, integridade, cancelamento, logout e colisão sem sobrescrita. Smoke Flutter-to-C++ incluído no CI. A confirmação do SHA-256 não autentica assinatura digital.
