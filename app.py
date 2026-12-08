import os
import sqlite3
from datetime import datetime, timezone, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from model import TourismRecommender

# Initialize Flask App
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'uttarakhand-tourism-ml-key-2026')
DATABASE = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'tourism.db')

# Initialize Machine Learning Recommender Model
recommender = TourismRecommender(csv_path='tourism.csv')

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # 1. Users Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        is_online INTEGER DEFAULT 0,
        is_banned INTEGER DEFAULT 0,
        last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Add is_banned column if upgrading from older schema
    try:
        cursor.execute('ALTER TABLE users ADD COLUMN is_banned INTEGER DEFAULT 0')
    except Exception:
        pass

    # 2. Site Analytics Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS site_analytics (
        metric_name TEXT PRIMARY KEY,
        metric_value INTEGER DEFAULT 0
    )
    ''')

    # 3. Recommendation Logs
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS recommendation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        budget REAL,
        days INTEGER,
        travel_type TEXT,
        season TEXT,
        interest TEXT,
        top_recommended TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # 4. Feedback & Reviews Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS feedbacks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        destination_id INTEGER,
        rating INTEGER,
        comment TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # 5. Cultural Regions Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS regions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        tagline TEXT,
        description TEXT,
        culture TEXT,
        cuisine TEXT,
        festivals TEXT,
        best_season TEXT,
        suggested_days TEXT,
        transport TEXT,
        image TEXT,
        hero_image TEXT,
        color TEXT DEFAULT '#0f5132',
        is_published INTEGER DEFAULT 1
    )
    ''')

    # 6. Food / Dishes Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS foods (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        region TEXT,
        district TEXT,
        description TEXT,
        dietary TEXT,
        where_to_find TEXT,
        image TEXT,
        is_published INTEGER DEFAULT 1
    )
    ''')

    # 7. Festivals & Events Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS festivals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        region TEXT,
        location TEXT,
        district TEXT,
        description TEXT,
        significance TEXT,
        month TEXT,
        duration TEXT,
        date_confidence TEXT DEFAULT 'variable',
        upcoming_date TEXT,
        visitor_tips TEXT,
        nearby_attractions TEXT,
        image TEXT,
        is_published INTEGER DEFAULT 1
    )
    ''')

    # 8. Wedding Destinations Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS wedding_destinations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        location TEXT,
        district TEXT,
        description TEXT,
        venue_type TEXT DEFAULT 'area',
        wedding_styles TEXT,
        best_season TEXT,
        budget_range TEXT,
        guest_capacity TEXT,
        accessibility TEXT,
        image TEXT,
        is_published INTEGER DEFAULT 1
    )
    ''')

    # 9. Temples Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS temples (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        deity TEXT,
        district TEXT,
        location TEXT,
        distance_km TEXT,
        altitude TEXT,
        significance TEXT,
        best_time TEXT,
        map_url TEXT,
        image TEXT,
        is_published INTEGER DEFAULT 1
    )
    ''')

    # 10. Char Dham Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS char_dham (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        deity TEXT,
        district TEXT,
        location TEXT,
        distance_km TEXT,
        altitude TEXT,
        opening_months TEXT,
        route_summary TEXT,
        significance TEXT,
        map_url TEXT,
        image TEXT,
        is_published INTEGER DEFAULT 1
    )
    ''')

    # 11. Adventure Routes (Bikers, Cars, Off-roading, Treks)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS adventure_routes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        route_type TEXT,
        district TEXT,
        starting_point TEXT,
        distance_km TEXT,
        duration TEXT,
        difficulty TEXT,
        highest_point TEXT,
        description TEXT,
        highlights TEXT,
        map_url TEXT,
        image TEXT,
        is_published INTEGER DEFAULT 1
    )
    ''')

    # 12. Wildlife & Zoos Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS wildlife_zoos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        category TEXT,
        district TEXT,
        location TEXT,
        distance_km TEXT,
        area_sq_km TEXT,
        fauna_flora TEXT,
        timings TEXT,
        entry_fee TEXT,
        description TEXT,
        map_url TEXT,
        image TEXT,
        is_published INTEGER DEFAULT 1
    )
    ''')

    # 13. Stadiums Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS stadiums (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        sport_type TEXT,
        district TEXT,
        location TEXT,
        capacity TEXT,
        distance_km TEXT,
        features TEXT,
        description TEXT,
        map_url TEXT,
        image TEXT,
        is_published INTEGER DEFAULT 1
    )
    ''')

    # Add new nutritional, simple_nutrition, and eatery columns to foods table if missing
    for col_def in [
        ('eatery_name', 'TEXT'),
        ('eatery_location', 'TEXT'),
        ('destination_link', 'TEXT'),
        ('distance_km', 'TEXT'),
        ('calories', 'INTEGER'),
        ('protein', 'REAL'),
        ('carbs', 'REAL'),
        ('fats', 'REAL'),
        ('fiber', 'REAL'),
        ('sugar_level', 'TEXT'),
        ('simple_nutrition', 'TEXT'),
        ('health_tag', 'TEXT'),
    ]:
        try:
            cursor.execute(f'ALTER TABLE foods ADD COLUMN {col_def[0]} {col_def[1]}')
        except Exception:
            pass

    # Ensure unique indexes exist on names to prevent duplication across all tables
    cursor.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_foods_name ON foods(name)')
    cursor.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_festivals_name ON festivals(name)')
    cursor.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_wedding_name ON wedding_destinations(name)')

    # Initialize metrics if not present
    cursor.execute('INSERT OR IGNORE INTO site_analytics (metric_name, metric_value) VALUES ("users_left_count", 0)')
    cursor.execute('INSERT OR IGNORE INTO site_analytics (metric_name, metric_value) VALUES ("total_recommendations", 0)')

    # ── Seed: Regions ────────────────────────────────────────────────────────
    regions_seed = [
        ('garhwal', 'Garhwal', 'Land of Gods & High Himalayan Shrines',
         'Garhwal is the northwestern division of Uttarakhand, home to the sacred Char Dham pilgrimage circuit — Kedarnath, Badrinath, Gangotri, and Yamunotri. The region spans rugged Himalayan terrain, emerald river valleys, and some of India\'s most dramatic trekking routes. Ancient temples, glaciers, and alpine meadows define the Garhwali landscape.',
         'Garhwali culture is deeply shaped by devotion, folk traditions, and the rhythms of mountain life. The Pahari dialect, colourful Pandava Leela performances, traditional Jhora and Chanchri dances, and intricate wood-carving in homes and temples reflect a living cultural heritage.',
         'Garhwali cuisine centres on slow-cooked lentils and locally grown grains. Kafuli (leafy green preparation), Phaanu (dal-based dish), Chainsoo (roasted black gram), and Mandua ki Roti (finger millet flatbread) are staples. Rhododendron juice (Buransh) is a cherished seasonal drink.',
         'Basant Panchami, Harela, Ganga Dussehra, Uttarayan, and local Devta festivals mark the Garhwali calendar.',
         'May–June and Sep–Nov (pilgrimage season); Dec–Feb for snow experiences at Auli',
         '5–10 days for Char Dham circuit; 2–3 days for Rishikesh/Haridwar',
         'Rishikesh and Haridwar are well-connected by road and rail. Jolly Grant Airport (Dehradun) serves flights. Inner valleys require travel by mountain roads.',
         'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a5/Kedarnath_temple_in_uttarakhand.jpg/1280px-Kedarnath_temple_in_uttarakhand.jpg',
         'https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=2000&q=90',
         '#0f5132'),
        ('kumaon', 'Kumaon', 'Lakes, Forests & Kumaoni Cultural Heritage',
         'Kumaon occupies the southeastern part of Uttarakhand and is celebrated for its network of picturesque lakes — Naini Lake, Bhimtal, Sattal, and Naukuchiatal — as well as forested ridges, wildlife sanctuaries, and the atmospheric hill towns of Almora, Ranikhet, and Mukteshwar. The Kumaoni landscape moves from the foothills of the Shivaliks to the high-altitude meadows near Munsiyari and Pithoragarh.',
         'Kumaoni culture is distinct from Garhwali traditions. It is expressed through Aipan (ritual floor art), Kumaoni Holi sung in classical ragas, Chholia sword dance, traditional woven shawls, and the heritage of Almora\'s bazaars. The Nanda Devi tradition — centred on the goddess Nanda — is a defining spiritual thread across the region.',
         'Kumaoni cuisine features Bal Mithai (fudge-like sweet), Singori (sweet wrapped in a Maalu leaf), Bhatt Ki Churkani (black soybean preparation), Dubuk (slow-cooked lentils), and Aloo Ke Gutke (spiced potato). Jhangora (barnyard millet) is used in both savoury dishes and kheer.',
         'Nanda Devi Fair (Almora), Uttarayani Fair (Bageshwar), Jauljibi Fair (Pithoragarh district), Phool Dei, and Harela.',
         'Mar–Jun and Sep–Nov; Munsiyari and high routes best in summer',
         '3–5 days for Nainital lake circuit; 7+ days for Kumaoni cultural trail',
         'Kathgodam (Nainital base) is the nearest railhead. Pantnagar Airport serves Kumaon. KMOU and Uttarakhand Transport buses connect major towns.',
         'https://upload.wikimedia.org/wikipedia/commons/thumb/9/97/Naini_lake.jpg/1280px-Naini_lake.jpg',
         'https://images.unsplash.com/photo-1585938389612-a552a28d6914?auto=format&fit=crop&w=2000&q=90',
         '#1a6b3c'),
        ('jaunsar-bawar', 'Jaunsar-Bawar', 'Ancient Traditions of the Himalayan Foothills',
         'Jaunsar-Bawar is a hilly tribal region primarily within Chakrata tehsil of Dehradun district. It is one of the most culturally distinct areas of Uttarakhand, home to the Jaunsari people whose traditions, architecture, social customs, and festivals differ significantly from both Garhwali and Kumaoni communities. The region\'s dense forests, rivers, and mountain landscapes remain relatively undiscovered by mainstream tourism.',
         'Jaunsari culture carries traces of very old Himalayan traditions, including distinct polyandrous customs historically, unique folk music (Haru Hit and Raso), elaborate silver jewellery, traditional woollen dress, and multi-storey wooden houses (kothi) decorated with intricate carvings. The Mahasu Devta tradition is central to religious life across the region.',
         'Jaunsari food includes Til ki Chutney (sesame chutney), dishes cooked in mustard oil, locally grown grains, and dairy products from mountain cattle. Recipes are passed orally within communities and are rarely documented commercially.',
         'Bissu (a spring festival unique to Jaunsari communities), Magh Mela, and Mahasu Devta festivals. Dates and forms vary by village and are determined locally.',
         'Apr–Jun and Sep–Oct (road conditions are best); avoid monsoon for road access',
         '2–4 days based in Chakrata with day excursions',
         'Chakrata is approximately 88 km from Dehradun. No railway connectivity. Roads are mountain roads and may be affected in monsoon. Dehradun is the nearest airport and rail hub.',
         'https://upload.wikimedia.org/wikipedia/commons/thumb/2/2e/Chakrata_Uttarakhand.jpg/1280px-Chakrata_Uttarakhand.jpg',
         'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?auto=format&fit=crop&w=2000&q=90',
         '#4a7c59'),
    ]
    for r in regions_seed:
        cursor.execute('''
            INSERT OR IGNORE INTO regions
            (slug,name,tagline,description,culture,cuisine,festivals,best_season,suggested_days,transport,image,hero_image,color)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''', r)

    # ── Seed: Foods ──────────────────────────────────────────────────────────
    foods_seed = [
        ('Kafuli', 'Garhwal', 'Pauri Garhwal, Chamoli, Tehri',
         'A slow-cooked, nutritious dark-green leafy gravy made from fresh spinach (palak) and fenugreek (methi) leaves, thickened with rice paste, tempered in mustard oil with aromatic mountain spices and jakhiya. Traditionally paired with Mandua (ragi) ki Roti.',
         'Vegetarian', 'Local dhabas across Pauri, Chamoli, Srinagar Garhwal, and authentic homestays',
         '/static/images/foods/kafuli.jpg'),
        ('Phaanu', 'Garhwal', 'Chamoli, Uttarkashi, Rudraprayag',
         'A hearty, protein-rich traditional Garhwali preparation made by slow-cooking soaked mixed Himalayan lentils (gahat, arhar, chainsoo, chana). Simmered gently for hours over mountain woodfire to achieve a velvety, wholesome texture.',
         'Vegetarian', 'Traditional dhabas along the Rishikesh-Badrinath highway and Garhwal hill villages',
         '/static/images/foods/phaanu.jpg'),
        ('Chainsoo', 'Garhwal', 'Uttarkashi, Chamoli, Tehri Garhwal',
         'Prepared by roasting whole black gram (urad dal) until deeply fragrant, then coarsely grinding and slow-cooking it with garlic, mountain herbs, and pure desi ghee. Renowned for its rich earthy aroma and warmth in Himalayan winters.',
         'Vegetarian', 'Local eateries in Uttarkashi, Gangotri pilgrim route, and traditional Garhwali homes',
         '/static/images/foods/chainsoo.jpg'),
        ('Jhangora Ki Kheer', 'Garhwal & Kumaon', 'Pauri, Almora, Pithoragarh',
         'A decadent Himalayan dessert prepared from local barnyard millet (jhangora), slow-cooked in rich whole milk, flavoured with green cardamom, saffron, roasted almonds, and raisins. A celebratory staple at mountain weddings.',
         'Vegetarian', 'Homestays across Uttarakhand, heritage hotels, and regional Pahadi food festivals',
         '/static/images/foods/jhangora_kheer.jpg'),
        ('Aloo Ke Gutke', 'Kumaon', 'Almora, Nainital, Pithoragarh',
         'The crowning jewel of Kumaoni street food: tender boiled mountain potatoes pan-fried in mustard oil with crackling wild celery seeds (jakhiya), dried red chillies, coriander, and finished with fresh lemon juice and green chutney.',
         'Vegetarian', 'Street stalls on Almora Mall Road, Nainital Flats, Bageshwar, and highway tea stops',
         '/static/images/foods/aloo_gutke.jpg'),
        ('Bhatt Ki Churkani', 'Kumaon', 'Almora, Bageshwar, Champawat',
         'A signature black soybean (bhatt) curry roasted in iron pans, simmered with wheat flour slurry, onions, tomatoes, and regional spices. High in iron and protein, famously eaten with hot steamed basmati rice.',
         'Vegetarian', 'Traditional Kumaoni restaurants in Almora, KMVN rest houses, and village kitchens',
         '/static/images/foods/bhatt_churkani.jpg'),
        ('Dubuk', 'Kumaon', 'Pithoragarh, Bageshwar, Almora',
         'A nourishing, comforting delicacy made from soaked horse gram (gahat dal) ground into a fine paste and slow-cooked in traditional iron cookware. Celebrated for medicinal warmth during freezing Himalayan winters.',
         'Vegetarian', 'Village homestays in Pithoragarh and Bageshwar, Kumaoni cultural restaurants',
         '/static/images/foods/dubuk.jpg'),
        ('Bal Mithai', 'Kumaon', 'Almora (Origin), Nainital, Haldwani',
         'The iconic geographical emblem of Almora: fudgy roasted condensed milk (khoya) cooked slowly to a deep chocolate brown, sliced into squares and lavishly coated with tiny crunchy white sugar beads.',
         'Vegetarian', 'Khim Singh Mohan Singh Rautela and Lala Bal Mithai in Almora Bazaar; sweet shops across Kumaon',
         '/static/images/foods/bal_mithai.jpg'),
        ('Singori', 'Kumaon', 'Bageshwar, Almora, Kausani',
         'A delicate cone-shaped sweet crafted from tender khoya and desiccated coconut, wrapped artfully in fragrant green Maalu leaves that impart a subtle wild aroma. A centuries-old royal Kumaoni sweet.',
         'Vegetarian', 'Specialist sweet makers in Bageshwar, Almora, and Kausani market',
         '/static/images/foods/singori.jpg'),
        ('Arsa', 'Garhwal & Kumaon', 'Throughout Uttarakhand',
         'A festive sweet made from soaked red/basmati rice flour kneaded with pure sugarcane jaggery (gur) syrup, shaped by hand, and deep-fried in pure ghee until crispy and golden with a chewy, fragrant center.',
         'Vegetarian', 'Prepared during weddings and Harela festivals; available in local sweet markets during festival seasons',
         '/static/images/foods/arsa.jpg'),
    ]
    for f in foods_seed:
        cursor.execute('''
            INSERT OR IGNORE INTO foods (name,region,district,description,dietary,where_to_find,image)
            VALUES (?,?,?,?,?,?,?)''', f)

    # ── Seed: Festivals ──────────────────────────────────────────────────────
    festivals_seed = [
        ('Kumbh Mela — Haridwar', 'Garhwal', 'Har Ki Pauri, Haridwar', 'Haridwar',
         'One of the largest peaceful spiritual gatherings on Earth, held at the sacred Har Ki Pauri where the river Ganga emerges into the plains. Millions of sadhus, pilgrims, and international travelers gather for the auspicious Shahi Snan (Royal Bath) along the sacred illuminated ghats.',
         'Celebrates the mythological celestial drops of the nectar of immortality (Amrita). Follows the 12-year Purna Kumbh and 6-year Ardh Kumbh cosmic planetary cycles.',
         'January–April (Cosmic Calendar cycle)', '45–60 days',
         'variable', 'Next Haridwar Kumbh cycle around 2033–2034; Ardh Kumbh earlier',
         'Arrive in Haridwar well ahead of designated Shahi Snan dates. Wear modest clothing, keep valuables in hotel lockers, and experience the evening Aarti.',
         'Mansa Devi Temple, Chandi Devi Temple, Rajaji National Park, Rishikesh ghats',
         '/static/images/festivals/kumbh_mela.jpg'),
        ('Nanda Devi Raj Jat Yatra', 'Garhwal & Kumaon', 'Nauti Village to Homkund Glacier', 'Chamoli, Almora',
         'Known as the Himalayan Mahakumbh: a sacred 280-km barefoot pilgrimage across high Himalayan passes, alpine meadows, and glaciers, led by a four-horned ram (Chausinghya Khadu) to escort Goddess Nanda Devi back to Mount Kailash.',
         'The ultimate cultural and spiritual bridge uniting Garhwal and Kumaon in honour of the supreme mountain goddess Nanda Devi.',
         'August–September (Every 12 Years)', '19–22 days',
         'variable', 'Last held in 2014; next grand yatra cycle to be scheduled by traditional priests',
         'Requires immense stamina and high-altitude gear (crosses 5,000 meters). Only experienced pilgrims should undertake the full high-altitude route.',
         'Bedni Bugyal, Roopkund Lake, Nauti Village, Valley of Flowers',
         '/static/images/festivals/nanda_devi_raj_jat.jpg'),
        ('Nanda Devi Fair — Almora', 'Kumaon', 'Nanda Devi Temple, Almora', 'Almora',
         'A grand annual cultural fair commemorating Goddesses Nanda and Sunanda at the ancient stone temple in Almora. Features vibrant processions of ceremonial banana idols, classical Kumaoni folk music, Chholia sword dances, and artisan stalls.',
         'Celebrates the return of Goddess Nanda Devi to her paternal Himalayan home; the cultural heartbeat of Kumaon.',
         'August–September (Bhadrapada month)', '5–7 days',
         'variable', 'Celebrated annually on Shukla Ashtami in August/September',
         'Explore the bustling cobblestone bazaar of old Almora on foot. Watch the live Chholia folk sword dancers in traditional attire.',
         'Bright End Corner, Kasar Devi Temple, Binsar Wildlife Sanctuary, Katarmal Sun Temple',
         '/static/images/festivals/nanda_devi_fair.jpg'),
        ('Harela Festival', 'Kumaon', 'Across Kumaon and Garhwal villages', 'Almora, Nainital, Bageshwar, Pithoragarh',
         'The traditional green harvest festival marking the onset of the monsoon and agricultural sowing. Ten days before the festival, seeds of 5 to 7 grains are sown in baskets; on Harela day, the lush green shoots are cut, worshipped, and placed over family elders\' ears for divine prosperity.',
         'Celebrates humanity\'s intimate harmony with nature, rainfall, and bountiful green harvests. Symbolizes health, green earth, and environmental care.',
         'July (Kark Sankranti / Shravan month)', '1 day (with 10-day prior ritual)',
         'fixed', 'Celebrated annually on 16 or 17 July (Shravan Sankranti)',
         'Best experienced in rural Kumaoni villages where families welcome travelers to take part in tree plantation and traditional feasts.',
         'Mukteshwar apple orchards, Binsar forests, Ranikhet meadows',
         '/static/images/festivals/harela.jpg'),
        ('Phool Dei', 'Garhwal & Kumaon', 'Across all Uttarakhand mountain villages', 'All Districts',
         'The most heartwarming spring festival of Uttarakhand: young children rise before dawn, gather fresh spring wildflowers (rhododendron, mustard, peach blossoms), and scatter them over neighborhood doorsteps while singing folk blessings for prosperity and happiness.',
         'Marks the arrival of the spring season and the flowering of the Himalayan rhododendron (Buransh). A community festival of innocence, kindness, and blooming life.',
         'March (Chaitra Sankranti)', '1 day',
         'fixed', 'Observed annually on 14 or 15 March (first day of Chaitra)',
         'Wake up early in village homestays to witness children singing traditional Phool Dei rhymes. Offer local sweets and coins to the visiting children.',
         'Chopta rhododendron trails, Deoria Tal, Binsar, Dhanaulti',
         '/static/images/festivals/phool_dei.jpg'),
        ('Uttarayani Fair — Bageshwar', 'Kumaon', 'Saryu-Gomti Sangam, Bageshwar', 'Bageshwar',
         'A historic, deeply revered mela held at the sacred river confluence in front of the ancient stone Bagnath Temple. Thousands take a holy dip on Makar Sankranti, followed by massive trade in hand-woven Danpuri carpets, copper utensils, and local spices.',
         'Marks Uttarayan (the sun\'s northward journey). Historically the epicenter of freedom movements in Uttarakhand and cultural mountain trade.',
         'January (Makar Sankranti)', '5–7 days',
         'fixed', 'Celebrated annually beginning 14 January (Makar Sankranti)',
         'Carry heavy winter woolens as January is chilly. Taste hot Aloo Ke Gutke with steaming pahadi chai along the mela riverside stalls.',
         'Bagnath Temple, Baijnath Temple Complex, Kausani viewpoints',
         '/static/images/festivals/uttarayani.jpg'),
        ('Jauljibi International Trade Fair', 'Kumaon', 'Confluence of Kali and Gori rivers', 'Pithoragarh',
         'A centuries-old trans-Himalayan border trade fair held at the junction of the Kali and Gori rivers near the Indo-Nepal border. Traders from remote Himalayan valleys, Nepal, and Tibet historically traded sheep, pashmina wool, Shilajit, and handmade rugs.',
         'One of India\'s most historically significant cross-border trade fairs, bridging Kumaoni, Shauka, Nepalese, and Tibetan commercial culture.',
         'November (Kartik Poornima)', '7–10 days',
         'variable', 'Held annually in mid-November',
         'A paradise for authentic hand-knotted woollen carpets, shawls, and Tibetan handicrafts. Check local border crossing guidelines.',
         'Dharchula, Munsiyari Panchachuli views, Askot Musk Deer Sanctuary',
         '/static/images/festivals/jauljibi.jpg'),
        ('Magh Mela — Uttarkashi', 'Garhwal', 'Bhagirathi riverbanks & Vishwanath Temple', 'Uttarkashi',
         'A grand month-long winter mela along the holy Bhagirathi river. Devotees carry the decorated palanquins (Dolis) of local village deities from across mountain ridges for sacred holy baths and community blessings.',
         'Associated with the auspicious month of Magh; a living display of Garhwali spiritual devta traditions, drums (Dhol-Damau), and community gatherings.',
         'January–February (Makar Sankranti onwards)', 'Throughout January',
         'fixed', 'Begins 14 January annually and continues throughout Magh month',
         'Witness the energetic devta doli dances and the rhythmic beats of traditional Garhwali dhol-damau players.',
         'Kashi Vishwanath Temple, Harsil Valley, Dayara Bugyal',
         '/static/images/festivals/magh_mela.jpg'),
        ('Ganga Dussehra', 'Garhwal', 'Har Ki Pauri Haridwar & Triveni Ghat Rishikesh', 'Haridwar, Dehradun',
         'Celebrates the descent of Mother Ganga (Akashganga) from the heavens to Earth through Lord Shiva\'s matted locks. Marked by grand sunset Maha Aartis, thousands of floating floral earthen lamps, and sacred river ceremonies.',
         'Believed to cleanse ten lifetimes of sins (Dasa-hara); one of the most visually stunning sacred events on the banks of holy Ganga.',
         'May–June (Jyeshtha Shukla Dashami)', '1–2 days',
         'variable', 'Celebrated annually on the 10th day of the waxing moon in Jyeshtha',
         'Reach the ghats by 5:30 PM to secure a seating spot for the grand Ganga Aarti. Purchase floral diya boats to release into the evening current.',
         'Triveni Ghat, Ram Jhula, Parmarth Niketan, Har Ki Pauri',
         '/static/images/festivals/ganga_dussehra.jpg'),
        ('Bissu & Bikhoti Folk Fair', 'Jaunsar-Bawar & Kumaon', 'Chakrata Tehsil and Bageshwar/Almora', 'Dehradun, Almora',
         'The vibrant mountain new year festival of the Jaunsari and Kumaoni communities. Villagers dress in colourful traditional attire to perform high-energy folk dances (Harul, Raso, Chholia) with ceremonial bows, arrows, and horns.',
         'Celebrates the spring equinox, harvest prosperity, and the ancient warrior and pastoral folk heritage of Jaunsar-Bawar and Kumaon.',
         'April (Baisakhi period / Mesha Sankranti)', '3–5 days',
         'fixed', 'Celebrated annually on 13–15 April (Baisakhi period)',
         'A photographer\'s delight: authentic traditional silver jewellery, embroidered woollen dresses, and spirited community archery contests.',
         'Tiger Falls Chakrata, Deoban, Bagnath Temple Bageshwar, Almora old town',
         '/static/images/festivals/bissu_folk.jpg'),
    ]
    for fv in festivals_seed:
        cursor.execute('''
            INSERT OR IGNORE INTO festivals
            (name,region,location,district,description,significance,month,duration,date_confidence,upcoming_date,visitor_tips,nearby_attractions,image)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''', fv)

    # ── Seed: Wedding Destinations ────────────────────────────────────────────
    weddings_seed = [
        ('Triyuginarayan Temple (Tirju Kinare)', 'Triyuginarayan, Rudraprayag (Near Kedarnath route)', 'Rudraprayag',
         'The ultimate sacred Vedic destination wedding point in the world: the ancient stone temple where Lord Shiva and Goddess Parvati were married in the presence of Lord Vishnu. The Akhand Dhuni (sacred eternal fire) lit during their divine wedding has been burning continuously across millennia, allowing couples to take their seven holy pheras around the eternal celestial flame.',
         'Ancient Sacred Temple & Heritage Mandap', 'Vedic, Spiritual, Celestial, Heritage Traditional',
         'April–June, September–November (Avoid severe snow & heavy monsoon)', '₹5L–₹25L',
         '20–150 guests',
         'Accessible via Sonprayag (12 km paved mountain road); nearest airport Jolly Grant Dehradun (225 km); helicopter access to nearby helipads available.',
         '/static/images/weddings/triyuginarayan.jpg'),
        ('Rishikesh (Ganga Kinare & Beach Lawns)', 'Ganga Riverbanks, Tapovan & Shivpuri', 'Dehradun & Tehri',
         'Dream destination weddings right on the sacred banks of the Ganges. Luxury riverside resorts (Ganga Kinare, Aloha on the Ganges, Taj Rishikesh) offer private white-sand beach lawns, sunset mandaps with the sound of rushing sacred waters, and enchanting evening river aartis for wedding guests.',
         'Riverside Resorts, Beach Lawns & Luxury Retreats', 'Ganga-Side, Spiritual, Bohemian Luxury, Beach Weddings',
         'October–April (pleasant sunshine and clear waters)', '₹15L–₹60L+',
         '50–400 guests',
         '35 km from Jolly Grant Airport (Dehradun), 25 km from Haridwar Railway Station; smooth 4-lane highway from Delhi (4.5 hours).',
         '/static/images/weddings/rishikesh_ganga.jpg'),
        ('Jim Corbett & Ramnagar (Riverfront & Forest Lawns)', 'Kosi Riverbank & Dhikuli, Ramnagar', 'Nainital',
         'Expansive luxury jungle resorts and riverside wedding lawns along the sparkling Kosi river (Namah, Tarangi Resort, Paatlidun). Known for sprawling green lawns, grand open-air mandaps, elephant-welcomed baraats, and bonfire sangeet nights surrounded by dense Sal forests.',
         'Jungle Wedding Resorts & Riverfront Marriage Lawns', 'Grand Royal, Forest Luxury, Destination Wedding, Nature',
         'October–April (Crisp, pleasant weather for open lawns)', '₹20L–₹80L+',
         '100–600 guests',
         'Ramnagar railway station (10 km); Pantnagar Airport (85 km); 5 hours drive from Delhi via Moradabad/Kashipur highway.',
         '/static/images/weddings/corbett_resort.jpg'),
        ('Mussoorie (Heritage Hill Resorts & Clifftop Lawns)', 'The Mall, Landour & Barlowganj', 'Dehradun',
         'The legendary "Queen of the Hills" boasting historic heritage properties (The Savoy, JW Marriott Walnut Grove, Jaypee Residency Manor). Features dramatic cliff-edge wedding lawns, grand Victorian ballrooms, and outdoor pheras overlooking the twinkling nighttime lights of the Doon Valley.',
         'Heritage Palaces, Clifftop Lawns & Luxury Hill Resorts', 'Heritage Regal, Grand Destination, Mountain Romance',
         'March–June, September–November', '₹25L–₹1.2Cr+',
         '50–500 guests',
         '35 km uphill from Dehradun Railway Station; 60 km from Dehradun Airport; excellent taxi and private coach access.',
         '/static/images/weddings/mussoorie_savoy.jpg'),
        ('Dehradun (Luxury Wedding Farmhouses & Lawns)', 'Rajpur Road, Old Mussoorie Road & Sahastradhara', 'Dehradun',
         'The capital city offers Uttarakhand\'s most spacious wedding farmhouses, boutique tea-garden estates, and luxury banquet resorts. Perfect for large weddings with expansive floral stages, designer mandaps, separate pool party areas, and complete luxury event infrastructure.',
         'Luxury Wedding Farms, Estate Lawns & Grand Banquets', 'Spacious Traditional, Luxury Farmhouse, Designer Weddings',
         'Year-round (October to March ideal for open-air lawns)', '₹15L–₹75L+',
         '100–1000+ guests',
         'Direct domestic flights to Jolly Grant Airport; central Dehradun railway terminus; Delhi-Dehradun Expressway.',
         '/static/images/weddings/dehradun_farm.jpg'),
        ('Nainital (Lakeside Heritage Resorts & Lawns)', 'Naini Lake Promenade & Ayarpatta Hills', 'Nainital',
         'Romantic weddings beside the glittering emerald waters of Naini Lake. Celebrated heritage hotels like The Naini Retreat and The Manu Maharani offer tiered outdoor garden lawns, pine-shaded banquet courtyards, and misty lake panoramas for intimate destination nuptials.',
         'Heritage Lakeside Resorts & Forest Terraces', 'Lakeside, Intimate Heritage, Romantic Nature',
         'March–June, September–November (Avoid peak monsoon)', '₹15L–₹50L',
         '50–300 guests',
         'Kathgodam Railway Station (35 km); Pantnagar Airport (70 km); scenic mountain highway connecting Delhi (6 hours).',
         '/static/images/weddings/nainital_lake.jpg'),
        ('Bhimtal (Lakeview Farm & Boutique Garden Resorts)', 'Bhimtal Lake Perimeter & Naukuchiatal', 'Nainital',
         'A peaceful, picturesque alternative to Nainital featuring serene open-air lawns directly fronting the lake, private island restaurants, and boutique farm stays. Ideal for nature-inspired, relaxed multi-day wedding celebrations with boating and mountain sunsets.',
         'Lakefront Garden Resorts & Organic Farm Venues', 'Intimate, Eco-Romantic, Lakeview Lawns',
         'March–June, September–November', '₹10L–₹35L',
         '30–250 guests',
         'Just 22 km from Kathgodam Railway Station; accessible by road from Nainital (20 km); wide roads suitable for wedding coaches.',
         '/static/images/weddings/bhimtal_resort.jpg'),
        ('Mukteshwar (Himalayan Orchard Estates & Cliff Mandaps)', 'Mukteshwar Ridge & Chauli Ki Jali', 'Nainital',
         'Perched at 2,286 meters amidst apple, plum, and peach orchards, Mukteshwar offers breathtaking 180-degree unobstructed panoramas of the snow-capped Himalayan peaks (Nanda Devi, Trishul). Boutique cliff resorts host deeply private, picturesque outdoor mandaps.',
         'Mountain Cliff Resorts & Apple Orchard Farmstays', 'Snow-Peak Backdrop, Orchard Weddings, Intimate Luxury',
         'April–June, September–November (Peak Himalayan visibility)', '₹8L–₹30L',
         '20–150 guests',
         '50 km from Nainital; 70 km from Kathgodam railhead; winding scenic ridge road through pine and oak forests.',
         '/static/images/weddings/mukteshwar_cliff.jpg'),
        ('Auli (Snow & High-Altitude Himalayan Meadow Weddings)', 'Auli Ski Slopes & Joshimath', 'Chamoli',
         'India\'s most dramatic alpine wedding destination: exchange wedding vows in a real-life winter wonderland on snow-covered slopes, or on velvet green bugyals (alpine meadows) in summer with the towering Himalayan giant Nanda Devi directly in the backdrop.',
         'High-Altitude Ski Lodges & Alpine Meadow Mandaps', 'Snow Weddings, Alpine Adventure, Ultra-Scenic',
         'January–March (Snow wedding), May–June (Green meadows)', '₹15L–₹50L+',
         '20–150 guests',
         'Joshimath (14 km below) by road or ropeway; nearest airport Dehradun (270 km); chartered helicopter transfers available.',
         '/static/images/weddings/auli_snow.jpg'),
        ('Tehri Lake (Waterfront Resorts & Island Venues)', 'New Tehri & Tehri Dam Waterfront', 'Tehri Garhwal',
         'One of Asia\'s largest emerald mountain reservoirs offers completely novel wedding possibilities: luxury floating resorts, waterfront garden lawns, and houseboats surrounded by majestic mountain ridges for an unforgettable Himalayan destination celebration.',
         'Lakeside Resorts, Floating Platforms & Waterfront Lawns', 'Aquatic Mountain, Unique Exotic, Adventure Romance',
         'October–May (Crisp, tranquil lake waters)', '₹12L–₹40L',
         '50–300 guests',
         '85 km from Rishikesh; 95 km from Dehradun Airport; scenic mountain drive overlooking the Bhagirathi river valley.',
         '/static/images/weddings/tehri_lake.jpg'),
    ]
    for w in weddings_seed:
        cursor.execute('''
            INSERT OR IGNORE INTO wedding_destinations
            (name,location,district,description,venue_type,wedding_styles,best_season,budget_range,guest_capacity,accessibility,image)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)''', w)

    # Ensure wedding_bookings table exists
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS wedding_bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        destination_id INTEGER,
        venue_name TEXT NOT NULL,
        client_name TEXT NOT NULL,
        client_email TEXT NOT NULL,
        client_phone TEXT NOT NULL,
        event_date TEXT NOT NULL,
        guest_count INTEGER NOT NULL,
        package_type TEXT NOT NULL,
        estimated_budget TEXT,
        notes TEXT,
        status TEXT DEFAULT 'Pending',
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # Create default admin and demo user
    cursor.execute('SELECT id FROM users WHERE username = "admin"')
    if not cursor.fetchone():
        admin_pass = generate_password_hash('admin123')
        cursor.execute(
            'INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)',
            ('admin', 'admin@uttarakhandtourism.in', admin_pass, 'admin')
        )

    cursor.execute('SELECT id FROM users WHERE username = "tourist"')
    if not cursor.fetchone():
        demo_pass = generate_password_hash('tourist123')
        cursor.execute(
            'INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)',
            ('tourist', 'tourist@uttarakhandtourism.in', demo_pass, 'user')
        )

    conn.commit()
    conn.close()

