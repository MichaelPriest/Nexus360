import 'dart:typed_data';
import 'package:crypto/crypto.dart';
import 'client.dart';

final _identity=RegExp(r'^[A-Za-z0-9_-]{1,64}$');
final _hex=RegExp(r'^[0-9a-f]+$');
const maxRemoteArtwork=96*1024;

Uint8List parseRemoteArtwork(Map<String,dynamic> raw,String provider,String item){
  final data=raw['data_hex'], digest=raw['sha256'];
  if(raw.length!=5||raw['provider_id']!=provider||raw['item_id']!=item||raw['format']!='png'||
     data is! String||data.length<66||data.length>maxRemoteArtwork*2||data.length.isOdd||!_hex.hasMatch(data)||
     digest is! String||digest.length!=64||!_hex.hasMatch(digest))throw const FormatException('Capa remota inválida');
  final bytes=Uint8List(data.length~/2);
  for(var i=0;i<bytes.length;i++){bytes[i]=int.parse(data.substring(i*2,i*2+2),radix:16);}
  const signature=[137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82];
  for(var i=0;i<signature.length;i++){if(bytes[i]!=signature[i])throw const FormatException('PNG inválido');}
  final view=ByteData.sublistView(bytes);
  final w=view.getUint32(16),h=view.getUint32(20);
  if(w<1||h<1||w>320||h>440||sha256.convert(bytes).toString()!=digest)throw const FormatException('Capa remota não conferida');
  return bytes;
}

Future<Uint8List> fetchRemoteArtwork(NexusClient client,String provider,String item)async{
  if(!_identity.hasMatch(provider)||!_identity.hasMatch(item))throw const FormatException('Identidade inválida');
  if(!capabilitiesOf(await client.request('GET','/v1/status')).contains('store_artwork'))throw StateError('Capa indisponível');
  final raw=await client.requestQuery('/v1/store/artwork',{'provider':provider,'item':item});
  return parseRemoteArtwork(raw,provider,item);
}
