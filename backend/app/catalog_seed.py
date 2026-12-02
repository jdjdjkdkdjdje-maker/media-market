"""Repeat-safe, deterministic starter catalog for the public MEDIA MARKET store."""
from urllib.parse import quote

from .models import Category, Product, db

# Product photos are category-specific Unsplash images. Each seeded item receives a
# valid, cropped image URL; the app still has a graceful placeholder on network errors.
_VARIANTS = {
    'phones': ['64 GB · 4 GB RAM', '128 GB · 4 GB RAM', '128 GB · 6 GB RAM', '128 GB · 8 GB RAM', '256 GB · 8 GB RAM', '256 GB · 12 GB RAM', '512 GB · 12 GB RAM', '5G · 128 GB', '5G · 256 GB', 'Global versiya · 256 GB'],
    'cases': ['iPhone 15', 'iPhone 15 Pro', 'iPhone 14', 'Galaxy S24', 'Galaxy A55', 'Redmi Note 13', 'POCO X6', 'Galaxy S23 FE', 'Pixel 8', 'universal 6,7 dyuym'],
    'audio': ['qora', 'oq', 'kulrang', 'ko‘k', 'bej', 'Bluetooth 5.3', 'USB-C', 'shovqinni faol pasaytirish', 'sport uchun', 'simsiz quvvatlash qutisi bilan'],
    'chargers': ['qora · USB-C', 'oq · USB-C', 'qora · USB-A + USB-C', 'oq · USB-A + USB-C', '1 m kabel bilan', '2 m kabel bilan', '65 W tez quvvatlash', '100 W tez quvvatlash', 'GaN texnologiyasi', 'sayohat adapteri bilan'],
    'watches': ['40 mm · qora', '40 mm · kumush', '44 mm · qora', '44 mm · pushti', '46 mm · qora', '46 mm · kumush', 'silikon tasma', 'charm tasma', 'GPS versiya', 'GPS + LTE versiya'],
    'computers': ['Core i3 · 8 GB RAM', 'Core i5 · 16 GB RAM', 'Core i7 · 16 GB RAM', 'Ryzen 5 · 16 GB RAM', 'Ryzen 7 · 32 GB RAM', '512 GB SSD', '1 TB SSD', 'RTX 4060 · 16 GB RAM', 'RTX 4070 · 32 GB RAM', 'Wi-Fi 6 · 1 TB SSD'],
    'computer_accessories': ['qora', 'oq', 'simsiz', 'Bluetooth', 'USB-C', 'RGB yoritish', 'ixcham o‘lcham', 'ergonomik dizayn', 'pro versiya', 'simsiz quvvatlash bilan'],
    'tv': ['43 dyuym · 4K UHD', '50 dyuym · 4K UHD', '55 dyuym · 4K UHD', '65 dyuym · 4K UHD', '55 dyuym · QLED', '65 dyuym · QLED', '55 dyuym · OLED', 'Dolby Atmos', 'Google TV', 'Smart TV · Wi-Fi'],
    'appliances': ['ixcham · oq', 'klassik · qora', '1,5 litr', '2 litr', '5 litr', 'energiya tejamkor', 'inverter motor', 'aqlli boshqaruv', 'oilaviy hajm', 'premium to‘plam'],
    'kitchen': ['1,5 litr · oq', '1,7 litr · zanglamas po‘lat', '1,8 litr · qora', '600 W · 2 tezlik', '1000 W · 5 tezlik', '1,2 litr · shisha idish', '2 bo‘lakli', '4 bo‘lakli', 'ixcham · sayohat uchun', 'to‘liq aksessuarlar bilan'],
    'furniture': ['oq · ixcham', 'tabiiy eman', 'yong‘oq rang', 'kulrang mato', 'bej mato', 'qora metall', '2 kishilik', '3 kishilik', 'yig‘ma dizayn', 'saqlash joyi bilan'],
    'clothing': ['qora · S', 'qora · M', 'qora · L', 'oq · M', 'oq · L', 'bej · M', 'ko‘k · L', 'yashil · XL', 'kulrang · XL', 'universal o‘lcham'],
    'shoes': ['qora · 39', 'qora · 41', 'qora · 43', 'oq · 39', 'oq · 41', 'oq · 43', 'kulrang · 40', 'ko‘k · 42', 'bej · 38', 'universal fit'],
    'sports': ['S o‘lcham', 'M o‘lcham', 'L o‘lcham', 'XL o‘lcham', 'qora', 'ko‘k', 'yengil model', 'mustahkam model', 'sayohat uchun', 'professional turkum'],
    'kids': ['2–3 yosh', '3–5 yosh', '5–7 yosh', '7–9 yosh', 'rangli to‘plam', 'ta’limiy turkum', 'sayohat uchun', 'yumshoq material', 'xavfsiz dizayn', 'sovg‘a qutisida'],
    'beauty': ['30 ml', '50 ml', '75 ml', '100 ml', 'sayohat to‘plami', 'kundalik parvarish', 'sezgir teri uchun', 'namlantiruvchi', 'SPF himoya', 'sovg‘a to‘plami'],
    'auto': ['universal · qora', '12 V', 'USB-C', 'tez quvvatlash', 'simsiz', 'ixcham dizayn', 'premium material', 'sedan uchun', 'krossover uchun', 'o‘rnatish to‘plami bilan'],
    'books': ['qattiq muqova', 'yumshoq muqova', 'A4 · 80 varaq', 'A5 · 96 varaq', 'chiziqli', 'katakli', 'qalamlar to‘plami', 'kundalik reja daftari', 'rangli qalamlar', 'sovg‘a nashri'],
    'decor': ['oq · minimal', 'qora · minimal', 'tabiiy yog‘och', 'bej rang', 'yashil rang', 'ixcham o‘lcham', 'o‘rta o‘lcham', 'katta o‘lcham', 'juft to‘plam', 'sovg‘a qutisida'],
    'electronics': ['Bluetooth 5.3', 'USB-C', 'Wi-Fi boshqaruv', 'qora', 'oq', 'ixcham', 'tezkor', 'energiya tejamkor', 'uy uchun', 'sovg‘a to‘plami'],
}

