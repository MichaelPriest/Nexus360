import 'dart:convert';
import 'dart:io';

/// Saved endpoints are address-book entries, never trusted sessions.
class ConsoleProfile {
  final String name,host;
  final int port;
  ConsoleProfile(String name,String host,this.port):name=name.trim(),host=host.trim(){
    if(this.name.isEmpty||this.name.length>48||
      this.name.runes.any((r)=>r<32||r==127)||InternetAddress.tryParse(this.host)==null||
      port<1||port>65535)throw const FormatException('Nome, IP ou porta inválidos');
  }
  String get endpoint=>'${host.contains(':')?'[$host]':host}:$port';
  Map<String,dynamic> toJson()=>{'name':name,'host':host,'port':port};
  factory ConsoleProfile.fromJson(dynamic value){
    if(value is! Map||value['name'] is! String||value['host'] is! String||value['port'] is! int){
      throw const FormatException('Perfil inválido');
    }
    return ConsoleProfile(value['name'] as String,value['host'] as String,value['port'] as int);
  }
}

class ProfileStore {
  static const maxProfiles=32;
  static const maxBytes=16384;
  final Directory root;
  ProfileStore(this.root);
  File get file=>File('${root.path}/nexus-console-profiles-v1.json');
  Future<List<ConsoleProfile>> read() async {
    if(!await file.exists())return [];
    if(await file.length()>maxBytes)throw const FormatException('Arquivo de perfis excede o limite');
    final value=jsonDecode(await file.readAsString());
    if(value is! List||value.length>maxProfiles)throw const FormatException('Lista de perfis inválida');
    final entries=value.map(ConsoleProfile.fromJson).toList();
    _validate(entries);
    return entries;
  }
  void _validate(List<ConsoleProfile> values){
    if(values.length>maxProfiles||values.map((e)=>e.endpoint).toSet().length!=values.length){
      throw const FormatException('Limite de perfis ou endereço duplicado');
    }
  }
  Future<void> write(List<ConsoleProfile> values) async {
    _validate(values);
    final data=jsonEncode(values.map((profile)=>profile.toJson()).toList());
    if(utf8.encode(data).length>maxBytes)throw const FormatException('Arquivo de perfis excede o limite');
    await root.create(recursive:true);
    final temp=File('${file.path}.tmp');
    try{
      await temp.writeAsString(data,flush:true);
      await temp.rename(file.path);
    }finally{
      if(await temp.exists())await temp.delete();
    }
  }
}
