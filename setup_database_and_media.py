import sqlite3
import os
import ssl
import urllib.request
import json
import shutil

ctx = ssl._create_unverified_context()
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 UttarakhandTourism/2.0'
}

# 1. Ensure directories exist
for folder in ['chardham', 'temples', 'adventure', 'wildlife', 'stadiums']:
    os.makedirs(os.path.join('static', 'images', folder), exist_ok=True)

# 2. Curated reliable image URLs with local fallbacks
image_downloads = {
    # Char Dham
    'static/images/chardham/yamunotri.jpg': 'https://images.unsplash.com/photo-1544735716-392fe2489ffa?auto=format&fit=crop&w=800&q=80',
    'static/images/chardham/gangotri.jpg': 'https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=800&q=80',
    'static/images/chardham/badrinath.jpg': 'https://images.unsplash.com/photo-1596401057633-54a8fe8ef647?auto=format&fit=crop&w=800&q=80',
    'static/images/chardham/kedarnath.jpg': 'https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=800&q=80',
    
    # Temples
    'static/images/temples/tungnath.jpg': 'https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=800&q=80',
    'static/images/temples/golu_devta.jpg': 'https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=800&q=80',
    'static/images/temples/kainchi_dham.jpg': 'https://images.unsplash.com/photo-1507692049790-de58290a4334?auto=format&fit=crop&w=800&q=80',
    'static/images/temples/naina_devi.jpg': 'https://images.unsplash.com/photo-1585938389612-a552a28d6914?auto=format&fit=crop&w=800&q=80',
    'static/images/temples/devprayag_sangam.jpg': 'https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=800&q=80',
    'static/images/temples/rudraprayag_sangam.jpg': 'https://images.unsplash.com/photo-1433086966358-54859d0ed716?auto=format&fit=crop&w=800&q=80',
    'static/images/temples/dhari_devi.jpg': 'https://images.unsplash.com/photo-1472214103451-9374bd1c798e?auto=format&fit=crop&w=800&q=80',
    'static/images/temples/jageshwar.jpg': 'https://images.unsplash.com/photo-1448375240586-882707db888b?auto=format&fit=crop&w=800&q=80',
    'static/images/temples/kasar_devi.jpg': 'https://images.unsplash.com/photo-1518495973542-4542c06a5843?auto=format&fit=crop&w=800&q=80',
    
    # Adventure & Off-Roading
    'static/images/adventure/mana_pass_4x4.jpg': 'https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?auto=format&fit=crop&w=800&q=80',
    'static/images/adventure/niti_valley.jpg': 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?auto=format&fit=crop&w=800&q=80',
    'static/images/adventure/george_everest_drive.jpg': 'https://images.unsplash.com/photo-1544620347-c4fd4a3d5957?auto=format&fit=crop&w=800&q=80',
    'static/images/adventure/rishikesh_mana_biking.jpg': 'https://images.unsplash.com/photo-1558981806-ec527fa84c39?auto=format&fit=crop&w=800&q=80',
    'static/images/adventure/kumaon_bike_circuit.jpg': 'https://images.unsplash.com/photo-1558981403-c5f9899a28bc?auto=format&fit=crop&w=800&q=80',
    'static/images/adventure/kedarkantha_trek.jpg': 'https://images.unsplash.com/photo-1486870591958-9b9d0d1dda99?auto=format&fit=crop&w=800&q=80',
    'static/images/adventure/valley_of_flowers_trek.jpg': 'https://images.unsplash.com/photo-1508873696983-2df5703bc20d?auto=format&fit=crop&w=800&q=80',
    'static/images/adventure/har_ki_dun_trek.jpg': 'https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=800&q=80',
    
    # Wildlife & Zoos
    'static/images/wildlife/corbett_park.jpg': 'https://images.unsplash.com/photo-1561731216-c3a4d99437d5?auto=format&fit=crop&w=800&q=80',
    'static/images/wildlife/rajaji_park.jpg': 'https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80',
    'static/images/wildlife/binsar_wildlife.jpg': 'https://images.unsplash.com/photo-1448375240586-882707db888b?auto=format&fit=crop&w=800&q=80',
    'static/images/wildlife/nainital_zoo.jpg': 'https://images.unsplash.com/photo-1546182990-dffeafbe841d?auto=format&fit=crop&w=800&q=80',
    'static/images/wildlife/dehradun_zoo.jpg': 'https://images.unsplash.com/photo-1484406566174-9da000fda645?auto=format&fit=crop&w=800&q=80',
    'static/images/wildlife/fri_museum.jpg': 'https://images.unsplash.com/photo-1513694203232-719a280e022f?auto=format&fit=crop&w=800&q=80',
    
    # Stadiums
    'static/images/stadiums/rajiv_gandhi_stadium.jpg': 'https://images.unsplash.com/photo-1540747913346-19e32dc3e97e?auto=format&fit=crop&w=800&q=80',
    'static/images/stadiums/indira_gandhi_stadium.jpg': 'https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=800&q=80',
    'static/images/stadiums/ransi_stadium.jpg': 'https://images.unsplash.com/photo-1470246973918-29a93221c455?auto=format&fit=crop&w=800&q=80',
}

