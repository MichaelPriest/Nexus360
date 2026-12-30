import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/rendering.dart' show RenderRepaintBoundary;
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:nexus360/main.dart';
import 'package:nexus360/profile_store.dart';
import 'package:nexus360/profiles_ui.dart';
import 'package:nexus360/nexus_ui.dart';
import 'package:nexus360/transfer_store.dart';
import 'package:nexus360/community_catalog_ui.dart';
import 'package:nexus360/community_catalog.dart';
import 'package:nexus360/title_update_review.dart';
import 'package:nexus360/title_update_ui.dart';

class DemoProfileStore extends ProfileStore {
  DemoProfileStore():super(Directory.systemTemp);
  @override Future<List<ConsoleProfile>> read() async=>[
    ConsoleProfile('Console da sala (exemplo)','192.0.2.10',47360),
    ConsoleProfile('Console do quarto (exemplo)','192.0.2.11',47360),
  ];
  @override Future<void> write(List<ConsoleProfile> values) async {}
}

const demoCaps={'status','input','library','files','dashboards','plugins','downloads'};
const demoOverview=NexusPreview(0,{
  'mode':'preview','hardware_verified':false,
  'storage_bytes':536870912000,'storage_free_bytes':214748364800,
  'network_link':true,'controller_count':2,'cpu_c':null,'gpu_c':null,
  'dashboard':'Painel fictício','title':null,'language_id':9,
},demoCaps);
const demoLibrary=NexusPreview(2,{
  'source':'owner_manifest','items':[
    {'name':'Projeto de corrida','id':'DEMO-001'},
    {'name':'Aventura de exploração','id':'DEMO-002'},
    {'name':'Laboratório de testes','id':'DEMO-003'},
    {'name':'Exemplo de biblioteca','id':'DEMO-004'},
  ],
},demoCaps);
const demoDownloads=NexusPreview(6,{
  'source':'local_offers','items':[
    {'id':1,'name':'manual.txt','size_bytes':20480},
    {'id':2,'name':'tema-exemplo.zip','size_bytes':524288},
    {'id':3,'name':'diagnostico.bin','size_bytes':32768},
  ],
},demoCaps);

const demoFiles=NexusPreview(3,{
  'source':'local_share','hardware_verified':false,'items':[
    {'name':'Documentos de exemplo','kind':'directory'},
    {'name':'manual.txt','kind':'file','size_bytes':20480},
    {'name':'config-demo.ini','kind':'file','size_bytes':1024},
  ],
},demoCaps,localTransfers:[
  TransferRecord('sample-1','tema-exemplo.zip','0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef',524288,524288,true,null),
  TransferRecord('sample-2','diagnostico.bin','abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789',32768,16384,false,null),
]);

const demoStore=NexusPreview(7,{
  'total':2,'next_offset':null,'items':[
    {'provider_id':'example','item_id':'port-1','title':'Port de demonstração',
     'kind':'port','state':'requires_assets','installable':false},
    {'provider_id':'example','item_id':'app-1','title':'Aplicativo de demonstração',
     'kind':'homebrew','state':'unverified','installable':false},
  ],
},{'status','store_discovery'});

