String statusLabel(String key) {
  return const {
    'mode':'Modo de conexão', 'dashboard':'Dashboard', 'title':'Jogo atual',
    'cpu_c':'Temperatura CPU', 'gpu_c':'Temperatura GPU',
    'storage_bytes':'Armazenamento total', 'storage_free_bytes':'Armazenamento livre',
    'controller_count':'Controles conectados', 'language_id':'Idioma do sistema',
    'network_link':'Link de rede', 'hardware_verified':'Hardware homologado',
  }[key] ?? key;
}
String statusValue(String key, dynamic value) {
  if (value == null) return 'Não disponível';
  if (key == 'storage_bytes' || key == 'storage_free_bytes') {
    if (value is num && value >= 0 && value.isFinite) {
      return '${(value / 1073741824).toStringAsFixed(1)} GiB';
    }
    return 'Não disponível';
  }
  if (key == 'network_link') return value == true ? 'Ativo' : value == false ? 'Inativo' : 'Não disponível';
  if (key == 'hardware_verified') return value == true ? 'Sim' : 'Ainda não';
  if (key == 'language_id') {
    return const {1:'Inglês',2:'Japonês',3:'Alemão',4:'Francês',5:'Espanhol',
      6:'Italiano',7:'Coreano',8:'Chinês tradicional',9:'Português',10:'Chinês simplificado',
      11:'Polonês',12:'Russo'}[value] ?? 'Não disponível';
  }
  if (key == 'mode') return const {'cpp-host':'Laboratório C++ (PC)',
    'xsdk-lab':'Laboratório XSDK (experimental)','simulator':'Simulador'}[value] ?? value.toString();
  return value.toString();
}

String fileSizeLabel(dynamic size) {
  if (size is! num || !size.isFinite || size < 0) return 'Tamanho indisponível';
  if (size < 1024) return '${size.toInt()} B';
  if (size < 1048576) return '${(size / 1024).toStringAsFixed(1)} KiB';
  if (size < 1073741824) return '${(size / 1048576).toStringAsFixed(1)} MiB';
  return '${(size / 1073741824).toStringAsFixed(1)} GiB';
}
