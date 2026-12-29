import 'package:material_ui/material_ui.dart';
import 'nexus_ui.dart';

/// Local presentation only; no launch or external artwork lookup.
class NexusLibrary extends StatelessWidget {
  final List<dynamic> items;
  final bool grid;
  final ValueChanged<bool> onLayout;
  const NexusLibrary({super.key,required this.items,required this.grid,required this.onLayout});
  String name(dynamic item)=>item is Map?(item['name']??'Sem nome').toString():item.toString();
  String? identifier(dynamic item)=>item is Map&&item['id']!=null?item['id'].toString():null;
  void showDetails(BuildContext context,dynamic item){
    showDialog<void>(context:context,builder:(ctx)=>AlertDialog(
      title:Text(name(item)),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[
        const Icon(Icons.sports_esports_outlined,color:nexusLime,size:48),
        const SizedBox(height:12),
        if(identifier(item)!=null)SelectableText('ID: ${identifier(item)}'),
        const SizedBox(height:8),
        const Text('Origem: manifesto do proprietário. Presença no console, capa e instalação não verificadas.'),
        const SizedBox(height:8),
        const Text('Execução pelo aplicativo ainda não disponível.',style:TextStyle(color:nexusMuted)),
      ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('Fechar'))]));
  }
  @override Widget build(BuildContext context)=>Column(
    crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Wrap(alignment:WrapAlignment.spaceBetween,crossAxisAlignment:WrapCrossAlignment.center,spacing:8,children:[
        Text('${items.length} jogos',style:const TextStyle(color:nexusMuted)),
        SegmentedButton<bool>(segments:const [
          ButtonSegment(value:true,icon:Icon(Icons.grid_view),label:Text('Grade')),
          ButtonSegment(value:false,icon:Icon(Icons.view_list),label:Text('Lista')),
        ],selected:{grid},showSelectedIcon:false,onSelectionChanged:(values)=>onLayout(values.first)),
      ]),
      const SizedBox(height:12),
      if(items.isEmpty)const NexusPanel(child:Text('Nenhum jogo encontrado.'))
      else if(!grid)
        for(final item in items)Padding(padding:const EdgeInsets.only(bottom:8),child:NexusPanel(
          padding:const EdgeInsets.all(4),child:Material(type:MaterialType.transparency,child:ListTile(
            leading:const Icon(Icons.sports_esports_outlined,color:nexusLime),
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
              Container(width:double.infinity,height:100,decoration:BoxDecoration(
                borderRadius:BorderRadius.circular(12),
                gradient:const LinearGradient(colors:[nexusSurfaceHigh,nexusBackground],
                  begin:Alignment.topLeft,end:Alignment.bottomRight)),
                child:const Center(child:Icon(Icons.sports_esports_outlined,size:42,color:nexusLime))),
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
