import 'dart:typed_data';
import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/store_artwork_remote.dart';

void main(){
  test('remote thumbnail verifies identity, dimensions and digest',(){
    final bytes=Uint8List(33);
    bytes.setAll(0,[137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82]);
    ByteData.sublistView(bytes)..setUint32(16,1)..setUint32(20,1);
    final raw={'provider_id':'demo','item_id':'one','format':'png',
      'data_hex':bytes.map((b)=>b.toRadixString(16).padLeft(2,'0')).join(),
      'sha256':sha256.convert(bytes).toString()};
    expect(parseRemoteArtwork(raw,'demo','one'),bytes);
    expect(()=>parseRemoteArtwork(raw,'other','one'),throwsFormatException);
    expect(()=>parseRemoteArtwork({...raw,'sha256':List.filled(64,'0').join()},'demo','one'),throwsFormatException);
  });
}
