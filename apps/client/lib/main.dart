import 'package:material_ui/material_ui.dart';
import 'client.dart';
import 'package:path_provider/path_provider.dart';
import 'package:file_selector/file_selector.dart';
import 'status_view.dart';
import 'transfer_store.dart';
import 'nexus_ui.dart';
import 'inventory_ui.dart';
import 'profiles_ui.dart';
import 'profile_store.dart';
import 'file_browser_ui.dart';
import 'appearance_store.dart';
import 'store_discovery_ui.dart';
import 'companion_ui.dart';
import 'activity_ui.dart';
import 'player_ui.dart';

Future<void> main() async{
  WidgetsFlutterBinding.ensureInitialized();
  AppearanceStore? store;
  var accent='Lima';
  try{store=AppearanceStore(await getApplicationDocumentsDirectory());accent=await store.read();}catch(_){/* default */}
  runApp(NexusApp(animateStartup:true,initialAccent:accent,appearanceStore:store));
}
// Explicit fixture used by UI screenshot tests only; never used by main().
class NexusPreview {
  final int section;
  final Map<String,dynamic> data;
  final Set<String> capabilities;
  final List<TransferRecord> localTransfers;
  const NexusPreview(this.section,this.data,this.capabilities,{this.localTransfers=const []});
}
class NexusApp extends StatefulWidget {
  final NexusPreview? preview;
  final String? previewFontFamily;
  final bool animateStartup;
  final String initialAccent;
  final AppearanceStore? appearanceStore;
  const NexusApp({super.key,this.preview,this.previewFontFamily,this.animateStartup=false,
    this.initialAccent='Lima',this.appearanceStore});
  @override State<NexusApp> createState()=>_NexusAppState();
}
class _NexusAppState extends State<NexusApp>{
  late String accent;
  @override void initState(){super.initState();accent=widget.initialAccent;}
  Future<void> changeAccent(String value) async{
    if(widget.appearanceStore==null)throw StateError('Preferência indisponível');
    await widget.appearanceStore!.write(value);
    if(mounted)setState(()=>accent=value);
  }
  @override Widget build(BuildContext context)=>MaterialApp(
    debugShowCheckedModeBanner:false,title:'Nexus360',theme:nexusTheme(fontFamily:widget.previewFontFamily,accent:accentColor(accent)),
    home:NexusStartup(enabled:widget.animateStartup&&widget.preview==null,
      child:NexusHome(preview:widget.preview,accent:accent,onAccent:widget.appearanceStore==null?null:changeAccent)));
}
class NexusHome extends StatefulWidget {
  final NexusPreview? preview;
  final String accent;
  final Future<void> Function(String)? onAccent;
  const NexusHome({super.key,this.preview,this.accent='Lima',this.onAccent});
  @override State<NexusHome> createState()=>_NexusHomeState();
}
class _NexusHomeState extends State<NexusHome> {
  static const names = ['Início','Controle','Jogos','Arquivos','Dashboards','Plugins','Downloads','Loja','Segunda tela','Atividades','Jogador'];
  static const icons = [Icons.space_dashboard_outlined,Icons.gamepad_outlined,
    Icons.grid_view,Icons.folder_open,Icons.layers_outlined,Icons.extension_outlined,Icons.download,Icons.storefront_outlined,Icons.video_library_outlined,Icons.notifications_outlined,Icons.person_outline];
  static const paths = ['/v1/status','', '/v1/library','/v1/files','/v1/dashboards','/v1/plugins','/v1/downloads','','','',''];
  final host = TextEditingController(text:'127.0.0.1');
  final port = TextEditingController(text:'47360');
  final pin = TextEditingController();
  final code = TextEditingController();
  NexusClient? client;
  Map<String,dynamic>? data;
  List<DetectedConsole> devices=[];
  static const sectionCaps = ['status','input','library','files','dashboards','plugins','downloads','store_discovery',companionCapability,activityCapability,playerCapability];
  Set<String> capabilities = {};
  String mode = '';
  int index=0;
  String itemFilter='';
  bool libraryGrid=true;
  bool busy=false,openingProfiles=false;
  bool downloading=false, cancelDownload=false;
  bool uploading=false,cancelUpload=false;
  double? uploadProgress;
  double? downloadProgress;
  final Set<int> selectedOffers={};
  int queueDone=0,queueTotal=0;
  String message='Nenhum console pareado';
  bool get isPreview=>widget.preview!=null;
  bool get connected=>client!=null||isPreview;
  @override void initState(){
    super.initState();
    final preview=widget.preview;
    if(preview!=null){index=preview.section;data=preview.data;capabilities=preview.capabilities;mode='preview';message='Prévia visual • dados fictícios';}
  }
  bool canNavigate(int i)=>!busy&&!isPreview&&(i==7|| (connected?capabilities.contains(sectionCaps[i])&&(i<8||mode=='simulator'):i==0));
  Future<void> run(Future<void> Function() action) async {
    if (busy||isPreview) return;
    setState(() {busy=true; message='Aguarde…';});
    try {await action();} catch(e) {message='Falha: $e';}
    finally {if(mounted) setState(() {busy=false;});}
  }
  Future<void> connect() => run(() async {
    final candidate=NexusClient(host.text.trim(), int.parse(port.text), pin.text);
    try {
      await candidate.pair(code.text);
      final status=await candidate.request('GET',paths[0]);
      client?.close(); client=candidate; data=status; index=0; selectedOffers.clear();
      capabilities=capabilitiesOf(status); mode=status['mode']?.toString()??'desconhecido';
      message='Sessão local • ${status['mode']}'; code.clear();
    } catch (_) {candidate.close(); rethrow;}
  });
  Future<void> showProfiles() async {
    if(busy||isPreview||openingProfiles)return;
    setState(()=>openingProfiles=true);
    try {
      final store=ProfileStore(await getApplicationDocumentsDirectory());
      if(!mounted)return;
      final selected=await Navigator.of(context).push<ConsoleProfile>(MaterialPageRoute(
        builder:(ctx)=>NexusProfilesPage(store:store,allowSelect:client==null,
          suggestedHost:host.text,suggestedPort:port.text,accent:widget.accent,onAccent:widget.onAccent)));
      if(!mounted||selected==null||client!=null)return;
      setState((){
        host.text=selected.host;port.text=selected.port.toString();
        pin.clear();code.clear();devices=[];
        message='Perfil selecionado • confira a impressão digital';
      });
    }catch(_){if(mounted)setState(()=>message='Não foi possível abrir os perfis locais');}
    finally{if(mounted)setState(()=>openingProfiles=false);}
  }
  Future<void> navigate(int i) => run(() async {
    if(i!=7 && client!=null && !capabilities.contains(sectionCaps[i])) {message='Recurso não disponível nesta conexão';return;}
    index=i; data=null; itemFilter=''; selectedOffers.clear();
    if(client!=null && paths[i].isNotEmpty) data=await client!.request('GET',paths[i]);
    if(i==0 && data!=null) {capabilities=capabilitiesOf(data!);mode=data!['mode']?.toString()??mode;}
    message=client==null?(i==7?'Loja pública • sem console':'Pareie um dispositivo primeiro'):'Sessão local • $mode';
  });
  Future<void> processQueue(List<DownloadOffer> queue) => run(() async {
    final current=client;
    if(current==null||queue.isEmpty)return;
    if(mounted)setState((){
      downloading=true;cancelDownload=false;downloadProgress=0;
      queueDone=0;queueTotal=queue.length;
    });
    try {
      final store=TransferStore(await getApplicationDocumentsDirectory());
      for(final offer in queue){
        if(cancelDownload||!mounted)break;
        try {
          await store.receive(current,offer,
            paused:()=>cancelDownload||!mounted,
            progress:(done,total){if(mounted)setState((){
              downloadProgress=total==0?1:done/total;
              message='${offer.name} • ${fileSizeLabel(done)} / ${fileSizeLabel(total)}';
            });});
          if(mounted)setState((){queueDone++;selectedOffers.remove(offer.id);});
        } on TransferPaused {
          message='Fila pausada • selecione novamente para retomar';
          return;
        }
      }
      message=queueDone==queueTotal?'$queueDone download(s) conferido(s) por SHA-256':'Fila pausada • $queueDone de $queueTotal';
    } finally {downloading=false;downloadProgress=null;}
  });
  Future<void> startSelected(List items) async {
    try {
      final queue=items.whereType<Map>().where((i)=>selectedOffers.contains(i['id']))
          .map(DownloadOffer.fromMap).toList();
      await processQueue(queue);
    } catch(e) {if(mounted)setState(()=>message='Falha: $e');}
  }
  Future<void> chooseUpload() => run(() async {
    final current=client;
    if(current==null||!capabilities.contains('uploads'))return;
    final file=await openFile();
    if(file==null){message='Nenhum arquivo selecionado';return;}
    final size=await file.length();
    if(size>uploadMaxBytes)throw const FormatException('Limite experimental de 1 MiB');
    if(!mounted)return;
    final confirmed=await showDialog<bool>(context:context,builder:(ctx)=>AlertDialog(
      title:const Text('Enviar arquivo ao PC?'),
      content:Text('${file.name} • ${fileSizeLabel(size)}\nDestino: ${current.base.host}. O arquivo será armazenado na caixa de entrada autorizada, sem execução ou instalação.'),
      actions:[
        TextButton(onPressed:()=>Navigator.of(ctx).pop(false),child:const Text('Cancelar')),
        FilledButton(onPressed:()=>Navigator.of(ctx).pop(true),child:const Text('Enviar')),
      ],
    ));
    if(confirmed!=true||!mounted){message='Envio cancelado';return;}
    final bytes=await file.openRead(0,size+1).fold<List<int>>(<int>[],(acc,chunk){
      if(acc.length+chunk.length>uploadMaxBytes)throw const FormatException('Arquivo local excede o limite');
      return acc..addAll(chunk);
    });
    if(bytes.length!=size||bytes.length>uploadMaxBytes)throw const FormatException('Arquivo local alterado');
    if(mounted)setState((){uploading=true;cancelUpload=false;uploadProgress=0;});
    try{
      final hash=await uploadBytes(current,bytes,cancelled:()=>cancelUpload||!mounted,
        progress:(done,total){if(mounted)setState((){
          uploadProgress=total==0?1:done/total;
          message='Enviando ${file.name} • ${fileSizeLabel(done)} / ${fileSizeLabel(total)}';
        });});
      message='Arquivo recebido e conferido: $hash.bin';
    }finally{uploading=false;uploadProgress=null;}
  });
  Future<void> showTransferHistory() async {
    try {
      final store=TransferStore(await getApplicationDocumentsDirectory());
      final records=await store.history();
      if(!mounted)return;
      await showDialog<void>(context:context,builder:(ctx)=>AlertDialog(
        title:const Text('Histórico de transferências'),
        content:SizedBox(width:480,child:SingleChildScrollView(child:Column(
          mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.stretch,children:[
          const Text('Arquivos privados do aplicativo. Retome os parciais selecionando a mesma oferta após parear com o mesmo certificado.'),
          if(records.isEmpty)const Text('Nenhuma transferência registrada.'),
          for(final r in records)ListTile(
            leading:Icon(r.complete?Icons.check_circle_outline:Icons.pause_circle_outline),
            title:Text(r.name),
            subtitle:Text(r.complete?'SHA-256 conferido na conclusão • ${fileSizeLabel(r.size)}':'Parcial • ${fileSizeLabel(r.received)} / ${fileSizeLabel(r.size)}'),
          ),
        ]))),
        actions:[TextButton(onPressed:()=>Navigator.of(ctx).pop(),child:const Text('Fechar'))],
      ));
    } catch(e){if(mounted)setState(()=>message='Falha no histórico: $e');}
  }
  @override void dispose() {
    client?.close(); host.dispose();port.dispose();pin.dispose();code.dispose();super.dispose();
  }
  Widget field(TextEditingController c,String label,{bool secret=false})=>Padding(
    padding:const EdgeInsets.only(bottom:12),child:TextField(controller:c,obscureText:secret,
      decoration:InputDecoration(labelText:label),autocorrect:false));
  Widget pairing()=>LayoutBuilder(builder:(ctx,c){
    final intro=NexusPanel(highlighted:true,child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      if(c.maxWidth>=760)...[
        const NexusPill('NÃO CONECTADO'),
        const SizedBox(height:14),
        Container(width:64,height:64,decoration:BoxDecoration(color:nexusAccent(context).withAlpha(25),borderRadius:BorderRadius.circular(20)),
          child:Icon(Icons.router_outlined,color:nexusAccent(context),size:36)),
        const SizedBox(height:16),
      ],
      Text(c.maxWidth>=760?'Seu console.\nSua rede.':'Seu console, sua rede.',style:TextStyle(fontSize:c.maxWidth>=760?33:25,height:1.08,fontWeight:FontWeight.w900,letterSpacing:-.8)),
      const SizedBox(height:8),
      const Text('Descubra dispositivos NexusConnect na rede local.',
        style:TextStyle(color:nexusMuted,fontSize:14,height:1.4)),
      const SizedBox(height:12),
      OutlinedButton.icon(onPressed:busy||isPreview?null:()=>navigate(7),icon:const Icon(Icons.storefront_outlined),label:const Text('Abrir Nexus Store sem console')),
      OutlinedButton.icon(onPressed:busy?null:()=>run(() async{
        devices=await discover();message='${devices.length} dispositivo(s) encontrado(s)';
      }),icon:const Icon(Icons.wifi_find),label:const Text('Buscar na rede')),
      for(final d in devices)ListTile(contentPadding:EdgeInsets.zero,
        leading:Icon(d.pairingAvailable?Icons.link:Icons.science_outlined,color:nexusAccent(context)),
        title:Text(d.name),
        subtitle:Text(d.pairingAvailable?'${d.host}:${d.port} • ${d.mode}':'${d.host} • Diagnóstico ou pareamento fechado'),
        onTap:busy||!d.pairingAvailable?null:(){host.text=d.host;port.text=d.port.toString();}),
    ]));
    final form=NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const NexusHeading('Conectar dispositivo','Confira a impressão SHA-256 exibida no dispositivo antes de parear.'),
      const SizedBox(height:20),
      Row(children:[Expanded(flex:2,child:field(host,'IP local')),const SizedBox(width:10),Expanded(child:field(port,'Porta'))]),
      field(pin,'Impressão digital SHA-256'),
      field(code,'Código de pareamento',secret:true),
      FilledButton.icon(onPressed:busy?null:connect,icon:const Icon(Icons.lock_outline),label:const Text('Parear com segurança')),
      const SizedBox(height:12),
      const Text('A descoberta não comprova a identidade do dispositivo.',style:TextStyle(color:nexusMuted,fontSize:12)),
    ]));
    return c.maxWidth>=760?Row(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Expanded(child:intro),const SizedBox(width:16),Expanded(child:form)
    ]):Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[intro,const SizedBox(height:16),form]);
  });
  Widget pulseButton(String b,String label,{Color? accent,double size=58})=>SizedBox(width:64,height:size,
    child:OutlinedButton(style:OutlinedButton.styleFrom(foregroundColor:accent??nexusWhite,disabledForegroundColor:isPreview?(accent??nexusMuted):null,padding:EdgeInsets.zero),
      onPressed:busy||client==null||!capabilities.contains('input')?null:()=>run(() async {
        final r=await client!.request('POST','/v1/input',{'button':b});
        message='${r['mode']}: ${r['accepted']}';
      }),child:Text(label,style:const TextStyle(fontWeight:FontWeight.w800,fontSize:17))));
  Widget controller()=>LayoutBuilder(builder:(context,c){
    final screen=MediaQuery.sizeOf(context);
    final landscape=screen.width>screen.height;
    final size=landscape?48.0:58.0;
    Widget button(String key,String text,{Color? accent})=>pulseButton(key,text,accent:accent,size:size);
    Widget cluster(String top,String left,String right,String bottom,List<String> labels,{List<Color>? colors}){
      return Column(mainAxisSize:MainAxisSize.min,children:[
        button(top,labels[0],accent:colors?[0]),
        Row(mainAxisSize:MainAxisSize.min,children:[
          button(left,labels[1],accent:colors?[1]),SizedBox(width:44,height:size),
          button(right,labels[2],accent:colors?[2]),
        ]),
        button(bottom,labels[3],accent:colors?[3]),
      ]);
    }
    final dpad=cluster('up','left','right','down',['↑','←','→','↓']);
    final actions=cluster('y','x','b','a',['Y','X','B','A'],
      colors:const [Color(0xffffdb65),Color(0xff7cc6ff),Color(0xffff9990),nexusLime]);
    final system=Wrap(spacing:8,runSpacing:8,alignment:WrapAlignment.center,children:[
      button('back','◁'),button('guide','N'),button('start','▷'),
    ]);
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      if(landscape && screen.height<500)const Text('Controle remoto · simulador',style:TextStyle(fontSize:18,fontWeight:FontWeight.w800))
      else const NexusHeading('Controle remoto','Pulsos somente no simulador; nenhum controle do Xbox validado.'),
      const SizedBox(height:8),
      NexusPanel(padding:const EdgeInsets.all(12),child:Column(children:[
        Wrap(spacing:8,runSpacing:8,alignment:WrapAlignment.center,children:[
          button('lb','LB'),button('lt','LT'),button('rt','RT'),button('rb','RB'),
        ]),
        SizedBox(height:landscape?12:20),
        Wrap(spacing:20,runSpacing:16,alignment:WrapAlignment.center,crossAxisAlignment:WrapCrossAlignment.center,children:[
          dpad,if(landscape && c.maxWidth>=680)system,actions,
        ]),
        if(!landscape || c.maxWidth<680)...[const SizedBox(height:16),system],
      ])),
    ]);
  });
  Widget details() {
    final value=data;
    if(value==null) return const Center(child:Text('Selecione ou atualize a seção.'));
    final items=value['items'];
    if(items is List) {
      final manifest=value['source']=='owner_manifest';
      final localShare=value['source']=='local_share';
      final offers=value['source']=='local_offers';
      final filtered=items.where((item)=>inventoryMatches(item,itemFilter)).toList();
      return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      NexusHeading(names[index],offers?'Fila e transferências autorizadas':localShare?'Metadados da pasta autorizada':'Inventário do dispositivo'),
      const SizedBox(height:12),
      if(manifest) const Card(child:ListTile(
        leading:Icon(Icons.info_outline),
        title:Text('Inventário informado pelo proprietário'),
        subtitle:Text('Somente consulta. Instalação e presença no Xbox ainda não verificadas.'))),
      if(localShare) const Card(child:ListTile(
        leading:Icon(Icons.lock_outline),
        title:Text('Pasta local autorizada'),
        subtitle:Text('Metadados no PC • Sem abrir, transferir ou excluir arquivos.'))),
      if(offers) const Card(child:ListTile(leading:Icon(Icons.download_outlined),
        title:Text('Arquivos oferecidos pelo operador do PC'),
        subtitle:Text('Selecione as ofertas. Retomada por identidade e SHA-256; sem instalação ou assinatura verificada.'))),
      if(offers)NexusTransferSummary(available:items.length,selected:selectedOffers.length,
        done:queueDone,total:queueTotal,running:downloading,progress:downloadProgress),
      if(offers)const SizedBox(height:10),
      if(offers)Row(children:[
        Expanded(child:FilledButton(onPressed:busy||isPreview||selectedOffers.isEmpty?null:()=>startSelected(items),child:Text('Baixar selecionados (${selectedOffers.length})'))),
        IconButton(tooltip:'Histórico',onPressed:busy||isPreview?null:showTransferHistory,icon:const Icon(Icons.history)),
      ]),
      if(downloading) ...[
        TextButton(onPressed:cancelDownload?null:()=>setState(()=>cancelDownload=true),child:const Text('Pausar fila')),
      ],
      if(value['truncated']==true) const Text('Listagem limitada. Nem todos os itens são exibidos.'),
      TextField(key:ValueKey(index), onChanged:(v)=>setState(()=>itemFilter=v),
        decoration:const InputDecoration(prefixIcon:Icon(Icons.search),hintText:'Buscar por nome ou ID',border:OutlineInputBorder())),
      const SizedBox(height:12),
      if(index==3 && localShare)NexusFileBrowser(items:filtered,total:items.length,truncated:value['truncated']==true,
        initialLocal:widget.preview?.localTransfers??const [],
        loadLocal:isPreview?null:() async=>TransferStore(await getApplicationDocumentsDirectory()).history())
      else if(index==2 && manifest)NexusLibrary(items:filtered,grid:libraryGrid,coversEnabled:!isPreview,
        onLayout:(value)=>setState(()=>libraryGrid=value))
      else ...[
      Text('${filtered.length} de ${items.length} itens'),
      if(filtered.isEmpty) const Text('Nenhum item encontrado.'),
      for(final item in filtered) Padding(padding:const EdgeInsets.only(bottom:10),child:NexusPanel(padding:const EdgeInsets.all(4),child:ListTile(leading:Icon(localShare && item is Map ? (item['kind']=='directory'?Icons.folder_outlined:Icons.insert_drive_file_outlined):icons[index]),
        title:Text(item is Map ? (item['name']??item.toString()).toString():item.toString()),
        subtitle:offers && item is Map?Text(fileSizeLabel(item['size_bytes'])):
          localShare && item is Map?Text(item['kind']=='directory'?'Pasta':fileSizeLabel(item['size_bytes'])):item is Map && item['id']!=null?Text('ID: ${item['id']}'):null,
        trailing:offers && item is Map && item['id'] is int?Checkbox(value:selectedOffers.contains(item['id']),onChanged:busy||isPreview?null:(checked)=>setState((){if(checked==true){selectedOffers.add(item['id'] as int);}else{selectedOffers.remove(item['id']);}})):null)))
      ],
    ]);
    }
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const NexusHeading('Visão geral','Conexão local, informações disponíveis e acesso aos recursos autorizados.'),
      const SizedBox(height:18),
      NexusPanel(highlighted:true,child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Row(children:[
          Container(width:56,height:56,decoration:BoxDecoration(color:nexusAccent(context).withAlpha(25),borderRadius:BorderRadius.circular(16)),
            child:Icon(Icons.dns_outlined,color:nexusAccent(context),size:30)),
          const SizedBox(width:14),
          Expanded(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
            Text(isPreview?'Console de demonstração':statusValue('mode',value['mode']),
              style:const TextStyle(fontSize:20,fontWeight:FontWeight.w800)),
            Text(isPreview?'Amostra visual, não conectado':'Rede local • TLS autenticado',style:const TextStyle(color:nexusMuted,fontSize:12)),
          ])),
        ]),
        const SizedBox(height:16),
        Wrap(spacing:8,runSpacing:8,children:[
          NexusPill(isPreview?'PRÉVIA VISUAL':'SESSÃO LOCAL',positive:!isPreview),
          NexusPill(value['hardware_verified']==true&&!isPreview?'Hardware verificado':'Hardware não validado'),
        ]),
      ])),
      const SizedBox(height:16),
      NexusMetricGrid([
        NexusMetric(Icons.storage_outlined,'Armazenamento',statusValue('storage_bytes',value['storage_bytes'])),
        NexusMetric(Icons.sd_storage_outlined,'Espaço livre',statusValue('storage_free_bytes',value['storage_free_bytes'])),
        NexusMetric(Icons.wifi,'Rede',statusValue('network_link',value['network_link'])),
        NexusMetric(Icons.gamepad_outlined,'Controles',statusValue('controller_count',value['controller_count'])),
        NexusMetric(Icons.thermostat,'CPU',value['cpu_c'] is num?'${value['cpu_c']} °C':'Não disponível'),
        NexusMetric(Icons.thermostat,'GPU',value['gpu_c'] is num?'${value['gpu_c']} °C':'Não disponível'),
      ]),
      const SizedBox(height:20),
      const Text('Atividade do dispositivo',style:TextStyle(fontSize:18,fontWeight:FontWeight.w800)),
      const SizedBox(height:10),
      NexusPanel(padding:const EdgeInsets.all(8),child:Column(children:[
        ListTile(leading:Icon(Icons.layers_outlined,color:nexusAccent(context)),title:const Text('Dashboard'),subtitle:Text(statusValue('dashboard',value['dashboard']))),
        const Divider(height:1),
        ListTile(leading:Icon(Icons.sports_esports_outlined,color:nexusAccent(context)),title:const Text('Jogo atual'),subtitle:Text(statusValue('title',value['title']))),
        const Divider(height:1),
        ListTile(leading:Icon(Icons.language,color:nexusAccent(context)),title:const Text('Idioma'),subtitle:Text(statusValue('language_id',value['language_id']))),
      ])),
      if(capabilities.contains('store_discovery'))...[
        const SizedBox(height:12),
        NexusPanel(child:ListTile(leading:const Icon(Icons.storefront_outlined),
          title:const Text('Nexus Store'),subtitle:const Text('Consultar ports e homebrew'),
          trailing:const Icon(Icons.chevron_right),onTap:canNavigate(7)?()=>navigate(7):null)),
      ],
      if(capabilities.contains('uploads'))NexusPanel(child:ListTile(leading:const Icon(Icons.upload_file),
        title:const Text('Enviar arquivo ao PC'),subtitle:const Text('Caixa de entrada autorizada • até 1 MiB'),
        trailing:IconButton(tooltip:'Selecionar arquivo',onPressed:busy||isPreview?null:chooseUpload,icon:const Icon(Icons.upload)))),
      if(uploading)...[LinearProgressIndicator(value:uploadProgress),
        TextButton(onPressed:cancelUpload?null:()=>setState(()=>cancelUpload=true),child:const Text('Cancelar envio'))],
    ]);
  }
  @override Widget build(BuildContext context)=>LayoutBuilder(builder:(context,c){
    final wide=c.maxWidth>=760;
    final content=index==7?NexusDiscoveryView(client:capabilities.contains('store_discovery')?client:null,artworkEnabled:capabilities.contains('store_artwork'),previewData:isPreview?data:null):!connected?pairing():index==1?controller():index==8?
       NexusCompanionView(client:client,previewData:isPreview?data:null):index==9?
       NexusActivityView(client:client,previewData:isPreview?data:null):index==10?
       NexusPlayerView(client:client,previewData:isPreview?data:null):details();
    final compact=c.maxWidth<1060;
    return Scaffold(
      appBar:AppBar(
        title:wide?Text(names[index],style:const TextStyle(fontSize:19,fontWeight:FontWeight.w700)):const NexusBrand(),
        actions:[
          IconButton(tooltip:'Dispositivos e configurações',onPressed:busy||isPreview||openingProfiles?null:showProfiles,icon:const Icon(Icons.settings_outlined)),
          IconButton(tooltip:'Histórico de transferências',onPressed:busy||isPreview?null:showTransferHistory,icon:const Icon(Icons.history)),
          if(client!=null&&index!=7&&index!=8&&index!=9&&index!=10)IconButton(tooltip:'Atualizar',onPressed:busy?null:()=>navigate(index),icon:const Icon(Icons.refresh)),
          if(client!=null)IconButton(tooltip:'Desconectar',onPressed:busy?null:()=>run(() async {
            final old=client!;client=null;data=null;index=0;capabilities={};mode='';await old.logout();message='Desconectado';
          }),icon:const Icon(Icons.logout)),
          const SizedBox(width:6),
        ]),
      body:SafeArea(child:Row(children:[
        if(wide)NexusSidebar(labels:names,icons:icons,selected:index,compact:compact,enabled:canNavigate,onSelect:navigate),
        if(wide)const VerticalDivider(width:1),
        Expanded(child:Column(children:[
          Container(padding:const EdgeInsets.symmetric(horizontal:18,vertical:10),color:nexusSurface,
            child:Row(children:[
              Icon(connected?Icons.link:Icons.link_off,size:18,color:connected?nexusAccent(context):nexusMuted),
              const SizedBox(width:8),Expanded(child:Text(message,style:const TextStyle(color:nexusMuted,fontSize:12),maxLines:2,overflow:TextOverflow.ellipsis)),
              if(busy)const SizedBox(width:17,height:17,child:CircularProgressIndicator(strokeWidth:2)),
              if(!busy&&!isPreview)const NexusPill('DESENVOLVIMENTO'),
            ])),
          Expanded(child:SingleChildScrollView(padding:EdgeInsets.all(wide?28:16),
            child:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:1100),child:content))))
        ]))
      ])),
      bottomNavigationBar:wide?null:NexusMobileNav(labels:names,icons:icons,selected:index,enabled:canNavigate,onSelect:navigate),
    );
  });
}
