import 'package:material_ui/material_ui.dart';
import 'profile_store.dart';
import 'nexus_ui.dart';
import 'appearance_store.dart';

class NexusProfilesPage extends StatefulWidget {
  final ProfileStore store;
  final bool allowSelect;
  final String suggestedHost,suggestedPort;
  final String accent;
  final Future<void> Function(String)? onAccent;
  const NexusProfilesPage({super.key,required this.store,required this.allowSelect,
    this.suggestedHost='',this.suggestedPort='47360',this.accent='Lima',this.onAccent});
  @override State<NexusProfilesPage> createState()=>_NexusProfilesPageState();
}

class _NexusProfilesPageState extends State<NexusProfilesPage> {
  List<ConsoleProfile> profiles=[];
  bool working=true,loaded=false;
  String? error;
  late String accent;
  bool changingAccent=false;
  @override void initState(){super.initState();accent=widget.accent;load();}
  Future<void> changeAccent(String value) async{
    if(changingAccent||widget.onAccent==null)return;
    setState(()=>changingAccent=true);
    try{await widget.onAccent!(value);if(mounted)setState(()=>accent=value);}
    catch(_){if(mounted)setState(()=>error='Não foi possível salvar a aparência.');}
    finally{if(mounted)setState(()=>changingAccent=false);}
  }
  Future<void> load() async{
    try{
      final values=await widget.store.read();
      if(mounted)setState((){profiles=values;loaded=true;error=null;});
    }catch(_){if(mounted)setState(()=>error='Não foi possível ler os perfis. Nenhum dado foi alterado.');}
    finally{if(mounted)setState(()=>working=false);}
  }
  Future<void> persist(List<ConsoleProfile> values) async{
    if(working||!loaded)return;
    setState((){working=true;error=null;});
    try{
      await widget.store.write(values);
      if(mounted)setState(()=>profiles=values);
    }catch(_){if(mounted)setState(()=>error='Não foi possível gravar. A lista anterior foi mantida.');}
    finally{if(mounted)setState(()=>working=false);}
  }
  Future<void> edit([int? index]) async {
    final existing=index==null?null:profiles[index];
    final result=await showDialog<ConsoleProfile>(context:context,builder:(context)=>_ProfileEditor(
      existing:existing,host:widget.suggestedHost,port:widget.suggestedPort));
    if(!mounted||result==null)return;
    final values=[...profiles];
    if(values.asMap().entries.any((entry)=>entry.key!=index&&entry.value.endpoint==result.endpoint)){
      setState(()=>error='Este IP e porta já estão cadastrados.');return;
    }
    if(index==null)values.add(result);else values[index]=result;
    await persist(values);
  }
  Future<void> remove(int index) async {
    final confirmed=await showDialog<bool>(context:context,builder:(context)=>AlertDialog(
      title:const Text('Excluir perfil?'),content:Text(profiles[index].name),actions:[
        TextButton(onPressed:()=>Navigator.pop(context,false),child:const Text('Cancelar')),
        FilledButton(onPressed:()=>Navigator.pop(context,true),child:const Text('Excluir')),
      ]));
    if(!mounted||confirmed!=true)return;
    await persist([...profiles]..removeAt(index));
  }
  @override Widget build(BuildContext context)=>Scaffold(
    appBar:AppBar(title:const Text('Dispositivos e configurações')),
    body:SafeArea(child:SingleChildScrollView(padding:const EdgeInsets.all(16),
      child:Center(child:ConstrainedBox(constraints:const BoxConstraints(maxWidth:760),
        child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
          const NexusHeading('Meus consoles','Endereços salvos neste dispositivo. O pareamento continua obrigatório.'),
          const SizedBox(height:16),
          if(error!=null)NexusPanel(child:Text(error!,style:const TextStyle(color:Colors.orangeAccent))),
          if(working)const LinearProgressIndicator(),
          if(loaded)...[
            NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
              Wrap(alignment:WrapAlignment.spaceBetween,crossAxisAlignment:WrapCrossAlignment.center,spacing:8,runSpacing:8,children:[
                Text('${profiles.length} de ${ProfileStore.maxProfiles} perfis'),
                FilledButton.icon(onPressed:working||profiles.length>=ProfileStore.maxProfiles?null:()=>edit(),
                  icon:const Icon(Icons.add),label:const Text('Adicionar console')),
              ]),
              if(profiles.isEmpty)const Padding(padding:EdgeInsets.symmetric(vertical:16),child:Text('Nenhum console salvo.')),
              for(var i=0;i<profiles.length;i++)Material(type:MaterialType.transparency,child:ListTile(
                contentPadding:EdgeInsets.zero,leading:Icon(Icons.dns_outlined,color:nexusAccent(context)),
                title:Text(profiles[i].name),subtitle:Text(profiles[i].endpoint),
                onTap:working||!widget.allowSelect?null:()=>Navigator.pop(context,profiles[i]),
                trailing:PopupMenuButton<String>(enabled:!working,onSelected:(action){
                  if(action=='edit')edit(i);if(action=='remove')remove(i);
                },itemBuilder:(context)=>const [
                  PopupMenuItem(value:'edit',child:Text('Editar')),
                  PopupMenuItem(value:'remove',child:Text('Excluir')),
                ]),
              )),
            ])),
            const SizedBox(height:12),
          ],
          if(!widget.allowSelect)const NexusPanel(child:Text('Desconecte a sessão atual antes de escolher outro console.')),
          const SizedBox(height:12),
          if(widget.onAccent!=null)...[
            NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
              const Text('Aparência',style:TextStyle(fontSize:18,fontWeight:FontWeight.w700)),
              const SizedBox(height:8),
              const Text('Cor de destaque do tema escuro',style:TextStyle(color:nexusMuted)),
              const SizedBox(height:10),
              Wrap(spacing:8,runSpacing:8,children:[
                for(final name in accentNames)ChoiceChip(avatar:CircleAvatar(backgroundColor:accentColor(name),radius:8),
                  label:Text(name),selected:accent==name,onSelected:changingAccent?null:(selected){if(selected)changeAccent(name);}),
              ]),
            ])),const SizedBox(height:12),
          ],
          const NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
            Text('Privacidade e segurança',style:TextStyle(fontWeight:FontWeight.w700,fontSize:18)),
            SizedBox(height:8),
            Text('Somente nome, IP e porta são gravados. A impressão digital deve ser conferida novamente; códigos e sessões não são armazenados. Sem conexão automática.'),
            SizedBox(height:12),
            Text('Nexus360 • Rede local • Sem dependência do Infinity360',style:TextStyle(color:nexusMuted)),
          ])),
        ]))))),
  );
}