void main(){
  final capture=Platform.environment['NEXUS_CAPTURE_PREVIEWS']=='1';
  final fontPath=Platform.environment['NEXUS_PREVIEW_FONT'];
  final iconPath=Platform.environment['NEXUS_ICON_FONT'];
  String? font;
  setUpAll(()async{
    if(capture){
      if(iconPath==null||!File(iconPath).existsSync())throw StateError('Material Icons font missing for captures');
      final bytes=await File(iconPath).readAsBytes();
      final loader=FontLoader('MaterialIcons')..addFont(Future.value(bytes.buffer.asByteData(bytes.offsetInBytes,bytes.lengthInBytes)));
      await loader.load();
    }
    if(capture&&fontPath!=null&&File(fontPath).existsSync()){
      final bytes=await File(fontPath).readAsBytes();
      final loader=FontLoader('NexusCapture')..addFont(Future.value(bytes.buffer.asByteData(bytes.offsetInBytes,bytes.lengthInBytes)));
      await loader.load();font='NexusCapture';
    }
  });
  Future<void> render(WidgetTester tester,Size size,String filename,{NexusPreview? preview,Widget? screen,Future<void> Function(WidgetTester)? interaction}) async {
    tester.view.devicePixelRatio=1.0;
    tester.view.physicalSize=size;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final key=GlobalKey();
    await tester.pumpWidget(RepaintBoundary(key:key,child:screen??NexusApp(preview:preview,previewFontFamily:font)));
    await tester.pumpAndSettle();
    expect(tester.takeException(),isNull);
    if(interaction!=null){await interaction(tester);expect(tester.takeException(),isNull);}
    if(capture){
      await tester.runAsync(()async{
        final boundary=key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
        final image=await boundary.toImage(pixelRatio:1);
        try{
          final bytes=await image.toByteData(format:ui.ImageByteFormat.png);
          final dir=Directory('build/readme-previews')..createSync(recursive:true);
          File('${dir.path}/$filename.png').writeAsBytesSync(bytes!.buffer.asUint8List());
        }finally{image.dispose();}
      });
      expect(tester.takeException(),isNull);
      expect(File('build/readme-previews/$filename.png').existsSync(),isTrue);
    }
  }
  testWidgets('mobile pairing fits 390x844',(tester)=>render(tester,const Size(390,844),'phone-pairing'));
  testWidgets('mobile controls fit 390x844',(tester)=>render(tester,const Size(390,844),'phone-control',
    preview:const NexusPreview(1,{},demoCaps)));
  testWidgets('landscape control fits 844x390',(tester)=>render(tester,const Size(844,390),'landscape-control',
    preview:const NexusPreview(1,{},demoCaps)));
  testWidgets('library toggles locally, without network',(tester) async {
    await render(tester,const Size(1024,768),'tablet-library-list',preview:demoLibrary,interaction:(tester) async{
      expect(find.text('Grade'),findsOneWidget);
      await tester.tap(find.text('Lista'));
      await tester.pumpAndSettle();
      expect(find.text('Projeto de corrida'),findsOneWidget);
    });
  });
  testWidgets('tablet library fits 1024x768',(tester)=>render(tester,const Size(1024,768),'tablet-library',preview:demoLibrary));
  testWidgets('desktop dashboard fits 1440x960',(tester)=>render(tester,const Size(1440,960),'desktop-overview',preview:demoOverview));
  testWidgets('mobile saved profiles fits 390x844',(tester)=>render(tester,const Size(390,844),'phone-profiles',
    screen:MaterialApp(debugShowCheckedModeBanner:false,theme:nexusTheme(fontFamily:font),home:NexusProfilesPage(store:DemoProfileStore(),allowSelect:true))));
  testWidgets('desktop file browser shows details without operations',(tester)=>render(tester,const Size(1440,960),'desktop-files',
    preview:demoFiles,interaction:(tester) async{
      await tester.tap(find.text('manual.txt'));
      await tester.pumpAndSettle();
      expect(find.text('Detalhes do item'),findsOneWidget);
      expect(find.text('Arquivos recebidos'),findsOneWidget);
      await tester.tap(find.text('tema-exemplo.zip'));
      await tester.pumpAndSettle();
      expect(find.text('SHA-256 anunciado'),findsOneWidget);
    }));
  testWidgets('mobile file browser fits 390x844',(tester)=>render(tester,const Size(390,844),'phone-files',preview:demoFiles));
  testWidgets('library details are read-only',(tester)=>render(tester,const Size(1024,768),'tablet-game-details',
    preview:demoLibrary,interaction:(tester)async{
      await tester.tap(find.text('Projeto de corrida'));
      await tester.pumpAndSettle();
      expect(find.text('Execução pelo aplicativo ainda não disponível.'),findsOneWidget);
    }));
  testWidgets('alternate blue accent desktop',(tester)=>render(tester,const Size(1440,960),'desktop-blue',
    screen:NexusApp(preview:demoOverview,previewFontFamily:font,initialAccent:'Azul')));
  testWidgets('appearance controls fit on mobile',(tester)=>render(tester,const Size(390,844),'phone-appearance',
    screen:MaterialApp(debugShowCheckedModeBanner:false,theme:nexusTheme(fontFamily:font),
      home:NexusProfilesPage(store:DemoProfileStore(),allowSelect:true,onAccent:(value)async{}))));
  testWidgets('mobile public store works without pairing',(tester)=>render(tester,const Size(390,844),'phone-store-public',
    interaction:(tester)async{
      await tester.tap(find.text('Abrir Nexus Store sem console'));
      await tester.pumpAndSettle();
      expect(find.text('Downloads neste dispositivo'),findsOneWidget);
      expect(find.text('Baixar neste dispositivo'),findsOneWidget);
      expect(find.text('Conecte um serviço para consultar outros catálogos.'),findsOneWidget);
    }));
  testWidgets('mobile community store shows Omni360 and GODSend fixture',(tester)=>render(tester,const Size(390,844),'phone-store-community',
    screen:MaterialApp(debugShowCheckedModeBanner:false,theme:nexusTheme(fontFamily:font),home:Scaffold(body:SingleChildScrollView(
      padding:const EdgeInsets.all(12),child:NexusCommunityCatalog(initialOmni:parseCommunityCatalog(
        '{"version":1,"provider_id":"omni360","items":[{"item_id":"demo-1","title":"Port de demonstração","kind":"port","state":"requires_assets"},{"item_id":"demo-2","title":"Homebrew de demonstração","kind":"homebrew","state":"unverified"}]}','omni360'))))),
    interaction:(tester)async{
      expect(find.text('Omni360 • 2'),findsOneWidget);
      expect(find.text('GODSend • —'),findsOneWidget);
      expect(find.text('GODStix • —'),findsOneWidget);
      expect(find.text('Sem capa'),findsWidgets);
    }));
  testWidgets('mobile TU review is offline and read only',(tester)=>render(tester,const Size(390,844),'phone-title-updates',
    screen:MaterialApp(debugShowCheckedModeBanner:false,theme:nexusTheme(fontFamily:font),home:const Scaffold(body:SingleChildScrollView(
      padding:EdgeInsets.all(12),child:NexusTuReview(initialReport:TuReview('1234ABCD','00010002','ABCDEF12',[TuCandidate(1,3,1048576),TuCandidate(2,2,524288)]))))),
    interaction:(tester)async{
      expect(find.text('Compatibilidade não verificada'),findsOneWidget);
      expect(find.text('2 candidato(s)'),findsOneWidget);
      expect(find.text('Baixar'),findsNothing);
    }));
  testWidgets('mobile store discovery is read-only',(tester)=>render(tester,const Size(390,844),'phone-store-discovery',
    preview:demoStore,interaction:(tester)async{
      expect(find.text('Nexus Store'),findsOneWidget);
      expect(find.textContaining('Requer arquivos originais'),findsOneWidget);
      expect(find.text('Baixar'),findsNothing);
    }));
  testWidgets('mobile second screen is explicitly simulated',(tester)=>render(tester,const Size(390,844),'phone-companion',
    preview:const NexusPreview(8,{'mode':'simulator','keyboard_open':true,
      'media':{'state':'paused','position_seconds':60,'duration_seconds':900}},
      {'status','companion_controls_simulated'}),interaction:(tester) async{
        expect(find.text('Teclado remoto'),findsOneWidget);
        expect(find.text('Não controla um Xbox real. Nenhuma mídia é reproduzida.'),findsOneWidget);
        expect(tester.widget<IconButton>(find.byWidgetPredicate((w)=>w is IconButton&&w.tooltip=='Reproduzir')).onPressed,isNull);
    }));
  testWidgets('activity preview fits and shows unread events',(tester)=>render(tester,const Size(390,844),'phone-activity',
    preview:const NexusPreview(9,{'mode':'simulator','gap':false,'next_cursor':4,'items':[
      {'sequence':1,'kind':'input_received'},{'sequence':2,'kind':'media_changed'},
      {'sequence':3,'kind':'keyboard_submitted'},{'sequence':4,'kind':'download_changed'},
    ]},{'status','activity_simulated'}),interaction:(tester)async{
      expect(find.text('4 não lidas'),findsOneWidget);
      expect(find.text('Fila simulada atualizada'),findsOneWidget);
    }));
  testWidgets('player preview fits and shows synthetic achievement totals',(tester)=>render(tester,const Size(390,844),'phone-player',
    preview:const NexusPreview(10,{'mode':'simulator','player':{'name':'Jogador de laboratório','gamerscore':150},
      'recent_games':[
        {'id':'demo-explore','name':'Exploração experimental','earned_score':100,'total_score':200,'unlocked':2,'total':4},
        {'id':'demo-race','name':'Corrida de laboratório','earned_score':50,'total_score':100,'unlocked':1,'total':3},
      ]},{'status','player_simulated'}),interaction:(tester)async{
      expect(find.text('150 G'),findsOneWidget);
      expect(find.text('2 de 4 conquistas • 100/200 G'),findsOneWidget);
      expect(find.text('Dados fictícios, somente leitura. Não conectado ao Xbox Live.'),findsOneWidget);
    }));
  testWidgets('mobile download queue fits 390x844',(tester)=>render(tester,const Size(390,844),'phone-downloads',preview:demoDownloads));
}
