import 'dart:convert';

const maxTuReportBytes=512*1024;

class TuCandidate {
  final int id,version,size;
  const TuCandidate(this.id,this.version,this.size);
}

class TuReview {
  final String titleId,baseVersion;
  final String? mediaId;
  final List<TuCandidate> items;
  const TuReview(this.titleId,this.baseVersion,this.mediaId,this.items);
}

bool _keys(dynamic value,Set<String> keys)=>value is Map&&value.length==keys.length&&value.keys.toSet().containsAll(keys);
bool _hex(dynamic value,{bool nonzero=false})=>value is String&&RegExp(r'^[0-9A-F]{8}$').hasMatch(value)&&(!nonzero||value!='00000000');
bool _uint(dynamic value,int min)=>value is int&&value>=min&&value<=0xffffffff;

TuReview parseTuReview(String raw){
  if(utf8.encode(raw).length>maxTuReportBytes)throw const FormatException('Relatório grande demais');
  final dynamic doc=jsonDecode(raw);
  if(!_keys(doc,{'format','source','request_context','source_authenticated','install_allowed','items'})||
     doc['format']!='nexus-tu-review-v1'||doc['source']!='xboxunity-user-supplied-metadata'||
     doc['source_authenticated']!=false||doc['install_allowed']!=false||
     doc['items'] is! List||(doc['items'] as List).length>256)throw const FormatException('Relatório inválido');
  final dynamic context=doc['request_context'];
  if(!_keys(context,{'title_id','base_version','media_id'})||
     !_hex(context['title_id'],nonzero:true)||!_hex(context['base_version'])||
     (context['media_id']!=null&&!_hex(context['media_id'],nonzero:true)))throw const FormatException('Identidade inválida');
  final ids=<int>{};
  final items=<TuCandidate>[];
  for(final dynamic row in doc['items'] as List){
    if(!_keys(row,{'update_id','version','size_bytes','compatibility'})||
       !_uint(row['update_id'],1)||!_uint(row['version'],0)||!_uint(row['size_bytes'],1)||
       row['compatibility']!='unverified'||!ids.add(row['update_id'] as int))throw const FormatException('TU inválida');
    items.add(TuCandidate(row['update_id'] as int,row['version'] as int,row['size_bytes'] as int));
  }
  return TuReview(context['title_id'] as String,context['base_version'] as String,context['media_id'] as String?,List.unmodifiable(items));
}
