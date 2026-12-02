import 'dart:async';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:intl/intl.dart';
import 'services/api.dart';
import 'widgets/brand.dart';

const ink = Color(0xff12362d);
const canvas = Color(0xfff4f7f4);
const muted = Color(0xff71817a);
const lime = Color(0xffc8f169);
const leaf = Color(0xff23745b);
final moneyFormat = NumberFormat('#,##0', 'uz_UZ');
String money(dynamic value) => '${moneyFormat.format((value as num?) ?? 0)} so‘m';

String uzbekError(Object error) {
  if (error is! ApiException) return 'Kutilmagan xatolik yuz berdi. Qayta urinib ko‘ring.';
  final message = error.message.toLowerCase();
  const known = <String, String>{
    'not enough stock': 'Omborda bu mahsulotdan yetarli miqdor yo‘q.',
    'product not found': 'Mahsulot topilmadi yoki sotuvda mavjud emas.',
    'cart item not found': 'Savatchadagi mahsulot topilmadi.',
    'your cart is empty': 'Savatchangiz hozircha bo‘sh.',
    'delivery address not found': 'Yetkazib berish manzili topilmadi.',
    'session expired': 'Kirish muddati tugadi. Qayta kiring.',
    'invalid credentials': 'Telefon raqami yoki parol noto‘g‘ri.',
    'phone number is already registered': 'Bu telefon raqami avval ro‘yxatdan o‘tgan.',
    'sms otp is disabled': 'SMS tasdiqlash o‘chirilgan. Telegram orqali davom eting.',
  };
  for (final entry in known.entries) {
    if (message.contains(entry.key)) return entry.value;
  }
  return switch (error.statusCode) {
    400 => 'Kiritilgan ma’lumotlarni tekshirib, qayta urinib ko‘ring.',
    401 => 'Kirish muddati tugadi. Qayta kiring.',
    403 => 'Bu amal uchun ruxsat yo‘q.',
    404 => 'Kerakli ma’lumot topilmadi.',
    409 => 'Bu amalni hozir bajarib bo‘lmaydi. Ma’lumotni yangilang.',
    429 => 'Juda ko‘p urinish. Biroz kutib, qayta urinib ko‘ring.',
    500 => 'Serverda vaqtinchalik xatolik. Keyinroq qayta urinib ko‘ring.',
    503 => 'Xizmat vaqtincha ishlamayapti. Birozdan so‘ng urinib ko‘ring.',
    _ => error.message.startsWith('Serverga ulanib bo‘lmadi') || error.message.startsWith('API manzil')
        ? error.message
        : 'So‘rov bajarilmadi. Internetni tekshirib, qayta urinib ko‘ring.',
  };
}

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
    title: 'MEDIA MARKET · Do‘kon', debugShowCheckedModeBanner: false,
    theme: ThemeData(useMaterial3: true, scaffoldBackgroundColor: canvas, colorScheme: ColorScheme.fromSeed(seedColor: leaf, primary: leaf, secondary: lime, surface: Colors.white), fontFamily: 'Roboto', appBarTheme: const AppBarTheme(backgroundColor: canvas, surfaceTintColor: Colors.transparent, foregroundColor: ink), inputDecorationTheme: InputDecorationTheme(filled: true, fillColor: Colors.white, hintStyle: const TextStyle(color: muted, fontSize: 14), contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 15), border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xffe7e7e3))), enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Color(0xffe7e7e3))), focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: ink, width: 1.3))), elevatedButtonTheme: ElevatedButtonThemeData(style: ElevatedButton.styleFrom(backgroundColor: ink, foregroundColor: Colors.white, minimumSize: const Size.fromHeight(52), shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)), textStyle: const TextStyle(fontWeight: FontWeight.w700, letterSpacing: 0.2))), bottomNavigationBarTheme: const BottomNavigationBarThemeData(backgroundColor: Colors.white, selectedItemColor: ink, unselectedItemColor: muted, type: BottomNavigationBarType.fixed, showUnselectedLabels: true, selectedLabelStyle: TextStyle(fontSize: 10, fontWeight: FontWeight.w700), unselectedLabelStyle: TextStyle(fontSize: 10)),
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
  @override Widget build(BuildContext context) => Scaffold(backgroundColor: ink, body: Center(child: FadeTransition(opacity: CurvedAnimation(parent: _controller, curve: Curves.easeOut), child: ScaleTransition(scale: Tween<double>(begin: 0.88, end: 1).animate(CurvedAnimation(parent: _controller, curve: Curves.easeOutBack)), child: Column(mainAxisSize: MainAxisSize.min, children: [const BrandMark(size: 77, inverse: true), const SizedBox(height: 20), const Wordmark(light: true), const SizedBox(height: 10), const Text('HAR KUNGI TANLOVINGIZ.', style: TextStyle(color: Color(0xffaaa9a4), fontSize: 9, letterSpacing: 2.4, fontWeight: FontWeight.w600))])))));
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
      setState(() => error = 'Telegram ochilmadi. Ilova o‘rnatilganini tekshirib, qayta urinib ko‘ring.');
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
      if (mounted) setState(() => error = uzbekError(e));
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
      if (mounted) setState(() => error = uzbekError(e));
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
      if (mounted) setState(() => error = uzbekError(e));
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
                  const Text('HAR KUNGA\nMOS TANLOV.', style: TextStyle(fontSize: 34, fontWeight: FontWeight.w800, height: 1.08, letterSpacing: -1.5)),
                  const SizedBox(height: 13),
                  const Text('Sifatli mahsulotlar, qulay narxlar va\neshigingizgacha yetkazib berish.', style: TextStyle(color: muted, height: 1.5, fontSize: 15)),
                  const SizedBox(height: 36),
                  if (!codeSent) ...[
                    Text(registering ? 'YANGI HISOB YARATISH' : 'TELEFON ORQALI KIRISH', style: const TextStyle(fontSize: 10, letterSpacing: 1.8, fontWeight: FontWeight.w800)),
                    const SizedBox(height: 15),
                    if (registering) ...[
                      TextField(controller: name, textCapitalization: TextCapitalization.words, decoration: const InputDecoration(labelText: 'Ism va familiya')),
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
                  const Center(child: Text('Xavfsiz Telegram tasdiqlash · Sifatli xaridlar', style: TextStyle(color: muted, fontSize: 11))),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
class StoreHome extends StatefulWidget {
  const StoreHome({super.key});
  @override
  State<StoreHome> createState() => _StoreHomeState();
}

class _StoreHomeState extends State<StoreHome> {
  int tab = 0;
  int page = 1;
  int catalogTotal = 0;
  bool loading = true;
  bool loadingMore = false;
  bool hasMore = true;
  bool inStockOnly = false;
  String search = '';
  String sort = 'newest';
  String? error;
  int? categoryFilter;
  double minPrice = 0;
  double maxPrice = 50000000;

  List<Map<String, dynamic>> products = [];
  List<Map<String, dynamic>> categories = [];
  List<Map<String, dynamic>> favorites = [];
  List<Map<String, dynamic>> cart = [];
  List<Map<String, dynamic>> orders = [];
  Map<String, dynamic>? me;

  final searchController = TextEditingController();
  Timer? searchTimer;

  @override
  void initState() {
    super.initState();
    loadAll();
  }

  @override
  void dispose() {
    searchTimer?.cancel();
    searchController.dispose();
    super.dispose();
  }

  Future<void> loadAll() async {
    if (!mounted) return;
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final categoryItems = await Api.instance.list('/categories');
      final profileResult = await Api.instance.request('GET', '/auth/me');
      categories = categoryItems.map((item) => Map<String, dynamic>.from(item as Map)).toList();
      me = Map<String, dynamic>.from(profileResult['user'] as Map);
      await loadPrivate();
      await loadProducts(reset: true, reportError: false);
      if (error != null) throw ApiException(error!);
    } catch (e) {
      error = uzbekError(e);
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Future<void> loadPrivate() async {
    final results = await Future.wait([
      Api.instance.list('/favorites'),
      Api.instance.request('GET', '/cart'),
      Api.instance.list('/orders'),
    ]);
    favorites = (results[0] as List).map((item) => Map<String, dynamic>.from(item as Map)).toList();
    final cartData = Map<String, dynamic>.from((results[1] as Map)['cart'] as Map);
    cart = (cartData['items'] as List).map((item) => Map<String, dynamic>.from(item as Map)).toList();
    orders = (results[2] as List).map((item) => Map<String, dynamic>.from(item as Map)).toList();
  }

  Future<void> refreshPrivate() async {
    try {
      await loadPrivate();
      if (mounted) setState(() {});
    } catch (e) {
      snack(uzbekError(e));
    }
  }

  Future<void> loadProducts({bool reset = true, bool reportError = true}) async {
    if (!reset && (loadingMore || !hasMore)) return;
    if (reset) {
      page = 1;
      if (mounted) setState(() { loadingMore = false; });
    } else {
      setState(() => loadingMore = true);
    }
    final requestedPage = reset ? 1 : page + 1;
    final query = <String, String>{
      'page': '$requestedPage',
      'per_page': '24',
      'sort': sort,
      if (search.trim().isNotEmpty) 'q': search.trim(),
      if (categoryFilter != null) 'category_id': '$categoryFilter',
      if (inStockOnly) 'in_stock': 'true',
      if (minPrice > 0) 'min_price': minPrice.round().toString(),
      if (maxPrice < 50000000) 'max_price': maxPrice.round().toString(),
    };
    try {
      final response = await Api.instance.request('GET', '/products', query: query);
      final items = (response['items'] as List? ?? [])
          .map((item) => Map<String, dynamic>.from(item as Map)).toList();
      final meta = Map<String, dynamic>.from(response['pagination'] as Map? ?? const {});
      if (!mounted) return;
      setState(() {
        products = reset ? items : [...products, ...items];
        page = (meta['page'] as num?)?.toInt() ?? requestedPage;
        catalogTotal = (meta['total'] as num?)?.toInt() ?? products.length;
        hasMore = meta['has_more'] as bool? ?? false;
        error = null;
        loadingMore = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        loadingMore = false;
        if (reportError || reset) error = uzbekError(e);
      });
      if (reportError && !reset) snack(uzbekError(e));
    }
  }

  void onSearchChanged(String value) {
    setState(() => search = value);
    searchTimer?.cancel();
    searchTimer = Timer(const Duration(milliseconds: 350), () => loadProducts(reset: true));
  }

  void snack(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message), behavior: SnackBarBehavior.floating));
  }

  List<Map<String, dynamic>> get visibleProducts => tab == 1 ? favorites : products;

  Future<void> addToCart(Map<String, dynamic> product) async {
    try {
      await Api.instance.post('/cart/items', {'product_id': product['id'], 'quantity': 1});
      await refreshPrivate();
      snack('Mahsulot savatchaga qo‘shildi.');
    } catch (e) {
      snack(uzbekError(e));
    }
  }

  Future<void> toggleFavorite(Map<String, dynamic> product) async {
    try {
      final isFavorite = favorites.any((item) => item['id'] == product['id']);
      if (isFavorite) {
        await Api.instance.request('DELETE', '/favorites/${product['id']}');
        snack('Sevimlilardan olib tashlandi.');
      } else {
        await Api.instance.post('/favorites/${product['id']}', {});
        snack('Sevimlilarga saqlandi.');
      }
      await refreshPrivate();
    } catch (e) {
      snack(uzbekError(e));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        toolbarHeight: 70,
        titleSpacing: 18,
        title: const Row(children: [BrandMark(size: 38), SizedBox(width: 10), Wordmark(compact: true)]),
        actions: [
          IconButton(
            tooltip: 'Savatchani ochish',
            onPressed: () => setState(() => tab = 2),
            icon: Badge(
              isLabelVisible: cart.isNotEmpty,
              label: Text('${cart.length}'),
              child: const Icon(Icons.shopping_bag_outlined),
            ),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: loading
          ? const Center(child: CircularProgressIndicator(color: leaf))
          : error != null
              ? ErrorState(message: error!, retry: loadAll)
              : IndexedStack(
                  index: tab,
                  children: [catalogView(), catalogView(favoritesOnly: true), cartView(), ordersView(), profileView()],
                ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: tab,
        onDestinationSelected: (index) => setState(() => tab = index),
        height: 72,
        destinations: [
          const NavigationDestination(icon: Icon(Icons.storefront_outlined), selectedIcon: Icon(Icons.storefront), label: 'Do‘kon'),
          const NavigationDestination(icon: Icon(Icons.favorite_border), selectedIcon: Icon(Icons.favorite), label: 'Sevimlilar'),
          NavigationDestination(
            icon: Badge(isLabelVisible: cart.isNotEmpty, label: Text('${cart.length}'), child: const Icon(Icons.shopping_bag_outlined)),
            selectedIcon: const Icon(Icons.shopping_bag), label: 'Savatcha',
          ),
          const NavigationDestination(icon: Icon(Icons.local_shipping_outlined), selectedIcon: Icon(Icons.local_shipping), label: 'Buyurtmalar'),
          const NavigationDestination(icon: Icon(Icons.person_outline), selectedIcon: Icon(Icons.person), label: 'Profil'),
        ],
      ),
    );
  }

  Widget catalogView({bool favoritesOnly = false}) {
    final items = visibleProducts;
    return RefreshIndicator(
      color: leaf,
      onRefresh: () async {
        if (favoritesOnly) {
          await refreshPrivate();
        } else {
          await loadProducts(reset: true);
        }
      },
      child: NotificationListener<ScrollNotification>(
        onNotification: (notification) {
          if (!favoritesOnly && tab == 0 && notification.metrics.extentAfter < 520 && hasMore && !loadingMore) {
            loadProducts(reset: false);
          }
          return false;
        },
        child: CustomScrollView(
          key: PageStorageKey(favoritesOnly ? 'sevimlilar-list' : 'mahsulotlar-list'),
          slivers: [
            if (!favoritesOnly) ...[
              SliverToBoxAdapter(child: _heroBanner()),
              SliverToBoxAdapter(child: _searchAndCategories()),
              SliverToBoxAdapter(child: _catalogToolbar()),
            ] else
              SliverToBoxAdapter(child: _sectionIntro('Sevimlilar', 'Siz saqlab qo‘ygan mahsulotlar')),
            if (favoritesOnly && items.isEmpty)
              const SliverFillRemaining(
                hasScrollBody: false,
                child: _EmptyState(icon: Icons.favorite_border, title: 'Hozircha sevimlilar yo‘q', body: 'Mahsulot yonidagi yurak belgisini bosib, uni shu yerda saqlang.'),
              )
            else if (!favoritesOnly && products.isEmpty && !loadingMore)
              SliverFillRemaining(
                hasScrollBody: false,
                child: _EmptyState(icon: Icons.search_off, title: 'Mahsulot topilmadi', body: 'Qidiruv yoki filtrlarni o‘zgartirib ko‘ring.'),
              )
            else ...[
              SliverPadding(
                padding: const EdgeInsets.fromLTRB(16, 6, 16, 20),
                sliver: SliverGrid(
                  delegate: SliverChildBuilderDelegate(
                    (context, index) {
                      final product = items[index];
                      return ProductCard(
                        product: product,
                        favorite: favorites.any((item) => item['id'] == product['id']),
                        onOpen: () => showProduct(product),
                        onFavorite: () => toggleFavorite(product),
                        onAdd: () => addToCart(product),
                      );
                    },
                    childCount: items.length,
                  ),
                  gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                    maxCrossAxisExtent: 230,
                    childAspectRatio: 0.64,
                    crossAxisSpacing: 12,
                    mainAxisSpacing: 14,
                  ),
                ),
              ),
              if (!favoritesOnly && (loadingMore || hasMore || products.isNotEmpty))
                SliverToBoxAdapter(
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(16, 2, 16, 26),
                    child: Center(
                      child: loadingMore
                          ? const Padding(padding: EdgeInsets.all(12), child: CircularProgressIndicator(color: leaf))
                          : Text('${products.length} / $catalogTotal ta mahsulot ko‘rsatildi', style: const TextStyle(color: muted, fontSize: 12)),
                    ),
                  ),
                ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _heroBanner() => Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
        child: Container(
          height: 206,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(26),
            gradient: const LinearGradient(colors: [Color(0xff123b30), Color(0xff277b5e)], begin: Alignment.topLeft, end: Alignment.bottomRight),
            boxShadow: [BoxShadow(color: leaf.withValues(alpha: .17), blurRadius: 24, offset: const Offset(0, 12))],
          ),
          clipBehavior: Clip.antiAlias,
          child: Stack(children: [
            Positioned(right: -34, top: -64, child: Container(width: 210, height: 210, decoration: BoxDecoration(shape: BoxShape.circle, color: Colors.white.withValues(alpha: .06)))),
            Positioned(right: 28, bottom: -84, child: Container(width: 190, height: 190, decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: lime.withValues(alpha: .24), width: 24)))),
            Padding(
              padding: const EdgeInsets.fromLTRB(23, 21, 18, 18),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Container(padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 6), decoration: BoxDecoration(color: lime, borderRadius: BorderRadius.circular(30)), child: const Text('YANGI MAVSUM', style: TextStyle(color: ink, fontSize: 9, fontWeight: FontWeight.w900, letterSpacing: 1.1))),
                const SizedBox(height: 13),
                const Text('Har kuni kerakli.\nHar xaridda qulay.', style: TextStyle(color: Colors.white, fontSize: 24, fontWeight: FontWeight.w800, height: 1.08, letterSpacing: -.5)),
                const SizedBox(height: 8),
                const Text('Tanlangan mahsulotlar — bir joyda.', style: TextStyle(color: Color(0xffd5e6dc), fontSize: 12)),
                const Spacer(),
                TextButton.icon(
                  style: TextButton.styleFrom(foregroundColor: lime, padding: EdgeInsets.zero),
                  onPressed: () { setState(() { categoryFilter = null; sort = 'newest'; }); loadProducts(reset: true); },
                  icon: const Text('Katalogni ko‘rish', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12)),
                  label: const Icon(Icons.arrow_forward_rounded, size: 16),
                ),
              ]),
            ),
            Positioned(right: 21, top: 73, child: Icon(Icons.shopping_bag_rounded, size: 87, color: Colors.white.withValues(alpha: .11))),
          ]),
        ),
      );

  Widget _sectionIntro(String title, String subtitle) => Padding(
        padding: const EdgeInsets.fromLTRB(18, 20, 18, 14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(title, style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800, color: ink, letterSpacing: -.5)),
          const SizedBox(height: 4),
          Text(subtitle, style: const TextStyle(fontSize: 13, color: muted)),
        ]),
      );

  Widget _searchAndCategories() => Padding(
        padding: const EdgeInsets.fromLTRB(16, 3, 16, 3),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          TextField(
            controller: searchController,
            onChanged: onSearchChanged,
            textInputAction: TextInputAction.search,
            decoration: InputDecoration(
              hintText: 'Mahsulot nomi yoki turini qidiring',
              prefixIcon: const Icon(Icons.search_rounded, color: leaf),
              suffixIcon: search.isEmpty ? null : IconButton(tooltip: 'Qidiruvni tozalash', onPressed: () { searchController.clear(); onSearchChanged(''); }, icon: const Icon(Icons.close_rounded)),
              filled: true,
              fillColor: Colors.white,
              border: OutlineInputBorder(borderRadius: BorderRadius.circular(17), borderSide: const BorderSide(color: Color(0xffe6ede8))),
              enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(17), borderSide: const BorderSide(color: Color(0xffe6ede8))),
              focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(17), borderSide: const BorderSide(color: leaf, width: 1.4)),
            ),
          ),
          const SizedBox(height: 14),
          SizedBox(
            height: 39,
            child: ListView(
              scrollDirection: Axis.horizontal,
              children: [
                _categoryChip('Barchasi', null),
                ...categories.map((category) => _categoryChip(category['name'].toString(), (category['id'] as num).toInt())),
              ],
            ),
          ),
        ]),
      );

  Widget _catalogToolbar() => Padding(
        padding: const EdgeInsets.fromLTRB(18, 13, 16, 8),
        child: Row(children: [
          Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('Mahsulotlar', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800, color: ink)),
            Text('$catalogTotal ta tanlangan mahsulot', style: const TextStyle(fontSize: 11, color: muted)),
          ])),
          IconButton.filledTonal(tooltip: 'Filtrlash', onPressed: showFilters, icon: const Icon(Icons.tune_rounded, color: ink)),
          const SizedBox(width: 3),
          DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: sort,
              borderRadius: BorderRadius.circular(14),
              items: const [
                DropdownMenuItem(value: 'newest', child: Text('Yangi')),
                DropdownMenuItem(value: 'price_asc', child: Text('Arzon')),
                DropdownMenuItem(value: 'price_desc', child: Text('Qimmat')),
                DropdownMenuItem(value: 'name_asc', child: Text('A–Z')),
              ],
              onChanged: (value) { if (value == null) return; setState(() => sort = value); loadProducts(reset: true); },
            ),
          ),
        ]),
      );

  Widget _categoryChip(String label, int? id) {
    final selected = categoryFilter == id;
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: ChoiceChip(
        label: Text(label), selected: selected,
        onSelected: (_) { setState(() => categoryFilter = id); loadProducts(reset: true); },
        visualDensity: VisualDensity.compact,
        backgroundColor: Colors.white,
        selectedColor: ink,
        labelStyle: TextStyle(color: selected ? Colors.white : ink, fontSize: 11, fontWeight: FontWeight.w700),
        side: BorderSide(color: selected ? ink : const Color(0xffe4ebe5)),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      ),
    );
  }

  void showFilters() {
    var draftStock = inStockOnly;
    var draftMin = minPrice;
    var draftMax = maxPrice;
    showModalBottomSheet<void>(
      context: context, showDragHandle: true, isScrollControlled: true,
      backgroundColor: Colors.white,
      builder: (sheetContext) => StatefulBuilder(builder: (context, setSheetState) => Padding(
        padding: EdgeInsets.fromLTRB(22, 8, 22, MediaQuery.viewInsetsOf(context).bottom + 25),
        child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('Mahsulotlarni saralash', style: TextStyle(fontSize: 21, fontWeight: FontWeight.w800, color: ink)),
          const SizedBox(height: 4),
          const Text('Narx oralig‘i va mavjudlikni tanlang.', style: TextStyle(color: muted, fontSize: 13)),
          const SizedBox(height: 12),
          SwitchListTile(contentPadding: EdgeInsets.zero, activeThumbColor: leaf, value: draftStock, title: const Text('Faqat omborda borlari'), onChanged: (value) => setSheetState(() => draftStock = value)),
          Text('Narx: ${money(draftMin)} — ${draftMax >= 50000000 ? 'istalgan' : money(draftMax)}', style: const TextStyle(fontWeight: FontWeight.w700)),
          RangeSlider(
            values: RangeValues(draftMin, draftMax), min: 0, max: 50000000, divisions: 100,
            activeColor: leaf,
            onChanged: (value) => setSheetState(() { draftMin = value.start; draftMax = value.end; }),
          ),
          const SizedBox(height: 8),
          Row(children: [
            Expanded(child: OutlinedButton(onPressed: () { setSheetState(() { draftStock = false; draftMin = 0; draftMax = 50000000; }); }, child: const Text('Tozalash'))),
            const SizedBox(width: 10),
            Expanded(child: FilledButton(onPressed: () { setState(() { inStockOnly = draftStock; minPrice = draftMin; maxPrice = draftMax; }); Navigator.pop(sheetContext); loadProducts(reset: true); }, style: FilledButton.styleFrom(backgroundColor: leaf), child: const Text('Natijalarni ko‘rish'))),
          ]),
        ]),
      )),
    );
  }

  void showProduct(Map<String, dynamic> product) {
    showModalBottomSheet<void>(
      context: context, isScrollControlled: true, showDragHandle: true, backgroundColor: Colors.white,
      builder: (sheetContext) => SafeArea(child: Padding(
        padding: const EdgeInsets.fromLTRB(18, 5, 18, 22),
        child: SingleChildScrollView(child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
          ClipRRect(borderRadius: BorderRadius.circular(20), child: AspectRatio(aspectRatio: 1.45, child: _productImage(product['image_url']?.toString()))),
          const SizedBox(height: 16),
          Text((product['category'] ?? 'MEDIA MARKET').toString(), style: const TextStyle(fontSize: 11, color: leaf, fontWeight: FontWeight.w800)),
          const SizedBox(height: 7),
          Text(product['name'].toString(), style: const TextStyle(fontSize: 23, color: ink, fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          Text(product['description']?.toString() ?? '', style: const TextStyle(color: muted, height: 1.5)),
          const SizedBox(height: 10),
          Row(children: [Icon(Icons.inventory_2_outlined, size: 17, color: (product['stock'] as num) > 0 ? leaf : Colors.red), const SizedBox(width: 7), Text((product['stock'] as num) > 0 ? 'Omborda ${product['stock']} dona bor' : 'Hozircha mavjud emas', style: TextStyle(color: (product['stock'] as num) > 0 ? leaf : Colors.red, fontWeight: FontWeight.w700))]),
          const SizedBox(height: 16),
          Row(children: [
            Expanded(child: Text(money(product['price']), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: ink))),
            IconButton(tooltip: 'Sevimlilarga qo‘shish', onPressed: () { Navigator.pop(sheetContext); toggleFavorite(product); }, icon: Icon(favorites.any((item) => item['id'] == product['id']) ? Icons.favorite : Icons.favorite_border, color: leaf)),
            FilledButton.icon(onPressed: (product['stock'] as num) > 0 ? () { Navigator.pop(sheetContext); addToCart(product); } : null, icon: const Icon(Icons.add_shopping_cart), label: const Text('Savatchaga'), style: FilledButton.styleFrom(backgroundColor: leaf)),
          ]),
        ])),
      )),
    );
  }

  Widget cartView() {
    final total = cart.fold<num>(0, (sum, item) => sum + (item['subtotal'] as num));
    return RefreshIndicator(color: leaf, onRefresh: refreshPrivate, child: ListView(padding: const EdgeInsets.fromLTRB(16, 20, 16, 28), children: [
      _sectionIntro('Savatcha', 'Xaridlaringizni ko‘rib chiqing'),
      if (cart.isEmpty)
        _EmptyState(icon: Icons.shopping_bag_outlined, title: 'Savatcha hozircha bo‘sh', body: 'Mahsulotlarni ko‘rib, yoqqanlarini savatchaga qo‘shing.', action: 'Do‘konga o‘tish', onAction: () => setState(() => tab = 0))
      else ...[
        ...cart.map((item) {
          final product = Map<String, dynamic>.from(item['product'] as Map);
          final quantity = (item['quantity'] as num).toInt();
          return Container(
            margin: const EdgeInsets.only(bottom: 11), padding: const EdgeInsets.all(11),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(18), border: Border.all(color: const Color(0xffe8eee9))),
            child: Row(children: [
              ClipRRect(borderRadius: BorderRadius.circular(13), child: SizedBox(width: 86, height: 92, child: _productImage(product['image_url']?.toString()))),
              const SizedBox(width: 12),
              Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(product['name'].toString(), maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w800, color: ink)),
                const SizedBox(height: 6),
                Text(money(product['price']), style: const TextStyle(color: leaf, fontWeight: FontWeight.w800)),
                const SizedBox(height: 7),
                Row(children: [
                  _qtyButton(Icons.remove, () => changeQty((product['id'] as num).toInt(), quantity - 1)),
                  Padding(padding: const EdgeInsets.symmetric(horizontal: 12), child: Text('$quantity', style: const TextStyle(fontWeight: FontWeight.w800))),
                  _qtyButton(Icons.add, () => changeQty((product['id'] as num).toInt(), quantity + 1)),
                  const Spacer(),
                  IconButton(tooltip: 'Olib tashlash', visualDensity: VisualDensity.compact, onPressed: () => removeCart((product['id'] as num).toInt()), icon: const Icon(Icons.delete_outline, color: muted)),
                ]),
              ])),
            ]),
          );
        }),
        const SizedBox(height: 10),
        _summaryRow('Mahsulotlar jami', money(total)),
        const SizedBox(height: 8),
        _summaryRow('Yetkazib berish', 'Buyurtmada hisoblanadi'),
        const Divider(height: 28),
        _summaryRow('Jami', money(total), bold: true),
        const SizedBox(height: 17),
        FilledButton.icon(onPressed: checkout, icon: const Icon(Icons.lock_outline), label: const Text('Buyurtmani rasmiylashtirish'), style: FilledButton.styleFrom(backgroundColor: leaf, minimumSize: const Size.fromHeight(54))),
        const SizedBox(height: 10),
        const Center(child: Text('To‘lov himoyalangan provayder orqali amalga oshiriladi.', style: TextStyle(color: muted, fontSize: 11))),
      ],
    ]));
  }

  Widget _summaryRow(String label, String value, {bool bold = false}) => Row(children: [
        Text(label, style: TextStyle(color: bold ? ink : muted, fontWeight: bold ? FontWeight.w800 : FontWeight.w500, fontSize: bold ? 16 : 13)),
        const Spacer(),
        Text(value, style: TextStyle(color: ink, fontWeight: bold ? FontWeight.w900 : FontWeight.w700, fontSize: bold ? 17 : 13)),
      ]);

  Widget _qtyButton(IconData icon, VoidCallback onTap) => InkWell(
        onTap: onTap, borderRadius: BorderRadius.circular(9),
        child: Container(width: 30, height: 30, decoration: BoxDecoration(color: canvas, borderRadius: BorderRadius.circular(9)), child: Icon(icon, size: 17, color: ink)),
      );

  Future<void> changeQty(int id, int quantity) async {
    try {
      await Api.instance.request('PATCH', '/cart/items/$id', body: {'quantity': quantity});
      await refreshPrivate();
    } catch (e) { snack(uzbekError(e)); }
  }

  Future<void> removeCart(int id) async {
    try {
      await Api.instance.request('DELETE', '/cart/items/$id');
      await refreshPrivate();
      snack('Mahsulot savatchadan olib tashlandi.');
    } catch (e) { snack(uzbekError(e)); }
  }

  Future<void> checkout() async {
    final recipient = TextEditingController(text: me?['full_name']?.toString() ?? '');
    final phone = TextEditingController(text: me?['phone']?.toString() ?? '');
    final city = TextEditingController(text: 'Toshkent');
    final street = TextEditingController();
    final formKey = GlobalKey<FormState>();
    final confirmed = await showModalBottomSheet<bool>(
      context: context, isScrollControlled: true, showDragHandle: true, backgroundColor: Colors.white,
      builder: (sheetContext) => Padding(
        padding: EdgeInsets.fromLTRB(20, 10, 20, MediaQuery.viewInsetsOf(sheetContext).bottom + 22),
        child: SingleChildScrollView(child: Form(key: formKey, child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisSize: MainAxisSize.min, children: [
          const Text('Yetkazib berish ma’lumotlari', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w900, color: ink)),
          const SizedBox(height: 5), const Text('Buyurtmangizni yetkazish uchun manzilni kiriting.', style: TextStyle(color: muted, fontSize: 13)),
          const SizedBox(height: 17),
          TextFormField(controller: recipient, textCapitalization: TextCapitalization.words, decoration: const InputDecoration(labelText: 'Qabul qiluvchi ism-familiyasi'), validator: (value) => value == null || value.trim().isEmpty ? 'Ism-familiyani kiriting.' : null),
          const SizedBox(height: 10),
          TextFormField(controller: phone, keyboardType: TextInputType.phone, decoration: const InputDecoration(labelText: 'Telefon raqami', hintText: '+998901234567'), validator: (value) => value == null || !RegExp(r'^\+[1-9]\d{7,14}$').hasMatch(value.trim()) ? 'Telefon raqamini xalqaro formatda kiriting.' : null),
          const SizedBox(height: 10),
          TextFormField(controller: city, decoration: const InputDecoration(labelText: 'Shahar yoki tuman'), validator: (value) => value == null || value.trim().isEmpty ? 'Shahar yoki tumanni kiriting.' : null),
          const SizedBox(height: 10),
          TextFormField(controller: street, decoration: const InputDecoration(labelText: 'Ko‘cha, uy va xonadon'), validator: (value) => value == null || value.trim().isEmpty ? 'Manzilni kiriting.' : null),
          const SizedBox(height: 15),
          FilledButton(onPressed: () { if (formKey.currentState!.validate()) Navigator.pop(sheetContext, true); }, style: FilledButton.styleFrom(backgroundColor: leaf, minimumSize: const Size.fromHeight(52)), child: const Text('Buyurtmani tasdiqlash')),
        ]))),
      ),
    );
    final recipientValue = recipient.text.trim();
    final phoneValue = phone.text.trim();
    final cityValue = city.text.trim();
    final streetValue = street.text.trim();
    recipient.dispose(); phone.dispose(); city.dispose(); street.dispose();
    if (confirmed != true) return;
    try {
      final address = await Api.instance.post('/addresses', {'recipient': recipientValue, 'phone': phoneValue, 'city': cityValue, 'street': streetValue});
      final created = await Api.instance.post('/orders', {'address_id': address['address']['id']});
      final order = Map<String, dynamic>.from(created['order'] as Map);
      await refreshPrivate();
      if (!mounted) return;
      snack('Buyurtma muvaffaqiyatli yaratildi.');
      await paymentOptions(order);
    } catch (e) { snack(uzbekError(e)); }
  }

  Future<void> paymentOptions(Map<String, dynamic> order) async {
    final provider = await showModalBottomSheet<String>(
      context: context, showDragHandle: true, backgroundColor: Colors.white,
      builder: (sheetContext) => SafeArea(child: Padding(padding: const EdgeInsets.fromLTRB(20, 8, 20, 22), child: Column(mainAxisSize: MainAxisSize.min, children: [
        const Text('To‘lov usulini tanlang', style: TextStyle(fontSize: 21, color: ink, fontWeight: FontWeight.w900)),
        const SizedBox(height: 6), Text('Buyurtma №${order['id']} · ${money(order['total'])}', style: const TextStyle(color: muted)),
        const SizedBox(height: 14),
        ListTile(leading: const Icon(Icons.account_balance_wallet_outlined, color: leaf), title: const Text('Payme'), subtitle: const Text('Payme orqali xavfsiz to‘lov'), trailing: const Icon(Icons.chevron_right), onTap: () => Navigator.pop(sheetContext, 'payme')),
        ListTile(leading: const Icon(Icons.credit_card_outlined, color: leaf), title: const Text('Click'), subtitle: const Text('Click orqali xavfsiz to‘lov'), trailing: const Icon(Icons.chevron_right), onTap: () => Navigator.pop(sheetContext, 'click')),
        TextButton(onPressed: () => Navigator.pop(sheetContext, 'later'), child: const Text('Keyinroq to‘lash')),
      ]))),
    );
    if (provider == null) return;
    if (provider == 'later') { setState(() => tab = 3); return; }
    try {
      final result = await Api.instance.post('/payments/initialize', {'provider': provider, 'order_id': order['id']});
      if (!mounted) return;
      final uri = Uri.tryParse(result['payment_url']?.toString() ?? '');
      if (uri == null || uri.scheme != 'https' || !await launchUrl(uri, mode: LaunchMode.externalApplication)) {
        snack('To‘lov sahifasini ochib bo‘lmadi. Qayta urinib ko‘ring.');
        return;
      }
      snack('${provider == 'payme' ? 'Payme' : 'Click'} to‘lov sahifasi ochildi.');
    } catch (e) { snack(uzbekError(e)); }
  }

  Widget ordersView() => RefreshIndicator(
        color: leaf, onRefresh: refreshPrivate,
        child: ListView(padding: const EdgeInsets.fromLTRB(16, 20, 16, 28), children: [
          _sectionIntro('Buyurtmalarim', 'Xaridlar va yetkazib berish holati'),
          if (orders.isEmpty)
            _EmptyState(icon: Icons.receipt_long_outlined, title: 'Buyurtmalar hali yo‘q', body: 'Birinchi xaridingiz shu sahifada ko‘rinadi.', action: 'Xaridni boshlash', onAction: () => setState(() => tab = 0))
          else ...orders.map((order) => Container(
            margin: const EdgeInsets.only(bottom: 12), padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(18), border: Border.all(color: const Color(0xffe7eee8))),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [Expanded(child: Text('BUYURTMA №${order['id']}', style: const TextStyle(fontSize: 11, color: leaf, fontWeight: FontWeight.w900, letterSpacing: .5))), _statusPill(order['status']?.toString() ?? 'Yangi')]),
              const Divider(height: 24),
              ...(order['items'] as List).map((item) => Padding(padding: const EdgeInsets.only(bottom: 7), child: Text('${item['name']}  × ${item['quantity']}', style: const TextStyle(fontSize: 13, color: ink)))),
              const SizedBox(height: 7),
              Row(children: [Text(money(order['total']), style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 16, color: ink)), const Spacer(), Text('To‘lov: ${_paymentStatus(order['payment_status']?.toString())}', style: const TextStyle(fontSize: 11, color: muted, fontWeight: FontWeight.w700))]),
              if (order['payment_status'] != 'paid' && order['status'] != 'Bekor qilindi')
                Align(alignment: Alignment.centerRight, child: TextButton.icon(onPressed: () => paymentOptions(order), icon: const Icon(Icons.lock_outline, size: 16), label: const Text('To‘lash'))),
            ]),
          )),
        ]),
      );

  Widget _statusPill(String value) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(color: const Color(0xffedf5ef), borderRadius: BorderRadius.circular(20)),
        child: Text(value, style: const TextStyle(color: leaf, fontSize: 10, fontWeight: FontWeight.w800)),
      );

  String _paymentStatus(String? value) => switch (value) {
        'paid' => 'To‘langan',
        'failed' => 'Muvaffaqiyatsiz',
        'cancelled' => 'Bekor qilingan',
        'refunded' => 'Qaytarilgan',
        _ => 'Kutilmoqda',
      };

  Widget profileView() => ListView(padding: const EdgeInsets.fromLTRB(16, 20, 16, 30), children: [
        _sectionIntro('Profilim', 'Shaxsiy ma’lumotlar va sozlamalar'),
        Container(
          padding: const EdgeInsets.all(19),
          decoration: BoxDecoration(gradient: const LinearGradient(colors: [ink, leaf]), borderRadius: BorderRadius.circular(22)),
          child: Row(children: [
            const CircleAvatar(radius: 25, backgroundColor: lime, child: Icon(Icons.person_outline, color: ink, size: 27)),
            const SizedBox(width: 13),
            Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text(me?['full_name']?.toString() ?? 'MEDIA MARKET mijozi', style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800, fontSize: 16)),
              const SizedBox(height: 4), Text(me?['phone']?.toString() ?? '', style: const TextStyle(color: Color(0xffd9e4dc), fontSize: 12)),
            ])),
            IconButton(tooltip: 'Profilni tahrirlash', onPressed: editProfile, icon: const Icon(Icons.edit_outlined, color: Colors.white)),
          ]),
        ),
        const SizedBox(height: 14),
        _profileRow(Icons.favorite_border, 'Sevimlilarim', '${favorites.length} ta mahsulot', () => setState(() => tab = 1)),
        _profileRow(Icons.shopping_bag_outlined, 'Savatcham', '${cart.length} ta mahsulot', () => setState(() => tab = 2)),
        _profileRow(Icons.receipt_long_outlined, 'Buyurtmalarim', '${orders.length} ta buyurtma', () => setState(() => tab = 3)),
        const SizedBox(height: 17),
        OutlinedButton.icon(onPressed: logout, icon: const Icon(Icons.logout), label: const Text('Hisobdan chiqish'), style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(50), foregroundColor: ink, side: const BorderSide(color: Color(0xffd9e4dc)))),
        const SizedBox(height: 28),
        const Center(child: Wordmark(compact: true)),
        const SizedBox(height: 7),
        const Center(child: Text('Yaxshi tanlov — har kuni.', style: TextStyle(color: muted, fontSize: 11))),
      ]);

  Widget _profileRow(IconData icon, String title, String trailing, VoidCallback onTap) => Card(
        margin: const EdgeInsets.only(bottom: 8), elevation: 0, color: Colors.white,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(15), side: const BorderSide(color: Color(0xffe8eee9))),
        child: ListTile(leading: Icon(icon, color: leaf), title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700, color: ink)), trailing: Row(mainAxisSize: MainAxisSize.min, children: [Text(trailing, style: const TextStyle(color: muted, fontSize: 11)), const SizedBox(width: 6), const Icon(Icons.chevron_right, size: 18, color: muted)]), onTap: onTap),
      );

  Future<void> editProfile() async {
    final name = TextEditingController(text: me?['full_name']?.toString() ?? '');
    final changed = await showDialog<String>(context: context, builder: (dialogContext) => AlertDialog(
      title: const Text('Profilni tahrirlash'),
      content: TextField(controller: name, textCapitalization: TextCapitalization.words, decoration: const InputDecoration(labelText: 'Ism va familiya')),
      actions: [TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Bekor qilish')), FilledButton(onPressed: () => Navigator.pop(dialogContext, name.text), child: const Text('Saqlash'))],
    ));
    name.dispose();
    if (changed == null || changed.trim().isEmpty) return;
    try {
      final result = await Api.instance.request('PATCH', '/auth/me', body: {'full_name': changed.trim()});
      me = Map<String, dynamic>.from(result['user'] as Map);
      if (mounted) setState(() {});
      snack('Profil ma’lumotlari saqlandi.');
    } catch (e) { snack(uzbekError(e)); }
  }

  Future<void> logout() async {
    try { await Api.instance.post('/auth/logout', {}); } catch (_) {}
    await Api.instance.clearToken();
    if (mounted) Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const WelcomeScreen()), (_) => false);
  }
}