# Download any missing files
print("Downloading media assets...")
fallback_img = 'static/images/foods/kafuli.jpg'
for local_path, url in image_downloads.items():
    if not os.path.exists(local_path) or os.path.getsize(local_path) < 1000:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, context=ctx, timeout=8) as resp:
                data = resp.read()
                with open(local_path, 'wb') as f:
                    f.write(data)
            print(f"Downloaded: {local_path} ({len(data)} bytes)")
        except Exception as e:
            print(f"Failed {local_path}: {e}, using local fallback")
            if os.path.exists(fallback_img):
                shutil.copyfile(fallback_img, local_path)

print("Media assets ready.")

# 3. Connect to tourism.db and migrate schema
conn = sqlite3.connect('tourism.db')
c = conn.cursor()

# Check and update foods table columns
c.execute("PRAGMA table_info(foods)")
existing_cols = [row[1] for row in c.fetchall()]

new_cols = [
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
]

for col_name, col_type in new_cols:
    if col_name not in existing_cols:
        try:
            c.execute(f"ALTER TABLE foods ADD COLUMN {col_name} {col_type}")
            print(f"Added column {col_name} to foods table.")
        except Exception as e:
            print(f"Col {col_name} alter notice:", e)

# Rich Food Updates with verified nutritional facts, sugar levels, eateries, and Google Maps pins
foods_rich_data = {
    'Kafuli': {
        'eatery_name': 'Garhwali Bhojanalaya & Local Homestays',
        'eatery_location': 'Badrinath Marg, Srinagar Garhwal & Pauri',
        'destination_link': 'https://maps.google.com/?q=Srinagar+Garhwal+Uttarakhand+Kafuli',
        'distance_km': '135 km from Dehradun / 105 km from Rishikesh',
        'calories': 210, 'protein': 8.5, 'carbs': 19.0, 'fats': 11.2, 'fiber': 6.8,
        'sugar_level': 'Zero Added Sugar (Diabetic-Friendly & Low Glycemic Index)'
    },
    'Phaanu': {
        'eatery_name': 'Himalayan Rasoi & Highway Dhabas',
        'eatery_location': 'Chamba, Tehri Garhwal & Joshimath Route',
        'destination_link': 'https://maps.google.com/?q=Chamba+Tehri+Garhwal+Uttarakhand',
        'distance_km': '85 km from Rishikesh / 110 km from Dehradun',
        'calories': 285, 'protein': 16.5, 'carbs': 33.0, 'fats': 9.0, 'fiber': 8.4,
        'sugar_level': 'Zero Added Sugar (Rich in Slow-Burning Complex Carbs & Protein)'
    },
    'Chainsoo': {
        'eatery_name': 'Bhagirathi Pahadi Dhaba',
        'eatery_location': 'Uttarkashi Market & Gangotri Pilgrim Route',
        'destination_link': 'https://maps.google.com/?q=Uttarkashi+Bhojanalaya+Uttarakhand',
        'distance_km': '145 km from Dehradun / 155 km from Rishikesh',
        'calories': 310, 'protein': 18.2, 'carbs': 36.5, 'fats': 10.5, 'fiber': 9.1,
        'sugar_level': 'Zero Added Sugar (High Fiber, Iron & Protein Superfood)'
    },
    'Jhangora Ki Kheer': {
        'eatery_name': 'Pahadi Zaika Heritage Restaurant',
        'eatery_location': 'Kausani Tea Estate & Almora Heritage Stalls',
        'destination_link': 'https://maps.google.com/?q=Kausani+Almora+Uttarakhand',
        'distance_km': '380 km from Dehradun / 45 km from Almora',
        'calories': 245, 'protein': 5.8, 'carbs': 38.0, 'fats': 7.5, 'fiber': 3.2,
        'sugar_level': 'Low Glycemic Index (Prepared with Natural Barnyard Millet & Unrefined Jaggery/Honey)'
    },
    'Aloo Ke Gutke': {
        'eatery_name': 'Mohan\'s Cafe & The Mall Road Kumaoni Stalls',
        'eatery_location': 'Lala Bazaar & Mall Road, Almora',
        'destination_link': 'https://maps.google.com/?q=Mall+Road+Almora+Uttarakhand',
        'distance_km': '360 km from Dehradun / 65 km from Kathgodam',
        'calories': 195, 'protein': 3.5, 'carbs': 28.0, 'fats': 8.2, 'fiber': 4.5,
        'sugar_level': 'Low Sugar (Savory Spiced Mountain Potato with Jakhiya Seeds)'
    },
    'Bhatt Ki Churkani': {
        'eatery_name': 'Kasar Rainbow Cafe & KMVN Rasoi',
        'eatery_location': 'Kasar Devi Ridge & Bageshwar Bazaar',
        'destination_link': 'https://maps.google.com/?q=Kasar+Devi+Almora+Uttarakhand',
        'distance_km': '368 km from Dehradun / 8 km from Almora',
        'calories': 295, 'protein': 22.4, 'carbs': 27.0, 'fats': 10.8, 'fiber': 10.2,
        'sugar_level': 'Zero Added Sugar (Black Soybean Powerhouse, Ideal for Diabetics & Gym Goers)'
    },
    'Dubuk': {
        'eatery_name': 'Gahat Traditional Rasoi',
        'eatery_location': 'Pithoragarh Old Town & Bageshwar Sangam Market',
        'destination_link': 'https://maps.google.com/?q=Bageshwar+Uttarakhand+Food',
        'distance_km': '420 km from Dehradun / 150 km from Kathgodam',
        'calories': 235, 'protein': 14.8, 'carbs': 31.0, 'fats': 6.2, 'fiber': 7.6,
        'sugar_level': 'Zero Added Sugar (Horse Gram Gahat - Clinically Renowned for Kidney Health)'
    },
    'Bal Mithai': {
        'eatery_name': 'Khim Singh Mohan Singh Rautela (Estd. 1865)',
        'eatery_location': 'Paltan Bazaar / Lala Bazaar, Almora',
        'destination_link': 'https://maps.google.com/?q=Khim+Singh+Mohan+Singh+Rautela+Almora',
        'distance_km': '360 km from Dehradun / 65 km from Kathgodam',
        'calories': 385, 'protein': 8.2, 'carbs': 59.0, 'fats': 14.0, 'fiber': 0.8,
        'sugar_level': 'High Sugar (Iconic Mountain Delicacy - Slow-roasted condensed milk fudge coated in sugar balls)'
    },
    'Singori': {
        'eatery_name': 'Mohan Sweets & Local Kumaoni Halwais',
        'eatery_location': 'Bageshwar Market & Almora',
        'destination_link': 'https://maps.google.com/?q=Bageshwar+Market+Uttarakhand',
        'distance_km': '410 km from Dehradun / 70 km from Almora',
        'calories': 325, 'protein': 7.0, 'carbs': 44.0, 'fats': 13.5, 'fiber': 2.1,
        'sugar_level': 'Moderate Sugar (Artisanal Khoya & Grated Coconut wrapped in aromatic wild Maalu leaf)'
    },
    'Arsa': {
        'eatery_name': 'Uttarakhand Traditional Sweet Center',
        'eatery_location': 'Kotdwar, Pauri & Srinagar Garhwal',
        'destination_link': 'https://maps.google.com/?q=Pauri+Garhwal+Uttarakhand',
        'distance_km': '150 km from Dehradun / 110 km from Rishikesh',
        'calories': 345, 'protein': 4.2, 'carbs': 54.0, 'fats': 13.0, 'fiber': 1.6,
        'sugar_level': 'Unrefined Natural Sugar (Handmade with Himalayan Red Rice Flour & Pure Sugarcane Jaggery)'
    }
}

