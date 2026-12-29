import 'dart:io';

const accentNames=['Lima','Azul','Âmbar'];
class AppearanceStore{
  final Directory root;
  AppearanceStore(this.root);
  File get file=>File('${root.path}/nexus-accent-v1.txt');
  Future<String> read() async{
    if(!await file.exists())return accentNames.first;
    if(await file.length()>32)throw const FormatException('Preferência inválida');
    final value=(await file.readAsString()).trim();
    if(!accentNames.contains(value))throw const FormatException('Preferência inválida');
    return value;
  }
  Future<void> write(String value) async{
    if(!accentNames.contains(value))throw const FormatException('Preferência inválida');
    await root.create(recursive:true);
    final temp=File('${file.path}.tmp');
    try{await temp.writeAsString(value,flush:true);await temp.rename(file.path);}
    finally{if(await temp.exists())await temp.delete();}
  }
}