class _EmptyState extends StatelessWidget {
  const _EmptyState({required this.icon, required this.title, required this.body, this.action, this.onAction});
  final IconData icon;
  final String title;
  final String body;
  final String? action;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) => Center(
        child: Padding(padding: const EdgeInsets.symmetric(horizontal: 25, vertical: 48), child: Column(mainAxisSize: MainAxisSize.min, children: [
          Container(width: 68, height: 68, decoration: const BoxDecoration(color: Color(0xffe9f1ea), shape: BoxShape.circle), child: Icon(icon, color: leaf, size: 30)),
          const SizedBox(height: 16),
          Text(title, textAlign: TextAlign.center, style: const TextStyle(color: ink, fontSize: 17, fontWeight: FontWeight.w800)),
          const SizedBox(height: 7),
          Text(body, textAlign: TextAlign.center, style: const TextStyle(color: muted, height: 1.45, fontSize: 13)),
          if (action != null && onAction != null) ...[const SizedBox(height: 16), FilledButton(onPressed: onAction, style: FilledButton.styleFrom(backgroundColor: leaf), child: Text(action!))],
        ])),
      );
}

class ProductCard extends StatelessWidget {
  const ProductCard({
    super.key,
    required this.product,
    required this.favorite,
    required this.onOpen,
    required this.onFavorite,
    required this.onAdd,
  });

