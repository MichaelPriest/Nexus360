import 'dart:convert';
import 'package:file_selector/file_selector.dart';
import 'package:material_ui/material_ui.dart';
import 'nexus_ui.dart';
import 'title_update_review.dart';

class NexusTuReview extends StatefulWidget {
  final TuReview? initialReport;
  const NexusTuReview({super.key,this.initialReport});
  @override State<NexusTuReview> createState()=>_NexusTuReviewState();
}

class _NexusTuReviewState extends State<NexusTuReview> {
  TuReview? report;
  bool loading=false;
  String error='';
  int page=0;
  @override void initState(){super.initState();report=widget.initialReport;}
  Future<void> choose()async{
    if(loading)return;
    setState((){loading=true;error='';});
    try{
      final file=await openFile(acceptedTypeGroups:const [XTypeGroup(label:'Relatório de TUs',extensions:['json'],mimeTypes:['application/json'],uniformTypeIdentifiers:['public.json'])]);
      if(file==null)return;
      if(await file.length()>maxTuReportBytes)throw const FormatException('Limite excedido');
      final bytes=await file.openRead().fold<List<int>>([], (out,chunk){
        if(out.length+chunk.length>maxTuReportBytes)throw const FormatException('Limite excedido');
        return out..addAll(chunk);
      });
      final parsed=parseTuReview(utf8.decode(bytes));
      if(mounted)setState((){report=parsed;page=0;});
    }catch(_){if(mounted)setState(()=>error='Relatório inválido. Confira o formato nexus-tu-review-v1.');}
    finally{if(mounted)setState(()=>loading=false);}
  }
  @override Widget build(BuildContext context){
    final current=report;
    return NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('XboxUnity • Title Updates',style:TextStyle(fontSize:18,fontWeight:FontWeight.w800)),
      const SizedBox(height:6),
      const Text('Consulta offline. Importe um relatório de metadados; nenhum download ou instalação é permitido.'),
      const SizedBox(height:10),
      OutlinedButton.icon(onPressed:loading?null:choose,icon:const Icon(Icons.file_open),label:const Text('Importar relatório TU')),
      if(error.isNotEmpty)Text(error),
      if(current!=null)...[
        const SizedBox(height:8),
        Text('Title ID: ${current.titleId}'),
        Text('BaseVersion: ${current.baseVersion}'),
        Text('Media ID: ${current.mediaId??"Não informado"}'),
        const SizedBox(height:8),
        const NexusPill('Compatibilidade não verificada'),
        Text('${current.items.length} candidato(s)'),
        for(final item in current.items.skip(page*6).take(6)) Card(child:ListTile(
          title:Text('TU • versão ${item.version}'),
          subtitle:Text('ID ${item.id} • ${(item.size/1048576).toStringAsFixed(2)} MiB'),
          trailing:const Icon(Icons.info_outline),
        )),
        if(current.items.length>6)Wrap(spacing:8,children:[
          TextButton(onPressed:page>0?()=>setState(()=>page--):null,child:const Text('Anterior')),
          TextButton(onPressed:(page+1)*6<current.items.length?()=>setState(()=>page++):null,child:const Text('Próxima')),
        ]),
        TextButton(onPressed:loading?null:()=>setState((){report=null;page=0;error='';}),child:const Text('Limpar relatório')),
      ],
    ]));
  }
}
