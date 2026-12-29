import 'package:material_ui/material_ui.dart';
import 'nexus_ui.dart';
import 'status_view.dart';
import 'transfer_store.dart';

/// Read-only view over the existing authorized metadata and private transfer history.
/// No paths, filesystem operations, or new network endpoints are introduced.
class NexusFileBrowser extends StatefulWidget{
  final List<dynamic> items;
  final int total;
  final bool truncated;
  final Future<List<TransferRecord>> Function()? loadLocal;
  final List<TransferRecord> initialLocal;
  const NexusFileBrowser({super.key,required this.items,required this.total,
    required this.truncated,this.loadLocal,this.initialLocal=const []});
  @override State<NexusFileBrowser> createState()=>_NexusFileBrowserState();
}
class _NexusFileBrowserState extends State<NexusFileBrowser>{
  Map? selected;
  TransferRecord? localSelected;
  late List<TransferRecord> records;
  bool loading=false,loaded=false;
  String? error;
  @override void initState(){
    super.initState();records=[...widget.initialLocal];loaded=widget.initialLocal.isNotEmpty;
  }
  Future<void> refreshLocal() async{
    if(loading||widget.loadLocal==null)return;
    setState((){loading=true;error=null;});
    try{
      final values=await widget.loadLocal!();
      if(mounted)setState((){records=values;loaded=true;localSelected=null;});
    }catch(_){if(mounted)setState(()=>error='Não foi possível consultar o histórico privado.');}
    finally{if(mounted)setState(()=>loading=false);}
  }
  String name(Map item)=>(item['name']??'Sem nome').toString();
  bool folder(Map item)=>item['kind']=='directory';
  Widget remotePane(){
    final visible=widget.items.whereType<Map>().toList();
    final current=visible.contains(selected)?selected:null;
    return NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Row(children:[Icon(Icons.dns_outlined,color:nexusAccent(context)),const SizedBox(width:10),
        const Expanded(child:Text('Pasta autorizada do PC',style:TextStyle(fontSize:18,fontWeight:FontWeight.w800)))]),
      const SizedBox(height:8),
      Text('${visible.length} de ${widget.total} itens • somente primeiro nível',style:const TextStyle(color:nexusMuted)),
      if(widget.truncated)const Padding(padding:EdgeInsets.only(top:6),child:Text('Listagem limitada pelo serviço.')),
      const SizedBox(height:12),
      if(visible.isEmpty)const Text('Nenhum item encontrado.'),
      for(final item in visible)Material(
        color:current==item?nexusSurfaceHigh:Colors.transparent,borderRadius:BorderRadius.circular(10),
        child:ListTile(contentPadding:const EdgeInsets.symmetric(horizontal:8),
          leading:Icon(folder(item)?Icons.folder_outlined:Icons.insert_drive_file_outlined,color:nexusAccent(context)),
          title:Text(name(item),maxLines:2,overflow:TextOverflow.ellipsis),
          subtitle:Text(folder(item)?'Pasta':fileSizeLabel(item['size_bytes'])),
          trailing:const Icon(Icons.chevron_right),
          onTap:()=>setState(()=>selected=item),
        )),
      if(current!=null)...[
        const Divider(),const Text('Detalhes do item',style:TextStyle(fontWeight:FontWeight.w700)),
        const SizedBox(height:8),
        Text(name(current)),Text(folder(current)?'Tipo: pasta':'Tamanho: ${fileSizeLabel(current['size_bytes'])}',
          style:const TextStyle(color:nexusMuted)),
        const SizedBox(height:8),
        const Text('Conteúdo e subpastas não estão disponíveis por este endpoint.',style:TextStyle(color:nexusMuted,fontSize:12)),
      ],
    ]));
  }
  Widget localPane()=>NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
    Row(children:[Icon(Icons.phone_android,color:nexusAccent(context)),const SizedBox(width:10),
      const Expanded(child:Text('Arquivos recebidos',style:TextStyle(fontSize:18,fontWeight:FontWeight.w800)))]),
    const SizedBox(height:8),
    const Text('Histórico privado do aplicativo • sem caminhos locais expostos',style:TextStyle(color:nexusMuted)),
    const SizedBox(height:12),
    if(widget.loadLocal!=null)OutlinedButton.icon(onPressed:loading?null:refreshLocal,
      icon:const Icon(Icons.refresh),label:Text(loaded?'Atualizar histórico':'Consultar histórico')),
    if(loading)const LinearProgressIndicator(),
    if(error!=null)Text(error!,style:const TextStyle(color:Colors.orangeAccent)),
    if(loaded&&records.isEmpty)const Text('Nenhuma transferência registrada.'),
    if(!loaded&&!loading)const Text('Consulte o histórico para listar arquivos recebidos.'),
    for(final record in records)Material(
      color:localSelected==record?nexusSurfaceHigh:Colors.transparent,borderRadius:BorderRadius.circular(10),
      child:ListTile(contentPadding:const EdgeInsets.symmetric(horizontal:8),
        leading:Icon(record.complete?Icons.check_circle_outline:Icons.pause_circle_outline,color:nexusAccent(context)),
        title:Text(record.name,maxLines:2,overflow:TextOverflow.ellipsis),
        subtitle:Text(record.complete?'Concluído • ${fileSizeLabel(record.size)}':'Parcial • ${fileSizeLabel(record.received)} / ${fileSizeLabel(record.size)}'),
        trailing:const Icon(Icons.chevron_right),onTap:()=>setState(()=>localSelected=record))),
    if(localSelected!=null)...[
      const Divider(),const Text('SHA-256 anunciado',style:TextStyle(fontWeight:FontWeight.w700)),
      const SizedBox(height:8),
      SelectableText(localSelected!.digest,style:const TextStyle(fontSize:12,color:nexusMuted)),
      Text(localSelected!.complete?'Conferido na conclusão; não é uma nova auditoria da integridade.':'Ainda não conferido integralmente.',
        style:const TextStyle(color:nexusMuted,fontSize:12)),
    ],
    const SizedBox(height:12),
    const Text('Transferências usam a seção Downloads, apenas para ofertas autorizadas. Não é possível arrastar, copiar, excluir ou abrir arquivos por estes painéis.',
      style:TextStyle(color:nexusMuted,fontSize:12)),
  ]));
  @override Widget build(BuildContext context)=>LayoutBuilder(builder:(context,c){
    final left=remotePane(),right=localPane();
    return c.maxWidth>=700?Row(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Expanded(child:left),const SizedBox(width:12),Expanded(child:right),
    ]):Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[left,const SizedBox(height:12),right]);
  });
}
