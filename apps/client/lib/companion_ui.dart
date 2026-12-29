import 'dart:convert';
import 'package:material_ui/material_ui.dart';
import 'client.dart';
import 'nexus_ui.dart';

const companionCapability = 'companion_controls_simulated';
const companionCommands = {'play','pause','stop','forward','rewind'};

bool supportsCompanion(Map<String,dynamic> status) =>
  status['mode']=='simulator' && capabilitiesOf(status).contains(companionCapability);

bool validCompanionText(String text) =>
  text.isNotEmpty && utf8.encode(text).length<=256 &&
  !text.runes.any((r)=>r<32 || (r>=127 && r<=159) || (r>=0xd800 && r<=0xdfff));

class CompanionSnapshot {
  final String state;
  final int position,duration;
  final bool keyboardOpen;
  const CompanionSnapshot(this.state,this.position,this.duration,this.keyboardOpen);
  factory CompanionSnapshot.fromMap(Map<String,dynamic> data) {
    final media=data['media'];
    if(data['mode']!='simulator'||media is! Map||data['keyboard_open'] is! bool){
      throw const FormatException('Resposta de laboratório inválida');
    }
    final state=media['state'],position=media['position_seconds'],duration=media['duration_seconds'];
    if(state is! String||!{'playing','paused','stopped'}.contains(state)||
      position is! int||duration is! int||duration<=0||position<0||position>duration){
      throw const FormatException('Estado de mídia inválido');
    }
    return CompanionSnapshot(state,position,duration,data['keyboard_open'] as bool);
  }
}

class NexusCompanionView extends StatefulWidget {
  final NexusClient? client;
  final Map<String,dynamic>? previewData;
  const NexusCompanionView({super.key,this.client,this.previewData});
  @override State<NexusCompanionView> createState()=>_NexusCompanionViewState();
}

class _NexusCompanionViewState extends State<NexusCompanionView> {
  final text=TextEditingController();
  CompanionSnapshot? snapshot;
  bool busy=false;
  String message='';
  bool get active=>widget.client!=null&&!busy;
  @override void initState(){
    super.initState();
    if(widget.previewData!=null){
      snapshot=CompanionSnapshot.fromMap(widget.previewData!);
    }else if(widget.client!=null){
      execute();
    }
  }
  Future<void> execute({String? command,bool sendText=false}) async {
    final client=widget.client;
    if(client==null||busy)return;
    final pending=text.text;
    if(sendText&&!validCompanionText(pending)){
      setState(()=>message='Digite de 1 a 256 bytes, sem caracteres de controle.');
      return;
    }
    if(command!=null&&!companionCommands.contains(command))return;
    setState((){busy=true;message='';});
    try{
      final status=await client.request('GET','/v1/status');
      if(!supportsCompanion(status))throw StateError('Recurso indisponível');
      final current=CompanionSnapshot.fromMap(await client.request('GET','/v1/companion'));
      if(sendText){
        if(!current.keyboardOpen)throw StateError('Teclado fechado');
        final ack=await client.request('POST','/v1/companion/text',{'text':pending});
        if(ack['mode']!='simulator'||ack['accepted_bytes']!=utf8.encode(pending).length){
          throw const FormatException('Confirmação inválida');
        }
        if(mounted){text.clear();message='Texto recebido pelo simulador.';}
      }
      final next=command==null?current:CompanionSnapshot.fromMap(
        await client.request('POST','/v1/companion/media',{'command':command}));
      if(mounted)setState(()=>snapshot=next);
    }catch(_){
      if(mounted)setState((){snapshot=null;message='Não foi possível confirmar o recurso de laboratório.';});
    }finally{
      if(mounted)setState(()=>busy=false);
    }
  }
  @override void dispose(){text.dispose();super.dispose();}
  @override Widget build(BuildContext context){
    final value=snapshot;
    const labels={'playing':'Reproduzindo','paused':'Pausado','stopped':'Parado'};
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const NexusHeading('Segunda tela','Controle de mídia e teclado remoto • simulação'),
      const SizedBox(height:12),
      const Text('Não controla um Xbox real. Nenhuma mídia é reproduzida.'),
      Align(alignment:Alignment.centerRight,child:TextButton.icon(onPressed:active?()=>execute():null,
        icon:const Icon(Icons.refresh),label:const Text('Atualizar'))),
      if(busy)const LinearProgressIndicator(),
      if(value!=null)...[
        NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
          const Text('Mídia de demonstração',style:TextStyle(fontWeight:FontWeight.w700,fontSize:18)),
          const SizedBox(height:8),
          Text(labels[value.state]??'Indisponível'),
          const SizedBox(height:12),
          LinearProgressIndicator(value:value.position/value.duration),
          const SizedBox(height:6),
          Text('${value.position} s / ${value.duration} s'),
          Wrap(spacing:4,children:[
            for(final entry in const [('rewind',Icons.fast_rewind,'Voltar 15 s'),('play',Icons.play_arrow,'Reproduzir'),
              ('pause',Icons.pause,'Pausar'),('stop',Icons.stop,'Parar'),('forward',Icons.fast_forward,'Avançar 15 s')])
              IconButton(tooltip:entry.$3,onPressed:active?()=>execute(command:entry.$1):null,icon:Icon(entry.$2)),
          ]),
        ])),
        const SizedBox(height:14),
        NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
          const Text('Teclado remoto',style:TextStyle(fontWeight:FontWeight.w700,fontSize:18)),
          const SizedBox(height:8),
          Text(value.keyboardOpen?'Campo de teste disponível':'Campo de teste fechado'),
          const SizedBox(height:12),
          TextField(controller:text,enabled:active&&value.keyboardOpen,maxLines:1,
            autocorrect:false,enableSuggestions:false,
            decoration:const InputDecoration(labelText:'Texto de teste',helperText:'Não envie senhas. Até 256 bytes.')),
          const SizedBox(height:10),
          FilledButton.icon(onPressed:active&&value.keyboardOpen?()=>execute(sendText:true):null,
            icon:const Icon(Icons.send),label:const Text('Enviar texto')),
        ])),
      ],
      if(message.isNotEmpty)Padding(padding:const EdgeInsets.only(top:12),child:Text(message)),
    ]);
  }
}
