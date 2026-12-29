import 'dart:io';
import 'dart:typed_data';
import 'dart:ui' as ui;
import 'dart:math' as math;

/// Explicitly selected local artwork only. Never downloads, uploads or executes.
class CoverStore{
  static const maxInput=4*1024*1024;
  static const maxStored=600*1024;
  static const maxCovers=48;
  final Directory root;
  CoverStore(this.root);
  static bool validId(String? id)=>id!=null&&RegExp(r'^[0-9A-F]{8}$').hasMatch(id);
  Directory get folder=>Directory('${root.path}/nexus-covers-v1');
  File file(String id){
    if(!validId(id))throw const FormatException('ID de jogo inválido');
    return File('${folder.path}/$id.png');
  }
  Future<void> ensureFolder() async{
    final kind=await FileSystemEntity.type(folder.path,followLinks:false);
    if(kind==FileSystemEntityType.notFound){await folder.create(recursive:true);return;}
    if(kind!=FileSystemEntityType.directory)throw const FileSystemException('Pasta de capas inválida');
  }
  Future<bool> regular(File f) async{
    final kind=await FileSystemEntity.type(f.path,followLinks:false);
    if(kind==FileSystemEntityType.notFound)return false;
    if(kind!=FileSystemEntityType.file)throw const FileSystemException('Capa local inválida');
    return true;
  }
  Future<Uint8List?> read(String id) async{
    await ensureFolder();
    final f=file(id);
    if(!await regular(f))return null;
    if(await f.length()>maxStored)throw const FormatException('Capa local excede limite');
    return f.readAsBytes();
  }
  Future<void> remove(String id) async{
    await ensureFolder();final f=file(id);if(await regular(f))await f.delete();
  }
  Future<Uint8List> normalize(Uint8List bytes) async{
    if(bytes.length<8||bytes.length>maxInput)throw const FormatException('Imagem excede limite ou é inválida');
    final png=bytes[0]==137&&bytes[1]==80&&bytes[2]==78&&bytes[3]==71&&bytes[4]==13&&bytes[5]==10&&bytes[6]==26&&bytes[7]==10;
    final jpeg=bytes[0]==255&&bytes[1]==216&&bytes[2]==255;
    if(!png&&!jpeg)throw const FormatException('Use PNG ou JPEG');
    final buffer=await ui.ImmutableBuffer.fromUint8List(bytes);
    ui.ImageDescriptor? descriptor;
    ui.Codec? codec;
    ui.Image? image;
    try{
      descriptor=await ui.ImageDescriptor.encoded(buffer);
      if(descriptor.width<1||descriptor.height<1||descriptor.width>4096||descriptor.height>4096||
        descriptor.width*descriptor.height>12000000)throw const FormatException('Dimensões da imagem excedem limite');
      final scale=math.min(1.0,math.min(320/descriptor.width,440/descriptor.height));
      codec=await descriptor.instantiateCodec(targetWidth:math.max(1,(descriptor.width*scale).round()),
        targetHeight:math.max(1,(descriptor.height*scale).round()));
      if(codec.frameCount!=1)throw const FormatException('Imagens animadas não aceitas');
      image=(await codec.getNextFrame()).image;
      final data=await image.toByteData(format:ui.ImageByteFormat.png);
      if(data==null||data.lengthInBytes>maxStored)throw const FormatException('Miniatura excede limite');
      return data.buffer.asUint8List(data.offsetInBytes,data.lengthInBytes);
    }finally{image?.dispose();codec?.dispose();descriptor?.dispose();buffer.dispose();}
  }
  Future<void> save(String id,Uint8List bytes) async{
    final f=file(id);
    await ensureFolder();
    if(!await regular(f)){
      var count=0,examined=0;
      await for(final entry in folder.list(followLinks:false)){
        if(++examined>128)throw const FormatException('Pasta de capas excede limite');
        if(entry is File&&entry.path.endsWith('.png')&&++count>=maxCovers){
          throw const FormatException('Limite de capas locais atingido');
        }
      }
    }
    final normalized=await normalize(bytes);
    final temp=File('${f.path}.tmp');
    try{
      if(await regular(temp))await temp.delete();
      await temp.writeAsBytes(normalized,flush:true);await temp.rename(f.path);
    }finally{if(await regular(temp))await temp.delete();}
  }
}
