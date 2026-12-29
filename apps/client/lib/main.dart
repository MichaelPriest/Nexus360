import 'package:material_ui/material_ui.dart';
import 'client.dart';
import 'package:path_provider/path_provider.dart';
import 'status_view.dart';

void main() => runApp(const NexusApp());
class NexusApp extends StatelessWidget {
  const NexusApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false, title: 'Nexus360',
    theme: ThemeData.dark(useMaterial3: true).copyWith(
      scaffoldBackgroundColor: const Color(0xff101714),
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xff87ea54),
          brightness: Brightness.dark)),
    home: const NexusHome());
}
class NexusHome extends StatefulWidget {
  const NexusHome({super.key});
  @override State<NexusHome> createState() => _NexusHomeState();
}
class _NexusHomeState extends State<NexusHome> {
  static const names = ['Início','Controle','Jogos','Arquivos','Dashboards','Plugins','Downloads'];
  static const icons = [Icons.space_dashboard_outlined,Icons.gamepad_outlined,
    Icons.grid_view,Icons.folder_open,Icons.layers_outlined,Icons.extension_outlined,Icons.download];
  static const paths = ['/v1/status','', '/v1/library','/v1/files','/v1/dashboards','/v1/plugins','/v1/downloads'];
  final host = TextEditingController(text:'127.0.0.1');
  final port = TextEditingController(text:'47360');
  final pin = TextEditingController();
  final code = TextEditingController();
  NexusClient? client;
  Map<String,dynamic>? data;
  List<DetectedConsole> devices=[];
  static const sectionCaps = ['status','input','library','files','dashboards','plugins','downloads'];
  Set<String> capabilities = {};
  String mode = '';
  int index=0;
  String itemFilter='';
  bool busy=false;
  bool downloading=false, cancelDownload=false;
  double? downloadProgress;
  String message='Nenhum console pareado';
  Future<void> run(Future<void> Function() action) async {
    if (busy) return;
    setState(() {busy=true; message='Aguarde…';});
    try {await action();} catch(e) {message='Falha: $e';}
    finally {if(mounted) setState(() {busy=false;});}
  }
  Future<void> connect() => run(() async {
    final candidate=NexusClient(host.text.trim(), int.parse(port.text), pin.text);
    try {
      await candidate.pair(code.text);
      final status=await candidate.request('GET',paths[0]);
      client?.close(); client=candidate; data=status; index=0;
      capabilities=capabilitiesOf(status); mode=status['mode']?.toString()??'desconhecido';
      message='Sessão local • ${status['mode']}'; code.clear();
    } catch (_) {candidate.close(); rethrow;}
  });
  Future<void> navigate(int i) => run(() async {
    if(client!=null && !capabilities.contains(sectionCaps[i])) {message='Recurso não disponível nesta conexão';return;}
    index=i; data=null; itemFilter='';
    if(client!=null && paths[i].isNotEmpty) data=await client!.request('GET',paths[i]);
    if(i==0 && data!=null) {capabilities=capabilitiesOf(data!);mode=data!['mode']?.toString()??mode;}
    message=client==null?'Pareie um dispositivo primeiro':'Sessão local • $mode';
  });
  Future<void> saveOffer(Map item) => run(() async {
    final offer=DownloadOffer.fromMap(item);
    final current=client;
    if(current==null) return;
    if(mounted)setState((){downloading=true;cancelDownload=false;downloadProgress=0;});
    try {
      final destination=await getApplicationDocumentsDirectory();
      final saved=await fetchOffer(current,offer,destination,
        cancelled:()=>cancelDownload||!mounted,
        progress:(done,total){if(mounted)setState((){
          downloadProgress=total==0?1:done/total;
          message='${offer.name} • ${fileSizeLabel(done)} / ${fileSizeLabel(total)}';
        });});
      message='Integridade conferida: ${offer.name} • ${saved.path}';
    } finally {downloading=false;downloadProgress=null;}
  });
  @override void dispose() {
    client?.close(); host.dispose();port.dispose();pin.dispose();code.dispose();super.dispose();
  }
  Widget field(TextEditingController c,String label,{bool secret=false}) => Padding(
    padding: const EdgeInsets.only(bottom:12),
    child: TextField(controller:c, obscureText:secret, decoration:InputDecoration(labelText:label,border:const OutlineInputBorder())));
  Widget pairing() => Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
    const Text('Conectar dispositivo',style:TextStyle(fontSize:23,fontWeight:FontWeight.bold)),
    const SizedBox(height:12),
    const Text('Confirme o SHA-256 exibido no console de teste. A descoberta não comprova a identidade.'),
    const SizedBox(height:16),
    OutlinedButton.icon(onPressed:busy?null:()=>run(() async {devices=await discover();message='${devices.length} dispositivo(s) encontrado(s)';}),icon:const Icon(Icons.wifi_find),label:const Text('Buscar na rede')),
    for(final d in devices) ListTile(
      leading: Icon(d.pairingAvailable?Icons.link:Icons.science_outlined),
      title:Text(d.name),
      subtitle:Text(d.pairingAvailable?'${d.host}:${d.port} • ${d.mode}':d.mode=='native-probe'?'${d.host} • Diagnóstico, sem pareamento':'${d.host} • Janela de pareamento fechada'),
      onTap:busy||!d.pairingAvailable?null:(){host.text=d.host;port.text=d.port.toString();}),
    const SizedBox(height:12),field(host,'IP local'),field(port,'Porta'),field(pin,'Impressão digital SHA-256'),field(code,'Código de pareamento',secret:true),
    FilledButton(onPressed:busy?null:connect,child:const Text('Parear com segurança')),
  ]);
  Widget controller() => Column(children:[
    const Text('Controle remoto',style:TextStyle(fontSize:24,fontWeight:FontWeight.bold)),
    const Text('Somente pulsos no simulador. Sem injeção de entrada no Xbox.'),
    const SizedBox(height:24),
    Wrap(spacing:12,runSpacing:12,alignment:WrapAlignment.center,children:[
      for(final b in ['up','left','down','right','a','b','x','y','lb','rb','lt','rt','start','back','guide'])
        SizedBox(width:92,height:58,child:OutlinedButton(onPressed:busy||client==null||!capabilities.contains('input')?null:()=>run(() async {
          final r=await client!.request('POST','/v1/input',{'button':b});
          message='${r['mode']}: ${r['accepted']}';
        }),child:Text(b.toUpperCase())))
    ])
  ]);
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
      Text(names[index],style:const TextStyle(fontSize:24,fontWeight:FontWeight.bold)),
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
        subtitle:Text('Salvos na pasta privada do aplicativo. SHA-256 conferido, sem instalação ou assinatura verificada.'))),
      if(downloading) ...[
        LinearProgressIndicator(value:downloadProgress),
        TextButton(onPressed:()=>setState(()=>cancelDownload=true),child:const Text('Cancelar download')),
      ],
      if(value['truncated']==true) const Text('Listagem limitada. Nem todos os itens são exibidos.'),
      TextField(key:ValueKey(index), onChanged:(v)=>setState(()=>itemFilter=v),
        decoration:const InputDecoration(prefixIcon:Icon(Icons.search),hintText:'Buscar por nome ou ID',border:OutlineInputBorder())),
      const SizedBox(height:12),
      Text('${filtered.length} de ${items.length} itens'),
      if(filtered.isEmpty) const Text('Nenhum item encontrado.'),
      for(final item in filtered) Card(child:ListTile(leading:Icon(localShare && item is Map ? (item['kind']=='directory'?Icons.folder_outlined:Icons.insert_drive_file_outlined):icons[index]),
        title:Text(item is Map ? (item['name']??item.toString()).toString():item.toString()),
        subtitle:offers && item is Map?Text(fileSizeLabel(item['size_bytes'])):
          localShare && item is Map?Text(item['kind']=='directory'?'Pasta':fileSizeLabel(item['size_bytes'])):item is Map && item['id']!=null?Text('ID: ${item['id']}'):null,
        trailing:offers && item is Map?IconButton(tooltip:'Salvar no aplicativo',onPressed:busy?null:()=>saveOffer(item),icon:const Icon(Icons.download)):null))
    ]);
    }
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('Visão geral',style:TextStyle(fontSize:24,fontWeight:FontWeight.bold)),
      const SizedBox(height:12),
      if(mode=='xsdk-lab') const Card(child:ListTile(
        leading:Icon(Icons.science_outlined),title:Text('Laboratório XSDK experimental'),
        subtitle:Text('Leitura autenticada. Não comprova hardware homologado ou plugin residente.'))),
      if(mode=='cpp-host') const Card(child:ListTile(
        leading:Icon(Icons.science_outlined),title:Text('Laboratório C++'),
        subtitle:Text('Conexão TLS de consulta. Nenhum hardware Xbox verificado.'))),
      for(final entry in value.entries.where((e)=>e.key!='capabilities')) Card(child:ListTile(
        title:Text(statusLabel(entry.key)),subtitle:Text(statusValue(entry.key,entry.value))))
    ]);
  }
  @override Widget build(BuildContext context) => LayoutBuilder(builder:(context,c){
    final wide=c.maxWidth>=820;
    final content=client==null?pairing():index==1?controller():details();
    final nav=NavigationRail(selectedIndex:index,extended:c.maxWidth>=1100,
      onDestinationSelected:busy?null:navigate,
      destinations:[for(int i=0;i<names.length;i++) NavigationRailDestination(icon:Icon(icons[i]),label:Text(names[i]))]);
    return Scaffold(appBar:AppBar(title:const Text('NEXUS / 360',style:TextStyle(fontWeight:FontWeight.w900,letterSpacing:2)),
      actions:[if(client!=null) IconButton(tooltip:'Atualizar',onPressed:busy?null:()=>navigate(index),icon:const Icon(Icons.refresh)),
        if(client!=null) IconButton(tooltip:'Desconectar',onPressed:busy?null:()=>run(() async {final old=client!; client=null;data=null;index=0;capabilities={};mode='';await old.logout();message='Desconectado';}),icon:const Icon(Icons.logout))]),
      body:SafeArea(child:Row(children:[if(wide) nav,if(wide) const VerticalDivider(width:1),
        Expanded(child:Column(children:[
          Material(color:Theme.of(context).colorScheme.surfaceContainerHighest,child:ListTile(
            leading:Icon(client==null?Icons.link_off:Icons.link),title:Text(message),subtitle:const Text('Prévia de desenvolvimento'),trailing:busy?const CircularProgressIndicator():null)),
          Expanded(child:SingleChildScrollView(padding:const EdgeInsets.all(20),child:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:780),child:content))))
        ]))])),
      bottomNavigationBar:wide?null:SafeArea(child:SingleChildScrollView(scrollDirection:Axis.horizontal,child:Row(children:[
        for(int i=0;i<names.length;i++) Padding(padding:const EdgeInsets.symmetric(horizontal:5),child:TextButton.icon(onPressed:busy||(client!=null&&!capabilities.contains(sectionCaps[i]))?null:()=>navigate(i),icon:Icon(icons[i]),label:Text(names[i]),style:index==i?TextButton.styleFrom(backgroundColor:Theme.of(context).colorScheme.secondaryContainer):null))
      ]))));
  });
}
