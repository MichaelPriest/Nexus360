import 'package:material_ui/material_ui.dart';

const nexusBackground=Color(0xff091510);
const nexusSurface=Color(0xff11231c);
const nexusSurfaceHigh=Color(0xff19332a);
const nexusLine=Color(0xff29443a);
const nexusLime=Color(0xffc0f66b);
const nexusMuted=Color(0xffa2b8ac);
const nexusWhite=Color(0xffeaf4ed);

Color nexusAccent(BuildContext context)=>Theme.of(context).colorScheme.primary;
Color accentColor(String name)=>switch(name){'Azul'=>const Color(0xff76d1ff),'Âmbar'=>const Color(0xffffc66b),_=>nexusLime};

ThemeData nexusTheme({String? fontFamily,Color accent=nexusLime}){
  final scheme=ColorScheme.fromSeed(seedColor:accent,brightness:Brightness.dark).copyWith(
    primary:accent,onPrimary:nexusBackground,surface:nexusSurface,
    onSurface:nexusWhite,outline:nexusLine,surfaceContainerHighest:nexusSurfaceHigh,
  );
  return ThemeData.dark(useMaterial3:true).copyWith(
    scaffoldBackgroundColor:nexusBackground,colorScheme:scheme,
    textTheme:ThemeData.dark().textTheme.apply(fontFamily:fontFamily,bodyColor:nexusWhite,displayColor:nexusWhite),
    appBarTheme:const AppBarTheme(backgroundColor:nexusBackground,foregroundColor:nexusWhite,elevation:0),
    inputDecorationTheme:InputDecorationTheme(
      filled:true,fillColor:nexusBackground,contentPadding:const EdgeInsets.symmetric(horizontal:16,vertical:16),
      border:OutlineInputBorder(borderRadius:BorderRadius.circular(13),borderSide:const BorderSide(color:nexusLine)),
      enabledBorder:OutlineInputBorder(borderRadius:BorderRadius.circular(13),borderSide:const BorderSide(color:nexusLine)),
    ),
    filledButtonTheme:FilledButtonThemeData(style:FilledButton.styleFrom(
      minimumSize:const Size(48,48),shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(12)),
      textStyle:TextStyle(fontFamily:fontFamily,fontWeight:FontWeight.w700))),
    outlinedButtonTheme:OutlinedButtonThemeData(style:OutlinedButton.styleFrom(
      minimumSize:const Size(48,46),side:const BorderSide(color:nexusLine),
      shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(12)))),
    dividerTheme:const DividerThemeData(color:nexusLine),
  );
}

