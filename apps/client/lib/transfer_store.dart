import 'dart:convert';
import 'dart:io';
import 'package:crypto/crypto.dart';
import 'client.dart';

class TransferPaused implements Exception {
  const TransferPaused();
  @override String toString()=>'Transferência pausada';
}

class TransferRecord {
  final String key,name,digest;
  final int size,received;
  final bool complete;
  final String? path;
  const TransferRecord(this.key,this.name,this.digest,this.size,this.received,this.complete,this.path);
}

typedef ChunkRequest = Future<Map<String,dynamic>> Function(int id,int offset);

/// Private app storage. No tokens, raw host addresses or arbitrary remote paths are stored.
class TransferStore {
  final Directory base;
  final Set<String> _active={};
  TransferStore(this.base);
  static final _keyPattern=RegExp(r'^[0-9a-f]{64}$');
  static String keyFor(String pin,DownloadOffer offer) {
    if(!_keyPattern.hasMatch(pin))throw const FormatException('Identidade inválida');
    return sha256.convert(utf8.encode('$pin:${offer.digest}:${offer.size}')).toString();
  }
  String _join(String a,String b)=>'$a${Platform.pathSeparator}$b';
  Directory get _root=>Directory(_join(base.path,'nexus-transfers-v1'));
  Future<void> _directory(Directory dir) async {
    final kind=await FileSystemEntity.type(dir.path,followLinks:false);
    if(kind==FileSystemEntityType.notFound){await dir.create();return;}
    if(kind!=FileSystemEntityType.directory)throw const FileSystemException('Diretório local inválido');
  }
  Future<bool> _regular(File f) async {
    final kind=await FileSystemEntity.type(f.path,followLinks:false);
    if(kind==FileSystemEntityType.notFound)return false;
    if(kind!=FileSystemEntityType.file)throw const FileSystemException('Arquivo local inválido');
    return true;
  }
  Future<Map<String,dynamic>?> _metadata(File f) async {
    if(!await _regular(f))return null;
    if(await f.length()>4096)throw const FormatException('Metadados locais excedem limite');
    final value=jsonDecode(await f.readAsString());
    if(value is! Map<String,dynamic>)throw const FormatException('Metadados locais inválidos');
    return value;
  }
  Future<void> _writeMetadata(File meta,DownloadOffer offer,String key) async {
    final existing=await _metadata(meta);
    if(existing!=null){
      if(existing['key']!=key||existing['digest']!=offer.digest||existing['size']!=offer.size) {
        throw const FormatException('Metadados da transferência divergentes');
      }
      return;
    }
    final tmp=File('${meta.path}.tmp');
    if(await _regular(tmp))await tmp.delete();
    await tmp.writeAsString(jsonEncode({'key':key,'name':offer.name,'digest':offer.digest,'size':offer.size}),flush:true);
    await tmp.rename(meta.path);
  }
  Future<File> receive(NexusClient client,DownloadOffer offer,
      {void Function(int,int)? progress,bool Function()? paused}) =>
      receiveUsing(client.pin,offer,(id,offset)=>client.request('GET','/v1/downloads/$id/$offset'),
        progress:progress,paused:paused);

  /// Re-select an offer from the same authenticated certificate and digest to resume.
  /// The final digest is always checked over the entire file including prior blocks.
  Future<File> receiveUsing(String pin,DownloadOffer offer,ChunkRequest request,
      {void Function(int,int)? progress,bool Function()? paused}) async {
    final key=keyFor(pin,offer);
    if(!_active.add(key))throw StateError('Transferência já em andamento');
    RandomAccessFile? handle;
    File? part;
    try {
      await _directory(_root);
      final folder=Directory(_join(_root.path,key));
      await _directory(folder);
      final meta=File(_join(folder.path,'meta.json'));
      await _writeMetadata(meta,offer,key);
      final finalFile=File(_join(folder.path,'payload.bin'));
      final partial=File(_join(folder.path,'payload.part'));
      part=partial;
      if(await _regular(finalFile)){
        if(await finalFile.length()!=offer.size||
           (await sha256.bind(finalFile.openRead()).first).toString()!=offer.digest) {
          throw const FormatException('Arquivo final local divergente');
        }
        progress?.call(offer.size,offer.size);
        return finalFile;
      }
      final existing=await _regular(partial)?await partial.length():0;
      if(existing>offer.size)throw const FormatException('Parcial excede tamanho anunciado');
      var offset=existing==offer.size?existing:existing-(existing%DownloadOffer.chunkBytes);
      // Append mode preserves the existing file; incomplete blocks are truncated.
      handle=await partial.open(mode:FileMode.append);
      await handle.truncate(offset);
      await handle.setPosition(offset);
      progress?.call(offset,offer.size);
      while(offset<offer.size){
        if(paused?.call()==true)throw const TransferPaused();
        final reply=await request(offer.id,offset);
        final raw=reply['data_hex'];
        final remaining=offer.size-offset;
        final count=remaining<DownloadOffer.chunkBytes?remaining:DownloadOffer.chunkBytes;
        if(reply['id']!=offer.id||reply['offset']!=offset||raw is! String||
            raw.length!=count*2||!RegExp(r'^[0-9a-f]+$').hasMatch(raw)){
          throw const FormatException('Bloco de download inválido');
        }
        if(paused?.call()==true)throw const TransferPaused();
        await handle.writeFrom(List<int>.generate(count,(i)=>int.parse(raw.substring(i*2,i*2+2),radix:16)));
        await handle.flush();
        offset+=count;
        progress?.call(offset,offer.size);
      }
      await handle.close();handle=null;
      if(paused?.call()==true)throw const TransferPaused();
      if(await partial.length()!=offer.size||
         (await sha256.bind(partial.openRead()).first).toString()!=offer.digest) {
        throw const FormatException('SHA-256 divergente');
      }
      if(paused?.call()==true)throw const TransferPaused();
      return await partial.rename(finalFile.path);
    } on FormatException {
      // Invalid protocol or hash: never resume possibly corrupted content.
      await handle?.close();handle=null;
      if(part!=null&&await _regular(part))await part.delete();
      rethrow;
    } finally {
      try{await handle?.close();}finally{_active.remove(key);}
    }
  }

  /// Bounded scan of only this application's own transfer directories.
  /// Complete means previously verified, not a new signature or disk integrity audit.
  Future<List<TransferRecord>> history() async {
    await _directory(_root);
    final entries=<TransferRecord>[];
    var examined=0;
    await for(final entity in _root.list(followLinks:false)){
      if(++examined>128)break;
      if(entity is! Directory)continue;
      final key=entity.path.split(Platform.pathSeparator).last;
      if(!_keyPattern.hasMatch(key))continue;
      try{
        final m=await _metadata(File(_join(entity.path,'meta.json')));
        if(m==null||m['key']!=key)continue;
        final offer=DownloadOffer.fromMap({'id':1,'name':m['name'],'sha256':m['digest'],'size_bytes':m['size']});
        final target=File(_join(entity.path,'payload.bin'));
        final part=File(_join(entity.path,'payload.part'));
        final complete=await _regular(target);
        final received=complete?await target.length():await _regular(part)?await part.length():0;
        if(received>offer.size||(complete&&received!=offer.size))continue;
        entries.add(TransferRecord(key,offer.name,offer.digest,offer.size,received,complete,complete?target.path:null));
      } on FormatException {continue;} on FileSystemException {continue;}
    }
    entries.sort((a,b)=>a.name.toLowerCase().compareTo(b.name.toLowerCase()));
    return entries;
  }
}
