import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/client.dart';
import 'package:nexus360/store_discovery.dart';

Map<String,dynamic> item({String id='a',bool installable=false})=> {
  'provider_id':'omni360','item_id':id,'title':'Example Port','kind':'port',
  'state':'requires_assets','installable':installable,
};
Map<String,dynamic> payload()=>{'total':1,'next_offset':null,'items':[item()]};

class DiscoveryClient extends NexusClient {
  final bool supported;
  Map<String,String>? parameters;
  DiscoveryClient(this.supported):super('127.0.0.1',47360,List.filled(64,'0').join());

  @override Future<Map<String,dynamic>> request(String method,String path,[Map<String,dynamic>? data]) async {
    expect(path,'/v1/status');
    return {'capabilities':supported?['store_discovery']:['status']};
  }
  @override Future<Map<String,dynamic>> requestQuery(String path,Map<String,String> query) async {
    expect(path,'/v1/store/discovery');
    parameters=query;
    return payload();
  }
}

void main(){
  test('metadata only and required assets displayed',(){
    final page=StoreDiscoveryPage.fromMap(payload(),offset:0);
    expect(page.items.single.title,'Example Port');
    expect(page.items.single.stateLabel,'Requer arquivos originais');
    expect(page.nextOffset,isNull);
  });
  test('reject forged installability, duplicates and bad pagination',(){
    expect(()=>StoreDiscoveryPage.fromMap({...payload(),'items':[item(installable:true)]},offset:0),throwsFormatException);
    expect(()=>StoreDiscoveryPage.fromMap({'total':2,'next_offset':null,'items':[item(),item()]},offset:0),throwsFormatException);
    expect(()=>StoreDiscoveryPage.fromMap({...payload(),'next_offset':50},offset:0),throwsFormatException);
    expect(()=>StoreDiscoveryPage.fromMap({...payload(),'total':5000},offset:0),throwsFormatException);
  });
  test('valid multipage metadata and last page',(){
    final first=StoreDiscoveryPage.fromMap({'total':51,'next_offset':50,
      'items':List.generate(50,(i)=>item(id:'item-$i'))},offset:0);
    expect(first.nextOffset,50);
    final last=StoreDiscoveryPage.fromMap({'total':51,'next_offset':null,'items':[item()]},offset:50);
    expect(last.offset,50);
    expect(last.items.length,1);
  });
  test('capability rechecked before discovery request',() async{
    final denied=DiscoveryClient(false), allowed=DiscoveryClient(true);
    try{
      await expectLater(fetchStoreDiscovery(denied),throwsStateError);
      expect(denied.parameters,isNull);
      final result=await fetchStoreDiscovery(allowed,kind:'port',query:'A & B');
      expect(result.total,1);
      expect(allowed.parameters,{'offset':'0','limit':'50','q':'A & B','kind':'port'});
    }finally{denied.close();allowed.close();}
  });
}
