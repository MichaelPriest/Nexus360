import 'dart:convert';
import 'dart:io';
import 'package:crypto/crypto.dart';

class DirectStoreItem {
  final String id,title,version,filename,digest;
  final Uri url;
  final int size;
  final bool requiresAssets;
  const DirectStoreItem(this.id,this.title,this.version,this.filename,this.digest,this.url,this.size,this.requiresAssets);
}

bool permittedPublicUrl(Uri url,{required bool first}) =>
    url.scheme=='https' && url.port==443 && url.userInfo.isEmpty && !url.hasFragment &&
    (first ? url.host=='github.com' && !url.hasQuery && url.path.contains('/releases/download/')
           : url.host=='release-assets.githubusercontent.com');

List<DirectStoreItem> parseDirectStore(String raw){
  final doc=jsonDecode(raw);
  if(doc is! Map || doc['version']!=1 || doc['items'] is! List)throw const FormatException('Catálogo inválido');
  final entries=doc['items'] as List;
  if(entries.isEmpty||entries.length>32)throw const FormatException('Catálogo inválido');
  final ids=<String>{};
  return entries.map((item){
    if(item is! Map)throw const FormatException('Item inválido');
    final id=item['id'],title=item['title'],version=item['version'],name=item['filename'],
      digest=item['sha256'],urlString=item['url'],size=item['size_bytes'],assets=item['requires_assets'];
    if(id is! String||!RegExp(r'^[a-z0-9.-]{1,96}$').hasMatch(id)||!ids.add(id)||
      title is! String||title.isEmpty||title.length>200||version is! String||version.isEmpty||
      name is! String||!RegExp(r'^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,123}\.zip$').hasMatch(name)||
      digest is! String||!RegExp(r'^[0-9a-f]{64}$').hasMatch(digest)||urlString is! String||
      size is! int||size<=0||size>32*1024*1024||assets is! bool)throw const FormatException('Item inválido');
    final url=Uri.parse(urlString);
    if(!permittedPublicUrl(url,first:true)||url.pathSegments.last!=name)throw const FormatException('Origem inválida');
    return DirectStoreItem(id,title,version,name,digest,url,size,assets);
  }).toList(growable:false);
}

/// Writes into a new uniquely named private directory; no existing file is overwritten.
/// Testable stream boundary: no network is needed to exercise size/hash/cancel checks.
Future<File> savePublicPackage(Directory base,DirectStoreItem item,Stream<List<int>> bytes,
    {required bool Function() cancelled,required void Function(int,int) progress}) async{
  if(!RegExp(r'^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,123}\.zip$').hasMatch(item.filename)||
    item.size<=0||item.size>32*1024*1024||!RegExp(r'^[0-9a-f]{64}$').hasMatch(item.digest))
    throw const FormatException('Metadados inválidos');
  final root=Directory('${base.path}${Platform.pathSeparator}nexus-public-downloads');
  final kind=await FileSystemEntity.type(root.path,followLinks:false);
  if(kind==FileSystemEntityType.notFound){await root.create();}
  else if(kind!=FileSystemEntityType.directory){throw const FileSystemException('Pasta inválida');}
  // Each published package occupies a unique directory. Bound even abandoned partials.
  var count=0;
  await for(final _ in root.list(followLinks:false)){if(++count>=16)throw const FileSystemException('Limite de 16 downloads locais');}
  if(cancelled())throw const FormatException('Cancelado');
  final folder=await root.createTemp('package-');
  final part=File('${folder.path}${Platform.pathSeparator}payload.part');
  RandomAccessFile? sink;
  var published=false;
  var received=0;
  try{
    sink=await part.open(mode:FileMode.write);
    progress(0,item.size);
    await for(final chunk in bytes.timeout(const Duration(seconds:30))){
      if(cancelled())throw const FormatException('Cancelado');
      received+=chunk.length;
      if(received>item.size)throw const FormatException('Tamanho excedido');
      await sink.writeFrom(chunk);
      progress(received,item.size);
    }
    await sink.flush();await sink.close();sink=null;
    if(cancelled()||received!=item.size||
      (await sha256.bind(part.openRead()).first).toString()!=item.digest)throw const FormatException('Download cancelado ou integridade divergente');
    if(cancelled())throw const FormatException('Cancelado');
    final target='${folder.path}${Platform.pathSeparator}${item.filename}';
    if(await FileSystemEntity.type(target,followLinks:false)!=FileSystemEntityType.notFound)throw const FileSystemException('Destino já existe');
    final file=await part.rename(target);
    published=true;
    return file;
  }finally{
    await sink?.close();
    if(!published){await folder.delete(recursive:true);}
  }
}

Future<File> downloadPublicPackage(Directory base,DirectStoreItem item,
    {required bool Function() cancelled,required void Function(int,int) progress}) async{
  // Default public CA validation; do not share certificate pin or credentials with LAN.
  final http=HttpClient()..connectionTimeout=const Duration(seconds:15)
    ..autoUncompress=false..findProxy=(_)=>'DIRECT';
  try{
    var url=item.url;
    if(!permittedPublicUrl(url,first:true))throw const FormatException('Origem inválida');
    for(var hop=0;hop<2;hop++){
      if(cancelled())throw const FormatException('Cancelado');
      final request=await http.getUrl(url).timeout(const Duration(seconds:20));
      request.followRedirects=false;
      request.headers.set(HttpHeaders.acceptEncodingHeader,'identity');
      final response=await request.close().timeout(const Duration(seconds:30));
      if(hop==0&&[301,302,303,307,308].contains(response.statusCode)){
        final target=response.headers.value(HttpHeaders.locationHeader);
        await response.listen((_){ }).cancel();
        if(target==null)throw const FormatException('Redirecionamento ausente');
        url=url.resolve(target);
        if(!permittedPublicUrl(url,first:false))throw const FormatException('Redirecionamento bloqueado');
        continue;
      }
      if(response.statusCode!=200||(response.contentLength>=0&&response.contentLength!=item.size))
        throw const FormatException('Resposta incompatível');
      return await savePublicPackage(base,item,response,cancelled:cancelled,progress:progress);
    }
    throw const FormatException('Redirecionamento inválido');
  }finally{http.close(force:true);}
}
