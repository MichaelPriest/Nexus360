// Exercise the real client outside Flutter widget-test HTTP overrides.
import 'dart:io';
import 'package:nexus360/client.dart';
import 'package:nexus360/transfer_store.dart';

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
    if (!caps.contains('downloads')) throw StateError('Download capability missing');
    final index = await client.request('GET','/v1/downloads');
    final offers = index['items'];
    if(index['source']!='local_offers'||offers is! List||offers.length!=1) {
      throw StateError('Invalid offer index');
    }
    final offer=DownloadOffer.fromMap(offers.first as Map);
    final dir=await Directory.systemTemp.createTemp('nexus-download-smoke-');
    try {
      final saved=await fetchOffer(client,offer,dir);
      final raw=await saved.readAsBytes();
      if(raw.length!=76800) throw StateError('Incorrect size');
      for(var i=0;i<raw.length;i++){if(raw[i]!=i%256)throw StateError('Incorrect contents');}
      final malicious=DownloadOffer.fromMap({...(offers.first as Map),'sha256':List.filled(64,'0').join()});
      var rejected=false;
      try {await fetchOffer(client,malicious,dir);} on FormatException {rejected=true;}
      if(!rejected||await dir.list().length!=1)throw StateError('Invalid digest or cleanup');
      var cancelled=false;
      try {await fetchOffer(client,offer,dir,cancelled:()=>true);} on StateError {cancelled=true;}
      if(!cancelled||await dir.list().length!=1)throw StateError('Cancellation cleanup failed');
    } finally {await dir.delete(recursive:true);}
    final resumeDir=await Directory.systemTemp.createTemp('nexus-resume-smoke-');
    try{
      final store=TransferStore(resumeDir);
      var paused=false;
      try{
        await store.receive(client,offer,progress:(done,total){if(done>=32768)paused=true;},paused:()=>paused);
        throw StateError('Pause not respected');
      }on TransferPaused{/* expected */}
      final partial=await store.history();
      if(partial.length!=1||partial.first.complete||partial.first.received!=32768){
        throw StateError('Partial transfer not recorded');
      }
      // Recreate store to simulate reopening the app. Verify actual first requested offset.
      final reopened=TransferStore(resumeDir);
      final offsets=<int>[];
      final saved=await reopened.receiveUsing(client.pin,offer,(id,offset){
        offsets.add(offset);
        return client.request('GET','/v1/downloads/$id/$offset');
      });
      if(offsets.length!=2||offsets.first!=32768||offsets.last!=65536){
        throw StateError('Resume did not reuse prior chunk');
      }
      final raw=await saved.readAsBytes();
      if(raw.length!=76800)throw StateError('Resumed payload length');
      for(var i=0;i<raw.length;i++){if(raw[i]!=i%256)throw StateError('Resumed contents');}
      final history=await TransferStore(resumeDir).history();
      if(history.length!=1||!history.first.complete||history.first.received!=76800){
        throw StateError('Completed history missing');
      }
      final cached=await reopened.receiveUsing(client.pin,offer,(id,offset)async{
        throw StateError('Completed offer should not request another chunk');
      });
      if(cached.path!=saved.path)throw StateError('Duplicate transfer');
    }finally{await resumeDir.delete(recursive:true);}
    if(!caps.contains('uploads'))throw StateError('Upload capability missing');
    final upload=List<int>.generate(5200,(i)=>i%256);
    final uploaded=await uploadBytes(client,upload);
    final received=await File('${env['NEXUS_SMOKE_INBOX']}/$uploaded.bin').readAsBytes();
    if(received.length!=upload.length)throw StateError('Upload size mismatch');
    for(var i=0;i<upload.length;i++){if(upload[i]!=received[i])throw StateError('Upload content mismatch');}
    var stopUpload=false;
    var uploadCancelled=false;
    try{
      await uploadBytes(client,List.filled(3000,7),cancelled:()=>stopUpload,
        progress:(done,total){stopUpload=true;});
    }on StateError{uploadCancelled=true;}
    if(!uploadCancelled||await Directory(env['NEXUS_SMOKE_INBOX']!).list().length!=1){
      throw StateError('Upload abort cleanup failed');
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