class _ProfileEditor extends StatefulWidget{
  final ConsoleProfile? existing;
  final String host,port;
  const _ProfileEditor({this.existing,required this.host,required this.port});
  @override State<_ProfileEditor> createState()=>_ProfileEditorState();
}
class _ProfileEditorState extends State<_ProfileEditor>{
  late final TextEditingController name,host,port;
  String? error;
  @override void initState(){
    super.initState();name=TextEditingController(text:widget.existing?.name??'');
    host=TextEditingController(text:widget.existing?.host??widget.host);
    port=TextEditingController(text:widget.existing?.port.toString()??widget.port);
  }
  @override void dispose(){name.dispose();host.dispose();port.dispose();super.dispose();}
  void save(){
    try{Navigator.pop(context,ConsoleProfile(name.text,host.text,int.parse(port.text)));}
    catch(_){setState(()=>error='Informe nome, IP numérico e porta válida.');}
  }
  @override Widget build(BuildContext context)=>AlertDialog(
    title:Text(widget.existing==null?'Adicionar console':'Editar console'),
    content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
      TextField(controller:name,maxLength:48,decoration:const InputDecoration(labelText:'Nome do console')),
      const SizedBox(height:8),
      TextField(controller:host,decoration:const InputDecoration(labelText:'IP local'),autocorrect:false),
      const SizedBox(height:8),
      TextField(controller:port,decoration:const InputDecoration(labelText:'Porta'),keyboardType:TextInputType.number),
      if(error!=null)Text(error!,style:const TextStyle(color:Colors.orangeAccent)),
    ])),
    actions:[TextButton(onPressed:()=>Navigator.pop(context),child:const Text('Cancelar')),
      FilledButton(onPressed:save,child:const Text('Salvar'))],
  );
}
