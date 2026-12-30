import 'dart:io';
import 'package:crypto/crypto.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/direct_store.dart';

void main(){
  test('HTTPS public release redirect allowlist',(){
    expect(permittedPublicUrl(Uri.parse('https://release-assets.githubusercontent.com/a?sig=test'),first:false),isTrue);
    for(final s in ['http://release-assets.githubusercontent.com/a','https://github.com.evil.invalid/a',
      'https://user@release-assets.githubusercontent.com/a','https://127.0.0.1/a']){
      expect(permittedPublicUrl(Uri.parse(s),first:false),isFalse);
    }
  });
  test('publish verified ZIP only and clean failures',()async{
    final base=await Directory.systemTemp.createTemp('nexus-public-test-');
    addTearDown(()=>base.delete(recursive:true));
    final data=[1,2,3];
    final item=DirectStoreItem('test','Test','1','test.zip',sha256.convert(data).toString(),
      Uri.parse('https://github.com/demo/repo/releases/download/v/test.zip'),3,false);
    final ok=await savePublicPackage(base,item,Stream.value(data),cancelled:()=>false,progress:(_,__){});
    expect(await ok.readAsBytes(),data);
    for(final bad in [[1,2],[1,2,4],[1,2,3,4]]){
      await expectLater(savePublicPackage(base,item,Stream.value(bad),cancelled:()=>false,progress:(_,__){}),throwsFormatException);
    }
    await expectLater(savePublicPackage(base,item,Stream.value(data),cancelled:()=>true,progress:(_,__){}),throwsFormatException);
    expect(await ok.parent.parent.list().length,1);
  });
}
