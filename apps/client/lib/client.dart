import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:crypto/crypto.dart';

class DetectedConsole {
  final String host, name, mode;
  final int port;
  final bool pairingAvailable;
  DetectedConsole(this.host, this.name, this.mode, this.port,
      {this.pairingAvailable = true});

  static DetectedConsole? fromPacket(String host, List<int> bytes) {
    if (bytes.length > 512) return null;
    try {
      final data = jsonDecode(utf8.decode(bytes));
      if (data is! Map || data['protocol'] != 1 ||
          data['port'] is! int || data['name'] is! String ||
          data['mode'] is! String || (data['name'] as String).length > 80) {
        return null;
      }
      final port = data['port'] as int;
      final mode = data['mode'] as String;
      if (mode == 'native-probe') {
        if (port != 0 || data['pairing'] != false) return null;
        return DetectedConsole(host, data['name'], mode, port,
            pairingAvailable: false);
      }
      if (port < 1 || port > 65535) return null;
      return DetectedConsole(host, data['name'], mode, port, pairingAvailable: data['pairing'] != false);
    } catch (_) {
      return null;
    }
  }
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
        final device = DetectedConsole.fromPacket(p.address.address, p.data);
        if (device == null || found.length >= 64) continue;
        found['${device.host}:${device.port}'] = device;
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
      [Map<String, dynamic>? data]) => _request(method, base.replace(path: path), data);

  Future<Map<String, dynamic>> requestQuery(String path, Map<String, String> query) =>
      _request('GET', base.replace(path: path, queryParameters: query), null);

  Future<Map<String, dynamic>> _request(String method, Uri uri,
      Map<String, dynamic>? data) async {
    final req = await _http.openUrl(method, uri)
        .timeout(const Duration(seconds: 8));
    req.followRedirects = false;
    req.headers.contentType = ContentType.json;
    if (_token != null) req.headers.set('Authorization', 'Bearer $_token');
    final bytes = data == null ? <int>[] : utf8.encode(jsonEncode(data));
    req.contentLength = bytes.length;
    if (bytes.isNotEmpty) req.add(bytes);
    final response = await req.close().timeout(const Duration(seconds: 8));
    final result = await response.fold<List<int>>(<int>[], (acc, chunk) {
      if (acc.length + chunk.length > 262144) {
        throw const FormatException('Resposta excede o limite de 256 KiB');
      }
      return acc..addAll(chunk);
    }).timeout(const Duration(seconds: 8));
    if (response.statusCode != 200) {
      throw HttpException('HTTP ${response.statusCode}');
    }
    return Map<String, dynamic>.from(jsonDecode(utf8.decode(result)) as Map);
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

/// Unknown servers are read-only until explicitly advertising capabilities.
/// The reference simulator implements all legacy read endpoints and simulated input.
Set<String> capabilitiesOf(Map<String, dynamic> status) {
  final caps = status['capabilities'];
  if (caps is List) return caps.whereType<String>().toSet();
  if (status['mode'] == 'simulator') {
    return {'status','input','library','files','dashboards','plugins','downloads','logout'};
  }
  return {'status','logout'};
}

/// Local inventory search, never forwards user text to a console path.
bool inventoryMatches(dynamic item, String query) {
  final name = item is Map ? (item['name'] ?? '').toString() : item.toString();
  final id = item is Map ? (item['id'] ?? '').toString() : '';
  return '$name $id'.toLowerCase().contains(query.toLowerCase().trim());
}

/// An explicit local offer; metadata from the authenticated host is not a signature.
class DownloadOffer {
  static const chunkBytes = 32768;
  static const maxBytes = 32 * 1024 * 1024;
  final int id, size;
  final String name, digest;
  DownloadOffer._(this.id,this.size,this.name,this.digest);
  factory DownloadOffer.fromMap(Map item) {
    final id=item['id'], size=item['size_bytes'], name=item['name'], hash=item['sha256'];
    if(id is! int || id<1 || id>8 || size is! int || size<0 || size>maxBytes ||
        name is! String || name.isEmpty || name.length>128 ||
        hash is! String || !RegExp(r'^[0-9a-f]{64}$').hasMatch(hash)) {
      throw const FormatException('Oferta de download inválida');
    }
    return DownloadOffer._(id,size,name,hash);
  }
}

/// Save a verified payload in a unique subdirectory. Never trust a remote filename.
Future<File> fetchOffer(NexusClient client, DownloadOffer offer, Directory destination,
    {void Function(int,int)? progress, bool Function()? cancelled}) async {
  final folder=await destination.createTemp('nexus-');
  final part=File('${folder.path}${Platform.pathSeparator}payload.part');
  final target=File('${folder.path}${Platform.pathSeparator}payload.bin');
  RandomAccessFile? handle;
  try {
    handle=await part.open(mode:FileMode.write);
    var offset=0;
    while(offset<offer.size) {
      if(cancelled?.call()==true) throw StateError('Download cancelado');
      final reply=await client.request('GET','/v1/downloads/${offer.id}/$offset');
      final raw=reply['data_hex'];
      final remaining=offer.size-offset;
      final count=remaining<DownloadOffer.chunkBytes?remaining:DownloadOffer.chunkBytes;
      if(reply['id']!=offer.id || reply['offset']!=offset || raw is! String ||
          raw.length!=count*2 || !RegExp(r'^[0-9a-f]+$').hasMatch(raw)) {
        throw const FormatException('Bloco de download inválido');
      }
      final bytes=List<int>.generate(count,(i)=>int.parse(raw.substring(i*2,i*2+2),radix:16));
      if(cancelled?.call()==true) throw StateError('Download cancelado');
      await handle.writeFrom(bytes);
      offset+=count;
      progress?.call(offset,offer.size);
    }
    await handle.close(); handle=null;
    if(cancelled?.call()==true) throw StateError('Download cancelado');
    final digest=await sha256.bind(part.openRead()).first;
    if(cancelled?.call()==true) throw StateError('Download cancelado');
    if(digest.toString()!=offer.digest) throw const FormatException('SHA-256 divergente');
    return await part.rename(target.path);
  } catch (_) {
    try { await handle?.close(); } finally { await folder.delete(recursive:true); }
    rethrow;
  }
}

/// PC-only, explicitly enabled inbox. No file names or paths are transmitted.
const uploadMaxBytes = 1024 * 1024;
const uploadChunkBytes = 1536;
Future<String> uploadBytes(NexusClient client,List<int> bytes,
    {void Function(int,int)? progress,bool Function()? cancelled}) async {
  if(bytes.length>uploadMaxBytes||bytes.any((b)=>b<0||b>255)) {
    throw const FormatException('Arquivo excede 1 MiB ou conteúdo inválido');
  }
  final digest=sha256.convert(bytes).toString();
  var started=false;
  try {
    if(cancelled?.call()==true)throw StateError('Envio cancelado');
    final start=await client.request('POST','/v1/uploads/start',{'manifest':'$digest-${bytes.length}'});
    if(start['ok']!=true)throw const FormatException('Servidor não confirmou início');
    started=true;
    for(var offset=0;offset<bytes.length;offset+=uploadChunkBytes){
      if(cancelled?.call()==true)throw StateError('Envio cancelado');
      final end=offset+uploadChunkBytes<bytes.length?offset+uploadChunkBytes:bytes.length;
      final data=bytes.sublist(offset,end).map((b)=>b.toRadixString(16).padLeft(2,'0')).join();
      final reply=await client.request('POST','/v1/uploads/chunk/$offset',{'data':data});
      if(reply['ok']!=true)throw const FormatException('Bloco não confirmado');
      progress?.call(end,bytes.length);
    }
    if(cancelled?.call()==true)throw StateError('Envio cancelado');
    final reply=await client.request('POST','/v1/uploads/finish',{});
    if(reply['stored']!=true||reply['sha256']!=digest)throw const FormatException('Confirmação de envio inválida');
    started=false;
    return digest;
  }catch(_){
    if(started){try{await client.request('POST','/v1/uploads/abort',{});}catch(_){/* host expires partial */}}
    rethrow;
  }
}