_PHOTOS = {
    'phones': ['photo-1511707171634-5f897ff02aa9', 'photo-1592750475338-74b7b21085ab', 'photo-1598327105666-5b89351aff97'],
    'cases': ['photo-1603313011108-4f2b2e3f2f5f', 'photo-1605236453806-6ff36851218e', 'photo-1511707171634-5f897ff02aa9'],
    'audio': ['photo-1505740420928-5e560c06d30e', 'photo-1590658268037-6bf12165a8df', 'photo-1484704849700-f032a568e944'],
    'chargers': ['photo-1583863788434-e58a36330cf0', 'photo-1609592806596-b43badaacbe9', 'photo-1583394838336-acd977736f90'],
    'watches': ['photo-1523275335684-37898b6baf30', 'photo-1546868871-7041f2a55e12', 'photo-1434493789847-2f02dc6ca35d'],
    'computers': ['photo-1496181133206-80ce9b88a853', 'photo-1517336714731-489689fd1ca8', 'photo-1498050108023-c5249f4df085'],
    'computer_accessories': ['photo-1587829741301-dc798b83add3', 'photo-1527864550417-7fd91fc51a46', 'photo-1527814050087-3793815479db'],
    'tv': ['photo-1593359677879-a4bb92f829d1', 'photo-1593784991095-a205069470b6', 'photo-1574375927938-d5a98e8ffe85'],
    'appliances': ['photo-1586201375761-83865001e31c', 'photo-1570222094114-d054a817e56b', 'photo-1556911220-bff31c812dba'],
    'kitchen': ['photo-1556911220-bff31c812dba', 'photo-1570222094114-d054a817e56b', 'photo-1604908176997-125f25cc6f3d'],
    'furniture': ['photo-1555041469-a586c61ea9bc', 'photo-1494438639946-1ebd1d20bf85', 'photo-1505693416388-ac5ce068fe85'],
    'clothing': ['photo-1521572163474-6864f9cf17ab', 'photo-1529139574466-a303027c1d8b', 'photo-1483985988355-763728e1935b'],
    'shoes': ['photo-1542291026-7eec264c27ff', 'photo-1549298916-b41d501d3772', 'photo-1460353581641-37baddab0fa2'],
    'sports': ['photo-1461896836934-ffe607ba8211', 'photo-1517836357463-d25dfeac3438', 'photo-1530549387789-4c1017266635'],
    'kids': ['photo-1596462502278-27bfdc403348', 'photo-1503919005314-30d93d07d823', 'photo-1566004100631-35d015d6a491'],
    'beauty': ['photo-1608248543803-ba4f8c70ae0b', 'photo-1596462502278-27bfdc403348', 'photo-1601049541289-9b1b7bbbfe19'],
    'auto': ['photo-1492144534655-ae79c964c9d7', 'photo-1503376780353-7e669b6e7e1f', 'photo-1486262715619-67b85e0b08d3'],
    'books': ['photo-1455390582262-044cdead277a', 'photo-1519682337058-a94d519337bc', 'photo-1453738773917-9c3eff1db985'],
    'decor': ['photo-1494438639946-1ebd1d20bf85', 'photo-1616486338812-3dadae4b4ace', 'photo-1600210492486-724fe5c67fb0'],
    'electronics': ['photo-1498049794561-7780e7231661', 'photo-1519389950473-47ba0277781c', 'photo-1518770660439-4636190af475'],
}

