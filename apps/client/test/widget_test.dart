import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/main.dart';
import 'package:nexus360/client.dart';

void main() {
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
