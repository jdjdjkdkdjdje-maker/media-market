import 'dart:async';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:intl/intl.dart';
import 'services/api.dart';
import 'widgets/brand.dart';

const ink = Color(0xff111111);
const canvas = Color(0xfff7f7f5);
const muted = Color(0xff85857f);
const lime = Color(0xffd9fb65);
final moneyFormat = NumberFormat('#,##0', 'en_US');
String money(dynamic value) => '${moneyFormat.format((value as num?) ?? 0)} UZS';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Api.instance.restore();
  SystemChrome.setSystemUIOverlayStyle(const SystemUiOverlayStyle(statusBarColor: canvas, statusBarIconBrightness: Brightness.dark, systemNavigationBarColor: Colors.white, systemNavigationBarIconBrightness: Brightness.dark));
  runApp(const MediaMarketApp());
}

class MediaMarketApp extends StatelessWidget {
  const MediaMarketApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'MEDIA MARKET', debugShowCheckedModeBanner: false,
    theme: ThemeData(useMaterial3: true, scaffoldBackgroundColor: canvas, colorScheme: ColorScheme.fromSeed(seedColor: ink, primary: ink, surface: Colors.white), fontFamily: 'Roboto', appBarTheme: const AppBarTheme(backgroundColor: canvas, surfaceTintColor: Colors.transparent, foregroundColor: ink), inputDecorationTheme: InputDecorationTheme(filled: true, fillColor: Colors.white, hintStyle: const TextStyle(color: muted, fontSize: 14), contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15), border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xffe7e7e3))), enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xffe7e7e3))), focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: ink, width: 1.3))), elevatedButtonTheme: ElevatedButtonThemeData(style: ElevatedButton.styleFrom(backgroundColor: ink, foregroundColor: Colors.white, minimumSize: const Size.fromHeight(52), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)), textStyle: const TextStyle(fontWeight: FontWeight.w700, letterSpacing: 0.2))), bottomNavigationBarTheme: const BottomNavigationBarThemeData(backgroundColor: Colors.white, selectedItemColor: ink, unselectedItemColor: muted, type: BottomNavigationBarType.fixed, showUnselectedLabels: true, selectedLabelStyle: TextStyle(fontSize: 10, fontWeight: FontWeight.w700), unselectedLabelStyle: TextStyle(fontSize: 10)),
    ), home: const SplashGate());
}

class SplashGate extends StatefulWidget {
  const SplashGate({super.key});
  @override State<SplashGate> createState() => _SplashGateState();
}
class _SplashGateState extends State<SplashGate> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(vsync: this, duration: const Duration(milliseconds: 850))..forward();
  @override void initState() { super.initState(); Future<void>.delayed(const Duration(milliseconds: 1150), () { if (!mounted) return; Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => Api.instance.signedIn ? const StoreHome() : const WelcomeScreen())); }); }
  @override void dispose() { _controller.dispose(); super.dispose(); }
  @override Widget build(BuildContext context) => Scaffold(backgroundColor: ink, body: Center(child: FadeTransition(opacity: CurvedAnimation(parent: _controller, curve: Curves.easeOut), child: ScaleTransition(scale: Tween<double>(begin: 0.88, end: 1).animate(CurvedAnimation(parent: _controller, curve: Curves.easeOutBack)), child: Column(mainAxisSize: MainAxisSize.min, children: [const BrandMark(size: 77, inverse: true), const SizedBox(height: 20), const Wordmark(light: true), const SizedBox(height: 10), const Text('ESSENTIALS, ELEVATED.', style: TextStyle(color: Color(0xffaaa9a4), fontSize: 9, letterSpacing: 2.4, fontWeight: FontWeight.w600))])))));
}

class WelcomeScreen extends StatefulWidget {
  const WelcomeScreen({super.key});
  @override State<WelcomeScreen> createState() => _WelcomeScreenState();
}
class _WelcomeScreenState extends State<WelcomeScreen> {
  bool registering = false, codeSent = false, busy = false;
  final phone = TextEditingController(), code = TextEditingController(), name = TextEditingController();
  String? error, challengeId, telegramUrl, telegramState;
  int resendSeconds = 0;
  Timer? resendTimer, statusTimer;

  @override
  void dispose() {
    resendTimer?.cancel();
    statusTimer?.cancel();
    phone.dispose();
    code.dispose();
    name.dispose();
    super.dispose();
  }

