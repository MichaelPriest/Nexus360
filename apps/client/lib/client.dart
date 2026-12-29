import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:crypto/crypto.dart';

class DetectedConsole {
  final String host, name, mode;
  final int port;
  DetectedConsole(this.host, this.name, this.mode, this.port);
}

Future<List<DetectedConsole>> discover() async {
  final socket = await RawDatagramSocket.bind(InternetAddress.anyIPv4, 0);
  final found = <String, DetectedConsole>{};
  try {
    socket.broadcastEnabled = true;
    final sub = socket.listen((event) {
      if (event != RawSocketEvent.read) return;
      Datagram? packet;
      while ((packet = socket.receive()) != null) {
        final p = packet!;
        try {
          final data = jsonDecode(utf8.decode(p.data));
          if (data is! Map || data['protocol'] != 1 ||
              data['port'] is! int || data['port'] < 1 ||
              data['port'] > 65535 || data['name'] is! String ||
              data['mode'] is! String) continue;
          final host = p.address.address;
          found['$host:${data['port']}'] =
              DetectedConsole(host, data['name'], data['mode'], data['port']);
        } catch (_) { /* Ignore malformed broadcasts. */ }
      }
    });
    try {
      socket.send(utf8.encode('NEXUS360_DISCOVER_V1'),
          InternetAddress('255.255.255.255'), 47361);
      socket.send(utf8.encode('NEXUS360_DISCOVER_V1'),
          InternetAddress.loopbackIPv4, 47361);
      await Future<void>.delayed(const Duration(seconds: 2));
      return found.values.toList();
    } finally {
      await sub.cancel();
    }
  } finally {
    socket.close();
  }
}

class NexusClient {
  final Uri base;
  final String pin;
  late final HttpClient _http;
  String? _token;
  NexusClient(String host, int port, String fingerprint)
      : base = Uri(scheme: 'https', host: host, port: port),
        pin = fingerprint.replaceAll(':', '').toLowerCase().trim() {
    if (InternetAddress.tryParse(host) == null || port < 1 || port > 65535 ||
        !RegExp(r'^[0-9a-f]{64}$').hasMatch(pin)) {
      throw const FormatException('IP, porta ou impressão digital inválidos');
    }
    _http = HttpClient(context: SecurityContext(withTrustedRoots: false))
      ..connectionTimeout = const Duration(seconds: 5)
      ..badCertificateCallback = (cert, host, port) =>
          host == base.host && port == base.port &&
          sha256.convert(cert.der).toString() == pin;
  }
  Future<Map<String, dynamic>> request(String method, String path,
      [Map<String, dynamic>? data]) async {
    final req = await _http.openUrl(method, base.replace(path: path))
        .timeout(const Duration(seconds: 8));
    req.followRedirects = false;
    req.headers.contentType = ContentType.json;
    if (_token != null) req.headers.set('Authorization', 'Bearer $_token');
    if (data != null) req.write(jsonEncode(data));
    final response = await req.close().timeout(const Duration(seconds: 8));
    final result = await response.transform(utf8.decoder).join()
        .timeout(const Duration(seconds: 8));
    if (response.statusCode != 200) {
      throw HttpException('HTTP ${response.statusCode}');
    }
    return Map<String, dynamic>.from(jsonDecode(result) as Map);
  }
  Future<void> pair(String code) async {
    final result = await request('POST', '/v1/pair', {'code': code.trim()});
    _token = result['token'] as String;
  }
  Future<void> logout() async {
    try { await request('POST', '/v1/logout', {}); }
    finally { close(); }
  }
  void close() { _token = null; _http.close(force: true); }
}
