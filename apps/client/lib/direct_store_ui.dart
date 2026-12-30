import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:path_provider/path_provider.dart';
import 'direct_store.dart';
import 'store_cover_ui.dart';

class NexusDirectStore extends StatefulWidget{
  const NexusDirectStore({super.key});
  @override State<NexusDirectStore> createState()=>_NexusDirectStoreState();
}
class _NexusDirectStoreState extends State<NexusDirectStore>{
  late final Future<List<DirectStoreItem>> catalog;
  bool active=false,cancelled=false;
  double progress=0;
  String notice='';
  @override void initState(){
    super.initState();
    catalog=rootBundle.loadString('assets/direct-store.json').then(parseDirectStore);
  }
  Future<void> download(DirectStoreItem item)async{
    if(active)return;
    setState((){active=true;cancelled=false;progress=0;notice='';});
    try{
      final file=await downloadPublicPackage(await getApplicationDocumentsDirectory(),item,
        cancelled:()=>cancelled||!mounted,progress:(done,total){
          if(mounted)setState(()=>progress=done/total);
        });
      if(mounted)setState(()=>notice='SHA-256 conferido. Salvo em: ${file.path}');
    }catch(_){
      if(mounted)setState(()=>notice=cancelled?'Transferência cancelada.':'Falha no download ou na verificação. Nenhum arquivo publicado.');
    }finally{if(mounted)setState(()=>active=false);}
  }
  @override void dispose(){cancelled=true;super.dispose();}
  @override Widget build(BuildContext context)=>Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
    const Text('Downloads neste dispositivo',style:TextStyle(fontSize:18,fontWeight:FontWeight.w800)),
    const Text('Não precisa conectar o Xbox. Arquivos ZIP ficam na área privada do aplicativo.'),
    const SizedBox(height:8),
    FutureBuilder<List<DirectStoreItem>>(future:catalog,builder:(ctx,snapshot){
      if(snapshot.hasError)return const Text('Catálogo público indisponível.');
      if(!snapshot.hasData)return const Text('Carregando catálogo público…');
      return Column(children:[for(final item in snapshot.data!) Card(child:Padding(
        padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
          Row(crossAxisAlignment:CrossAxisAlignment.start,children:[
            SizedBox(width:104,child:StoreArtwork(provider:'public',id:item.id,title:item.title)),
            const SizedBox(width:12),
            Expanded(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
              Text(item.title,style:const TextStyle(fontWeight:FontWeight.w800)),
              Text('Versão ${item.version} • ${(item.size/1048576).toStringAsFixed(1)} MiB • ZIP'),
              if(item.requiresAssets)const Text('Requer arquivos originais, não incluídos.'),
              const Text('GitHub do autor • execução não homologada'),
            ])),
          ]),
          const SizedBox(height:8),
          FilledButton.icon(onPressed:active?null:()=>download(item),icon:const Icon(Icons.download),label:const Text('Baixar neste dispositivo')),
        ])))]); 
    }),
    if(active)...[LinearProgressIndicator(value:progress),
      TextButton(onPressed:cancelled?null:()=>setState(()=>cancelled=true),child:const Text('Cancelar download'))],
    if(notice.isNotEmpty)SelectableText(notice),
  ]);
}
