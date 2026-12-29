import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/profile_store.dart';
import 'package:nexus360/profiles_ui.dart';
import 'package:nexus360/nexus_ui.dart';
import 'package:material_ui/material_ui.dart';

class MemoryProfiles extends ProfileStore {
  MemoryProfiles():super(Directory.systemTemp);
  List<ConsoleProfile> values=[ConsoleProfile('Console de teste','192.168.1.8',47360)];
  @override Future<List<ConsoleProfile>> read() async=>[...values];
  @override Future<void> write(List<ConsoleProfile> entries) async{values=[...entries];}
}
void main(){
  test('persists addresses only, rejects duplicates and corruption',()async{
    final dir=await Directory.systemTemp.createTemp('nexus-profiles-test-');
    try{
      final store=ProfileStore(dir);
      expect(await store.read(),isEmpty);
      final a=ConsoleProfile('  Sala  ','192.168.1.8',47360);
      final b=ConsoleProfile('Quarto','192.168.1.9',47360);
      await store.write([a,b]);
      final restored=await ProfileStore(dir).read();
      expect(restored.map((e)=>e.name),['Sala','Quarto']);
      expect(restored.first.toJson().keys,unorderedEquals(['name','host','port']));
      await expectLater(store.write([a,a]),throwsA(isA<FormatException>()));
      expect((await store.read()).length,2);
      await store.write([b]);
      expect((await store.read()).single.name,'Quarto');
      await store.file.writeAsString('invalid json');
      await expectLater(store.read(),throwsA(isA<FormatException>()));
    }finally{await dir.delete(recursive:true);}
  });
  test('validates numerical endpoints and profile bounds',(){
    expect(()=>ConsoleProfile('','127.0.0.1',47360),throwsFormatException);
    expect(()=>ConsoleProfile('Test','example.org',47360),throwsFormatException);
    expect(()=>ConsoleProfile('Test','127.0.0.1',0),throwsFormatException);
    expect(ConsoleProfile('IPv6','::1',47360).endpoint,'[::1]:47360');
  });
  testWidgets('profile selection is disabled when a session is active',(tester)async{
    final store=MemoryProfiles();
    await tester.pumpWidget(MaterialApp(theme:nexusTheme(),home:NexusProfilesPage(store:store,allowSelect:false)));
    await tester.pumpAndSettle();
    expect(find.text('Console de teste'),findsOneWidget);
    expect(find.text('Desconecte a sessão atual antes de escolher outro console.'),findsOneWidget);
    final tile=tester.widget<ListTile>(find.ancestor(of:find.text('Console de teste'),matching:find.byType(ListTile)));
    expect(tile.onTap,isNull);
    expect(tester.takeException(),isNull);
  });
  testWidgets('startup reveal settles without a network request',(tester)async{
    await tester.pumpWidget(MaterialApp(theme:nexusTheme(),home:const NexusStartup(
      enabled:true,child:Scaffold(body:Text('Pronto')))));
    await tester.pumpAndSettle();
    expect(find.text('Pronto'),findsOneWidget);
    expect(find.byType(NexusBrand),findsNothing);
  });
}
