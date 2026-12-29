import 'package:material_ui/material_ui.dart';
import 'client.dart';
import 'nexus_ui.dart';

const playerCapability='player_simulated';
bool supportsPlayer(Map<String,dynamic> status)=>
    status['mode']=='simulator'&&capabilitiesOf(status).contains(playerCapability);

class PlayerGame {
  final String id,name;
  final int earnedScore,totalScore,unlocked,total;
  const PlayerGame(this.id,this.name,this.earnedScore,this.totalScore,this.unlocked,this.total);
}
class PlayerSnapshot {
  final String name;
  final int gamerscore;
  final List<PlayerGame> recentGames;
  const PlayerSnapshot(this.name,this.gamerscore,this.recentGames);
  static String label(dynamic value){
    if(value is! String||value.trim().isEmpty||value.length>80||
        value.codeUnits.any((c)=>c<32||(c>=127&&c<=159))){
      throw const FormatException('Nome inválido');
    }
    return value;
  }
  static int number(dynamic value,int maximum){
    if(value is! int||value<0||value>maximum)throw const FormatException('Pontuação inválida');
    return value;
  }
  factory PlayerSnapshot.fromMap(Map<String,dynamic> data){
    final player=data['player'],rows=data['recent_games'];
    if(data['mode']!='simulator'||player is! Map||rows is! List||rows.length>20){
      throw const FormatException('Perfil inválido');
    }
    final name=label(player['name']),score=number(player['gamerscore'],100000000);
    final games=<PlayerGame>[],ids=<String>{};
    for(final row in rows){
      if(row is! Map)throw const FormatException('Jogo inválido');
      final id=row['id'];
      if(id is! String||!RegExp(r'^[a-zA-Z0-9_-]{1,64}$').hasMatch(id)||!ids.add(id)){
        throw const FormatException('Identificador inválido');
      }
      final total=number(row['total'],1000),maxScore=number(row['total_score'],100000);
      games.add(PlayerGame(id,label(row['name']),number(row['earned_score'],maxScore),
        maxScore,number(row['unlocked'],total),total));
    }
    if(games.fold<int>(0,(sum,g)=>sum+g.earnedScore)>score){
      throw const FormatException('Gamerscore inconsistente');
    }
    return PlayerSnapshot(name,score,List.unmodifiable(games));
  }
}

class NexusPlayerView extends StatefulWidget {
  final NexusClient? client;
  final Map<String,dynamic>? previewData;
  const NexusPlayerView({super.key,this.client,this.previewData});
  @override State<NexusPlayerView> createState()=>_NexusPlayerViewState();
}
class _NexusPlayerViewState extends State<NexusPlayerView> {
  PlayerSnapshot? snapshot;
  bool busy=false,failed=false;
  @override void initState(){
    super.initState();
    if(widget.previewData!=null){
      try{snapshot=PlayerSnapshot.fromMap(widget.previewData!);}catch(_){failed=true;}
    }else if(widget.client!=null){refresh();}
  }
  Future<void> refresh() async {
    final client=widget.client;
    if(busy||client==null||!mounted)return;
    setState((){busy=true;failed=false;snapshot=null;});
    try{
      if(!supportsPlayer(await client.request('GET','/v1/status')))throw StateError('Perfil indisponível');
      final result=PlayerSnapshot.fromMap(await client.request('GET','/v1/player'));
      if(mounted)setState(()=>snapshot=result);
    }catch(_){if(mounted)setState(()=>failed=true);}
    finally{if(mounted)setState(()=>busy=false);}
  }
  @override Widget build(BuildContext context){
    final data=snapshot;
    return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const NexusHeading('Jogador','Perfil e progresso de laboratório'),
      const SizedBox(height:12),
      const Text('Dados fictícios, somente leitura. Não conectado ao Xbox Live.'),
      const SizedBox(height:8),
      Align(alignment:Alignment.centerRight,child:OutlinedButton(
        onPressed:widget.client!=null&&!busy?refresh:null,child:const Text('Atualizar'))),
      if(busy)const LinearProgressIndicator(),
      if(failed)const NexusPanel(child:Text('Perfil indisponível nesta sessão.')),
      if(data!=null)...[
        NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
          const Icon(Icons.person_outline,size:40),
          const SizedBox(height:8),
          Text(data.name,style:const TextStyle(fontSize:21,fontWeight:FontWeight.w700)),
          const SizedBox(height:6),
          Text('${data.gamerscore} G',style:TextStyle(fontSize:28,color:nexusAccent(context),fontWeight:FontWeight.w700)),
          const Text('Gamerscore simulado'),
        ])),
        const SizedBox(height:20),
        const Text('Jogos recentes',style:TextStyle(fontSize:19,fontWeight:FontWeight.w700)),
        const SizedBox(height:8),
        if(data.recentGames.isEmpty)const Text('Nenhum jogo recente.'),
        for(final game in data.recentGames)Padding(padding:const EdgeInsets.only(bottom:8),
          child:NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
            Text(game.name,style:const TextStyle(fontWeight:FontWeight.w700)),
            const SizedBox(height:6),
            Text('${game.unlocked} de ${game.total} conquistas • ${game.earnedScore}/${game.totalScore} G'),
            const SizedBox(height:8),
            LinearProgressIndicator(value:game.total==0?0.0:game.unlocked/game.total),
          ]))),
      ],
    ]);
  }
}
