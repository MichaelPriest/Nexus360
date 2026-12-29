import 'package:nexus360/status_view.dart';
import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/main.dart';
import 'package:nexus360/client.dart';

void main() {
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
