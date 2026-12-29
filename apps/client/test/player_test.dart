import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/player_ui.dart';

Map<String,dynamic> fixture()=>{'mode':'simulator','player':{'name':'Demo','gamerscore':100},
  'recent_games':[{'id':'demo','name':'Jogo demo','earned_score':100,'total_score':200,'unlocked':2,'total':4}]};

void main(){
  test('player requires simulator and explicit capability',(){
    expect(supportsPlayer({'mode':'simulator'}),isFalse);
    expect(supportsPlayer({'mode':'native','capabilities':[playerCapability]}),isFalse);
    expect(supportsPlayer({'mode':'simulator','capabilities':[playerCapability]}),isTrue);
  });
  test('read-only player snapshot validates scores and bounded rows',(){
    final valid=PlayerSnapshot.fromMap(fixture());
    expect(valid.gamerscore,100);
    expect(valid.recentGames.single.unlocked,2);
    for(final entry in {'earned_score':201,'unlocked':5,'total':-1,'id':'../x','name':'\n','total_score':true}.entries){
      final invalid=fixture();
      invalid['recent_games'][0][entry.key]=entry.value;
      expect(()=>PlayerSnapshot.fromMap(invalid),throwsFormatException);
    }
    final duplicate=fixture();
    duplicate['recent_games'].add(duplicate['recent_games'][0]);
    expect(()=>PlayerSnapshot.fromMap(duplicate),throwsFormatException);
    final oversized=fixture();
    oversized['recent_games']=List.filled(21,oversized['recent_games'][0]);
    expect(()=>PlayerSnapshot.fromMap(oversized),throwsFormatException);
    final inconsistent=fixture();
    inconsistent['player']['gamerscore']=99;
    expect(()=>PlayerSnapshot.fromMap(inconsistent),throwsFormatException);
    expect(()=>PlayerSnapshot.fromMap(fixture()..['mode']='native'),throwsFormatException);
  });
}
