import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/activity_ui.dart';

void main(){
  test('activity requires explicit simulation capability',(){
    expect(supportsActivity({'mode':'simulator'}),isFalse);
    expect(supportsActivity({'mode':'native','capabilities':[activityCapability]}),isFalse);
    expect(supportsActivity({'mode':'simulator','capabilities':[activityCapability]}),isTrue);
  });
  test('validates sequential pages and retention gaps',(){
    Map<String,dynamic> page(int sequence,{bool gap=false,String kind='media_changed'})=>
      {'mode':'simulator','items':[{'sequence':sequence,'kind':kind}],'gap':gap,'next_cursor':sequence};
    expect(ActivityPage.fromMap(page(2),after:1).cursor,2);
    expect(ActivityPage.fromMap(page(5,gap:true),after:1).gap,isTrue);
    expect(()=>ActivityPage.fromMap(page(5),after:1),throwsFormatException);
    expect(()=>ActivityPage.fromMap(page(2,gap:true),after:1),throwsFormatException);
    expect(()=>ActivityPage.fromMap(page(2,kind:'secret'),after:1),throwsFormatException);
  });
}