# Each category has ten real-world product families and ten model/size variations.
# The cross-product creates exactly 100 unique, plausible catalog entries per category.
_CATEGORIES = [
    ('Telefonlar', 'telefonlar', 'phones', 1_200_000, 35_000, [
        'Samsung Galaxy A15', 'Samsung Galaxy S24', 'Apple iPhone 15', 'Xiaomi Redmi Note 13', 'Xiaomi POCO X6',
        'HONOR X9b', 'Huawei nova 12', 'OPPO Reno 11', 'vivo V29', 'TECNO Camon 30']),
    ('Telefon aksessuarlari', 'telefon-aksessuarlari', 'cases', 35_000, 4_000, [
        'Spigen Ultra Hybrid g‘ilofi', 'Baseus MagSafe g‘ilofi', 'Nillkin himoya g‘ilofi', 'Ugreen USB-C kabeli', 'Anker simsiz quvvatlagichi',
        'Hoco avtomobil ushlagichi', 'ESR kamera himoyasi', 'Xiaomi quvvatlash stendi', 'Samsung ekran himoyasi', 'Apple MagSafe hamyoni']),
    ('Quloqchinlar', 'quloqchinlar', 'audio', 180_000, 18_000, [
        'Sony WH-1000XM5', 'JBL Tune 770NC', 'Apple AirPods Pro', 'Samsung Galaxy Buds2 Pro', 'Anker Soundcore Q45',
        'Bose QuietComfort Ultra', 'Marshall Major IV', 'Xiaomi Redmi Buds 5', 'Huawei FreeBuds Pro 3', 'Beats Studio Pro']),
    ('Zaryadlovchilar', 'zaryadlovchilar', 'chargers', 45_000, 5_000, [
        'Baseus GaN tezkor adapteri', 'Anker Nano USB-C adapteri', 'Xiaomi HyperCharge adapteri', 'Samsung 25W USB-C adapteri', 'Apple 20W quvvatlagichi',
        'Ugreen Nexode quvvatlagichi', 'Belkin BoostCharge adapteri', 'Hoco C-seriya adapteri', 'Remax USB-C kabeli', 'Aukey Omnia quvvatlagichi']),
    ('Smart soatlar', 'smart-soatlar', 'watches', 320_000, 25_000, [
        'Apple Watch Series 9', 'Samsung Galaxy Watch6', 'Huawei Watch GT 4', 'Garmin Forerunner 255', 'Amazfit GTR Mini',
        'Xiaomi Watch S3', 'HONOR Watch 4', 'Fitbit Versa 4', 'Amazfit Bip 5', 'Huawei Band 8']),
    ('Kompyuterlar', 'kompyuterlar', 'computers', 3_500_000, 180_000, [
        'Lenovo ThinkCentre ish stansiyasi', 'HP Pavilion Desktop', 'ASUS ROG gaming kompyuteri', 'Acer Aspire Tower', 'Dell OptiPlex kompyuteri',
        'MSI MAG gaming tizimi', 'Apple Mac mini', 'Lenovo Legion Tower', 'HP ProDesk biznes kompyuteri', 'Acer Nitro gaming kompyuteri']),
    ('Noutbuklar', 'noutbuklar', 'computers', 4_200_000, 240_000, [
        'Apple MacBook Air M3', 'Lenovo ThinkPad E14', 'ASUS Vivobook 15', 'HP Pavilion 14', 'Acer Swift Go 14',
        'Dell Inspiron 15', 'MSI Modern 14', 'Lenovo IdeaPad Slim 5', 'ASUS TUF Gaming A15', 'HP Victus 16']),
    ('Kompyuter aksessuarlari', 'kompyuter-aksessuarlari', 'computer_accessories', 65_000, 9_000, [
        'Logitech MX Master 3S sichqonchasi', 'Logitech K380 klaviaturasi', 'Keychron K2 klaviaturasi', 'Razer DeathAdder sichqonchasi', 'HyperX Cloud III garniturasi',
        'Anker USB-C dok-stansiyasi', 'Ugreen HDMI adapteri', 'A4Tech Bloody o‘yin sichqonchasi', 'SteelSeries Apex klaviaturasi', 'Logitech Brio veb-kamerasi']),
    ('Televizor va audio', 'televizor-va-audio', 'tv', 1_500_000, 110_000, [
        'Samsung QLED televizori', 'LG OLED televizori', 'Sony BRAVIA televizori', 'TCL Mini LED televizori', 'Hisense ULED televizori',
        'Xiaomi TV Box', 'JBL Bar soundbar', 'Samsung Crystal UHD televizori', 'LG XBOOM audio tizimi', 'Sony HT soundbar']),
    ('Uy-ro‘zg‘or texnikasi', 'uy-rozgor-texnikasi', 'appliances', 280_000, 30_000, [
        'Dyson V12 changyutgichi', 'Xiaomi Robot Vacuum', 'Samsung kir yuvish mashinasi', 'LG inverter konditsioneri', 'Philips bug‘ dazmoli',
        'Bosch idish yuvish mashinasi', 'Tefal bug‘ stansiyasi', 'Artel muzlatgichi', 'Electrolux havo tozalagichi', 'Xiaomi havo namlagichi']),
    ('Oshxona jihozlari', 'oshxona-jihozlari', 'kitchen', 95_000, 12_000, [
        'Philips blenderi', 'Bosch mikseri', 'Tefal elektr choynagi', 'Moulinex maydalagichi', 'Kenwood oshxona kombayni',
        'DeLonghi qahva mashinasi', 'Redmond multivarkasi', 'Braun qo‘l blenderi', 'Xiaomi aqlli tarozisi', 'Kitfort havo fritözi']),
    ('Mebel', 'mebel', 'furniture', 450_000, 42_000, [
        'Skandinaviya uslubidagi divan', 'Ish stoli', 'Ergonomik ofis kreslosi', 'Kitob javoni', 'Yotoqxona tumbochkasi',
        'Ovqatlanish stoli', 'Yumshoq kreslo', 'TV uchun tumba', 'Yig‘ma kiyim shkafi', 'Kofe stoli']),
    ('Kiyim-kechak', 'kiyim-kechak', 'clothing', 90_000, 8_000, [
        'Nike Sportswear futbolkasi', 'Adidas Essentials hudisi', 'Puma sport shimlari', 'Levi’s jinsi shimlari', 'Zara klassik ko‘ylagi',
        'LC Waikiki kundalik sviteri', 'Under Armour sport maykasi', 'Columbia yomg‘ir kurtkasi', 'Uniqlo basic futbolkasi', 'New Balance sport kiyimi']),
    ('Poyabzal', 'poyabzal', 'shoes', 220_000, 17_000, [
        'Nike Air Max krossovkasi', 'Adidas Ultraboost krossovkasi', 'Puma Suede krossovkasi', 'New Balance 574 krossovkasi', 'Converse Chuck Taylor kedi',
        'Skechers Go Walk oyoq kiyimi', 'Reebok Classic krossovkasi', 'Vans Old Skool kedi', 'Timberland kundalik botinkasi', 'ASICS Gel sport oyoq kiyimi']),
    ('Sport va sayohat', 'sport-va-sayohat', 'sports', 75_000, 11_000, [
        'Decathlon yoga mati', 'Nike trenajyor sumkasi', 'Adidas futbol to‘pi', 'Speedo suzish ko‘zoynagi', 'The North Face ryukzagi',
        'Columbia sayohat termosu', 'Garmin yugurish aksessuari', 'Wilson tennis raketkasi', 'Everlast boks qo‘lqopi', 'Quechua trekking tayoqchasi']),
    ('Bolalar mahsulotlari', 'bolalar-mahsulotlari', 'kids', 55_000, 7_000, [
        'LEGO City qurilish to‘plami', 'Fisher-Price ta’limiy o‘yinchog‘i', 'Barbie qo‘g‘irchog‘i', 'Hot Wheels avtomobil to‘plami', 'Chicco bolalar idishi',
        'Lego Friends ijodiy to‘plami', 'Play-Doh plastilin to‘plami', 'Kinderkraft bolalar ryukzagi', 'Ravensburger pazli', 'BabyBjörn ovqatlantirish aksessuari']),
    ('Go‘zallik va parvarish', 'gozallik-va-parvarish', 'beauty', 65_000, 9_000, [
        'CeraVe namlantiruvchi kremi', 'La Roche-Posay SPF kremi', 'The Ordinary serum', 'Nivea yuz parvarishi', 'L’Oréal Paris shampuni',
        'Garnier micellar suvi', 'Maybelline maskarasi', 'Neutrogena qo‘l kremi', 'COSRX yuz tozalagichi', 'Beauty of Joseon SPF kremi']),
    ('Avtomobil aksessuarlari', 'avtomobil-aksessuarlari', 'auto', 85_000, 10_000, [
        'Baseus avtomobil zaryadlagichi', 'Xiaomi videoregistratori', '70mai orqa kamera', 'Ugreen telefon ushlagichi', 'Bosch avtomobil kompressori',
        'Hoco Bluetooth FM uzatgichi', 'Michelin yo‘l to‘plami', 'Baseus havo nasosi', 'Philips LED fara lampasi', 'Carlinkit simsiz adapteri']),
    ('Kitob va kanselyariya', 'kitob-va-kanselyariya', 'books', 25_000, 3_000, [
        'O‘zbek adabiyoti kitobi', 'Biznes va boshqaruv kitobi', 'Bolalar uchun ertaklar', 'Ilmiy-ommabop kitob', 'Til o‘rganish qo‘llanmasi',
        'Moleskine reja daftari', 'Leuchtturm kundalik daftari', 'Pilot siyohli ruchkasi', 'Faber-Castell rangli qalamlar', 'Stabilo markerlar to‘plami']),
    ('Uy bezaklari', 'uy-bezaklari', 'decor', 35_000, 4_500, [
        'IKEA minimal vaza', 'Zara Home dekor yostig‘i', 'H&M Home shamdon', 'IKEA devor javoni', 'Philips dekor chirog‘i',
        'Umbra foto ramkasi', 'IKEA saqlash savati', 'Zara Home stol chirog‘i', 'Sinsay Home ko‘rpa jildi', 'IKEA gul tuvagi']),
]


