// Exercise the real client outside Flutter widget-test HTTP overrides.
import 'dart:io';
import 'package:nexus360/client.dart';

Future<void> main() async {
  final env = Platform.environment;
  final host = '127.0.0.1';
  final port = int.parse(env['NEXUS_SMOKE_PORT']!);
  final fingerprint = env['NEXUS_SMOKE_PIN']!;
  final code = env['NEXUS_SMOKE_CODE']!;
  final wrong = NexusClient(host, port, List.filled(64, '0').join());
  var rejected = false;
  try {
    await wrong.pair(code);
  } catch (_) {
    rejected = true;
  } finally {
    wrong.close();
  }
  if (!rejected) throw StateError('Invalid fingerprint accepted');
  final client = NexusClient(host, port, fingerprint);
  try {
    await client.pair(code);
    final status = await client.request('GET', '/v1/status');
    final caps = capabilitiesOf(status);
    if (status['mode'] != 'cpp-host' ||
        status['hardware_verified'] != false ||
        caps.contains('input') || !caps.contains('status')) {
      throw StateError('Invalid capability response');
    }
    for (final section in ['library','dashboards','plugins']) {
      if (!caps.contains(section)) throw StateError('Inventory capability missing');
      final result = await client.request('GET','/v1/$section');
      final items = result['items'];
      if (result['source'] != 'owner_manifest' || result['hardware_verified'] != false ||
          items is! List || items.length != 1 ||
          !inventoryMatches(items.first,'local') && section != 'library' ||
          section == 'library' && !inventoryMatches(items.first,'ABCDEF01')) {
        throw StateError('Invalid inventory: $section');
      }
    }
    if (!caps.contains('files')) throw StateError('Share capability missing');
    final share = await client.request('GET','/v1/files');
    final files = share['items'];
    if (share['source'] != 'local_share' || share['hardware_verified'] != false ||
        files is! List || files.length != 1 || files.first['name'] != 'test.txt' ||
        files.first['size_bytes'] != 3) {
      throw StateError('Invalid local share');
    }
    var disabled = false;
    try {
      await client.request('POST', '/v1/input', {'button':'a'});
    } on HttpException catch (e) {
      disabled = e.message.contains('501');
    }
    if (!disabled) throw StateError('Disabled control not rejected');
    await client.logout();
    stdout.writeln('Dart-to-C++ TLS smoke test passed (read-only; no console).');
  } finally {
    client.close();
  }
}