class NexusBrand extends StatelessWidget{
  final bool compact;
  const NexusBrand({super.key,this.compact=false});
  @override Widget build(BuildContext context)=>FittedBox(fit:BoxFit.scaleDown,alignment:Alignment.centerLeft,child:Row(mainAxisSize:MainAxisSize.min,children:[
    Container(width:38,height:38,decoration:BoxDecoration(color:nexusAccent(context),borderRadius:BorderRadius.circular(12)),
      child:const Icon(Icons.hub_outlined,color:nexusBackground,size:24)),
    if(!compact)...[
      const SizedBox(width:11),
      const Text('NEXUS',style:TextStyle(fontWeight:FontWeight.w900,fontSize:19,letterSpacing:2)),
      Text('360',style:TextStyle(fontWeight:FontWeight.w800,fontSize:19,color:nexusAccent(context))),
    ]
  ]));
}
class NexusPanel extends StatelessWidget{
  final Widget child;
  final EdgeInsetsGeometry padding;
  final bool highlighted;
  const NexusPanel({super.key,required this.child,this.padding=const EdgeInsets.all(18),this.highlighted=false});
  @override Widget build(BuildContext context)=>Container(
    padding:padding,decoration:BoxDecoration(
      color:highlighted?nexusSurfaceHigh:nexusSurface,
      borderRadius:BorderRadius.circular(19),
      border:Border.all(color:highlighted?nexusAccent(context).withAlpha(90):nexusLine),
    ),child:child);
}
class NexusHeading extends StatelessWidget{
  final String title,subtitle;
  const NexusHeading(this.title,this.subtitle,{super.key});
  @override Widget build(BuildContext context)=>Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
    Text(title,style:const TextStyle(fontSize:31,fontWeight:FontWeight.w800,letterSpacing:-1.1)),
    const SizedBox(height:5),
    Text(subtitle,style:const TextStyle(color:nexusMuted,fontSize:14,height:1.45)),
  ]);
}
class NexusPill extends StatelessWidget{
  final String text;
  final bool positive;
  const NexusPill(this.text,{super.key,this.positive=false});
  @override Widget build(BuildContext context)=>Container(
    padding:const EdgeInsets.symmetric(horizontal:10,vertical:6),
    decoration:BoxDecoration(color:positive?nexusAccent(context).withAlpha(22):nexusBackground,
      border:Border.all(color:positive?nexusAccent(context).withAlpha(75):nexusLine),borderRadius:BorderRadius.circular(30)),
    child:Text(text,style:TextStyle(color:positive?nexusAccent(context):nexusMuted,fontSize:11,fontWeight:FontWeight.w700)));
}
class NexusMetric extends StatelessWidget{
  final IconData icon;
  final String label,value;
  const NexusMetric(this.icon,this.label,this.value,{super.key});
  @override Widget build(BuildContext context)=>NexusPanel(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
    Icon(icon,size:21,color:nexusAccent(context)),const SizedBox(height:14),
    Text(label,style:const TextStyle(color:nexusMuted,fontSize:12)),
    const SizedBox(height:5),Text(value,style:const TextStyle(fontSize:19,fontWeight:FontWeight.w700),maxLines:2,overflow:TextOverflow.ellipsis),
  ]));
}
class NexusMetricGrid extends StatelessWidget{
  final List<NexusMetric> metrics;
  const NexusMetricGrid(this.metrics,{super.key});
  @override Widget build(BuildContext context)=>LayoutBuilder(builder:(ctx,c){
    final count=c.maxWidth>=780?3:c.maxWidth>=300?2:1;
    final width=(c.maxWidth-(count-1)*12)/count;
    return Wrap(spacing:12,runSpacing:12,children:[for(final m in metrics)SizedBox(width:width,child:m)]);
  });
}
class NexusSidebar extends StatelessWidget{
  final List<String> labels;
  final List<IconData> icons;
  final int selected;
  final bool compact;
  final bool Function(int) enabled;
  final ValueChanged<int> onSelect;
  const NexusSidebar({super.key,required this.labels,required this.icons,required this.selected,
    required this.compact,required this.enabled,required this.onSelect});
  @override Widget build(BuildContext context)=>Container(
    width:compact?80:226,color:nexusSurface,
    padding:EdgeInsets.symmetric(horizontal:compact?10:16,vertical:22),
    child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Center(child:NexusBrand(compact:compact)),const SizedBox(height:32),
      if(!compact)const Padding(padding:EdgeInsets.only(left:10,bottom:12),child:Text('DISPOSITIVO',style:TextStyle(fontSize:11,color:nexusMuted,letterSpacing:1.3,fontWeight:FontWeight.w700))),
      Expanded(child:ListView(children:[for(int i=0;i<labels.length;i++)_destination(context,i)])),
      if(!compact)const Text('Nexus360 • Rede local',style:TextStyle(color:nexusMuted,fontSize:11)),
    ]));
  Widget _destination(BuildContext context,int i){
    final color=selected==i?nexusAccent(context):enabled(i)?nexusWhite:nexusMuted.withAlpha(100);
    return Padding(padding:const EdgeInsets.only(bottom:6),child:Tooltip(message:labels[i],
      child:Material(color:selected==i?nexusSurfaceHigh:Colors.transparent,borderRadius:BorderRadius.circular(12),
        child:InkWell(borderRadius:BorderRadius.circular(12),onTap:enabled(i)?()=>onSelect(i):null,
          child:Padding(padding:EdgeInsets.symmetric(horizontal:compact?12:14,vertical:13),
            child:Row(children:[
              Icon(icons[i],size:21,color:color),
              if(!compact)...[const SizedBox(width:12),Expanded(child:Text(labels[i],style:TextStyle(
                color:color,fontSize:14,fontWeight:selected==i?FontWeight.w700:FontWeight.w500)))],
            ]))))));
  }

}

