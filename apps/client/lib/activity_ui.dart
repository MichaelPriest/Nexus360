import 'dart:async';
import 'package:material_ui/material_ui.dart';
import 'client.dart';
import 'nexus_ui.dart';

const activityCapability='activity_simulated';
const activityKinds={
  'media_changed':'Comando de mídia recebido',
  'keyboard_submitted':'Texto de teste recebido',
  'download_changed':'Fila simulada atualizada',
  'input_received':'Comando de controle recebido',
};
bool supportsActivity(Map<String,dynamic> status)=>
  status['mode']=='simulator'&&capabilitiesOf(status).contains(activityCapability);

class ActivityEvent {
  final int sequence;
  final String kind;
  const ActivityEvent(this.sequence,this.kind);
}

class ActivityPage {
  final List<ActivityEvent> items;
  final int cursor;
  final bool gap;
  const ActivityPage(this.items,this.cursor,this.gap);
  factory ActivityPage.fromMap(Map<String,dynamic> data,{required int after}){
    final rows=data['items'],next=data['next_cursor'],gap=data['gap'];
    if(data['mode']!='simulator'||rows is! List||rows.length>50||
      next is! int||gap is! bool||after<0||next<after){
      throw const FormatException('Página de atividades inválida');
    }
    final items=<ActivityEvent>[];
    var last=after;
    for(final row in rows){
      if(row is! Map)throw const FormatException('Evento inválido');
      final sequence=row['sequence'],kind=row['kind'];
      if(sequence is! int||sequence<=last||
        (sequence!=last+1&&(!gap||items.isNotEmpty))||
        kind is! String||!activityKinds.containsKey(kind)){
        throw const FormatException('Evento inválido');
      }
      items.add(ActivityEvent(sequence,kind));last=sequence;
    }
    if(next!=last||(gap&&(items.isEmpty||items.first.sequence==after+1))){
      throw const FormatException('Cursor inválido');
    }
    return ActivityPage(List.unmodifiable(items),next,gap);
  }
}

class NexusActivityView extends StatefulWidget {
  final NexusClient? client;
  final Map<String,dynamic>? previewData;
  const NexusActivityView({super.key,this.client,this.previewData});
  @override State<NexusActivityView> createState()=>_NexusActivityViewState();
}
class _NexusActivityViewState extends State<NexusActivityView> with WidgetsBindingObserver {
  List<ActivityEvent> events=[];
  int cursor=0,readThrough=0;
  bool busy=false,gap=false,failed=false,foreground=true;
  Timer? timer;
  @override void initState(){
    super.initState();WidgetsBinding.instance.addObserver(this);
    if(widget.previewData!=null){
      final page=ActivityPage.fromMap(widget.previewData!,after:0);
      events=page.items;cursor=page.cursor;gap=page.gap;
    }else if(widget.client!=null){
      refresh();timer=Timer.periodic(const Duration(seconds:8),(_){
        if(foreground&&!failed)refresh();
      });
    }
  }
  @override void didChangeAppLifecycleState(AppLifecycleState state){
    foreground=state==AppLifecycleState.resumed;
  }
  Future<void> refresh({bool reset=false}) async {
    final client=widget.client;
    if(client==null||busy||!mounted)return;
    setState((){busy=true;if(reset){events=[];cursor=0;readThrough=0;gap=false;}failed=false;});
    try{
      final status=await client.request('GET','/v1/status');
      if(!supportsActivity(status))throw StateError('Atividades indisponíveis');
      final page=ActivityPage.fromMap(await client.requestQuery('/v1/activity',
        {'after':'$cursor','limit':'50'}),after:cursor);
      if(!mounted)return;
      setState((){
        final merged=[...events,...page.items];
        events=merged.length>128?merged.sublist(merged.length-128):merged;
        cursor=page.cursor;gap=gap||page.gap;
      });
    }catch(_){if(mounted)setState(()=>failed=true);}
    finally{if(mounted)setState(()=>busy=false);}
  }
  @override void dispose(){timer?.cancel();WidgetsBinding.instance.removeObserver(this);super.dispose();}
  @override Widget build(BuildContext context){
    final unread=events.where((event)=>event.sequence>readThrough).length;
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const NexusHeading('Atividades','Histórico temporário do simulador'),
      const SizedBox(height:12),
      const Text('Eventos de laboratório. Não são notificações reais do Xbox.'),
      const SizedBox(height:14),
      NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text('$unread não lidas',style:const TextStyle(fontSize:22,fontWeight:FontWeight.w700)),
        const SizedBox(height:8),
        Wrap(spacing:8,runSpacing:8,children:[
          OutlinedButton(onPressed:widget.client!=null&&!busy?()=>refresh():null,child:const Text('Atualizar')),
          TextButton(onPressed:unread>0?()=>setState(()=>readThrough=cursor):null,child:const Text('Marcar como lidas')),
        ]),
      ])),
      if(busy)const LinearProgressIndicator(),
      if(failed)...[
        const SizedBox(height:12),const Text('Não foi possível atualizar. Reconecte ou reinicie a consulta.'),
        TextButton(onPressed:busy?null:()=>refresh(reset:true),child:const Text('Reiniciar consulta')),
      ],
      if(gap)const Padding(padding:EdgeInsets.symmetric(vertical:12),
        child:Text('Parte dos eventos anteriores não está mais disponível.')),
      const SizedBox(height:14),
      if(events.isEmpty&&!busy&&!failed)const NexusPanel(child:Text('Nenhuma atividade recebida.')),
      for(final event in events.reversed)Padding(padding:const EdgeInsets.only(bottom:8),
        child:NexusPanel(padding:const EdgeInsets.all(6),child:ListTile(
          leading:Icon(event.sequence>readThrough?Icons.notifications_active_outlined:Icons.notifications_none),
          title:Text(activityKinds[event.kind]!),
          subtitle:Text('Evento ${event.sequence} • Simulação'),
        ))),
    ]);
  }
}