init_db()

# ================= HELPER FUNCTIONS =================
class CurrentUser:
    def __init__(self, user_dict):
        self.is_authenticated = bool(user_dict)
        self.id = user_dict.get('id') if user_dict else None
        self.username = user_dict.get('username') if user_dict else None
        self.role = user_dict.get('role', 'user') if user_dict else None

@app.context_processor
def inject_user():
    user = None
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
        row = cursor.fetchone()
        conn.close()
        if row:
            user = dict(row)
    return {'current_user': CurrentUser(user)}

def admin_required(f):
    """Decorator: redirects non-admins to the dedicated admin login page."""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Please log in with admin credentials to access this area.', 'error')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

# ================= ROUTES =================

@app.route('/')
def index():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM foods WHERE is_published=1 ORDER BY id')
    homepage_foods = [dict(r) for r in cursor.fetchall()]
    cursor.execute('SELECT * FROM festivals WHERE is_published=1 ORDER BY id')
    homepage_festivals = [dict(r) for r in cursor.fetchall()]
    cursor.execute('SELECT * FROM wedding_destinations WHERE is_published=1 ORDER BY id')
    homepage_weddings = [dict(r) for r in cursor.fetchall()]
    cursor.execute('SELECT * FROM regions WHERE is_published=1 ORDER BY id')
    homepage_regions = [dict(r) for r in cursor.fetchall()]
    cursor.execute('SELECT * FROM char_dham WHERE is_published=1 ORDER BY id')
    homepage_chardham = [dict(r) for r in cursor.fetchall()]
    cursor.execute('SELECT * FROM temples WHERE is_published=1 ORDER BY id')
    homepage_temples = [dict(r) for r in cursor.fetchall()]
    cursor.execute('SELECT * FROM adventure_routes WHERE is_published=1 ORDER BY id')
    homepage_adventures = [dict(r) for r in cursor.fetchall()]
    cursor.execute('SELECT * FROM wildlife_zoos WHERE is_published=1 ORDER BY id')
    homepage_wildlife = [dict(r) for r in cursor.fetchall()]
    cursor.execute('SELECT * FROM stadiums WHERE is_published=1 ORDER BY id')
    homepage_stadiums = [dict(r) for r in cursor.fetchall()]
    conn.close()

    featured_dests = [
        recommender.get_destination_by_name('Auli'),
        recommender.get_destination_by_name('Rishikesh'),
        recommender.get_destination_by_name('Lansdowne'),
        recommender.get_destination_by_name('Dhanaulti & Kanatal'),
    ]
    featured_dests = [d for d in featured_dests if d]

    return render_template('index.html',
                           homepage_foods=homepage_foods,
                           homepage_festivals=homepage_festivals,
                           homepage_weddings=homepage_weddings,
                           homepage_regions=homepage_regions,
                           homepage_chardham=homepage_chardham,
                           homepage_temples=homepage_temples,
                           homepage_adventures=homepage_adventures,
                           homepage_wildlife=homepage_wildlife,
                           homepage_stadiums=homepage_stadiums,
                           featured_dests=featured_dests)

