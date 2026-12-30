import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'package:crypto/crypto.dart';
import 'package:file_selector/file_selector.dart';
import 'package:material_ui/material_ui.dart';
import 'package:path_provider/path_provider.dart';
import 'cover_store.dart';
import 'nexus_ui.dart';
import 'client.dart';
import 'store_artwork_remote.dart';

/// Same normalization and bounded storage as library covers, keyed by provider
/// and item (not by title text). GODSend can reuse an already imported game cover.
class StoreCoverStore extends CoverStore {
  StoreCoverStore(super.root);
  static bool validKey(String key)=>RegExp(r'^[A-Za-z0-9_-]{1,64}/[A-Za-z0-9_.-]{1,96}$').hasMatch(key);
  @override Directory get folder=>Directory('${root.path}/nexus-store-covers-v1');
  @override File file(String id){
    if(!validKey(id))throw const FormatException('Identidade de capa inválida');
    final digest=sha256.convert(utf8.encode(id));
    return File('${folder.path}/$digest.png');
  }
  @override Future<Uint8List?> read(String id)async{
    final own=await super.read(id);
    if(own!=null)return own;
    final match=RegExp(r'^godsend-local/godsend-([a-f0-9]{8})$').firstMatch(id);
    if(match!=null)return CoverStore(root).read(match[1]!.toUpperCase());
    return null;
  }
}

class StoreArtwork extends StatefulWidget {
  final String provider,id,title;
  final bool editable;
  final NexusClient? artworkClient;
  const StoreArtwork({super.key,required this.provider,required this.id,required this.title,this.editable=true,this.artworkClient});
  @override State<StoreArtwork> createState()=>_StoreArtworkState();
}
class _StoreArtworkState extends State<StoreArtwork>{
  Uint8List? bytes;
  bool busy=false,remote=false;
  int generation=0;
  String? notice;
  String get identity=>'${widget.provider}/${widget.id}';
  @override void initState(){super.initState();load();}
  @override void didUpdateWidget(StoreArtwork old){
    super.didUpdateWidget(old);
    if(old.provider!=widget.provider||old.id!=widget.id||old.editable!=widget.editable||old.artworkClient!=widget.artworkClient){
      bytes=null;remote=false;notice=null;load();
    }
  }
  Future<StoreCoverStore> store()async=>StoreCoverStore(await getApplicationDocumentsDirectory());
  Future<void> load()async{
    if(!widget.editable)return;
    final key=identity,run=++generation;
    final client=widget.artworkClient;
    Uint8List? art;
    try{art=await (await store()).read(key);}catch(_){/* no local artwork yet */}
    if(!mounted||generation!=run)return;
    if(art!=null){setState((){bytes=art;remote=false;});return;}
    if(client!=null){
      try{
        final fromSession=await fetchRemoteArtwork(client,widget.provider,widget.id);
        if(mounted&&generation==run)setState((){bytes=fromSession;remote=true;});
        return;
      }catch(_){/* missing or invalid remote art, keep placeholder */}
    }
    if(mounted&&generation==run)setState((){bytes=null;remote=false;});
  }
  Future<void> pick()async{
    if(busy||!widget.editable)return;
    final key=identity;
    generation++;
    setState(()=>busy=true);
    try{
      final file=await openFile(acceptedTypeGroups:const [
        XTypeGroup(label:'PNG ou JPEG',extensions:['png','jpg','jpeg'],mimeTypes:['image/png','image/jpeg'],uniformTypeIdentifiers:['public.png','public.jpeg'])
      ]);
      if(file==null)return;
      if(await file.length()>CoverStore.maxInput)throw const FormatException('Imagem excede limite');
      final buffer=await file.openRead().fold<List<int>>([], (out,chunk){
        if(out.length+chunk.length>CoverStore.maxInput)throw const FormatException('Imagem excede limite');
        return out..addAll(chunk);
      });
      final target=await store();
      await target.save(key,Uint8List.fromList(buffer));
      if(mounted&&identity==key){await load();if(mounted)setState(()=>notice=null);}
    }catch(_){if(mounted)setState(()=>notice='Capa inválida ou limite de armazenamento.');}
    finally{if(mounted)setState(()=>busy=false);}
  }
  Future<void> remove()async{
    if(busy||!widget.editable)return;
    final key=identity;
    setState(()=>busy=true);
    try{await (await store()).remove(key);await load();if(mounted)setState(()=>notice=null);}
    catch(_){if(mounted)setState(()=>notice='Não foi possível remover a capa.');}
    finally{if(mounted)setState(()=>busy=false);}
  }
  @override Widget build(BuildContext context){
    final fallback=Column(mainAxisAlignment:MainAxisAlignment.center,children:[
      Icon(Icons.sports_esports_outlined,size:32,color:nexusAccent(context)),
      const SizedBox(height:6),const Text('Sem capa',style:TextStyle(fontSize:11,color:nexusMuted)),
    ]);
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      AspectRatio(aspectRatio:2/3,child:Container(clipBehavior:Clip.antiAlias,
        decoration:BoxDecoration(borderRadius:BorderRadius.circular(10),gradient:
        const LinearGradient(colors:[nexusSurfaceHigh,nexusBackground],begin:Alignment.topLeft,end:Alignment.bottomRight)),
        child:bytes==null?fallback:Image.memory(bytes!,fit:BoxFit.contain,errorBuilder:(_,__,___)=>fallback))),
      if(widget.editable)Wrap(alignment:WrapAlignment.spaceBetween,children:[
        TextButton(onPressed:busy?null:pick,child:const Text('Escolher capa')),
        if(bytes!=null&&!remote)IconButton(onPressed:busy?null:remove,tooltip:'Remover capa da loja',icon:const Icon(Icons.delete_outline,size:18)),
      ]),
      if(remote)const Text('Capa da sessão',style:TextStyle(fontSize:11,color:nexusMuted)),
      if(notice!=null)Text(notice!,style:const TextStyle(fontSize:11)),
    ]);
  }
}

class StoreCoverGrid extends StatelessWidget{
  final List<StoreCoverCard> cards;
  const StoreCoverGrid({super.key,required this.cards});
  @override Widget build(BuildContext context)=>LayoutBuilder(builder:(context,c){
    final columns=c.maxWidth>=700?4:c.maxWidth>=440?3:2;
    const gap=10.0;
    final width=(c.maxWidth-gap*(columns-1))/columns;
    return Wrap(spacing:gap,runSpacing:gap,children:[
      for(final card in cards)SizedBox(width:width,child:card),
    ]);
  });
}

class StoreCoverCard extends StatelessWidget{
  final String provider,id,title,subtitle,status;
  final bool editable;
  final NexusClient? artworkClient;
  const StoreCoverCard({super.key,required this.provider,required this.id,required this.title,required this.subtitle,required this.status,this.editable=true,this.artworkClient});
  @override Widget build(BuildContext context)=>NexusPanel(padding:const EdgeInsets.all(8),child:Column(
    crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      StoreArtwork(key:ValueKey('$provider/$id'),provider:provider,id:id,title:title,editable:editable,artworkClient:artworkClient),
      const SizedBox(height:6),
      Text(title,maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:14,fontWeight:FontWeight.w800)),
      Text(subtitle,maxLines:1,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:11,color:nexusMuted)),
      const SizedBox(height:4),
      Text(status,maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:11,color:nexusMuted)),
    ]));
}
