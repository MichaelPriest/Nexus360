import 'package:material_ui/material_ui.dart';
import 'nexus_ui.dart';
import 'dart:typed_data';
import 'package:path_provider/path_provider.dart';
import 'cover_store.dart';
import 'cover_ui.dart';

/// Local presentation only; no launch or external artwork lookup.
class NexusLibrary extends StatefulWidget {
  final List<dynamic> items;
  final bool grid;
  final ValueChanged<bool> onLayout;
  final bool coversEnabled;
  const NexusLibrary({super.key,required this.items,required this.grid,required this.onLayout,this.coversEnabled=false});
  @override State<NexusLibrary> createState()=>_NexusLibraryState();
}
class _NexusLibraryState extends State<NexusLibrary>{
  List<dynamic> get items=>widget.items;
  bool get grid=>widget.grid;
  final Map<String,Future<Uint8List?>> cache={};
  Future<CoverStore?>? store;
  @override void initState(){super.initState();if(widget.coversEnabled)store=openStore();}
  Future<CoverStore?> openStore() async{
    try{return CoverStore(await getApplicationDocumentsDirectory());}catch(_){return null;}
  }
  Future<Uint8List?>? cover(String? id){
    if(id==null||!CoverStore.validId(id)||store==null)return null;
    return cache.putIfAbsent(id,()async{try{return await (await store!)?.read(id);}catch(_){return null;}});
  }
  String name(dynamic item)=>item is Map?(item['name']??'Sem nome').toString():item.toString();
  String? identifier(dynamic item)=>item is Map&&item['id']!=null?item['id'].toString():null;
  Future<void> showDetails(BuildContext context,dynamic item) async{
    final id=identifier(item);
    final local=store==null?null:await store!;
    if(!context.mounted)return;
    await showDialog<void>(context:context,barrierDismissible:false,builder:(ctx)=>NexusGameDetails(name:name(item),id:id,store:local));
    if(mounted)setState(()=>cache.remove(id));
  }
  @override Widget build(BuildContext context)=>Column(
    crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Wrap(alignment:WrapAlignment.spaceBetween,crossAxisAlignment:WrapCrossAlignment.center,spacing:8,children:[
        Text('${items.length} jogos',style:const TextStyle(color:nexusMuted)),
        SegmentedButton<bool>(segments:const [
          ButtonSegment(value:true,icon:Icon(Icons.grid_view),label:Text('Grade')),
          ButtonSegment(value:false,icon:Icon(Icons.view_list),label:Text('Lista')),
        ],selected:{grid},showSelectedIcon:false,onSelectionChanged:(values)=>widget.onLayout(values.first)),
      ]),
      const SizedBox(height:12),
      if(items.isEmpty)const NexusPanel(child:Text('Nenhum jogo encontrado.'))
      else if(!grid)
        for(final item in items)Padding(padding:const EdgeInsets.only(bottom:8),child:NexusPanel(
          padding:const EdgeInsets.all(4),child:Material(type:MaterialType.transparency,child:ListTile(
            leading:Icon(Icons.sports_esports_outlined,color:nexusAccent(context)),
            title:Text(name(item)),subtitle:identifier(item)==null?null:Text('ID: ${identifier(item)}'),
            onTap:()=>showDetails(context,item),trailing:const Icon(Icons.chevron_right),
          )),
        ))
      else LayoutBuilder(builder:(context,c){
        final count=c.maxWidth>=850?4:c.maxWidth>=520?3:c.maxWidth>=270?2:1;
        final width=(c.maxWidth-(count-1)*12)/count;
        return Wrap(spacing:12,runSpacing:12,children:[
          for(final item in items)SizedBox(width:width,child:NexusPanel(
            padding:const EdgeInsets.all(10),child:Material(type:MaterialType.transparency,child:InkWell(
            borderRadius:BorderRadius.circular(12),onTap:()=>showDetails(context,item),
            child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
              NexusCover(artwork:cover(identifier(item))),
              const SizedBox(height:10),
              SizedBox(height:50,child:Text(name(item),maxLines:2,overflow:TextOverflow.ellipsis,
                style:const TextStyle(fontSize:15,fontWeight:FontWeight.w700))),
              if(identifier(item)!=null)Text('ID: ${identifier(item)}',maxLines:1,overflow:TextOverflow.ellipsis,
                style:const TextStyle(color:nexusMuted,fontSize:11)),
            ]))),
          )),
        ]);
      }),
    ]);
}

class NexusTransferSummary extends StatelessWidget {
  final int available,selected,done,total;
  final bool running;
  final double? progress;
  const NexusTransferSummary({super.key,required this.available,required this.selected,
    required this.done,required this.total,required this.running,this.progress});
  @override Widget build(BuildContext context)=>NexusPanel(
    highlighted:running,child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      const Text('Central de transferências',style:TextStyle(fontSize:19,fontWeight:FontWeight.w800)),
      const SizedBox(height:12),
      Wrap(spacing:8,runSpacing:8,children:[
        NexusPill('$available disponíveis'),
        NexusPill('$selected selecionados',positive:selected>0),
      ]),
      if(running)...[
        const SizedBox(height:16),
        LinearProgressIndicator(value:progress),
        const SizedBox(height:8),
        Text('Fila: $done de $total concluídos'),
      ],
    ]));
}