for fname, fvals in foods_rich_data.items():
    c.execute('''
        UPDATE foods SET
            eatery_name = ?,
            eatery_location = ?,
            destination_link = ?,
            distance_km = ?,
            calories = ?,
            protein = ?,
            carbs = ?,
            fats = ?,
            fiber = ?,
            sugar_level = ?
        WHERE name = ?
    ''', (
        fvals['eatery_name'], fvals['eatery_location'], fvals['destination_link'],
        fvals['distance_km'], fvals['calories'], fvals['protein'], fvals['carbs'],
        fvals['fats'], fvals['fiber'], fvals['sugar_level'], fname
    ))
print("Foods table updated with nutrition, sugar levels, eateries, and maps links.")

# 4. Create Temples Table
c.execute('''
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

temples_data = [
    (
        'Tungnath Mahadev Temple',
        'Lord Shiva (Third Kedar)',
        'Rudraprayag',
        'Chopta, Garhwal Himalayas',
        '210 km from Rishikesh + 4 km scenic trek from Chopta',
        '3,680 meters (12,073 ft) - World\'s Highest Shiva Temple',
        'Built over 1,000 years ago by the Pandavas; the highest among the sacred Panch Kedar temples where Lord Shiva\'s arms (bahu) are worshipped. Offers a breathtaking panoramic view of Chaukhamba and Nanda Devi peaks.',
        'May to November (Closed during heavy winter snow; deity moves to Makkumath)',
        'https://maps.google.com/?q=Tungnath+Temple+Chopta+Uttarakhand',
        '/static/images/temples/tungnath.jpg'
    ),
    (
        'Chitai Golu Devta Temple',
        'Golu Devta (God of Justice / Avatar of Shiva)',
        'Almora',
        'Chitai, 8 km from Almora City',
        '360 km from Dehradun / 8 km from Almora / 88 km from Kathgodam',
        '1,950 meters (6,398 ft)',
        'Known as the Temple of Five Hundred Bells and the Court of Supreme Justice. Devotees write legal petitions on stamp paper and tie brass bells of all sizes when their wishes and court litigations are resolved.',
        'All Year Round (Grand celebrations during Navratri and Chaitra)',
        'https://maps.google.com/?q=Chitai+Golu+Devta+Temple+Almora',
        '/static/images/temples/golu_devta.jpg'
    ),
    (
        'Kainchi Dham Ashram (Neem Karoli Baba)',
        'Lord Hanuman & Maharaj-ji Neem Karoli Baba',
        'Nainital',
        'Kainchi Village, Bhowali-Almora Highway (NH 109)',
        '290 km from Dehradun / 18 km from Nainital / 38 km from Kathgodam',
        '1,400 meters (4,593 ft)',
        'World-famous spiritual sanctuary established in 1962 by Neem Karoli Baba. Attracted global visionaries including Steve Jobs, Mark Zuckerberg, and Julia Roberts seeking spiritual direction and clarity.',
        'Year-round; Annual Bhandara on June 15 attracts over 100,000 pilgrims',
        'https://maps.google.com/?q=Kainchi+Dham+Neem+Karoli+Baba+Ashram+Nainital',
        '/static/images/temples/kainchi_dham.jpg'
    ),
    (
        'Maa Naina Devi Shaktipeeth',
        'Goddess Naina Devi (Avatar of Sati / Parvati)',
        'Nainital',
        'Northern Shore of Emerald Naini Lake, Nainital',
        '280 km from Dehradun / 1 km from Nainital Mall / 35 km from Kathgodam',
        '2,084 meters (6,837 ft)',
        'One of the 51 sacred Shaktipeeths where the eyes (Naina) of Goddess Sati fell while Lord Shiva performed the Tandava. Beautiful stone shrine overlooking the shimmering lake waters.',
        'March to June and September to November (Nanda Ashtami festival is celebrated with great pomp)',
        'https://maps.google.com/?q=Naina+Devi+Temple+Nainital+Uttarakhand',
        '/static/images/temples/naina_devi.jpg'
    ),
    (
        'Devprayag Sangam & Raghunathji Temple',
        'Confluence of Holy Bhagirathi & Alaknanda Rivers',
        'Tehri Garhwal',
        'Devprayag Town, Badrinath Highway',
        '70 km from Rishikesh / 115 km from Dehradun',
        '618 meters (2,027 ft)',
        'The paramount sacred confluence of India where the turbulent Alaknanda and calm turquoise Bhagirathi unite to form the Holy River Ganga. Home to the ancient Raghunathji stone temple.',
        'September to May (Ideal weather and clear river colors)',
        'https://maps.google.com/?q=Devprayag+Sangam+Ghat+Uttarakhand',
        '/static/images/temples/devprayag_sangam.jpg'
    ),
    (
        'Rudraprayag Sangam & Chamunda Devi',
        'Confluence of Holy Alaknanda & Mandakini Rivers',
        'Rudraprayag',
        'Rudraprayag Town, Kedarnath-Badrinath Junction',
        '140 km from Rishikesh / 180 km from Dehradun',
        '895 meters (2,936 ft)',
        'Named after Lord Shiva\'s Rudra avatar, where the fierce Alaknanda meets the emerald Mandakini arriving from Kedarnath. The celestial Narada Muni was blessed with music mastery here.',
        'All Year Round (Gateway to both Kedarnath and Badrinath)',
        'https://maps.google.com/?q=Rudraprayag+Sangam+Uttarakhand',
        '/static/images/temples/rudraprayag_sangam.jpg'
    ),
    (
        'Maa Dhari Devi Temple',
        'Maa Dhari Devi (Guardian Deity of Uttarakhand)',
        'Pauri / Srinagar Garhwal',
        'Kalyasaur, on the banks of Alaknanda River, NH 07',
        '135 km from Rishikesh / 175 km from Dehradun / 15 km from Srinagar',
        '560 meters (1,837 ft)',
        'The supreme guardian deity and protector of the Char Dham yatra. The upper half of Goddess Kali\'s idol is enshrined here; legend says the deity changes appearance from a young girl to a woman to an old grandmother through the day.',
        'Open all year round; heavily visited during Navratri and Char Dham season',
        'https://maps.google.com/?q=Dhari+Devi+Temple+Kalyasaur+Uttarakhand',
        '/static/images/temples/dhari_devi.jpg'
    ),
    (
        'Jageshwar Dham (Valley of 124 Stone Temples)',
        'Lord Shiva (Tarun Jageshwar)',
        'Almora',
        'Jageshwar Valley, surrounded by dense Deodar forest',
        '380 km from Dehradun / 36 km from Almora / 120 km from Kathgodam',
        '1,870 meters (6,135 ft)',
        'An architectural masterpiece consisting of 124 9th-to-13th century stone temples clustered in a narrow forested Himalayan ravine. Celebrated as the origin of the sacred Linga worship tradition in Shaivism.',
        'April to June and September to November (Monsoon Maha Shivratri Fair in Shravan)',
        'https://maps.google.com/?q=Jageshwar+Dham+Almora+Uttarakhand',
        '/static/images/temples/jageshwar.jpg'
    ),
    (
        'Kasar Devi Temple (Crank\'s Ridge)',
        'Goddess Durga / Kasar Devi',
        'Almora',
        'Kasar Devi Hilltop, Almora-Bageshwar Highway',
        '365 km from Dehradun / 9 km from Almora / 95 km from Kathgodam',
        '2,116 meters (6,942 ft)',
        'Situated on a high geomagnetic radiation belt (Van Allen Belt) recognized by NASA. Revered for deep spiritual vibrations that drew Swami Vivekananda, Lama Govinda, Bob Dylan, and Beat Generation poets.',
        'September to June (Spectacular sunset views over the 300-km Himalayan snow range)',
        'https://maps.google.com/?q=Kasar+Devi+Temple+Almora+Uttarakhand',
        '/static/images/temples/kasar_devi.jpg'
    )
]

for t in temples_data:
    c.execute('''
        INSERT OR REPLACE INTO temples
        (name, deity, district, location, distance_km, altitude, significance, best_time, map_url, image)
        VALUES (?,?,?,?,?,?,?,?,?,?)
    ''', t)

# 5. Create Char Dham Table
c.execute('''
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

char_dham_data = [
    (
        'Yamunotri Dham',
        'Goddess Yamuna & Surya Dev',
        'Uttarkashi',
        'Western Garhwal Himalayas, Bandarpunch Peak',
        '210 km from Dehradun to Janki Chatti base + 6 km mountain trek',
        '3,293 meters (10,804 ft)',
        'May to November (Opens on Akshaya Tritiya, closes on Bhai Dooj)',
        'Dehradun -> Barkot -> Janki Chatti (Drive) -> 6 km paved scenic mountain trek to Temple',
        'The first stop of the sacred Char Dham Yatra. Devotees cook rice and potatoes in the boiling water of Surya Kund hot springs as blessed prasadam and bathe in the thermal Divya Shila.',
        'https://maps.google.com/?q=Yamunotri+Temple+Uttarkashi+Uttarakhand',
        '/static/images/chardham/yamunotri.jpg'
    ),
    (
        'Gangotri Dham',
        'Goddess Ganga & Lord Shiva',
        'Uttarkashi',
        'Banks of Bhagirathi River, Greater Himalayas',
        '240 km from Dehradun / 285 km from Rishikesh (Direct motorable road)',
        '3,100 meters (10,170 ft)',
        'May to November (Opens on Akshaya Tritiya, closes on Diwali)',
        'Dehradun -> Uttarkashi -> Harsil Valley -> Gangotri (Scenic high mountain highway)',
        'The sacred seat where River Ganga descended to Earth when King Bhagiratha meditated. Encircled by snow-capped peaks and deodar forests, it is also the launchpad for the Gaumukh glacier and Tapovan treks.',
        'https://maps.google.com/?q=Gangotri+Temple+Uttarkashi+Uttarakhand',
        '/static/images/chardham/gangotri.jpg'
    ),
    (
        'Kedarnath Dham',
        'Lord Shiva (Supreme Jyotirlinga)',
        'Rudraprayag',
        'Mandakini River Valley, Kedarnath Peak',
        '220 km from Rishikesh to Gaurikund + 16 km mountain trek (or helicopter from Phata/Guptkashi)',
        '3,583 meters (11,755 ft)',
        'May to November (Opens around Akshaya Tritiya, closes after Diwali)',
        'Rishikesh -> Devprayag -> Rudraprayag -> Guptkashi -> Sonprayag -> Gaurikund -> 16 km Trek to Temple',
        'One of the 12 sacred Jyotirlingas and the heart of Panch Kedar. Surrounded by towering glacial peaks, this ancient 8th-century stone temple withstood the historic 2013 floods protected by the miraculous Bhim Shila rock.',
        'https://maps.google.com/?q=Kedarnath+Temple+Rudraprayag+Uttarakhand',
        '/static/images/chardham/kedarnath.jpg'
    ),
    (
        'Badrinath Dham',
        'Lord Badri Vishal (Lord Vishnu / Narayana)',
        'Chamoli',
        'Between Nar and Narayana mountain ranges on the Alaknanda',
        '295 km from Rishikesh / 340 km from Dehradun (Fully motorable highway)',
        '3,133 meters (10,279 ft)',
        'May to November (Opens in May, closes on Vijayadashami/Bhatridwitiya in late autumn)',
        'Rishikesh -> Devprayag -> Srinagar -> Rudraprayag -> Karnaprayag -> Joshimath -> Badrinath',
        'The paramount shrine among both the All-India Char Dham and the Chota Char Dham. Pilgrims take a purifying bath in the natural thermal Tapt Kund before darshan of the black Saligram stone idol of Badri Narayan.',
        'https://maps.google.com/?q=Badrinath+Temple+Chamoli+Uttarakhand',
        '/static/images/chardham/badrinath.jpg'
    )
]

for cd in char_dham_data:
    c.execute('''
        INSERT OR REPLACE INTO char_dham
        (name, deity, district, location, distance_km, altitude, opening_months, route_summary, significance, map_url, image)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
    ''', cd)

# 6. Create Adventure Routes Table (Bikers, Cars, Off-roading, Treks)
c.execute('''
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

adventure_data = [
    (
        'Mana Pass 4x4 Extreme Off-Road Expedition',
        'Off-Road 4x4 & High Altitude Expedition',
        'Chamoli',
        'Mana Village (3 km from Badrinath)',
        '50 km off-road route / 345 km from Rishikesh base',
        '1–2 Days (Special ILP army permit required)',
        'Extreme / Expert 4x4 Only',
        '5,632 meters (18,477 ft) - One of Highest Motorable Passes on Earth',
        'The ultimate holy grail for four-wheel off-road drivers in the world. Ascends from the ancient village of Mana through rocky moraines and military terrain along the Tibetan border to Deo Tal glacial lake.',
        'Deo Tal sacred lake, Saraswati river canyon, jagged Himalayan borders, high-altitude alpine moonscapes.',
        'https://maps.google.com/?q=Mana+Pass+Uttarakhand+India',
        '/static/images/adventure/mana_pass_4x4.jpg'
    ),
    (
        'Niti Valley 4x4 Border & Expedition Trail',
        'Off-Road 4x4 & Adventure Driving',
        'Chamoli',
        'Joshimath',
        '88 km mountain drive / 330 km from Rishikesh',
        '2 Days',
        'Challenging Mountain Trail',
        '3,600 meters (11,811 ft)',
        'A spellbinding trans-Himalayan gorge journey following the Dhauliganga river past Malari village with stone houses, carved cliffs, and barren border landscapes leading to the last Indian outpost of Niti.',
        'Malari wooden heritage houses, dramatic vertical canyon roads, Dhauliganga roaring riverbeds, border wilderness.',
        'https://maps.google.com/?q=Niti+Valley+Chamoli+Uttarakhand',
        '/static/images/adventure/niti_valley.jpg'
    ),
    (
        'George Everest Off-Road Dirt Track & Mountain Drive',
        'Car Off-Road & Scenic Bikers Track',
        'Dehradun',
        'Mussoorie / Hathipaon',
        '35 km from Dehradun city / 8 km from Mussoorie Mall',
        'Half Day / 1 Day',
        'Moderate Dirt Track',
        '2,050 meters (6,725 ft)',
        'Rugged dirt track winding through dense oak forests to Sir George Everest’s historic colonial laboratory. Features panoramic ridgeline views of the snow-capped Himalayas on one side and the sprawling Doon Valley on the other.',
        'Hathipaon forest curves, Everest summit viewpoint, Benog wildlife sanctuary trails, sunset cliff points.',
        'https://maps.google.com/?q=Sir+George+Everest+House+Mussoorie',
        '/static/images/adventure/george_everest_drive.jpg'
    ),
    (
        'Rishikesh to Mana Himalayan Biking Highway (NH 07 / 58)',
        'Bikers Touring & Motorcycling Circuit',
        'Dehradun, Tehri, Rudraprayag, Chamoli',
        'Rishikesh (Laxman Jhula)',
        '320 km one-way epic riding route',
        '3–5 Days',
        'High Endurance Motorbiking',
        '3,133 meters (Badrinath) to 3,200 meters (Mana)',
        'India’s most celebrated motorcycle journey after Ladakh: riding from the subtropical Ganga river plains through five holy river confluences (Panch Prayags), roaring mountain gorges, and high Himalayan switchbacks.',
        'Devprayag view, Rudraprayag gorge, Joshimath hairpin climbs, riding across Mana "India\'s First Village".',
        'https://maps.google.com/?q=Rishikesh+to+Badrinath+Highway+Uttarakhand',
        '/static/images/adventure/rishikesh_mana_biking.jpg'
    ),
    (
        'Kumaon Ridge Motorbike Circuit',
        'Bikers Route & Twisty Mountain Tour',
        'Nainital, Almora, Bageshwar, Pithoragarh',
        'Kathgodam Railhead',
        '290 km circuit ride',
        '4–6 Days',
        'Moderate to Challenging Curves',
        '2,200 meters (Munsiyari base 2,298m)',
        'A motorcyclist\'s dream through the pine-clad roads of Kumaon: weaving through Nainital\'s lakes, Almora\'s cobblestone ridges, the tea estates of Kausani, and on to the dramatic base of the Panchachuli peaks.',
        'Bhimtal lake road, Kasar Devi curves, Kausani Himalayan panoramic balcony, Birthi waterfall switchbacks.',
        'https://maps.google.com/?q=Kathgodam+to+Kausani+Uttarakhand',
        '/static/images/adventure/kumaon_bike_circuit.jpg'
    ),
    (
        'Kedarkantha Winter Snow Summit Trek',
        'Mountain Trek & Winter Camping',
        'Uttarkashi',
        'Sankri Village (190 km from Dehradun)',
        '20 km round-trip trek / 190 km drive from Dehradun',
        '4–5 Days',
        'Easy to Moderate (Great for beginners)',
        '3,810 meters (12,500 ft)',
        'India’s most popular winter snow trek. Climbs through pine and oak forests, frozen Juda Ka Tal lake, and open alpine meadows to reach a 360-degree summit offering views of Swargarohini, Bandarpoonch, and Black Peak.',
        'Frozen Juda Ka Tal lake camping, snowy pine forests, 360-degree summit sunrise, Sankri apple village.',
        'https://maps.google.com/?q=Kedarkantha+Trek+Sankri+Uttarakhand',
        '/static/images/adventure/kedarkantha_trek.jpg'
    ),
    (
        'Valley of Flowers & Hemkund Sahib Alpine Trek',
        'Mountain Trek & UNESCO Biosphere',
        'Chamoli',
        'Govindghat (275 km from Rishikesh base)',
        '38 km round-trip trek / 275 km road drive',
        '5–6 Days',
        'Moderate High-Altitude Trek',
        '4,329 meters (14,200 ft at Hemkund Sahib)',
        'A UNESCO World Heritage National Park famous for endemic alpine meadows blooming with over 500 varieties of wild blossoms (Brahmakamal, blue poppies). Includes a climb to the glacial lake of Hemkund Sahib.',
        'Carpet of 500 wildflower varieties, Pushpawati river cascades, glacial lake of Hemkund Sahib, Ghangaria valley.',
        'https://maps.google.com/?q=Valley+of+Flowers+National+Park+Chamoli+Uttarakhand',
        '/static/images/adventure/valley_of_flowers_trek.jpg'
    ),
    (
        'Har Ki Dun "Valley of Gods" Trek',
        'Mountain Trek & Cultural Valley',
        'Uttarkashi',
        'Taluka / Sankri (210 km from Dehradun)',
        '47 km round-trip trek / 210 km road drive',
        '6–7 Days',
        'Moderate Valley Trek',
        '3,566 meters (11,700 ft)',
        'A cradle-shaped hanging valley in the Garhwal Himalayas. The trail follows the roaring Supin river past ancient multi-storey carved wooden villages (Osla, Gangad) inhabited by communities living a timeless Himalayan culture.',
        'Centuries-old Duryodhana temple at Osla, Swargarohini glacier view, pristine alpine forests, mountain birdwatching.',
        'https://maps.google.com/?q=Har+Ki+Dun+Valley+Uttarkashi+Uttarakhand',
        '/static/images/adventure/har_ki_dun_trek.jpg'
    )
]

for adv in adventure_data:
    c.execute('''
        INSERT OR REPLACE INTO adventure_routes
        (name, route_type, district, starting_point, distance_km, duration, difficulty, highest_point, description, highlights, map_url, image)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    ''', adv)

# 7. Create Wildlife & Zoos Table
c.execute('''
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

wildlife_data = [
    (
        'Jim Corbett National Park (Project Tiger)',
        'National Park & Tiger Reserve',
        'Nainital & Pauri Garhwal',
        'Ramnagar, Foothills of Kumaon',
        '240 km from Dehradun / 260 km from New Delhi / 70 km from Nainital',
        '1,288 sq km (520 sq km core reserve)',
        'Royal Bengal Tigers, Asian Elephants, Leopards, Gharials, Sambar, 650+ species of migratory and resident birds.',
        'Morning Safari: 6:00 AM – 9:30 AM | Afternoon Safari: 2:30 PM – 5:30 PM (Dhikala zone open Nov–June)',
        '₹4,500 – ₹7,500 per Jeep Safari (Indian/Foreigner tiers apply)',
        'India’s oldest national park, established in 1936. Famous for dense sal forests, the meandering Ramganga river, and unmatched wildlife safaris in open 4x4 Gypsy vehicles.',
        'https://maps.google.com/?q=Jim+Corbett+National+Park+Ramnagar+Uttarakhand',
        '/static/images/wildlife/corbett_park.jpg'
    ),
    (
        'Rajaji National Park (Elephant & Tiger Corridor)',
        'National Park & Tiger Reserve',
        'Dehradun, Haridwar & Pauri',
        'Chilla & Mohand Gates, Shivalik Foothills',
        '25 km from Dehradun / 15 km from Haridwar / 20 km from Rishikesh',
        '820 sq km',
        'Wild Asian Elephants, Royal Bengal Tigers, Leopards, King Cobra, Sloth Bears, Spotted Deer, Barking Deer.',
        '6:00 AM – 9:00 AM & 3:00 PM – 6:00 PM (Open 15 Nov to 15 June)',
        '₹150 Indian entry + Jeep Safari fees (approx ₹3,000 per vehicle)',
        'Sprawled across the Shivalik foothills where the Ganga flows. Renowned as the premier wild elephant habitat in northern India with thrilling riverine jeep safari routes.',
        'https://maps.google.com/?q=Rajaji+National+Park+Chilla+Gate+Uttarakhand',
        '/static/images/wildlife/rajaji_park.jpg'
    ),
    (
        'Binsar Wildlife Sanctuary',
        'High Altitude Wildlife Sanctuary',
        'Almora',
        'Jhandi Dhar Ridge, Kumaon Himalayas',
        '350 km from Dehradun / 30 km from Almora / 115 km from Kathgodam',
        '47 sq km',
        'Himalayan Black Bears, Leopards, Barking Deer (Kakar), Flying Squirrels, Himalayan Monal, 200+ bird species.',
        'Sunrise to Sunset (Open All Year Round)',
        '₹150 per person | Vehicle entry ₹250',
        'Perched at 2,412 meters, Binsar is a tranquil canopy of ancient oak and rhododendron forests. Zero Point offers a 300-km panoramic vista of Kedarnath, Trishul, and Nanda Devi peaks.',
        'https://maps.google.com/?q=Binsar+Wildlife+Sanctuary+Almora+Uttarakhand',
        '/static/images/wildlife/binsar_wildlife.jpg'
    ),
    (
        'Pt. G.B. Pant High Altitude Zoo',
        'High Altitude Zoological Park',
        'Nainital',
        'Sher Ka Danda Hill, Nainital',
        '280 km from Dehradun / 2 km from Tallital Bus Stand / 35 km from Kathgodam',
        '4.69 hectares (perched at 2,100 meters altitude)',
        'Snow Leopards, Tibetan Wolves, Himalayan Black Bears, Red Pandas, Sambar, Steppe Eagles, Lady Amherst Pheasant.',
        '10:00 AM – 4:30 PM (Closed on Mondays)',
        '₹50 Adults | ₹20 Children (Camera: ₹25)',
        'One of only three high-altitude zoos in India. Provides a safe sanctuary for endangered Himalayan mountain species in an authentic sub-alpine climate with views of Nainital valley.',
        'https://maps.google.com/?q=Pt.+G.B.+Pant+High+Altitude+Zoo+Nainital',
        '/static/images/wildlife/nainital_zoo.jpg'
    ),
    (
        'Dehradun Zoo (Malsi Deer Park)',
        'Zoo, Aviary & Botanical Garden',
        'Dehradun',
        'Mussoorie Road, Malsi, Dehradun',
        '10 km from Dehradun Clock Tower / 22 km from Mussoorie Mall',
        '25 hectares',
        'Spotted Deer, Nilgai, Leopards, Emu, Ostrich, Himalayan Peafowls, Exotic Birds Aviary, Aquarium, Cactus Garden.',
        '9:30 AM – 5:00 PM (Closed on Mondays)',
        '₹50 Adults | ₹20 Children | 3D Theater ₹40',
        'Nestled in the lush Shivalik foothills on the way to Mussoorie. Features a state-of-the-art walk-through aviary, large natural deer enclosures, modern reptile exhibits, and nature walkways.',
        'https://maps.google.com/?q=Dehradun+Zoo+Mussoorie+Road+Uttarakhand',
        '/static/images/wildlife/dehradun_zoo.jpg'
    ),
    (
        'Forest Research Institute & Forestry Museums (FRI)',
        'National Heritage Forest Museum & Arboretum',
        'Dehradun',
        'Kaulagarh Road / Chakrata Road, Dehradun',
        '5 km from Dehradun Clock Tower / 30 km from Rishikesh',
        '450 hectares campus',
        'Extensive Himalayan botanical gardens, century-old herbarium, 6 specialized forestry & wildlife museums.',
        '9:00 AM – 5:30 PM (Daily)',
        '₹50 Entry per person',
        'A magnificent Greco-Roman architectural marvel larger than Buckingham Palace. Houses 6 national museums on Pathology, Social Forestry, Silviculture, Timber, Non-Wood Products, and Entomology.',
        'https://maps.google.com/?q=Forest+Research+Institute+Dehradun+Uttarakhand',
        '/static/images/wildlife/fri_museum.jpg'
    )
]

for w in wildlife_data:
    c.execute('''
        INSERT OR REPLACE INTO wildlife_zoos
        (name, category, district, location, distance_km, area_sq_km, fauna_flora, timings, entry_fee, description, map_url, image)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
    ''', w)

# 8. Create Stadiums Table (Cricket & High-Altitude Sports)
c.execute('''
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

stadiums_data = [
    (
        'Rajiv Gandhi International Cricket Stadium',
        'International Cricket & Multi-Sport Arena',
        'Dehradun',
        'Raipur, Dehradun Valley',
        '25,000 Spectators',
        '8 km from Dehradun City Center / 42 km from Rishikesh',
        'ICC-approved international venue, 6 floodlight towers, LED replay scoreboards, modern pavilion, mountain backdrop.',
        'State-of-the-art international stadium that served as the home ground for the Afghanistan National Cricket Team for international ODIs and T20s. Surrounded by scenic green rolling hills of Raipur.',
        'https://maps.google.com/?q=Rajiv+Gandhi+International+Cricket+Stadium+Dehradun',
        '/static/images/stadiums/rajiv_gandhi_stadium.jpg'
    ),
    (
        'Indira Gandhi International Sports Stadium',
        'Cricket & Olympic Athletics Complex',
        'Nainital',
        'Gaula Paar, Haldwani',
        '25,000 Spectators',
        '275 km from Dehradun / 40 km from Nainital / 5 km from Kathgodam',
        'International cricket ground, synthetic 8-lane athletic track, Olympic size swimming pool, indoor sports stadium.',
        'The premier sports hub of Kumaon region situated near the Gaula river. Hosts state and national cricket championships, athletics tournaments, and regional sports development camps.',
        'https://maps.google.com/?q=Indira+Gandhi+International+Stadium+Haldwani',
        '/static/images/stadiums/indira_gandhi_stadium.jpg'
    ),
    (
        'Ransi High-Altitude Sports Stadium',
        'Athletics, Football & High Altitude Training',
        'Pauri Garhwal',
        'Ransi Grounds, Pauri Hilltop',
        '10,000 Spectators',
        '150 km from Rishikesh / 190 km from Dehradun / 30 km from Srinagar Garhwal',
        'Perched at 2,100 meters (6,890 ft), making it the second highest sports stadium in India after Dharamshala.',
        'Spectacular mountain sports ground surrounded by dense oak and pine woods with uninterrupted vistas of snow-capped peaks including Chaukhamba and Kedarnath. Used for high-altitude endurance training.',
        'https://maps.google.com/?q=Ransi+Ground+Pauri+Garhwal+Uttarakhand',
        '/static/images/stadiums/ransi_stadium.jpg'
    )
]

for s in stadiums_data:
    c.execute('''
        INSERT OR REPLACE INTO stadiums
        (name, sport_type, district, location, capacity, distance_km, features, description, map_url, image)
        VALUES (?,?,?,?,?,?,?,?,?,?)
    ''', s)

conn.commit()
conn.close()
print("All database tables (temples, char_dham, adventure_routes, wildlife_zoos, stadiums, foods) successfully populated!")
