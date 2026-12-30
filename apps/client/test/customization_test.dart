import 'dart:io';
import 'dart:typed_data';
import 'dart:ui' as ui;
import 'package:flutter_test/flutter_test.dart';
import 'package:nexus360/appearance_store.dart';
import 'package:nexus360/cover_store.dart';
import 'package:nexus360/store_cover_ui.dart';
import 'package:nexus360/nexus_ui.dart';
import 'package:nexus360/main.dart';
import 'package:material_ui/material_ui.dart';

void main(){
  test('appearance persists and rejects unknown values',()async{
    final root=await Directory.systemTemp.createTemp('nexus-appearance-');
    try{
      final store=AppearanceStore(root);
      expect(await store.read(),'Lima');
      await store.write('Azul');
      expect(await AppearanceStore(root).read(),'Azul');
      await expectLater(store.write('unknown'),throwsFormatException);
      expect(await store.read(),'Azul');
      await store.write('Âmbar');
      expect(await store.read(),'Âmbar');
    }finally{await root.delete(recursive:true);}
  });
  testWidgets('local artwork normalization, persistence and removal',(tester) async{
    await tester.runAsync(()async{
      final root=await Directory.systemTemp.createTemp('nexus-cover-');
      try{
        final store=CoverStore(root);
        expect(CoverStore.validId('../escape'),isFalse);
        expect(()=>store.file('../escape'),throwsFormatException);
        await expectLater(store.save('ABCD1234',Uint8List.fromList([1,2,3,4,5,6,7,8,9])),throwsFormatException);
        final recorder=ui.PictureRecorder();
        final canvas=ui.Canvas(recorder);
        canvas.drawRect(const ui.Rect.fromLTWH(0,0,640,880),ui.Paint()..color=const ui.Color(0xff234567));
        final picture=recorder.endRecording();
        final image=await picture.toImage(640,880);
        final png=await image.toByteData(format:ui.ImageByteFormat.png);
        image.dispose();picture.dispose();
        await store.save('ABCD1234',png!.buffer.asUint8List(png.offsetInBytes,png.lengthInBytes));
        final output=await CoverStore(root).read('ABCD1234');
        expect(output,isNotNull);
        final codec=await ui.instantiateImageCodec(output!);
        final frame=await codec.getNextFrame();
        expect(frame.image.width,320);
        expect(frame.image.height,440);
        frame.image.dispose();codec.dispose();
        await store.remove('ABCD1234');
        expect(await store.read('ABCD1234'),isNull);
      }finally{await root.delete(recursive:true);}
    });
    expect(tester.takeException(),isNull);
  });
  testWidgets('store artwork key isolation and GODSend local fallback',(tester)async{
    await tester.runAsync(()async{
      final root=await Directory.systemTemp.createTemp('nexus-store-cover-');
      try{
        final store=StoreCoverStore(root);
        expect(()=>store.file('../escape'),throwsFormatException);
        final recorder=ui.PictureRecorder();
        ui.Canvas(recorder).drawRect(const ui.Rect.fromLTWH(0,0,12,18),ui.Paint()..color=const ui.Color(0xff1a8c60));
        final picture=recorder.endRecording();
        final image=await picture.toImage(12,18);
        final png=await image.toByteData(format:ui.ImageByteFormat.png);
        image.dispose();picture.dispose();
        final bytes=png!.buffer.asUint8List(png.offsetInBytes,png.lengthInBytes);
        await CoverStore(root).save('ABCD1234',bytes);
        expect(await store.read('godsend-local/godsend-abcd1234'),isNotNull);
        expect(await store.read('omni360/godsend-abcd1234'),isNull);
        await store.save('omni360/omni-example',bytes);
        expect(await StoreCoverStore(root).read('omni360/omni-example'),isNotNull);
        expect(await store.read('public/omni-example'),isNull);
        await store.remove('omni360/omni-example');
        expect(await store.read('omni360/omni-example'),isNull);
      }finally{await root.delete(recursive:true);}
    });
  });
  testWidgets('alternate accent propagates to the theme',(tester)async{
    await tester.pumpWidget(const NexusApp(initialAccent:'Azul'));
    final context=tester.element(find.byType(NexusHome));
    expect(Theme.of(context).colorScheme.primary,accentColor('Azul'));
  });
}
