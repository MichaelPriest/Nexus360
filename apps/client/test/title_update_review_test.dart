import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/title_update_review.dart';

void main(){
  final item={'update_id':1,'version':2,'size_bytes':1024,'compatibility':'unverified'};
  final doc={'format':'nexus-tu-review-v1','source':'xboxunity-user-supplied-metadata',
    'request_context':{'title_id':'1234ABCD','base_version':'00010002','media_id':'ABCDEF12'},
    'source_authenticated':false,'install_allowed':false,'items':[item]};
  test('only metadata from review reports can be rendered',(){
    final report=parseTuReview(jsonEncode(doc));
    expect(report.items.single.version,2);
    expect(report.mediaId,'ABCDEF12');
    for(final forged in [
      {...doc,'install_allowed':true},
      {...doc,'items':[item,item]},
      {...doc,'items':[{...item,'url':'https://invalid.example'}]},
      {...doc,'items':[{...item,'compatibility':'verified'}]},
      {...doc,'request_context':{'title_id':'00000000','base_version':'00010002','media_id':null}},
    ]){
      expect(()=>parseTuReview(jsonEncode(forged)),throwsFormatException);
    }
  });
}
