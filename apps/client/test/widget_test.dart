import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/main.dart';
import 'package:nexus360/client.dart';

void main() {
  testWidgets('initial pairing screen', (tester) async {
    await tester.pumpWidget(const NexusApp());
    expect(find.text('Conectar dispositivo'), findsOneWidget);
    expect(find.text('Parear com segurança'), findsOneWidget);
  });
  test('invalid fingerprint fails closed', () {
    expect(()=>NexusClient('127.0.0.1',47360,'bad'), throwsFormatException);
  });
}
