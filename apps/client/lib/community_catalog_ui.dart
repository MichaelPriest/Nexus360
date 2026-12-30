import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:file_selector/file_selector.dart';
import 'client.dart';
import 'community_catalog.dart';
import 'store_discovery.dart';
import 'nexus_ui.dart';
import 'store_cover_ui.dart';

class NexusCommunityCatalog extends StatefulWidget{
  final List<StoreDiscoveryItem>? initialOmni;
  final NexusClient? client;
  final bool artworkEnabled;
  const NexusCommunityCatalog({super.key,this.initialOmni,this.client,this.artworkEnabled=false});
  @override State<NexusCommunityCatalog> createState()=>_NexusCommunityCatalogState();
}

class _NexusCommunityCatalogState extends State<NexusCommunityCatalog>{
  final search=TextEditingController();
  List<StoreDiscoveryItem> omni=[],godsend=[];
  final remote=<String,StoreDiscoveryPage>{};
  final failed=<String>{};
  final loadingSources=<String>{};
  String source='omni360';
  bool loading=true,importing=false,advanced=false;
  int page=0,revision=0;
  String error='';
  @override void initState(){super.initState();if(widget.initialOmni!=null){omni=widget.initialOmni!;loading=false;}else{loadOmni();}refreshSources();}
  @override void didUpdateWidget(NexusCommunityCatalog old){
    super.didUpdateWidget(old);
    if(old.client!=widget.client){revision++;remote.clear();failed.clear();loadingSources.clear();page=0;refreshSources();}
  }
  void refreshSources(){
    if(widget.client==null)return;
    for(final provider in ['godsend-local','godstix']){loadRemote(provider,0);}
  }
  Future<void> loadRemote(String provider,int offset)async{
    final client=widget.client;
    if(client==null||loadingSources.contains(provider))return;
    final generation=revision;
    setState((){loadingSources.add(provider);failed.remove(provider);});
    try{
      final result=await fetchStoreDiscovery(client,offset:offset,provider:provider);
      if(mounted&&revision==generation)setState(()=>remote[provider]=result);
    }catch(_){if(mounted&&revision==generation)setState(()=>failed.add(provider));}
    finally{if(mounted&&revision==generation)setState(()=>loadingSources.remove(provider));}
  }
  Future<void> loadOmni()async{
    try{
      final rows=parseCommunityCatalog(await rootBundle.loadString('assets/omni360-discovery.json'),'omni360');
      if(mounted)setState(()=>omni=rows);
    }catch(_){if(mounted)setState(()=>error='Catálogo Omni360 indisponível.');}
    finally{if(mounted)setState(()=>loading=false);}
  }
  Future<void> importGodsend()async{
    if(importing)return;
    setState((){importing=true;error='';});
    try{
      final file=await openFile(acceptedTypeGroups:[const XTypeGroup(label:'Manifesto GODSend',extensions:['json'])]);
      if(file==null)return;
      if(await file.length()>2*1024*1024)throw const FormatException('Limite excedido');
      final items=parseCommunityCatalog(await file.readAsString(),'godsend-local');
      if(mounted)setState((){godsend=items;page=0;search.clear();});
    }catch(_){if(mounted)setState(()=>error='Manifesto GODSend inválido.');}
    finally{if(mounted)setState(()=>importing=false);}
  }
  void select(String value)=>setState((){source=value;page=0;search.clear();error='';advanced=false;});
  int? count(String provider){final n=remote[provider]?.total;return provider=='godsend-local'&&godsend.isNotEmpty&&(n==null||n==0)?godsend.length:n;}
  String label(String name,String provider)=>'$name • ${count(provider)??"—"}';
  @override void dispose(){search.dispose();super.dispose();}
  @override Widget build(BuildContext context){
    final current=remote[source];
    final useRemote=source!='omni360'&&current!=null&&current.total>0;
    final local=source=='godsend-local';
    final base=source=='omni360'?omni:current!=null&&useRemote?current.items:local?godsend:<StoreDiscoveryItem>[];
    final items=base.where((item)=>item.title.toLowerCase().contains(search.text.trim().toLowerCase())).toList();
    final shown=items.skip(page*6).take(6);
    return NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('Catálogos da comunidade',style:TextStyle(fontSize:18,fontWeight:FontWeight.w800)),
      const SizedBox(height:8),
      Wrap(spacing:8,runSpacing:8,children:[
        ChoiceChip(label:Text('Omni360 • ${omni.length}'),selected:source=='omni360',onSelected:(_)=>select('omni360')),
        ChoiceChip(label:Text(label('GODSend','godsend-local')),selected:local,onSelected:(_)=>select('godsend-local')),
        ChoiceChip(label:Text(label('GODStix','godstix')),selected:source=='godstix',onSelected:(_)=>select('godstix')),
      ]),
      const SizedBox(height:8),
      Text(source=='omni360'?'Ports e homebrew • catálogo embarcado • somente consulta':local?'Biblioteca GODSend anunciada pela sessão.':'GODStix • catálogo de metadados anunciado pela sessão; API direta não verificada.'),
      if(source!='omni360')...[
        if(widget.client==null)const Text('Disponível quando um serviço autenticado anunciar esta fonte.'),
        if(loadingSources.contains(source))const Text('Consultando fonte…'),
        if(failed.contains(source))const Text('Fonte indisponível.'),
        if(current!=null&&current.total==0)const Text('Nenhum catálogo anunciado para esta fonte.'),
        if(widget.client!=null)TextButton(onPressed:loadingSources.contains(source)?null:()=>loadRemote(source,0),child:const Text('Atualizar fonte')),
      ],
      if(local)...[
        TextButton(onPressed:()=>setState(()=>advanced=!advanced),child:Text(advanced?'Ocultar opções locais':'Opções locais')),
        if(advanced)OutlinedButton.icon(onPressed:importing?null:importGodsend,icon:const Icon(Icons.file_open),label:const Text('Importar manifesto GODSend')),
      ],
      TextField(controller:search,onChanged:(_)=>setState(()=>page=0),maxLength:200,
        decoration:InputDecoration(prefixIcon:const Icon(Icons.search),hintText:useRemote?'Buscar nesta página':'Buscar no catálogo')),
      if(loading&&source=='omni360')const Text('Carregando catálogo…'),
      if(error.isNotEmpty)Text(error),
      Text(current!=null&&useRemote?'${current.total} resultado(s) na fonte':'${items.length} resultado(s)'),
      if(items.isEmpty&&!loading)const Text('Nenhum item neste catálogo.'),
      StoreCoverGrid(cards:[for(final item in shown) StoreCoverCard(
        key:ValueKey('${item.provider}/${item.id}'),provider:item.provider,id:item.id,title:item.title,
        artworkClient:widget.artworkEnabled?widget.client:null,subtitle:item.kindLabel,status:local?'Biblioteca local • consulta':item.stateLabel,
      )]),
      if(items.length>6)Wrap(spacing:8,children:[
        TextButton(onPressed:page>0?()=>setState(()=>page--):null,child:const Text('Anterior')),
        TextButton(onPressed:(page+1)*6<items.length?()=>setState(()=>page++):null,child:const Text('Próxima')),
      ]),
      if(current!=null&&useRemote&&current.total>discoveryPageSize)Wrap(spacing:8,children:[
        TextButton(onPressed:current.offset>0&&!loadingSources.contains(source)?(){setState(()=>page=0);loadRemote(source,current.offset-discoveryPageSize);}:null,child:const Text('Página da fonte anterior')),
        TextButton(onPressed:current.nextOffset!=null&&!loadingSources.contains(source)?(){setState(()=>page=0);loadRemote(source,current.nextOffset!);}:null,child:const Text('Próxima página da fonte')),
      ]),
    ]));
  }
}
