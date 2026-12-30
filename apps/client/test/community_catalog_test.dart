import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/community_catalog.dart';

void main(){
  test('only normalized local discovery metadata is accepted',(){
    final row={'item_id':'godsend-00000001','title':'Local title','kind':'xbox360','state':'requires_pc'};
    String doc(List items)=>jsonEncode({'version':1,'provider_id':'godsend-local','items':items});
    expect(parseCommunityCatalog(doc([row]),'godsend-local').single.title,'Local title');
    expect(()=>parseCommunityCatalog(doc([row,row]),'godsend-local'),throwsFormatException);
    expect(()=>parseCommunityCatalog(doc([{...row,'url':'https://example.invalid'}]),'godsend-local'),throwsFormatException);
    expect(()=>parseCommunityCatalog(doc([{...row,'state':'requires_assets'}]),'godsend-local'),throwsFormatException);
    expect(()=>parseCommunityCatalog(doc([row]),'omni360'),throwsFormatException);
  });
}