  void startCountdown(int seconds) {
    resendTimer?.cancel();
    setState(() => resendSeconds = seconds);
    resendTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (!mounted || resendSeconds <= 1) {
        timer.cancel();
        if (mounted) setState(() => resendSeconds = 0);
      } else {
        setState(() => resendSeconds--);
      }
    });
  }

  void watchTelegramStatus() {
    statusTimer?.cancel();
    statusTimer = Timer.periodic(const Duration(seconds: 3), (_) async {
      final id = challengeId;
      if (!mounted || id == null || !codeSent) return;
      try {
        final response = await Api.instance.request('GET', '/auth/telegram/status', query: {'challenge_id': id});
        if (mounted) setState(() => telegramState = response['state']?.toString());
      } catch (_) {
        // A temporary status-poll failure must not interrupt OTP entry.
      }
    });
  }

  Future<void> openTelegram() async {
    final target = telegramUrl;
    if (target == null) return;
    final opened = await launchUrl(Uri.parse(target), mode: LaunchMode.externalApplication);
    if (!opened && mounted) {
      setState(() => error = 'Telegram ochilmadi. Telegram o‘rnatilganini tekshiring yoki qayta urinib ko‘ring.');
    }
  }

  Future<void> sendCode() async {
    final normalized = phone.text.trim();
    if (!RegExp(r'^\+998\d{9}$').hasMatch(normalized)) {
      setState(() => error = 'Telefonni +998901234567 formatida kiriting.');
      return;
    }
    if (registering && name.text.trim().length < 2) {
      setState(() => error = 'Iltimos, ism-sharifingizni kiriting.');
      return;
    }
    setState(() { busy = true; error = null; });
    try {
      final result = await Api.instance.post('/auth/telegram/start', {
        'phone': normalized,
        'purpose': registering ? 'register' : 'login',
        if (registering) 'full_name': name.text.trim(),
      });
      if (!mounted) return;
      setState(() {
        challengeId = result['challenge_id']?.toString();
        telegramUrl = result['telegram_url']?.toString();
        telegramState = 'waiting_start';
        codeSent = true;
        code.clear();
      });
      startCountdown((result['resend_after'] as num?)?.toInt() ?? 60);
      watchTelegramStatus();
      await openTelegram();
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> resendCode() async {
    final id = challengeId;
    if (id == null || resendSeconds > 0 || busy) return;
    setState(() { busy = true; error = null; });
    try {
      final result = await Api.instance.post('/auth/telegram/resend', {
        'challenge_id': id,
        'phone': phone.text.trim(),
      });
      if (!mounted) return;
      setState(() {
        telegramUrl = result['telegram_url']?.toString();
        telegramState = 'waiting_start';
        code.clear();
      });
      startCountdown((result['resend_after'] as num?)?.toInt() ?? 60);
      await openTelegram();
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> verify() async {
    final id = challengeId;
    if (id == null) return;
    setState(() { busy = true; error = null; });
    try {
      final result = await Api.instance.post('/auth/telegram/verify', {
        'challenge_id': id,
        'phone': phone.text.trim(),
        'code': code.text.trim(),
      });
      await Api.instance.saveToken(result['access_token'] as String);
      if (!mounted) return;
      resendTimer?.cancel();
      statusTimer?.cancel();
      await showDialog<void>(
        context: context,
        barrierDismissible: false,
        builder: (dialogContext) => AlertDialog(
          icon: const Icon(Icons.verified_outlined, color: ink, size: 34),
          title: const Text('Tasdiq muvaffaqiyatli'),
          content: const Text('Telegram akkauntingiz tasdiqlandi. MEDIA MARKET xaridlarini davom ettiring.'),
          actions: [TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Davom etish'))],
        ),
      );
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const StoreHome()), (_) => false);
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  void changePhone() {
    resendTimer?.cancel();
    statusTimer?.cancel();
    setState(() {
      codeSent = false;
      code.clear();
      challengeId = null;
      telegramUrl = null;
      telegramState = null;
      error = null;
    });
  }

  String get telegramStatusText => switch (telegramState) {
    'waiting_start' => 'Telegram botga o‘ting va START tugmasini bosing.',
    'waiting_contact' => 'Botdagi tugmani bosib, o‘z +998 raqamingizni ulashing.',
    'code_sent' => 'Kod Telegram chatiga yuborildi. Kod 3 daqiqada tugaydi.',
    'code_expired' => 'Kod muddati tugadi. Yangi kod so‘rang.',
    'locked' => 'Ko‘p xato urinish. Vaqtincha bloklangan.',
    _ => 'Telegram orqali tasdiq kutilmoqda. Botda START ni bosing va raqamingizni ulashing.',
  };

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 27, vertical: 20),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 460),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const BrandMark(size: 55),
                  const SizedBox(height: 35),
                  const Text('THE EVERYDAY,\nUPGRADED.', style: TextStyle(fontSize: 34, fontWeight: FontWeight.w800, height: 1.08, letterSpacing: -1.5)),
                  const SizedBox(height: 13),
                  const Text('Original tech essentials. Thoughtfully chosen,\ndelivered to your door.', style: TextStyle(color: muted, height: 1.5, fontSize: 15)),
                  const SizedBox(height: 36),
                  if (!codeSent) ...[
                    Text(registering ? 'CREATE YOUR ACCOUNT' : 'SIGN IN WITH PHONE', style: const TextStyle(fontSize: 10, letterSpacing: 1.8, fontWeight: FontWeight.w800)),
                    const SizedBox(height: 15),
                    if (registering) ...[
                      TextField(controller: name, textCapitalization: TextCapitalization.words, decoration: const InputDecoration(labelText: 'Full name')),
                      const SizedBox(height: 12),
                    ],
                    TextField(
                      controller: phone,
                      keyboardType: TextInputType.phone,
                      maxLength: 13,
                      inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[+0-9]'))],
                      decoration: const InputDecoration(labelText: 'Telefon raqami', hintText: '+998901234567', counterText: '', prefixIcon: Icon(Icons.phone_iphone)),
                    ),
                    const SizedBox(height: 17),
                    ElevatedButton(
                      onPressed: busy ? null : sendCode,
                      child: busy
                        ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                        : const Text('Telegram orqali davom etish  →'),
                    ),
                    const SizedBox(height: 15),
                    Center(child: TextButton(
                      onPressed: busy ? null : () => setState(() { registering = !registering; error = null; }),
                      child: Text(registering ? 'Akkauntingiz bormi? Kirish' : 'Yangi foydalanuvchimisiz? Ro‘yxatdan o‘tish', style: const TextStyle(color: ink, fontWeight: FontWeight.w600)),
                    )),
                  ] else ...[
                    Text('TELEGRAM TASDIQLASH · ${phone.text}', style: const TextStyle(fontSize: 10, letterSpacing: 1.4, fontWeight: FontWeight.w800)),
                    const SizedBox(height: 12),
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(12), border: Border.all(color: const Color(0xffe7e7e3))),
                      child: Row(children: [
                        if (telegramState != 'code_sent' && telegramState != 'code_expired') const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: ink)) else const Icon(Icons.send_rounded, color: ink),
                        const SizedBox(width: 11),
                        Expanded(child: Text(telegramStatusText, style: const TextStyle(color: ink, height: 1.35, fontSize: 13))),
                      ]),
                    ),
                    const SizedBox(height: 15),
                    OutlinedButton.icon(
                      onPressed: busy ? null : openTelegram,
                      icon: const Icon(Icons.open_in_new, size: 18),
                      label: const Text('Telegram botni ochish'),
                      style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48), foregroundColor: ink),
                    ),
                    const SizedBox(height: 15),
                    TextField(
                      controller: code,
                      keyboardType: TextInputType.number,
                      maxLength: 6,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                      decoration: const InputDecoration(labelText: 'Telegramdan kelgan 6 xonali kod', counterText: '', prefixIcon: Icon(Icons.lock_outline)),
                    ),
                    const SizedBox(height: 17),
                    ElevatedButton(
                      onPressed: busy ? null : verify,
                      child: busy ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Text('Kodni tasdiqlash  →'),
                    ),
                    const SizedBox(height: 8),
                    Center(child: TextButton(
                      onPressed: resendSeconds == 0 && !busy ? resendCode : null,
                      child: Text(resendSeconds > 0 ? 'Yangi kod uchun ${resendSeconds}s kuting' : 'Telegram orqali yangi kod olish'),
                    )),
                    Center(child: TextButton(onPressed: busy ? null : changePhone, child: const Text('Telefon raqamini o‘zgartirish', style: TextStyle(color: muted)))),
                  ],
                  if (error != null) Padding(padding: const EdgeInsets.only(top: 12), child: Text(error!, style: const TextStyle(color: Color(0xffb3261e)))),
                  const SizedBox(height: 39),
                  const Center(child: Wordmark(compact: true)),
                  const SizedBox(height: 12),
                  const Center(child: Text('Xavfsiz Telegram tasdiqlash · Original essentials', style: TextStyle(color: muted, fontSize: 11))),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