  final Map<String, dynamic> product;
  final bool favorite;
  final VoidCallback onOpen;
  final VoidCallback onFavorite;
  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) {
    final inStock = (product['stock'] as num? ?? 0) > 0;
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(19),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onOpen,
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Expanded(
            flex: 6,
            child: Stack(fit: StackFit.expand, children: [
              _productImage(product['image_url']?.toString()),
              Positioned(
                top: 9, right: 9,
                child: Material(
                  color: Colors.white.withValues(alpha: .95),
                  shape: const CircleBorder(),
                  child: InkWell(
                    onTap: onFavorite,
                    customBorder: const CircleBorder(),
                    child: Padding(padding: const EdgeInsets.all(8), child: Icon(favorite ? Icons.favorite : Icons.favorite_border, size: 18, color: favorite ? const Color(0xffd54a58) : ink)),
                  ),
                ),
              ),
              Positioned(
                left: 9, top: 9,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
                  decoration: BoxDecoration(color: lime, borderRadius: BorderRadius.circular(20)),
                  child: Text(inStock ? 'MAVJUD' : 'TUGAGAN', style: const TextStyle(color: ink, fontSize: 8, fontWeight: FontWeight.w900, letterSpacing: .35)),
                ),
              ),
            ]),
          ),
          Expanded(
            flex: 4,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(11, 9, 11, 10),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text((product['category'] ?? 'MEDIA MARKET').toString().toUpperCase(), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 8, color: leaf, letterSpacing: .8, fontWeight: FontWeight.w900)),
                const SizedBox(height: 4),
                Expanded(child: Text(product['name']?.toString() ?? '', maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(color: ink, fontWeight: FontWeight.w800, fontSize: 12, height: 1.2))),
                const SizedBox(height: 5),
                Row(children: [
                  Expanded(child: Text(money(product['price']), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(color: ink, fontSize: 11, fontWeight: FontWeight.w900))),
                  const SizedBox(width: 5),
                  Material(
                    color: inStock ? leaf : const Color(0xffe8ece8),
                    borderRadius: BorderRadius.circular(10),
                    child: InkWell(onTap: inStock ? onAdd : null, borderRadius: BorderRadius.circular(10), child: Padding(padding: const EdgeInsets.all(7), child: Icon(Icons.add_shopping_cart_rounded, size: 15, color: inStock ? Colors.white : muted))),
                  ),
                ]),
              ]),
            ),
          ),
        ]),
      ),
    );
  }
}

