import 'dart:convert';
import 'store_discovery.dart';

List<StoreDiscoveryItem> parseCommunityCatalog(String raw,String provider){
  if(utf8.encode(raw).length>2*1024*1024||!{'omni360','godsend-local'}.contains(provider))throw const FormatException('Catálogo inválido');
  final doc=jsonDecode(raw);
  if(doc is! Map||doc['version']!=1||doc['provider_id']!=provider||doc['items'] is! List)throw const FormatException('Fonte inválida');
  final items=doc['items'] as List;
  if(items.length>4096)throw const FormatException('Catálogo grande demais');
  final ids=<String>{};
  return items.map((raw){
    if(raw is! Map||raw.length!=4||!raw.keys.toSet().containsAll({'item_id','title','kind','state'}))throw const FormatException('Metadados inválidos');
    final row=StoreDiscoveryItem.fromMap({...raw,'provider_id':provider,'installable':false});
    if(!ids.add(row.id)||(provider=='godsend-local'&&(row.kind!='xbox360'||row.state!='requires_pc')))throw const FormatException('Registro inválido');
    return row;
  }).toList(growable:false);
}
