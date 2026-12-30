import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:file_selector/file_selector.dart';
import 'community_catalog.dart';
import 'store_discovery.dart';
import 'nexus_ui.dart';
import 'store_cover_ui.dart';

class NexusCommunityCatalog extends StatefulWidget{
  final List<StoreDiscoveryItem>? initialOmni;
  const NexusCommunityCatalog({super.key,this.initialOmni});
  @override State<NexusCommunityCatalog> createState()=>_NexusCommunityCatalogState();
}

class _NexusCommunityCatalogState extends State<NexusCommunityCatalog>{
  final search=TextEditingController();
  List<StoreDiscoveryItem> omni=[],godsend=[];
  bool local=false,loading=true,importing=false;
  int page=0;
  String error='';
  @override void initState(){super.initState();if(widget.initialOmni!=null){omni=widget.initialOmni!;loading=false;}else{loadOmni();}}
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
  @override void dispose(){search.dispose();super.dispose();}
  @override Widget build(BuildContext context){
    final items=(local?godsend:omni).where((item)=>item.title.toLowerCase().contains(search.text.trim().toLowerCase())).toList();
    final shown=items.skip(page*6).take(6);
    return NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('Catálogos da comunidade',style:TextStyle(fontSize:18,fontWeight:FontWeight.w800)),
      const SizedBox(height:8),
      Wrap(spacing:8,runSpacing:8,children:[
        ChoiceChip(label:Text('Omni360 • ${omni.length}'),selected:!local,onSelected:(_)=>setState((){local=false;page=0;search.clear();error='';})),
        ChoiceChip(label:Text('GODSend • ${godsend.length}'),selected:local,onSelected:(_)=>setState((){local=true;page=0;search.clear();error='';})),
      ]),
      const SizedBox(height:8),
      Text(local?'Biblioteca local importada do Aurora. Somente metadados; nenhuma oferta de download.':'Ports e homebrew • catálogo revisado • somente consulta'),
      if(local)...[
        const SizedBox(height:6),
        OutlinedButton.icon(onPressed:importing?null:importGodsend,icon:const Icon(Icons.file_open),label:const Text('Importar manifesto GODSend')),
        const Text('Use o conversor de content.db documentado no projeto.'),
      ],
      TextField(controller:search,onChanged:(_)=>setState(()=>page=0),maxLength:200,
        decoration:const InputDecoration(prefixIcon:Icon(Icons.search),hintText:'Buscar no catálogo')),
      if(loading&&!local)const Text('Carregando catálogo…'),
      if(error.isNotEmpty)Text(error),
      Text('${items.length} resultado(s)'),
      if(items.isEmpty&&!loading)const Text('Nenhum item neste catálogo.'),
      StoreCoverGrid(cards:[for(final item in shown) StoreCoverCard(
        key:ValueKey('${item.provider}/${item.id}'),provider:item.provider,id:item.id,title:item.title,
        subtitle:item.kindLabel,status:local?'Biblioteca local • consulta':item.stateLabel,
      )]),
      if(items.length>6)Wrap(spacing:8,children:[
        TextButton(onPressed:page>0?()=>setState(()=>page--):null,child:const Text('Anterior')),
        TextButton(onPressed:(page+1)*6<items.length?()=>setState(()=>page++):null,child:const Text('Próxima')),
      ]),
    ]));
  }
}