Widget _productImage(String? url) {
  if (url == null || url.isEmpty) {
    return Container(color: const Color(0xffedf2ee), child: const Center(child: Icon(Icons.devices_other_rounded, size: 38, color: Color(0xff9eb1a5))));
  }
  final imageUrl = (url.startsWith('https://') || url.startsWith('http://'))
      ? url
      : '${Api.baseUrl}${url.startsWith('/') ? '' : '/'}$url';
  return CachedNetworkImage(
    imageUrl: imageUrl,
    fit: BoxFit.cover,
    fadeInDuration: const Duration(milliseconds: 220),
    placeholder: (_, __) => Container(color: const Color(0xffedf2ee), child: const Center(child: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 1.7, color: leaf)))),
    errorWidget: (_, __, ___) => Container(color: const Color(0xffedf2ee), child: const Center(child: Icon(Icons.image_not_supported_outlined, size: 35, color: Color(0xff9eb1a5)))),
  );
}

class ErrorState extends StatelessWidget {
  const ErrorState({super.key, required this.message, required this.retry});
  final String message;
  final Future<void> Function() retry;

  @override
  Widget build(BuildContext context) => Center(child: Padding(
    padding: const EdgeInsets.all(26),
    child: Column(mainAxisSize: MainAxisSize.min, children: [
      const Icon(Icons.cloud_off_outlined, size: 42, color: muted),
      const SizedBox(height: 13),
      Text(message, textAlign: TextAlign.center, style: const TextStyle(color: muted, height: 1.4)),
      const SizedBox(height: 15),
      OutlinedButton.icon(onPressed: retry, icon: const Icon(Icons.refresh_rounded), label: const Text('Qayta urinish')),
    ]),
  ));
}
