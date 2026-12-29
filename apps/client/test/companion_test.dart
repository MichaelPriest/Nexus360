import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/companion_ui.dart';

void main(){
  test('capability is explicit and only supports simulator',(){
    expect(supportsCompanion({'mode':'simulator'}),isFalse);
    expect(supportsCompanion({'mode':'xsdk-lab','capabilities':[companionCapability]}),isFalse);
    expect(supportsCompanion({'mode':'simulator','capabilities':[companionCapability]}),isTrue);
  });
  test('keyboard limits use UTF-8 bytes',(){
    expect(validCompanionText('Olá'),isTrue);
    expect(validCompanionText(List.filled(128,'é').join()),isTrue);
    expect(validCompanionText(List.filled(129,'é').join()),isFalse);
    expect(validCompanionText('a\n'),isFalse);
    expect(validCompanionText(''),isFalse);
  });
  test('rejects invalid state, including non-simulator',(){
    Map<String,dynamic> payload(String mode,int position)=>{'mode':mode,'keyboard_open':true,
      'media':{'state':'paused','position_seconds':position,'duration_seconds':900}};
    expect(CompanionSnapshot.fromMap(payload('simulator',60)).position,60);
    expect(()=>CompanionSnapshot.fromMap(payload('xsdk-lab',60)),throwsFormatException);
    expect(()=>CompanionSnapshot.fromMap(payload('simulator',901)),throwsFormatException);
  });
}
