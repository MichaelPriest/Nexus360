import 'package:material_ui/material_ui.dart';
import 'client.dart';
import 'nexus_ui.dart';
import 'store_discovery.dart';
import 'direct_store_ui.dart';
import 'community_catalog_ui.dart';
import 'store_cover_ui.dart';
import 'title_update_ui.dart';

class NexusDiscoveryView extends StatefulWidget {
  final NexusClient? client;
  final bool artworkEnabled;
  final Map<String,dynamic>? previewData;
  const NexusDiscoveryView({super.key,this.client,this.previewData,this.artworkEnabled=false});
  @override State<NexusDiscoveryView> createState()=>_NexusDiscoveryViewState();
}

class _NexusDiscoveryViewState extends State<NexusDiscoveryView> {
  final search=TextEditingController();
  StoreDiscoveryPage? page;
  bool busy=false;
  bool failed=false;
  String query='';
  String? kind;
  static const categories={'port':'Ports','homebrew':'Homebrew','emulator':'Emuladores',
    'plugin':'Plugins','xbox360':'Xbox 360','xbox':'Xbox original','xbla':'Arcade',
    'xblig':'Indie','dlc':'DLC','tu':'Atualizações'};
  bool get canLoad=>widget.client!=null&&!busy;

  @override void initState(){
    super.initState();
    if(widget.previewData!=null){
      try{page=StoreDiscoveryPage.fromMap(widget.previewData!,offset:0);}
      catch(_){failed=true;}
    }else if(widget.client!=null){
      load(0);
    }
  }
  Future<void> load(int offset) async {
    final client=widget.client;
    if(client==null||busy)return;
    setState((){busy=true;failed=false;});
    try{
      final result=await fetchStoreDiscovery(client,offset:offset,query:query,kind:kind);
      if(mounted)setState(()=>page=result);
    }catch(_){
      if(mounted)setState((){failed=true;page=null;});
    }finally{if(mounted)setState(()=>busy=false);}
  }
  void apply(){
    if(!canLoad)return;
    query=search.text.trim();
    load(0);
  }
  @override void dispose(){search.dispose();super.dispose();}

  @override Widget build(BuildContext context){
    final result=page;
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const NexusHeading('Nexus Store','Ports e homebrew'),
      if(widget.previewData==null)...[const SizedBox(height:12),const NexusDirectStore(),const SizedBox(height:12),NexusCommunityCatalog(client:widget.client,artworkEnabled:widget.artworkEnabled),const SizedBox(height:12),const NexusTuReview()],
      if(widget.client==null&&widget.previewData==null)const Padding(padding:EdgeInsets.only(top:12),child:Text('Conecte um serviço para consultar outros catálogos.')),
      if(widget.client!=null||widget.previewData!=null)...[
      const SizedBox(height:12),
      const Card(child:ListTile(leading:Icon(Icons.info_outline),
        title:Text('Ports e homebrew'),
        subtitle:Text('Metadados externos não comprovam compatibilidade. Nenhum item desta lista pode ser baixado ou instalado aqui.'))),
      const SizedBox(height:12),
      TextField(controller:search,enabled:canLoad,maxLength:200,
        decoration:const InputDecoration(prefixIcon:Icon(Icons.search),hintText:'Buscar título'),
        onSubmitted:(_)=>apply()),
      Wrap(spacing:8,runSpacing:6,children:[
        ChoiceChip(label:const Text('Todos'),selected:kind==null,onSelected:!canLoad?null:(_){kind=null;apply();}),
        for(final entry in categories.entries)
          ChoiceChip(label:Text(entry.value),selected:kind==entry.key,onSelected:!canLoad?null:(_){kind=entry.key;apply();}),
      ]),
      const SizedBox(height:12),
      OutlinedButton.icon(onPressed:canLoad?apply:null,icon:const Icon(Icons.search),label:const Text('Buscar / atualizar')),
      if(busy)const LinearProgressIndicator(),
      if(failed)const Text('Não foi possível carregar o catálogo de descoberta.'),
      if(result!=null&&!busy)...[
        const SizedBox(height:12),
        Text('${result.total} resultado(s)'),
        if(result.items.isEmpty)const Text('Nenhum item encontrado.'),
        StoreCoverGrid(cards:[for(final item in result.items)StoreCoverCard(
          key:ValueKey('${item.provider}/${item.id}'),provider:item.provider,id:item.id,title:item.title,
          subtitle:'${item.kindLabel} • ${item.provider}',status:item.stateLabel,
          editable:widget.previewData==null,
        )]),
        if(result.total>discoveryPageSize)Wrap(spacing:8,runSpacing:8,children:[
          TextButton(onPressed:canLoad&&result.offset>0?()=>load(result.offset-discoveryPageSize):null,
            child:const Text('Anterior')),
          TextButton(onPressed:canLoad&&result.nextOffset!=null?()=>load(result.nextOffset!):null,
            child:const Text('Próxima')),
        ]),
      ],
      ],
    ]);
  }
}