@app.route('/recommend', methods=['POST'])
def recommend():
    try:
        interest = request.form.get('interest', 'nature')
        travel_type = request.form.get('travelType', 'solo')
        region_pref = request.form.get('region_pref', 'all')
        trip_focus = request.form.get('trip_focus', 'all')
        dietary_pref = request.form.get('dietary_pref', 'all')

        # Base score mapping from sliders
        nature_score = int(request.form.get('nature', 4))
        adventure_score = int(request.form.get('adventure', 3))
        snow_score = int(request.form.get('snow', 2))

        # Map interest to ML feature weights
        religious_score = 2
        wildlife_score = 1
        peace_score = 3

        if interest == 'religious' or trip_focus in ('chardham', 'temples'):
            religious_score = 5
        elif interest == 'wildlife' or trip_focus == 'wildlife':
            wildlife_score = 5
        elif interest == 'adventure' or trip_focus in ('biking', 'offroad'):
            adventure_score = 5
        elif interest == 'peace':
            peace_score = 5
        elif interest == 'sports' or trip_focus == 'sports':
            adventure_score = 4
            peace_score = 3
        elif interest == 'culture' or trip_focus == 'culture_food':
            religious_score = 4
            peace_score = 4
            nature_score = max(nature_score, 3)
        elif interest == 'food':
            peace_score = 4
            nature_score = max(nature_score, 3)
        elif interest == 'festival':
            religious_score = 3
            peace_score = 3
            nature_score = max(nature_score, 3)
        elif interest == 'romance':
            peace_score = 5
            nature_score = max(nature_score, 4)
        elif travel_type == 'wedding':
            peace_score = 5
            nature_score = max(nature_score, 4)

        user_prefs = {
            'budget': float(request.form.get('budget', 7000)),
            'days': int(request.form.get('days', 3)),
            'travelType': travel_type,
            'season': request.form.get('season', 'summer'),
            'interest': interest,
            'region_pref': region_pref,
            'trip_focus': trip_focus,
            'dietary_pref': dietary_pref,
            'nature': nature_score,
            'adventure': adventure_score,
            'snow': snow_score,
            'religious': religious_score,
            'wildlife': wildlife_score,
            'peace': peace_score
        }

        # Execute ML recommendation pipeline
        top_destinations = recommender.recommend(user_prefs, top_n=6)

        # Log recommendation in database & increment metric
        conn = get_db()
        cursor = conn.cursor()
        top_name = top_destinations[0]['name'] if top_destinations else 'None'
        user_id = session.get('user_id')
        cursor.execute('''
            INSERT INTO recommendation_logs (user_id, budget, days, travel_type, season, interest, top_recommended)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, user_prefs['budget'], user_prefs['days'], user_prefs['travelType'], user_prefs['season'], user_prefs['interest'], top_name))
        cursor.execute('UPDATE site_analytics SET metric_value = metric_value + 1 WHERE metric_name = "total_recommendations"')
        conn.commit()

        # Target districts of top recommendations
        rec_districts = [d.get('district', '') for d in top_destinations[:3]]

        # 1. Matching Temples along route (Tungnath, Golu Devta, Kainchi Dham, Naina Devi, Sangam, Dhari Devi)
        cursor.execute('SELECT * FROM temples WHERE is_published=1')
        all_temples = [dict(r) for r in cursor.fetchall()]
        if trip_focus in ('temples', 'chardham') or interest == 'religious':
            related_temples = all_temples[:6]
        else:
            matching = [t for t in all_temples if any(d.lower() in t['district'].lower() for d in rec_districts if d)]
            related_temples = matching if matching else all_temples[:4]

        # 2. Matching Char Dham Shrines
        cursor.execute('SELECT * FROM char_dham WHERE is_published=1')
        all_chardham = [dict(r) for r in cursor.fetchall()]
        related_chardham = all_chardham if (interest == 'religious' or trip_focus in ('chardham', 'temples')) else all_chardham[:2]

        # 3. Matching Adventure, Biking & Off-Road Routes
        cursor.execute('SELECT * FROM adventure_routes WHERE is_published=1')
        all_adventures = [dict(r) for r in cursor.fetchall()]
        if trip_focus in ('biking', 'offroad') or interest == 'adventure':
            related_adventures = all_adventures[:6]
        else:
            matching = [a for a in all_adventures if any(d.lower() in a['district'].lower() for d in rec_districts if d)]
            related_adventures = matching if matching else all_adventures[:3]

        # 4. Matching Wildlife & Zoos
        cursor.execute('SELECT * FROM wildlife_zoos WHERE is_published=1')
        all_wildlife = [dict(r) for r in cursor.fetchall()]
        if trip_focus == 'wildlife' or interest == 'wildlife':
            related_wildlife = all_wildlife[:4]
        else:
            matching = [w for w in all_wildlife if any(d.lower() in w['district'].lower() for d in rec_districts if d)]
            related_wildlife = matching if matching else all_wildlife[:2]

        # 5. Matching Stadiums
        cursor.execute('SELECT * FROM stadiums WHERE is_published=1')
        all_stadiums = [dict(r) for r in cursor.fetchall()]
        related_stadiums = all_stadiums

        # 6. Matching Authentic Foods with Nutrition, Sugar Levels, Eateries, and Maps Links
        cursor.execute('SELECT * FROM foods WHERE is_published=1')
        all_foods = [dict(r) for r in cursor.fetchall()]
        if dietary_pref == 'diabetic_friendly':
            related_foods = [f for f in all_foods if 'diabetic' in str(f.get('sugar_level', '')).lower() or 'zero' in str(f.get('sugar_level', '')).lower()]
        elif dietary_pref == 'high_protein':
            related_foods = [f for f in all_foods if float(f.get('protein') or 0) >= 12.0]
        elif dietary_pref == 'sweets':
            related_foods = [f for f in all_foods if 'sweet' in str(f.get('sugar_level', '')).lower()]
        else:
            related_foods = all_foods[:6]
        if not related_foods:
            related_foods = all_foods[:4]

        # 7. Related Festivals & Weddings
        cursor.execute('SELECT * FROM festivals WHERE is_published=1 ORDER BY RANDOM() LIMIT 3')
        related_festivals = [dict(r) for r in cursor.fetchall()]

        cursor.execute('SELECT * FROM wedding_destinations WHERE is_published=1 ORDER BY RANDOM() LIMIT 3')
        related_weddings = [dict(r) for r in cursor.fetchall()]

        conn.close()

        return render_template('result.html',
                               recommendations=top_destinations,
                               user_prefs=user_prefs,
                               related_temples=related_temples,
                               related_chardham=related_chardham,
                               related_adventures=related_adventures,
                               related_wildlife=related_wildlife,
                               related_stadiums=related_stadiums,
                               related_foods=related_foods,
                               related_festivals=related_festivals,
                               related_weddings=related_weddings)
    except Exception as e:
        flash(f'Recommendation Error: {str(e)}', 'error')
        return redirect(url_for('index'))
        flash(f'Recommendation Error: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/details/<int:dest_id>')
def details(dest_id):
    destination = recommender.get_destination_by_id(dest_id)
    if not destination:
        flash('Destination not found.', 'error')
        return redirect(url_for('index'))

    trip_days = int(request.args.get('days', destination.get('days', 3)))

    # Fetch feedbacks
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT f.id, f.rating, f.comment, f.created_at, u.username
        FROM feedbacks f
        JOIN users u ON f.user_id = u.id
        WHERE f.destination_id = ?
        ORDER BY f.created_at DESC
    ''', (dest_id,))
    feedbacks = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return render_template('details.html', dest=destination, trip_days=trip_days, feedbacks=feedbacks)