def _image_url(photo_id):
    return f'https://images.unsplash.com/{quote(photo_id)}?auto=format&fit=crop&w=900&q=82'


def seed_catalog():
    """Insert a deterministic 2,000-item assortment without deleting or rewriting rows."""
    categories = {}
    new_categories = []
    for name, slug, _group, _base, _step, _families in _CATEGORIES:
        category = Category.query.filter_by(name=name).first()
        if category is None:
            occupied = Category.query.filter_by(slug=slug).first()
            safe_slug = slug if occupied is None else f'{slug}-market'
            category = Category(name=name, slug=safe_slug)
            db.session.add(category)
            new_categories.append(category)
        categories[name] = category
    if new_categories:
        db.session.flush()

    existing_names = {row[0] for row in db.session.query(Product.name).all()}
    additions = []
    target_count = len(_CATEGORIES) * 100
    for category_index, (category_name, _slug, group, base, step, families) in enumerate(_CATEGORIES):
        variants = _VARIANTS[group]
        photos = _PHOTOS[group]
        for family_index, family in enumerate(families):
            for variant_index, variant in enumerate(variants):
                name = f'{family} · {variant}'
                if name in existing_names:
                    continue
                existing_names.add(name)
                stock = ((category_index * 29 + family_index * 11 + variant_index * 7) % 45) + 1
                price = base + ((category_index * 17 + family_index * 7 + variant_index * 3) % 31) * step
                image = _image_url(photos[(family_index + variant_index) % len(photos)])
                additions.append(Product(
                    name=name,
                    description=(
                        f'{family} mahsuloti — {variant}. Kundalik foydalanish uchun sinchiklab tanlangan; '
                        'sifat, qulaylik va ishonchlilik uyg‘unligi.'
                    ),
                    price=price,
                    stock=stock,
                    category_id=categories[category_name].id,
                    image_url=image,
                    active=True,
                ))
    if additions:
        db.session.add_all(additions)
        db.session.commit()
    else:
        db.session.commit()
    return {'categories_added': len(new_categories), 'products_added': len(additions), 'seeded_target': target_count}
