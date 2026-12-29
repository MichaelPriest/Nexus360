import 'package:nexus360/status_view.dart';
import 'dart:convert';
import 'dart:io';
import 'package:crypto/crypto.dart';
import 'package:nexus360/transfer_store.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/main.dart';
import 'package:nexus360/client.dart';

void main() {
  test('resume store: partial crash recovery, wrong digest and identity isolation', () async {
    final root=await Directory.systemTemp.createTemp('nexus-store-test-');
    try {
      final bytes=List<int>.generate(70000,(i)=>i%256);
      final digest=sha256.convert(bytes).toString();
      final offer=DownloadOffer.fromMap({'id':1,'size_bytes':bytes.length,'name':'sample.bin','sha256':digest});
      final pin=List.filled(64,'a').join();
      final otherPin=List.filled(64,'b').join();
      expect(TransferStore.keyFor(pin,offer),isNot(TransferStore.keyFor(otherPin,offer)));
      final store=TransferStore(root);
      var first=true;
      Future<Map<String,dynamic>> chunk(int id,int offset) async {
        final end=offset+32768<bytes.length?offset+32768:bytes.length;
        return {'id':id,'offset':offset,'data_hex':bytes.sublist(offset,end).map((b)=>b.toRadixString(16).padLeft(2,'0')).join()};
      }
      await expectLater(store.receiveUsing(pin,offer,(id,offset)async{
        if(!first)throw const SocketException('interrupted');
        first=false;return chunk(id,offset);
      }),throwsA(isA<SocketException>()));
      final history=await store.history();
      expect(history.single.received,32768);
      final key=TransferStore.keyFor(pin,offer);
      final part=File('${root.path}/nexus-transfers-v1/$key/payload.part');
      await part.writeAsBytes([1,2,3],mode:FileMode.append);
      final offsets=<int>[];
      final file=await TransferStore(root).receiveUsing(pin,offer,(id,offset){
        offsets.add(offset);return chunk(id,offset);
      });
      expect(offsets,[32768,65536]);
      expect(await file.readAsBytes(),bytes);
      expect((await store.history()).single.complete,isTrue);
      final wrong=DownloadOffer.fromMap({'id':1,'size_bytes':bytes.length,'name':'bad','sha256':List.filled(64,'0').join()});
      await expectLater(store.receiveUsing(pin,wrong,chunk),throwsFormatException);
      final badKey=TransferStore.keyFor(pin,wrong);
      expect(await File('${root.path}/nexus-transfers-v1/$badKey/payload.part').exists(),isFalse);
    }finally{await root.delete(recursive:true);}
  });
  test('download offer bounds', () {
    final valid={'id':1,'size_bytes':32768,'name':'arquivo.txt','sha256':List.filled(64,'0').join()};
    expect(DownloadOffer.fromMap(valid).size,32768);
    expect(()=>DownloadOffer.fromMap({...valid,'id':0}),throwsFormatException);
    expect(()=>DownloadOffer.fromMap({...valid,'size_bytes':DownloadOffer.maxBytes+1}),throwsFormatException);
    expect(()=>DownloadOffer.fromMap({...valid,'sha256':'bad'}),throwsFormatException);
  });
  test('file sizes use binary units', () {
    expect(fileSizeLabel(5),'5 B');
    expect(fileSizeLabel(1024),'1.0 KiB');
    expect(fileSizeLabel(1048576),'1.0 MiB');
    expect(fileSizeLabel(null),'Tamanho indisponível');
  });
  test('inventory search by name or ID', () {
    final item = {'name':'Jogo próprio','id':'ABC12345'};
    expect(inventoryMatches(item,'  jogo '),isTrue);
    expect(inventoryMatches(item,'abc12345'),isTrue);
    expect(inventoryMatches(item,'outro'),isFalse);
    expect(inventoryMatches('Dashboard local','LOCAL'),isTrue);
  });
  test('status uses real units and marks missing data', () {
    expect(statusLabel('storage_bytes'), 'Armazenamento total');
    expect(statusValue('storage_bytes',1073741824), '1.0 GiB');
    expect(statusValue('storage_free_bytes',null), 'Não disponível');
    expect(statusValue('language_id',9), 'Português');
    expect(statusValue('network_link',true), 'Ativo');
    expect(statusValue('hardware_verified',false), 'Ainda não');
  });
  test('capabilities do not invent hardware control', () {
    expect(capabilitiesOf({'mode':'cpp-host','capabilities':['status','logout']}), {'status','logout'});
    expect(capabilitiesOf({'mode':'unknown'}).contains('input'), false);
    expect(capabilitiesOf({'mode':'simulator'}).contains('input'), true);
  });
  test('diagnostic probe cannot be paired', () {
    final d = DetectedConsole.fromPacket('127.0.0.1', utf8.encode(
      '{"protocol":1,"name":"Probe","mode":"native-probe","port":0,"pairing":false}'));
    expect(d?.pairingAvailable, false);
    expect(d?.port, 0);
  });
  test('malformed discovery ignored', () {
    expect(DetectedConsole.fromPacket('127.0.0.1', utf8.encode('not-json')), isNull);
    expect(DetectedConsole.fromPacket('127.0.0.1', utf8.encode(
      '{"protocol":1,"name":"Probe","mode":"native-probe","port":0}')), isNull);
    expect(DetectedConsole.fromPacket('127.0.0.1', utf8.encode(
      '{"protocol":1,"name":"Probe","mode":"native-probe","port":47360,"pairing":true}')), isNull);
  });
  testWidgets('initial pairing screen', (tester) async {
    await tester.pumpWidget(const NexusApp());
    expect(find.text('Conectar dispositivo'), findsOneWidget);
    expect(find.text('Parear com segurança'), findsOneWidget);
  });
  test('invalid fingerprint fails closed', () {
    expect(()=>NexusClient('127.0.0.1',47360,'bad'), throwsFormatException);
  });
}