@app.route('/feedback', methods=['POST'])
def feedback():
    if 'user_id' not in session:
        flash('Please login to submit feedback.', 'error')
        return redirect(url_for('login'))

    dest_id = request.form.get('destination_id')
    rating = int(request.form.get('rating', 5))
    comment = request.form.get('comment', '').strip()

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO feedbacks (user_id, destination_id, rating, comment)
        VALUES (?, ?, ?, ?)
    ''', (session['user_id'], dest_id, rating, comment))
    conn.commit()
    conn.close()

    # Retrain ML model with new feedback
    recommender.retrain_model()

    flash('Thank you! Your feedback has been recorded and the model has been updated.', 'success')
    return redirect(url_for('details', dest_id=dest_id))

# ================= AUTHENTICATION =================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        if not username or not email or not password:
            flash('All fields are required.', 'error')
            return redirect(url_for('register'))

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM users WHERE username = ? OR email = ?', (username, email))
        if cursor.fetchone():
            conn.close()
            flash('Username or email already exists.', 'error')
            return redirect(url_for('register'))

        pw_hash = generate_password_hash(password)
        cursor.execute('INSERT INTO users (username, email, password_hash, role, is_online) VALUES (?, ?, ?, "user", 1)',
                       (username, email, pw_hash))
        conn.commit()
        user_id = cursor.lastrowid
        conn.close()

        session['user_id'] = user_id
        session['username'] = username
        session['role'] = 'user'
        flash(f'Account created successfully! Welcome, {username}.', 'success')
        return redirect(url_for('index'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()

        if user and check_password_hash(user['password_hash'], password):
            if user['is_banned']:
                conn.close()
                flash('Your account has been suspended. Contact admin.', 'error')
                return redirect(url_for('login'))

            # Mark user online and update last_active
            cursor.execute('UPDATE users SET is_online = 1, last_active = CURRENT_TIMESTAMP WHERE id = ?', (user['id'],))
            conn.commit()
            conn.close()

            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Welcome back, {user["username"]}!', 'success')

            if user['role'] == 'admin':
                return redirect(url_for('admin'))
            return redirect(url_for('index'))
        else:
            conn.close()
            flash('Invalid username or password.', 'error')
            return redirect(url_for('login'))

    return render_template('login.html')

@app.route('/logout')
def logout():
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET is_online = 0, last_active = CURRENT_TIMESTAMP WHERE id = ?', (session['user_id'],))
        conn.commit()
        conn.close()
        session.clear()
        flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        new_password = request.form.get('new_password', '')

        if not username or not email or not new_password:
            flash('All fields are required.', 'error')
            return redirect(url_for('forgot_password'))

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ? AND email = ?', (username, email))
        user = cursor.fetchone()

        if user:
            new_hash = generate_password_hash(new_password)
            cursor.execute('UPDATE users SET password_hash = ? WHERE id = ?', (new_hash, user['id']))
            conn.commit()
            conn.close()
            flash('Password reset successful! You can now log in with your new password.', 'success')
            return redirect(url_for('login'))
        else:
            conn.close()
            flash('No matching account found with that username and email.', 'error')
            return redirect(url_for('forgot_password'))

    return render_template('forgot_password.html')

@app.route('/search')
def search():
    query = request.args.get('q', '').strip()
    results = recommender.search_destinations(query) if query else []

    if query:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('UPDATE site_analytics SET metric_value = metric_value + 1 WHERE metric_name = "total_recommendations"')
        conn.commit()
        conn.close()

    return render_template('search_results.html', query=query, results=results)

# ================= REAL-TIME HEARTBEAT & EXIT API =================

@app.route('/api/heartbeat', methods=['POST'])
def heartbeat():
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET is_online = 1, last_active = CURRENT_TIMESTAMP WHERE id = ?', (session['user_id'],))
        conn.commit()
        conn.close()
    return jsonify({'status': 'ok'})

@app.route('/api/user-left', methods=['POST'])
def user_left():
    conn = get_db()
    cursor = conn.cursor()
    if 'user_id' in session:
        cursor.execute('UPDATE users SET is_online = 0, last_active = CURRENT_TIMESTAMP WHERE id = ?', (session['user_id'],))
    cursor.execute('UPDATE site_analytics SET metric_value = metric_value + 1 WHERE metric_name = "users_left_count"')
    conn.commit()
    conn.close()
    return jsonify({'status': 'recorded'})

# ================= ADMIN DASHBOARD =================

@app.route('/admin')
@admin_required
def admin():
    conn = get_db()
    cursor = conn.cursor()

    # Auto-expire stale online sessions
    cursor.execute('''
        UPDATE users
        SET is_online = 0
        WHERE is_online = 1 AND (julianday('now') - julianday(last_active)) * 86400 > 90
    ''')
    conn.commit()

    # ── Metrics ─────────────────────────────────────────────────────────────
    cursor.execute('SELECT COUNT(*) FROM users')
    total_users = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM users WHERE is_online = 1')
    active_users = cursor.fetchone()[0]

    offline_users = max(0, total_users - active_users)

    cursor.execute('SELECT metric_value FROM site_analytics WHERE metric_name = "users_left_count"')
    row = cursor.fetchone()
    users_left = row[0] if row else 0

    cursor.execute('SELECT metric_value FROM site_analytics WHERE metric_name = "total_recommendations"')
    row = cursor.fetchone()
    total_recommendations = row[0] if row else 0

    cursor.execute('SELECT COUNT(*) FROM feedbacks')
    total_feedbacks = cursor.fetchone()[0]

    cursor.execute('SELECT COUNT(*) FROM users WHERE is_banned = 1')
    banned_users = cursor.fetchone()[0]

    cursor.execute('SELECT AVG(rating) FROM feedbacks')
    avg_row = cursor.fetchone()
    avg_rating = round(float(avg_row[0]), 2) if avg_row[0] else 0.0

    # ── User List ────────────────────────────────────────────────────────────
    cursor.execute('''
        SELECT id, username, email, role, is_online, is_banned, last_active, created_at
        FROM users ORDER BY created_at DESC
    ''')
    users = [dict(r) for r in cursor.fetchall()]

    # ── All Feedbacks ────────────────────────────────────────────────────────
    # Note: SQLite does not support VALUES(...) as an inline table/subquery,
    # so destination names are resolved in Python using the recommender.
    cursor.execute('''\
        SELECT f.id, f.rating, f.comment, f.created_at, u.username,
               f.destination_id
        FROM feedbacks f
        JOIN users u ON f.user_id = u.id
        ORDER BY f.created_at DESC LIMIT 30
    ''')
    feedbacks = [dict(r) for r in cursor.fetchall()]

    # Resolve destination names in Python (recommender df is already loaded)
    for fb in feedbacks:
        dest = recommender.get_destination_by_id(fb['destination_id'])
        fb['destination_name'] = dest['name'] if dest else None

    # ── Recent Logs ──────────────────────────────────────────────────────────
    cursor.execute('''
        SELECT rl.*, u.username FROM recommendation_logs rl
        LEFT JOIN users u ON rl.user_id = u.id
        ORDER BY rl.created_at DESC LIMIT 20
    ''')
    logs = [dict(r) for r in cursor.fetchall()]

    # ── Per-destination feedback stats ───────────────────────────────────────
    cursor.execute('''
        SELECT destination_id, COUNT(*) as cnt, ROUND(AVG(rating), 2) as avg_r
        FROM feedbacks GROUP BY destination_id ORDER BY cnt DESC
    ''')
    dest_stats = [dict(r) for r in cursor.fetchall()]

    # ── Content tables ───────────────────────────────────────────────────────
    cursor.execute('SELECT COUNT(*) FROM regions')
    total_regions = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM foods')
    total_foods = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM festivals')
    total_festivals = cursor.fetchone()[0]
    cursor.execute('SELECT COUNT(*) FROM wedding_destinations')
    total_weddings = cursor.fetchone()[0]

    cursor.execute('SELECT * FROM regions ORDER BY id')
    admin_regions = [dict(r) for r in cursor.fetchall()]

    cursor.execute('SELECT * FROM foods ORDER BY id')
    admin_foods = [dict(r) for r in cursor.fetchall()]

    cursor.execute('SELECT * FROM festivals ORDER BY id')
    admin_festivals = [dict(r) for r in cursor.fetchall()]

    cursor.execute('SELECT * FROM wedding_destinations ORDER BY id')
    admin_weddings = [dict(r) for r in cursor.fetchall()]

    # ── Wedding Bookings ─────────────────────────────────────────────────────
    cursor.execute('SELECT COUNT(*) FROM wedding_bookings')
    total_wedding_bookings = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM wedding_bookings WHERE status = 'Pending'")
    pending_wedding_bookings = cursor.fetchone()[0]
    cursor.execute('SELECT * FROM wedding_bookings ORDER BY created_at DESC')
    admin_wedding_bookings = [dict(r) for r in cursor.fetchall()]

    conn.close()

    # ── ML model info ────────────────────────────────────────────────────────
    ml_info = recommender.ml_model_info()

    stats = {
        'total_users': total_users,
        'active_users': active_users,
        'offline_users': offline_users,
        'users_left': users_left,
        'total_recommendations': total_recommendations,
        'total_feedbacks': total_feedbacks,
        'avg_rating': avg_rating,
        'banned_users': banned_users,
        'total_regions': total_regions,
        'total_foods': total_foods,
        'total_festivals': total_festivals,
        'total_weddings': total_weddings,
        'total_wedding_bookings': total_wedding_bookings,
        'pending_wedding_bookings': pending_wedding_bookings,
    }

    return render_template('admin.html',
                           stats=stats, users=users, feedbacks=feedbacks,
                           logs=logs, dest_stats=dest_stats, ml_info=ml_info,
                           admin_regions=admin_regions, admin_foods=admin_foods,
                           admin_festivals=admin_festivals, admin_weddings=admin_weddings,
                           admin_wedding_bookings=admin_wedding_bookings)


# ================= WEDDING BOOKINGS & CONCIERGE =================

@app.route('/weddings/book', methods=['POST'])
def book_wedding():
    destination_id = request.form.get('destination_id')
    venue_name = request.form.get('venue_name', '').strip()
    client_name = request.form.get('client_name', '').strip()
    client_email = request.form.get('client_email', '').strip()
    client_phone = request.form.get('client_phone', '').strip()
    event_date = request.form.get('event_date', '').strip()
    guest_count = request.form.get('guest_count', '100')
    package_type = request.form.get('package_type', 'Destination Wedding (3 Days)').strip()
    estimated_budget = request.form.get('estimated_budget', 'Custom').strip()
    notes = request.form.get('notes', '').strip()

    if not client_name or not client_phone or not event_date or not venue_name:
        flash('Please fill out all required fields: Name, Phone, Event Date, and Venue.', 'error')
        return redirect(request.referrer or url_for('weddings'))

    try:
        guest_count = int(guest_count)
    except ValueError:
        guest_count = 50

    user_id = session.get('user_id')

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO wedding_bookings (destination_id, venue_name, client_name, client_email, client_phone, event_date, guest_count, package_type, estimated_budget, notes, status, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
    ''', (destination_id, venue_name, client_name, client_email, client_phone, event_date, guest_count, package_type, estimated_budget, notes, user_id))
    conn.commit()
    booking_id = cursor.lastrowid
    conn.close()

    flash(f'🎉 Congratulations! Your destination wedding inquiry for "{venue_name}" has been registered (Booking Ref #{booking_id}). Our Himalayan wedding concierge team will connect with you within 24 hours!', 'success')
    return redirect(request.referrer or url_for('weddings'))