class StoreHome extends StatefulWidget { const StoreHome({super.key}); @override State<StoreHome> createState() => _StoreHomeState(); }
class _StoreHomeState extends State<StoreHome> {
  int tab=0; bool loading=true, inStockOnly=false; String search=''; String? error; double? maxPrice;
  List<Map<String,dynamic>> products=[], categories=[], favorites=[], cart=[], orders=[]; Map<String,dynamic>? me;
  final searchController=TextEditingController();
  @override void initState(){super.initState();loadAll();}
  @override void dispose(){searchController.dispose();super.dispose();}
  Future<void> loadAll() async {
    if (!mounted) return;
    setState(() { loading = true; error = null; });
    try {
      final productItems = await Api.instance.list('/products');
      final categoryItems = await Api.instance.list('/categories');
      final profileResult = await Api.instance.request('GET', '/auth/me');
      products = productItems.map((item) => Map<String, dynamic>.from(item as Map)).toList();
      categories = categoryItems.map((item) => Map<String, dynamic>.from(item as Map)).toList();
      me = Map<String, dynamic>.from(profileResult['user'] as Map);
      await loadPrivate();
    } catch (e) {
      error = e.toString();
    }
    if (mounted) setState(() => loading = false);
  }

  Future<void> loadPrivate() async {
    final favoriteItems = await Api.instance.list('/favorites');
    final cartResult = await Api.instance.request('GET', '/cart');
    final orderItems = await Api.instance.list('/orders');
    favorites = favoriteItems.map((item) => Map<String, dynamic>.from(item as Map)).toList();
    final cartData = Map<String, dynamic>.from(cartResult['cart'] as Map);
    cart = (cartData['items'] as List).map((item) => Map<String, dynamic>.from(item as Map)).toList();
    orders = orderItems.map((item) => Map<String, dynamic>.from(item as Map)).toList();
  }
  Future<void> refreshPrivate() async {try{await loadPrivate();if(mounted)setState((){});}catch(e){snack(e.toString());}}
  void snack(String message){if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(message),behavior:SnackBarBehavior.floating));}
  List<Map<String,dynamic>> get visibleProducts {
    Iterable<Map<String,dynamic>> list=tab==1?favorites:products;
    if(search.isNotEmpty)list=list.where((p)=>('${p['name']} ${p['description']}').toLowerCase().contains(search.toLowerCase()));
    if(inStockOnly)list=list.where((p)=>(p['stock'] as num)>0);
    if(maxPrice!=null)list=list.where((p)=>(p['price'] as num)<=maxPrice!);
    if(tab==0 && categoryFilter!=null)list=list.where((p)=>p['category_id']==categoryFilter);
    return list.toList();
  }
  Future<void> addToCart(Map<String,dynamic> p) async {try{await Api.instance.post('/cart/items',{'product_id':p['id'],'quantity':1});await refreshPrivate();snack('Added to your bag');}catch(e){snack(e.toString());}}
  Future<void> toggleFavorite(Map<String,dynamic> p) async {try{final isFav=favorites.any((f)=>f['id']==p['id']);if(isFav){await Api.instance.request('DELETE','/favorites/${p['id']}');}else{await Api.instance.post('/favorites/${p['id']}',{});}await refreshPrivate();}catch(e){snack(e.toString());}}
  @override Widget build(BuildContext context) {
    return Scaffold(appBar: AppBar(toolbarHeight:64,title:const Row(children:[BrandMark(size:35),SizedBox(width:11),Wordmark(compact:true)]),actions:[IconButton(onPressed:()=>setState(()=>tab=2),icon:Badge(isLabelVisible:cart.isNotEmpty,label:Text('${cart.length}'),child:const Icon(Icons.shopping_bag_outlined))),const SizedBox(width:8)]),
      body:loading?const Center(child:CircularProgressIndicator(color:ink)):error!=null?ErrorState(message:error!,retry:loadAll):IndexedStack(index:tab,children:[catalogView(),catalogView(favoritesOnly:true),cartView(),ordersView(),profileView()]),
      bottomNavigationBar:NavigationBar(selectedIndex:tab,onDestinationSelected:(i)=>setState(()=>tab=i),height:68,destinations:[const NavigationDestination(icon:Icon(Icons.grid_view_rounded),label:'Shop'),const NavigationDestination(icon:Icon(Icons.favorite_border),label:'Saved'),NavigationDestination(icon:Badge(isLabelVisible:cart.isNotEmpty,label:Text('${cart.length}'),child:const Icon(Icons.shopping_bag_outlined)),label:'Bag'),const NavigationDestination(icon:Icon(Icons.local_shipping_outlined),label:'Orders'),const NavigationDestination(icon:Icon(Icons.person_outline),label:'Profile')]),
    );
  }
  Widget catalogView({bool favoritesOnly = false}) {
    final items = visibleProducts.where((product) => !favoritesOnly || favorites.any((favorite) => favorite['id'] == product['id'])).toList();
    final slivers = <Widget>[];

    if (!favoritesOnly) {
      slivers.add(SliverToBoxAdapter(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 9, 20, 15),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('GOOD TASTE,\nGREAT GEAR.', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w800, height: 1.05, letterSpacing: -1.1)),
              const SizedBox(height: 8),
              const Text('The little things that make your tech better.', style: TextStyle(color: muted, fontSize: 13)),
              const SizedBox(height: 19),
              TextField(controller: searchController, onChanged: (value) => setState(() => search = value), decoration: const InputDecoration(hintText: 'Search accessories', prefixIcon: Icon(Icons.search), contentPadding: EdgeInsets.symmetric(vertical: 0))),
              const SizedBox(height: 14),
              SizedBox(height: 36, child: ListView(scrollDirection: Axis.horizontal, children: [_categoryChip('Everything', null), ...categories.map((category) => _categoryChip(category['name'].toString(), category['id'] as int?))])),
              const SizedBox(height: 10),
              Row(children: [const Text('CURATED FOR YOU', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, letterSpacing: 1.5)), const Spacer(), TextButton.icon(onPressed: showFilters, icon: const Icon(Icons.tune, size: 16), label: const Text('Filter', style: TextStyle(fontSize: 12)))]),
            ],
          ),
        ),
      ));
    } else {
      slivers.add(SliverToBoxAdapter(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 22, 20, 12),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('YOUR EDITS.', style: TextStyle(fontSize: 27, fontWeight: FontWeight.w800, letterSpacing: -1)),
            const SizedBox(height: 6),
            const Text('The pieces you have your eye on.', style: TextStyle(color: muted)),
          ]),
        ),
      ));
    }

    if (items.isEmpty) {
      slivers.add(SliverFillRemaining(
        hasScrollBody: false,
        child: Center(child: Text(favoritesOnly ? 'Save a few favorites to see them here.' : 'No products match your search.', style: const TextStyle(color: muted))),
      ));
    } else {
      slivers.add(SliverPadding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 28),
        sliver: SliverGrid(
          delegate: SliverChildBuilderDelegate(
            (context, index) => ProductCard(
              product: items[index],
              favorite: favorites.any((favorite) => favorite['id'] == items[index]['id']),
              onOpen: () => showProduct(items[index]),
              onFavorite: () => toggleFavorite(items[index]),
              onAdd: () => addToCart(items[index]),
            ),
            childCount: items.length,
          ),
          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount: 2, childAspectRatio: 0.62, crossAxisSpacing: 12, mainAxisSpacing: 15),
        ),
      ));
    }

    return RefreshIndicator(color: ink, onRefresh: loadAll, child: CustomScrollView(slivers: slivers));
  }
  Widget _categoryChip(String label,int? id)=>Padding(padding:const EdgeInsets.only(right:7),child:ChoiceChip(label:Text(label),selected:categoryFilter==id,onSelected:(_)=>setState(()=>categoryFilter=id),visualDensity:VisualDensity.compact,backgroundColor:Colors.white,selectedColor:ink,labelStyle:TextStyle(color:categoryFilter==id?Colors.white:ink,fontSize:11,fontWeight:FontWeight.w600),side:BorderSide(color:categoryFilter==id?ink:const Color(0xffe7e7e3))));
  int? categoryFilter;
  void showFilters(){showModalBottomSheet(context:context,showDragHandle:true,backgroundColor:Colors.white,builder:(ctx)=>StatefulBuilder(builder:(ctx,setModal)=>Padding(padding:const EdgeInsets.fromLTRB(22,8,22,30),child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[const Text('Refine your selection',style:TextStyle(fontSize:21,fontWeight:FontWeight.w800)),const SizedBox(height:18),SwitchListTile(value:inStockOnly,title:const Text('Available now'),onChanged:(v){setModal(()=>inStockOnly=v);setState((){});}),Text('Maximum price: ${maxPrice==null?'Any':money(maxPrice)}'),Slider(value:maxPrice??500000,max:500000,divisions:10,onChanged:(v){setModal(()=>maxPrice=v==500000?null:v);setState((){});}),ElevatedButton(onPressed:()=>Navigator.pop(ctx),child:const Text('Show results'))]))));}
  void showProduct(Map<String,dynamic> p){showModalBottomSheet(context:context,isScrollControlled:true,showDragHandle:true,backgroundColor:Colors.white,builder:(ctx)=>Padding(padding:const EdgeInsets.fromLTRB(20,8,20,30),child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[ClipRRect(borderRadius:BorderRadius.circular(15),child:AspectRatio(aspectRatio:1.8,child:_productImage(p['image_url']?.toString(),fit:BoxFit.cover))),const SizedBox(height:18),Text((p['category']??'MEDIA MARKET').toString().toUpperCase(),style:const TextStyle(fontSize:10,letterSpacing:1.4,color:muted,fontWeight:FontWeight.w700)),const SizedBox(height:7),Text(p['name'].toString(),style:const TextStyle(fontSize:24,fontWeight:FontWeight.w800,letterSpacing:-0.7)),const SizedBox(height:9),Text(p['description']?.toString()??'',style:const TextStyle(color:muted,height:1.5)),const SizedBox(height:12),Text((p['stock'] as num)>0?'${p['stock']} available':'Currently out of stock',style:TextStyle(color:(p['stock'] as num)>0?const Color(0xff548243):Colors.red,fontWeight:FontWeight.w600)),const SizedBox(height:14),Row(children:[Text(money(p['price']),style:const TextStyle(fontSize:19,fontWeight:FontWeight.w800)),const Spacer(),IconButton(onPressed:(){Navigator.pop(ctx);toggleFavorite(p);},icon:Icon(favorites.any((f)=>f['id']==p['id'])?Icons.favorite:Icons.favorite_border)),FilledButton(onPressed:(p['stock'] as num)>0?(){Navigator.pop(ctx);addToCart(p);}:null,style:FilledButton.styleFrom(backgroundColor:ink),child:const Text('Add to bag'))])])));}
  Widget cartView(){final total=cart.fold<num>(0,(sum,i)=>sum+(i['subtotal'] as num));return RefreshIndicator(onRefresh:refreshPrivate,child:ListView(padding:const EdgeInsets.all(20),children:[const Text('YOUR BAG.',style:TextStyle(fontSize:27,fontWeight:FontWeight.w800,letterSpacing:-1)),const SizedBox(height:5),Text('${cart.length} selected pieces',style:const TextStyle(color:muted)),const SizedBox(height:20),if(cart.isEmpty)const Padding(padding:EdgeInsets.symmetric(vertical:70),child:Center(child:Text('Your bag is waiting for something good.',style:TextStyle(color:muted)))) else ...[...cart.map((item){final p=Map<String,dynamic>.from(item['product'] as Map);final qty=item['quantity'] as int;return Container(margin:const EdgeInsets.only(bottom:12),padding:const EdgeInsets.all(11),decoration:BoxDecoration(color:Colors.white,borderRadius:BorderRadius.circular(14)),child:Row(children:[ClipRRect(borderRadius:BorderRadius.circular(10),child:SizedBox(width:78,height:82,child:_productImage(p['image_url']?.toString()))),const SizedBox(width:13),Expanded(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(p['name'].toString(),maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontWeight:FontWeight.w700)),const SizedBox(height:7),Text(money(p['price']),style:const TextStyle(fontWeight:FontWeight.w700)),const SizedBox(height:8),Row(children:[_qtyButton(Icons.remove,()=>changeQty(p['id'],qty-1)),Padding(padding:const EdgeInsets.symmetric(horizontal:12),child:Text('$qty',style:const TextStyle(fontWeight:FontWeight.w700))),_qtyButton(Icons.add,()=>changeQty(p['id'],qty+1)),const Spacer(),IconButton(visualDensity:VisualDensity.compact,onPressed:()=>removeCart(p['id']),icon:const Icon(Icons.delete_outline,size:19,color:muted))])]))]));}),const SizedBox(height:12),_line('Subtotal',money(total)),const SizedBox(height:8),_line('Delivery','Calculated at checkout'),const Divider(height:28),_line('Total',money(total),bold:true),const SizedBox(height:22),ElevatedButton(onPressed:checkout,child:const Text('Continue to checkout  →')),const SizedBox(height:10),const Center(child:Text('Secure checkout · Payment handled by provider',style:TextStyle(color:muted,fontSize:11)))]]));}
  Widget _line(String left,String right,{bool bold=false})=>Row(children:[Text(left,style:TextStyle(fontWeight:bold?FontWeight.w800:FontWeight.w400,fontSize:bold?16:13)),const Spacer(),Text(right,style:TextStyle(fontWeight:bold?FontWeight.w800:FontWeight.w500,fontSize:bold?16:13))]);
  Widget _qtyButton(IconData icon,VoidCallback onTap)=>InkWell(onTap:onTap,borderRadius:BorderRadius.circular(6),child:Container(width:26,height:26,decoration:BoxDecoration(border:Border.all(color:const Color(0xffe7e7e3)),borderRadius:BorderRadius.circular(6)),child:Icon(icon,size:15)));
  Future<void> changeQty(int id,int qty)async{try{await Api.instance.request('PATCH','/cart/items/$id',body:{'quantity':qty});await refreshPrivate();}catch(e){snack(e.toString());}}
  Future<void> removeCart(int id)async{try{await Api.instance.request('DELETE','/cart/items/$id');await refreshPrivate();}catch(e){snack(e.toString());}}
  Future<void> checkout()async{final recipient=TextEditingController(text:me?['full_name']?.toString()??'');final phone=TextEditingController(text:me?['phone']?.toString()??'');final address=TextEditingController(),city=TextEditingController();final key=GlobalKey<FormState>();final result=await showModalBottomSheet<bool>(context:context,isScrollControlled:true,showDragHandle:true,backgroundColor:Colors.white,builder:(ctx)=>Padding(padding:EdgeInsets.fromLTRB(20,12,20,MediaQuery.viewInsetsOf(ctx).bottom+24),child:SingleChildScrollView(child:Form(key:key,child:Column(crossAxisAlignment:CrossAxisAlignment.start,mainAxisSize:MainAxisSize.min,children:[const Text('Delivery details',style:TextStyle(fontSize:23,fontWeight:FontWeight.w800)),const SizedBox(height:17),TextFormField(controller:recipient,decoration:const InputDecoration(labelText:'Recipient name'),validator:(v)=>v==null||v.trim().isEmpty?'Required':null),const SizedBox(height:11),TextFormField(controller:phone,keyboardType:TextInputType.phone,decoration:const InputDecoration(labelText:'Phone number'),validator:(v)=>v==null||v.trim().isEmpty?'Required':null),const SizedBox(height:11),TextFormField(controller:city,decoration:const InputDecoration(labelText:'City / district'),validator:(v)=>v==null||v.trim().isEmpty?'Required':null),const SizedBox(height:11),TextFormField(controller:address,decoration:const InputDecoration(labelText:'Street and building'),validator:(v)=>v==null||v.trim().isEmpty?'Required':null),const SizedBox(height:16),ElevatedButton(onPressed:(){if(key.currentState!.validate())Navigator.pop(ctx,true);},child:const Text('Place order'))])))));if(result!=true)return;try{final savedAddress=await Api.instance.post('/addresses',{'recipient':recipient.text,'phone':phone.text,'city':city.text,'street':address.text});final created=await Api.instance.post('/orders',{'address_id':savedAddress['address']['id']});final order=Map<String,dynamic>.from(created['order'] as Map);await refreshPrivate();if(!mounted)return;paymentOptions(order);}catch(e){snack(e.toString());}}
  Future<void> paymentOptions(Map<String,dynamic> order)async{final provider=await showModalBottomSheet<String>(context:context,showDragHandle:true,builder:(ctx)=>SafeArea(child:Padding(padding:const EdgeInsets.all(22),child:Column(mainAxisSize:MainAxisSize.min,children:[const Text('Choose payment',style:TextStyle(fontSize:21,fontWeight:FontWeight.w800)),const SizedBox(height:12),Text('Order #${order['id']} · ${money(order['total'])}',style:const TextStyle(color:muted)),const SizedBox(height:16),ListTile(leading:const Icon(Icons.account_balance_wallet_outlined),title:const Text('Payme'),trailing:const Icon(Icons.arrow_forward_ios,size:14),onTap:()=>Navigator.pop(ctx,'payme')),ListTile(leading:const Icon(Icons.credit_card_outlined),title:const Text('Click'),trailing:const Icon(Icons.arrow_forward_ios,size:14),onTap:()=>Navigator.pop(ctx,'click')),TextButton(onPressed:()=>Navigator.pop(ctx,'later'),child:const Text('Pay later'))]))));if(provider==null)return;if(provider=='later'){snack('Order placed. Pay from your order details when online payment is configured.');setState(()=>tab=3);return;}try{final p=await Api.instance.post('/payments/initialize',{'provider':provider,'order_id':order['id']});if(!mounted)return;final uri=Uri.tryParse(p['payment_url']?.toString()??'');if(uri==null||uri.scheme!='https'||!await launchUrl(uri,mode:LaunchMode.externalApplication)){snack('Payment link could not be opened. Please try again.');return;}snack('Secure ${provider.toUpperCase()} checkout opened. Payment will update after provider confirmation.');}catch(e){snack(e.toString());}}
  Widget ordersView()=>RefreshIndicator(onRefresh:refreshPrivate,child:ListView(padding:const EdgeInsets.all(20),children:[const Text('ORDER JOURNAL.',style:TextStyle(fontSize:25,fontWeight:FontWeight.w800,letterSpacing:-1)),const SizedBox(height:15),if(orders.isEmpty)const Padding(padding:EdgeInsets.symmetric(vertical:70),child:Center(child:Text('Your first order will appear here.',style:TextStyle(color:muted)))) else ...orders.map((o)=>Container(margin:const EdgeInsets.only(bottom:12),padding:const EdgeInsets.all(16),decoration:BoxDecoration(color:Colors.white,borderRadius:BorderRadius.circular(13)),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Row(children:[Expanded(child:Text('ORDER #${o['id']}',style:const TextStyle(fontSize:10,fontWeight:FontWeight.w800,letterSpacing:1.2))),Text((o['status']??'').toString().toUpperCase(),style:const TextStyle(fontSize:10,fontWeight:FontWeight.w800))]),const Divider(height:22),...(o['items'] as List).map((i)=>Padding(padding:const EdgeInsets.only(bottom:6),child:Text('${i['name']}  × ${i['quantity']}',style:const TextStyle(fontSize:13)))),const SizedBox(height:8),Row(children:[Text(money(o['total']),style:const TextStyle(fontWeight:FontWeight.w800)),const Spacer(),Text('PAYMENT · ${o['payment_status']}',style:const TextStyle(fontSize:9,color:muted,fontWeight:FontWeight.w700))]),if(o['payment_status']!='paid'&&o['status']!='Bekor qilindi')Align(alignment:Alignment.centerRight,child:TextButton(onPressed:()=>paymentOptions(o),child:const Text('Pay securely →')))])))]));
  Widget profileView()=>ListView(padding:const EdgeInsets.all(20),children:[const Text('YOUR ACCOUNT.',style:TextStyle(fontSize:25,fontWeight:FontWeight.w800,letterSpacing:-1)),const SizedBox(height:18),Container(padding:const EdgeInsets.all(18),decoration:BoxDecoration(color:ink,borderRadius:BorderRadius.circular(15)),child:Row(children:[const CircleAvatar(backgroundColor:lime,child:Icon(Icons.person_outline,color:ink)),const SizedBox(width:12),Expanded(child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(me?['full_name']?.toString()??'MEDIA MARKET member',style:const TextStyle(color:Colors.white,fontWeight:FontWeight.w700,fontSize:16)),const SizedBox(height:4),Text(me?['phone']?.toString()??'',style:const TextStyle(color:Color(0xffbdbdb8),fontSize:12))])),IconButton(onPressed:editProfile,icon:const Icon(Icons.edit_outlined,color:Colors.white,size:19))])),const SizedBox(height:15),_profileRow(Icons.favorite_border,'Saved pieces','${favorites.length} items',()=>setState(()=>tab=1)),_profileRow(Icons.shopping_bag_outlined,'Shopping bag','${cart.length} items',()=>setState(()=>tab=2)),_profileRow(Icons.receipt_long_outlined,'Order history','${orders.length} orders',()=>setState(()=>tab=3)),const SizedBox(height:20),OutlinedButton.icon(onPressed:logout,icon:const Icon(Icons.logout),label:const Text('Sign out'),style:OutlinedButton.styleFrom(minimumSize:const Size.fromHeight(50),foregroundColor:ink,side:const BorderSide(color:Color(0xffdeded9)))),const SizedBox(height:35),const Center(child:Wordmark(compact:true)),const SizedBox(height:8),const Center(child:Text('Made for the things you use every day.',style:TextStyle(color:muted,fontSize:11)))]);
  Widget _profileRow(IconData icon,String title,String trailing,VoidCallback tap)=>ListTile(contentPadding:const EdgeInsets.symmetric(vertical:3),leading:Icon(icon),title:Text(title,style:const TextStyle(fontWeight:FontWeight.w600)),trailing:Row(mainAxisSize:MainAxisSize.min,children:[Text(trailing,style:const TextStyle(color:muted)),const SizedBox(width:7),const Icon(Icons.chevron_right,size:18)]),onTap:tap);
  Future<void> editProfile()async{final name=TextEditingController(text:me?['full_name']?.toString()??'');final changed=await showDialog<String>(context:context,builder:(ctx)=>AlertDialog(title:const Text('Edit profile'),content:TextField(controller:name,decoration:const InputDecoration(labelText:'Full name')),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('Cancel')),TextButton(onPressed:()=>Navigator.pop(ctx,name.text),child:const Text('Save'))]));if(changed==null)return;try{final r=await Api.instance.request('PATCH','/auth/me',body:{'full_name':changed});me=Map<String,dynamic>.from(r['user'] as Map);setState((){});}catch(e){snack(e.toString());}}
  Future<void> logout()async{try{await Api.instance.post('/auth/logout',{});}catch(_){}await Api.instance.clearToken();if(mounted)Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder:(_)=>const WelcomeScreen()),(_)=>false);}
}

