import 'client.dart';

const discoveryKinds = {'xbox360','xbox','xbla','xblig','dlc','tu','homebrew','emulator','plugin','port'};
const discoveryStates = {'unverified','requires_pc','requires_assets','no_release'};
const discoveryPageSize = 50;
final _id = RegExp(r'^[A-Za-z0-9_-]{1,64}$');
final _control = RegExp(r'[\x00-\x1f\x7f]');

class StoreDiscoveryItem {
  final String provider, id, title, kind, state;
  const StoreDiscoveryItem._(this.provider,this.id,this.title,this.kind,this.state);

  factory StoreDiscoveryItem.fromMap(dynamic raw) {
    if(raw is! Map) throw const FormatException('Item inválido');
    final provider=raw['provider_id'], id=raw['item_id'], title=raw['title'];
    final kind=raw['kind'], state=raw['state'];
    if(provider is! String || !_id.hasMatch(provider) || id is! String || !_id.hasMatch(id) ||
        title is! String || title.trim().isEmpty || title.runes.length>200 || _control.hasMatch(title) ||
        kind is! String || !discoveryKinds.contains(kind) || state is! String || !discoveryStates.contains(state) ||
        raw['installable'] != false) {
      throw const FormatException('Metadados de descoberta inválidos');
    }
    return StoreDiscoveryItem._(provider,id,title,kind,state);
  }

  String get stateLabel => const {
    'unverified':'Aguardando verificação','requires_pc':'Requer computador',
    'requires_assets':'Requer arquivos originais','no_release':'Sem versão disponível',
  }[state]!;
  String get kindLabel => const {
    'xbox360':'Xbox 360','xbox':'Xbox original','xbla':'Arcade','xblig':'Indie',
    'dlc':'DLC','tu':'Atualização','homebrew':'Homebrew','emulator':'Emulador',
    'plugin':'Plugin','port':'Port',
  }[kind]!;
}

class StoreDiscoveryPage {
  final List<StoreDiscoveryItem> items;
  final int total, offset;
  final int? nextOffset;
  const StoreDiscoveryPage._(this.items,this.total,this.offset,this.nextOffset);

  factory StoreDiscoveryPage.fromMap(Map<String,dynamic> raw,{required int offset}) {
    final total=raw['total'], items=raw['items'], next=raw['next_offset'];
    if(offset<0 || offset>4096 || total is! int || total<0 || total>4096 ||
        items is! List || items.length>discoveryPageSize ||
        !raw.containsKey('next_offset')) {
      throw const FormatException('Página inválida');
    }
    final remaining=total-offset;
    final expected=remaining<=0?0:remaining>discoveryPageSize?discoveryPageSize:remaining;
    final expectedNext=offset+expected<total?offset+expected:null;
    if(items.length!=expected || next!=expectedNext || (next!=null && next is! int)){
      throw const FormatException('Paginação inconsistente');
    }
    final seen=<String>{};
    final validated=<StoreDiscoveryItem>[];
    for(final item in items){
      final row=StoreDiscoveryItem.fromMap(item);
      if(!seen.add('${row.provider}/${row.id}')) throw const FormatException('Item repetido');
      validated.add(row);
    }
    return StoreDiscoveryPage._(List<StoreDiscoveryItem>.unmodifiable(validated),total,offset,expectedNext);
  }
}

Future<StoreDiscoveryPage> fetchStoreDiscovery(NexusClient client,
    {int offset=0,String query='',String? kind,String? provider}) async {
  if(offset<0||offset>4096||query.runes.length>200||
     _control.hasMatch(query)||(kind!=null&&!discoveryKinds.contains(kind))||(provider!=null&&!_id.hasMatch(provider))){
    throw const FormatException('Filtro inválido');
  }
  final status=await client.request('GET','/v1/status');
  if(!capabilitiesOf(status).contains('store_discovery')){
    throw StateError('Descoberta da loja indisponível nesta sessão');
  }
  final result=await client.requestQuery('/v1/store/discovery',{
    'offset':offset.toString(),'limit':discoveryPageSize.toString(),
    if(query.trim().isNotEmpty)'q':query.trim(),if(kind!=null)'kind':kind,if(provider!=null)'provider':provider,
  });
  final page=StoreDiscoveryPage.fromMap(result,offset:offset);
  if(provider!=null&&page.items.any((row)=>row.provider!=provider))throw const FormatException('Fonte divergente');
  return page;
}