@app.route('/admin/wedding-booking/<int:booking_id>/status', methods=['POST'])
@admin_required
def admin_wedding_booking_status(booking_id):
    new_status = request.form.get('status', 'Pending').strip()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE wedding_bookings SET status = ? WHERE id = ?', (new_status, booking_id))
    conn.commit()
    conn.close()
    flash(f'Wedding booking #{booking_id} status updated to "{new_status}".', 'success')
    return redirect(url_for('admin') + '#wedding_bookings')


@app.route('/admin/wedding-booking/<int:booking_id>/delete', methods=['POST'])
@admin_required
def admin_delete_wedding_booking(booking_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM wedding_bookings WHERE id = ?', (booking_id,))
    conn.commit()
    conn.close()
    flash(f'Wedding booking inquiry #{booking_id} has been permanently deleted.', 'success')
    return redirect(url_for('admin') + '#wedding_bookings')


# ================= ADMIN USER MANAGEMENT ACTIONS =================

@app.route('/admin/user/delete/<int:uid>', methods=['POST'])
@admin_required
def admin_delete_user(uid):
    if uid == session['user_id']:
        flash('You cannot delete your own admin account.', 'error')
        return redirect(url_for('admin'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT username FROM users WHERE id = ?', (uid,))
    row = cursor.fetchone()
    if row:
        cursor.execute('DELETE FROM users WHERE id = ?', (uid,))
        cursor.execute('DELETE FROM feedbacks WHERE user_id = ?', (uid,))
        conn.commit()
        flash(f'User "{row["username"]}" has been permanently deleted.', 'success')
    else:
        flash('User not found.', 'error')
    conn.close()
    return redirect(url_for('admin'))


@app.route('/admin/user/ban/<int:uid>', methods=['POST'])
@admin_required
def admin_ban_user(uid):
    if uid == session['user_id']:
        flash('You cannot ban your own account.', 'error')
        return redirect(url_for('admin'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT username, is_banned FROM users WHERE id = ?', (uid,))
    row = cursor.fetchone()
    if row:
        new_status = 0 if row['is_banned'] else 1
        cursor.execute('UPDATE users SET is_banned = ?, is_online = 0 WHERE id = ?', (new_status, uid))
        conn.commit()
        action = 'banned' if new_status else 'unbanned'
        flash(f'User "{row["username"]}" has been {action}.', 'success')
    conn.close()
    return redirect(url_for('admin'))


@app.route('/admin/user/promote/<int:uid>', methods=['POST'])
@admin_required
def admin_promote_user(uid):
    if uid == session['user_id']:
        flash('You cannot change your own role.', 'error')
        return redirect(url_for('admin'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT username, role FROM users WHERE id = ?', (uid,))
    row = cursor.fetchone()
    if row:
        new_role = 'user' if row['role'] == 'admin' else 'admin'
        cursor.execute('UPDATE users SET role = ? WHERE id = ?', (new_role, uid))
        conn.commit()
        flash(f'User "{row["username"]}" role changed to {new_role.upper()}.', 'success')
    conn.close()
    return redirect(url_for('admin'))


@app.route('/admin/user/reset-password/<int:uid>', methods=['POST'])
@admin_required
def admin_reset_password(uid):
    new_password = request.form.get('new_password', '').strip()
    if not new_password or len(new_password) < 6:
        flash('New password must be at least 6 characters.', 'error')
        return redirect(url_for('admin'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT username FROM users WHERE id = ?', (uid,))
    row = cursor.fetchone()
    if row:
        cursor.execute('UPDATE users SET password_hash = ? WHERE id = ?',
                       (generate_password_hash(new_password), uid))
        conn.commit()
        flash(f'Password for "{row["username"]}" has been reset.', 'success')
    conn.close()
    return redirect(url_for('admin'))


@app.route('/admin/feedback/delete/<int:fid>', methods=['POST'])
@admin_required
def admin_delete_feedback(fid):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM feedbacks WHERE id = ?', (fid,))
    conn.commit()
    conn.close()
    # Retrain model after feedback removal
    recommender.retrain_model()
    flash('Feedback deleted and ML model retrained.', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/ml/retrain', methods=['POST'])
@admin_required
def admin_retrain_ml():
    result = recommender.retrain_model()
    if result.get('retrain_success'):
        flash(f"ML model retrained successfully on {result['training_samples']} samples. R² = {result['model_accuracy']}", 'success')
    else:
        flash(f"Not enough feedback data to train yet (need at least 3 ratings).", 'warning')
    return redirect(url_for('admin'))


@app.route('/admin/analytics/reset', methods=['POST'])
@admin_required
def admin_reset_analytics():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE site_analytics SET metric_value = 0')
    conn.commit()
    conn.close()
    flash('Site analytics counters have been reset to zero.', 'success')
    return redirect(url_for('admin'))


# ================= ADMIN AUTH =================

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    # Already logged in as admin — go straight to dashboard
    if session.get('role') == 'admin' and 'user_id' in session:
        return redirect(url_for('admin'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()

        if user and user['role'] == 'admin' and check_password_hash(user['password_hash'], password):
            if user['is_banned']:
                conn.close()
                flash('This admin account has been suspended.', 'error')
                return redirect(url_for('admin_login'))

            cursor.execute(
                'UPDATE users SET is_online = 1, last_active = CURRENT_TIMESTAMP WHERE id = ?',
                (user['id'],)
            )
            conn.commit()
            conn.close()

            session['user_id']  = user['id']
            session['username'] = user['username']
            session['role']     = user['role']
            flash(f'Welcome, {user["username"]}! Admin session started.', 'success')
            return redirect(url_for('admin'))
        else:
            conn.close()
            flash('Invalid admin credentials. Access denied.', 'error')
            return redirect(url_for('admin_login'))

    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE users SET is_online = 0, last_active = CURRENT_TIMESTAMP WHERE id = ?',
            (session['user_id'],)
        )
        conn.commit()
        conn.close()
    session.clear()
    flash('You have been logged out of the admin panel.', 'info')
    return redirect(url_for('admin_login'))


# ================= ADMIN CONTENT MANAGEMENT =================

@app.route('/admin/toggle-content/<content_type>/<int:item_id>', methods=['POST'])
@admin_required
def admin_toggle_content(content_type, item_id):
    table_map = {
        'regions': 'regions',
        'foods': 'foods',
        'festivals': 'festivals',
        'weddings': 'wedding_destinations'
    }
    table = table_map.get(content_type)
    if not table:
        flash('Invalid content type.', 'error')
        return redirect(url_for('admin'))
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(f'UPDATE {table} SET is_published = CASE WHEN is_published = 1 THEN 0 ELSE 1 END WHERE id = ?', (item_id,))
    conn.commit()
    conn.close()
    flash(f'{content_type.capitalize()} status updated successfully.', 'success')
    return redirect(url_for('admin'))


# ================= REGIONS =================

@app.route('/regions')
def regions():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM regions WHERE is_published=1 ORDER BY id')
    all_regions = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return render_template('regions.html', regions=all_regions)

@app.route('/region/<slug>')
def region_detail(slug):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM regions WHERE slug=? AND is_published=1', (slug,))
    region = cursor.fetchone()
    if not region:
        flash('Region not found.', 'error')
        return redirect(url_for('regions'))
    region = dict(region)
    # Get destinations from recommender that match this region
    destinations = []
    region_keywords = {
        'garhwal': ['Kedarnath','Badrinath','Auli','Rishikesh','Haridwar','Chopta','Gangotri','Yamunotri','Uttarkashi','Devprayag','Tehri','Valley of Flowers','Har Ki Dun'],
        'kumaon': ['Nainital','Almora','Ranikhet','Mukteshwar','Bhimtal','Sattal','Jim Corbett','Kausani','Binsar','Munsiyari','Pithoragarh','Chaukori','Bageshwar','Ramgarh','Bhimtal','Champawat'],
        'jaunsar-bawar': ['Chakrata']
    }
    keywords = region_keywords.get(slug, [])
    all_dests = recommender.df.to_dict('records')
    for d in all_dests:
        if any(k.lower() in d['name'].lower() or k.lower() in str(d.get('location','')).lower() for k in keywords):
            d['activities'] = d.get('parsed_activities', [])
            destinations.append(d)
    conn.close()
    return render_template('region_detail.html', region=region, destinations=destinations)

# ================= FOOD =================

@app.route('/food')
def food():
    region_filter = request.args.get('region', '')
    conn = get_db()
    cursor = conn.cursor()
    if region_filter:
        cursor.execute('SELECT * FROM foods WHERE is_published=1 AND region LIKE ? ORDER BY id', (f'%{region_filter}%',))
    else:
        cursor.execute('SELECT * FROM foods WHERE is_published=1 ORDER BY id')
    dishes = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return render_template('food.html', dishes=dishes, region_filter=region_filter)

@app.route('/food/<int:food_id>')
def food_detail(food_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM foods WHERE id=? AND is_published=1', (food_id,))
    dish = cursor.fetchone()
    if not dish:
        flash('Dish not found.', 'error')
        return redirect(url_for('food'))
    dish = dict(dish)
    # Related dishes from same region
    cursor.execute('SELECT * FROM foods WHERE is_published=1 AND id!=? AND region LIKE ? LIMIT 3', (food_id, f'%{dish["region"].split("/")[0].strip()}%'))
    related = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return render_template('food_detail.html', dish=dish, related=related)

# ================= FESTIVALS =================

@app.route('/festivals')
def festivals():
    month_filter = request.args.get('month', '')
    region_filter = request.args.get('region', '')
    conn = get_db()
    cursor = conn.cursor()
    query = 'SELECT * FROM festivals WHERE is_published=1'
    params = []
    if month_filter:
        query += ' AND month LIKE ?'
        params.append(f'%{month_filter}%')
    if region_filter:
        query += ' AND region LIKE ?'
        params.append(f'%{region_filter}%')
    query += ' ORDER BY id'
    cursor.execute(query, params)
    all_festivals = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return render_template('festivals.html', festivals=all_festivals, month_filter=month_filter, region_filter=region_filter)

@app.route('/festival/<int:festival_id>')
def festival_detail(festival_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM festivals WHERE id=? AND is_published=1', (festival_id,))
    festival = cursor.fetchone()
    if not festival:
        flash('Festival not found.', 'error')
        return redirect(url_for('festivals'))
    festival = dict(festival)
    cursor.execute('SELECT * FROM festivals WHERE is_published=1 AND id!=? AND region LIKE ? LIMIT 3', (festival_id, f'%{festival["region"].split("/")[0].strip()}%'))
    related = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return render_template('festival_detail.html', festival=festival, related=related)

# ================= WEDDINGS =================

@app.route('/weddings')
def weddings():
    season_filter = request.args.get('season', '')
    conn = get_db()
    cursor = conn.cursor()
    if season_filter:
        cursor.execute('SELECT * FROM wedding_destinations WHERE is_published=1 AND best_season LIKE ? ORDER BY id', (f'%{season_filter}%',))
    else:
        cursor.execute('SELECT * FROM wedding_destinations WHERE is_published=1 ORDER BY id')
    venues = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return render_template('weddings.html', venues=venues, season_filter=season_filter)

@app.route('/wedding/<int:wedding_id>')
def wedding_detail(wedding_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM wedding_destinations WHERE id=? AND is_published=1', (wedding_id,))
    venue = cursor.fetchone()
    if not venue:
        flash('Wedding destination not found.', 'error')
        return redirect(url_for('weddings'))
    venue = dict(venue)
    cursor.execute('SELECT * FROM wedding_destinations WHERE is_published=1 AND id!=? LIMIT 3', (wedding_id,))
    related = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return render_template('wedding_detail.html', venue=venue, related=related)

# ================= TRAVEL BY INTEREST =================

@app.route('/interest/<slug>')
def travel_interest(slug):
    interest_map = {
        'pilgrimage': {'label': 'Spiritual & Pilgrimage', 'icon': '🛕', 'interests': ['religious'], 'desc': 'Sacred temples, holy rivers, Char Dham circuit and ancient shrines of Uttarakhand.'},
        'adventure': {'label': 'Adventure & Trekking', 'icon': '🧗', 'interests': ['adventure'], 'desc': 'River rafting, high-altitude treks, skiing, bungee jumping and mountain expeditions.'},
        'wildlife': {'label': 'Nature & Wildlife', 'icon': '🐅', 'interests': ['wildlife', 'nature'], 'desc': 'Jim Corbett, Rajaji, Binsar and rich Himalayan biodiversity.'},
        'food': {'label': 'Food & Culinary Tourism', 'icon': '🍛', 'interests': ['peace'], 'desc': 'Garhwali and Kumaoni traditional cuisine, local markets and mountain flavours.'},
        'culture': {'label': 'Culture & Heritage', 'icon': '🎭', 'interests': ['religious', 'peace'], 'desc': 'Ancient temples, folk traditions, Kumaoni Holi, Garhwali dance and living heritage.'},
        'snow': {'label': 'Snow & Winter', 'icon': '❄️', 'interests': ['snow', 'adventure'], 'desc': 'Auli skiing, Chopta snow treks and winter Himalayan landscapes.'},
        'wellness': {'label': 'Yoga & Wellness', 'icon': '🧘', 'interests': ['peace'], 'desc': 'Rishikesh yoga ashrams, meditation retreats and Himalayan wellness experiences.'},
        'nature': {'label': 'Nature & Scenic', 'icon': '🌲', 'interests': ['nature'], 'desc': 'Valley of Flowers, Chopta meadows, Sattal lakes and Himalayan panoramas.'},
        'family': {'label': 'Family Holidays', 'icon': '👨‍👩‍👧', 'interests': ['peace', 'nature'], 'desc': 'Child-friendly hill stations, lakes, safe treks and engaging nature experiences.'},
        'photography': {'label': 'Photography & Scenic', 'icon': '📷', 'interests': ['nature', 'snow'], 'desc': 'Dramatic Himalayan peaks, rhododendron forests, glacial lakes and golden hour landscapes.'},
        'village': {'label': 'Village & Rural Tourism', 'icon': '🏡', 'interests': ['peace', 'nature'], 'desc': 'Authentic mountain village life, homestays, organic farms and traditional crafts.'},
        'romance': {'label': 'Romantic Getaways', 'icon': '💑', 'interests': ['peace', 'nature'], 'desc': 'Lakeside retreats, mountain-view properties, and intimate hill-station escapes.'},
    }
    interest_info = interest_map.get(slug)
    if not interest_info:
        flash('Interest category not found.', 'error')
        return redirect(url_for('index'))
    # Pull recommendations using first matching interest
    user_prefs = {
        'budget': 8000, 'days': 3,
        'travelType': 'couple' if slug == 'romance' else 'solo',
        'season': 'summer', 'interest': interest_info['interests'][0],
        'nature': 5 if 'nature' in interest_info['interests'] else 2,
        'adventure': 5 if 'adventure' in interest_info['interests'] else 2,
        'snow': 5 if 'snow' in interest_info['interests'] else 1,
        'religious': 5 if 'religious' in interest_info['interests'] else 1,
        'wildlife': 5 if 'wildlife' in interest_info['interests'] else 1,
        'peace': 5 if 'peace' in interest_info['interests'] else 2,
    }
    destinations = recommender.recommend(user_prefs, top_n=6)
    return render_template('interest.html', interest=interest_info, destinations=destinations, slug=slug)


# ---------------------------------------------------------
# Report Download Routes
# ---------------------------------------------------------
@app.route('/download/report/pdf')
def download_report_pdf():
    pdf_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'Uttarakhand_Tourism_Final_Project_Report.pdf')
    if os.path.exists(pdf_path):
        return send_file(pdf_path, as_attachment=True, download_name='Uttarakhand_Tourism_Final_Project_Report.pdf')
    flash('PDF report is not available.', 'error')
    return redirect(url_for('home'))

@app.route('/download/report/docx')
def download_report_docx():
    docx_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'Uttarakhand_Tourism_Final_Project_Report.docx')
    if os.path.exists(docx_path):
        return send_file(docx_path, as_attachment=True, download_name='Uttarakhand_Tourism_Final_Project_Report.docx')
    flash('DOCX report is not available.', 'error')
    return redirect(url_for('home'))

@app.route('/download/appendix/pdf')
def download_appendix_pdf():
    pdf_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'Uttarakhand_Tourism_Appendix.pdf')
    if os.path.exists(pdf_path):
        return send_file(pdf_path, as_attachment=True, download_name='Uttarakhand_Tourism_Appendix.pdf')
    flash('PDF appendix is not available.', 'error')
    return redirect(url_for('home'))

@app.route('/download/appendix/docx')
def download_appendix_docx():
    docx_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'Uttarakhand_Tourism_Appendix.docx')
    if os.path.exists(docx_path):
        return send_file(docx_path, as_attachment=True, download_name='Uttarakhand_Tourism_Appendix.docx')
    flash('DOCX appendix is not available.', 'error')
    return redirect(url_for('home'))


if __name__ == '__main__':
    print('Starting Uttarakhand Tourism ML Recommender on http://127.0.0.1:5000')
    app.run(debug=True, port=5000)