class NexusMobileNav extends StatelessWidget{
  final List<String> labels;
  final List<IconData> icons;
  final int selected;
  final bool Function(int) enabled;
  final ValueChanged<int> onSelect;
  const NexusMobileNav({super.key,required this.labels,required this.icons,required this.selected,required this.enabled,required this.onSelect});
  @override Widget build(BuildContext context){
    const primary=[0,1,2,6];
    return SafeArea(top:false,child:Container(color:nexusSurface,padding:const EdgeInsets.fromLTRB(8,8,8,7),
      child:Row(children:[
        for(final i in primary)Expanded(child:_navItem(context,labels[i],icons[i],selected==i,enabled(i)?()=>onSelect(i):null)),
        Expanded(child:_navItem(context,'Mais',Icons.apps,!primary.contains(selected),()=>showModalBottomSheet<void>(
          context:context,showDragHandle:true,builder:(ctx)=>SafeArea(child:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
            for(final i in List<int>.generate(labels.length,(i)=>i).where((i)=>!primary.contains(i)))ListTile(leading:Icon(icons[i]),title:Text(labels[i]),enabled:enabled(i),
              onTap:enabled(i)?(){Navigator.of(ctx).pop();onSelect(i);}:null),
          ])))))),
      ])));
  }
  Widget _navItem(BuildContext context,String label,IconData icon,bool active,VoidCallback? action)=>InkWell(
    onTap:action,borderRadius:BorderRadius.circular(14),child:Padding(padding:const EdgeInsets.symmetric(vertical:5),
      child:Column(mainAxisSize:MainAxisSize.min,children:[
        Container(padding:const EdgeInsets.symmetric(horizontal:13,vertical:6),
          decoration:BoxDecoration(color:active?nexusAccent(context).withAlpha(28):Colors.transparent,borderRadius:BorderRadius.circular(14)),
          child:Icon(icon,color:active?nexusAccent(context):action==null?nexusMuted.withAlpha(100):nexusMuted,size:22)),
        const SizedBox(height:3),Text(label,maxLines:1,overflow:TextOverflow.ellipsis,style:TextStyle(
          color:active?nexusAccent(context):action==null?nexusMuted.withAlpha(100):nexusMuted,fontSize:10,fontWeight:FontWeight.w600)),
      ])));
}

/// Short, local brand reveal. No networking and no artificial delays;
/// system reduced-motion preference bypasses it.
class NexusStartup extends StatelessWidget{
  final Widget child;
  final bool enabled;
  const NexusStartup({super.key,required this.child,required this.enabled});
  @override Widget build(BuildContext context){
    if(!enabled||MediaQuery.disableAnimationsOf(context))return child;
    return Stack(fit:StackFit.expand,children:[
      child,
      TweenAnimationBuilder<double>(tween:Tween(begin:0,end:1),
        duration:const Duration(milliseconds:800),builder:(context,progress,_){
          if(progress>=1)return const SizedBox.shrink();
          return AbsorbPointer(child:Opacity(opacity:progress<.65?1:((1-progress)/.35).clamp(0.0,1.0).toDouble(),
            child:Material(color:nexusBackground,child:Center(
              child:Transform.scale(scale:.86+.14*progress,child:const SizedBox(width:230,child:NexusBrand())),
            )),
          ));
        }),
    ]);
  }
}