class ProductCard extends StatelessWidget {
  const ProductCard({super.key,required this.product,required this.favorite,required this.onOpen,required this.onFavorite,required this.onAdd});
  final Map<String,dynamic> product;final bool favorite;final VoidCallback onOpen,onFavorite,onAdd;
  @override Widget build(BuildContext context)=>GestureDetector(onTap:onOpen,child:Container(decoration:BoxDecoration(color:Colors.white,borderRadius:BorderRadius.circular(14)),clipBehavior:Clip.antiAlias,child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Expanded(child:Stack(fit:StackFit.expand,children:[_productImage(product['image_url']?.toString()),Positioned(top:7,right:7,child:Material(color:Colors.white.withValues(alpha:0.95),shape:const CircleBorder(),child:InkWell(onTap:onFavorite,customBorder:const CircleBorder(),child:Padding(padding:const EdgeInsets.all(7),child:Icon(favorite?Icons.favorite:Icons.favorite_border,size:17,color:favorite?const Color(0xffc24645):ink))))),if((product['stock'] as num)==0)Positioned(left:8,bottom:8,child:Container(padding:const EdgeInsets.symmetric(horizontal:8,vertical:5),decoration:BoxDecoration(color:ink,borderRadius:BorderRadius.circular(5)),child:const Text('SOLD OUT',style:TextStyle(color:Colors.white,fontSize:8,fontWeight:FontWeight.w800,letterSpacing:0.5))))])),Padding(padding:const EdgeInsets.fromLTRB(10,10,10,10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text((product['category']??'ACCESSORIES').toString().toUpperCase(),maxLines:1,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:8,color:muted,letterSpacing:1,fontWeight:FontWeight.w700)),const SizedBox(height:5),Text(product['name'].toString(),maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontWeight:FontWeight.w700,fontSize:13,height:1.15)),const SizedBox(height:7),Row(children:[Expanded(child:Text(money(product['price']),maxLines:1,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:11,fontWeight:FontWeight.w800))),InkWell(onTap:(product['stock'] as num)>0?onAdd:null,borderRadius:BorderRadius.circular(7),child:Container(padding:const EdgeInsets.all(7),decoration:BoxDecoration(color:(product['stock'] as num)>0?ink:const Color(0xffeeeeea),borderRadius:BorderRadius.circular(7)),child:Icon(Icons.add,size:15,color:(product['stock'] as num)>0?Colors.white:muted)))])]))])));
}
Widget _productImage(String? url,{BoxFit fit=BoxFit.cover}){if(url==null||url.isEmpty)return Container(color:const Color(0xffefefec),child:const Center(child:Icon(Icons.devices_other_outlined,size:38,color:Color(0xffc9c9c3))));final imageUrl=(url.startsWith('https://')||url.startsWith('http://'))?url:'${Api.baseUrl}${url.startsWith('/')?'':'/'}$url';return CachedNetworkImage(imageUrl:imageUrl,fit:fit,placeholder:(_,__)=>Container(color:const Color(0xffefefec),child:const Center(child:SizedBox(width:18,height:18,child:CircularProgressIndicator(strokeWidth:1.5,color:ink)))),errorWidget:(_,__,___)=>Container(color:const Color(0xffefefec),child:const Center(child:Icon(Icons.devices_other_outlined,size:38,color:Color(0xffc9c9c3)))));}
class ErrorState extends StatelessWidget {const ErrorState({super.key,required this.message,required this.retry});final String message;final Future<void> Function() retry;@override Widget build(BuildContext context)=>Center(child:Padding(padding:const EdgeInsets.all(25),child:Column(mainAxisSize:MainAxisSize.min,children:[const Icon(Icons.cloud_off_outlined,size:38,color:muted),const SizedBox(height:12),Text(message,textAlign:TextAlign.center,style:const TextStyle(color:muted)),const SizedBox(height:14),OutlinedButton(onPressed:retry,child:const Text('Try again'))])));}
