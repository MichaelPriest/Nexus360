import 'dart:typed_data';
import 'package:file_selector/file_selector.dart';
import 'package:material_ui/material_ui.dart';
import 'cover_store.dart';
import 'nexus_ui.dart';

class NexusCover extends StatelessWidget{
  final Future<Uint8List?>? artwork;
  final double height;
  const NexusCover({super.key,this.artwork,this.height=100});
  @override Widget build(BuildContext context){
    final placeholder=Center(child:Icon(Icons.sports_esports_outlined,size:42,color:nexusAccent(context)));
    return Container(height:height,width:double.infinity,clipBehavior:Clip.antiAlias,
      decoration:BoxDecoration(borderRadius:BorderRadius.circular(12),
        gradient:const LinearGradient(colors:[nexusSurfaceHigh,nexusBackground],begin:Alignment.topLeft,end:Alignment.bottomRight)),
      child:artwork==null?placeholder:FutureBuilder<Uint8List?>(future:artwork,builder:(context,snapshot){
        return snapshot.data==null?placeholder:Image.memory(snapshot.data!,fit:BoxFit.contain,errorBuilder:(context,error,stack)=>placeholder);
      }));
  }
}

class NexusGameDetails extends StatefulWidget{
  final String name;
  final String? id;
  final CoverStore? store;
  const NexusGameDetails({super.key,required this.name,this.id,this.store});
  @override State<NexusGameDetails> createState()=>_NexusGameDetailsState();
}
class _NexusGameDetailsState extends State<NexusGameDetails>{
  Future<Uint8List?>? artwork;
  bool working=false;
  String? status;
  bool get supported=>widget.store!=null&&CoverStore.validId(widget.id);
  @override void initState(){super.initState();if(supported)artwork=widget.store!.read(widget.id!);}
  Future<void> choose() async{
    if(working||!supported)return;
    setState(()=>working=true);
    try{
      final picked=await openFile(acceptedTypeGroups:const [
        XTypeGroup(label:'PNG ou JPEG',extensions:['png','jpg','jpeg'],mimeTypes:['image/png','image/jpeg'],uniformTypeIdentifiers:['public.png','public.jpeg'])
      ]);
      if(picked==null)return;
      if(await picked.length()>CoverStore.maxInput)throw const FormatException('Limite de 4 MiB');
      final bytes=await picked.openRead().fold<List<int>>(<int>[],(acc,chunk){
        if(acc.length+chunk.length>CoverStore.maxInput)throw const FormatException('Imagem excede limite');
        return acc..addAll(chunk);
      });
      await widget.store!.save(widget.id!,Uint8List.fromList(bytes));
      if(mounted)setState((){artwork=widget.store!.read(widget.id!);status='Capa local salva';});
    }catch(_){if(mounted)setState(()=>status='Não foi possível importar. Use PNG/JPEG estático de até 4 MiB e dimensões válidas.');}
    finally{if(mounted)setState(()=>working=false);}
  }
  Future<void> remove() async{
    if(working||!supported)return;
    setState(()=>working=true);
    try{await widget.store!.remove(widget.id!);if(mounted)setState((){artwork=null;status='Capa local removida';});}
    catch(_){if(mounted)setState(()=>status='Não foi possível remover a capa.');}
    finally{if(mounted)setState(()=>working=false);}
  }
  @override Widget build(BuildContext context)=>PopScope(canPop:!working,child:AlertDialog(
    title:Text(widget.name),
    content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[
      NexusCover(artwork:artwork,height:160),
      const SizedBox(height:12),
      if(widget.id!=null)SelectableText('ID: ${widget.id}'),
      const SizedBox(height:8),
      const Text('Origem: manifesto do proprietário. Presença e instalação no console não verificadas.'),
      const SizedBox(height:8),
      const Text('Execução pelo aplicativo ainda não disponível.',style:TextStyle(color:nexusMuted)),
      if(supported)...[
        const SizedBox(height:12),
        const Text('Capa local • não será enviada ao console.'),
        Wrap(spacing:8,children:[
          OutlinedButton.icon(onPressed:working?null:choose,icon:const Icon(Icons.image_outlined),label:const Text('Escolher capa')),
          TextButton(onPressed:working?null:remove,child:const Text('Remover capa')),
        ]),
      ],
      if(working)const LinearProgressIndicator(),
      if(status!=null)Text(status!,style:const TextStyle(color:nexusMuted)),
    ])),
    actions:[TextButton(onPressed:working?null:()=>Navigator.pop(context),child:const Text('Fechar'))],
  ));
}
