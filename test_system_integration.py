import os
import sqlite3
from app import app, init_db, recommender

def run_tests():
    print("========================================")
    print("UTTARAKHAND TOURISM SYSTEM TEST SUITE")
    print("========================================")

    # 1. DB Init
    init_db()
    print("[PASS] init_db() executed cleanly")

    # 2. Check Database Tables and Row Counts
    conn = sqlite3.connect('tourism.db')
    c = conn.cursor()
    tables = ['foods', 'festivals', 'wedding_destinations', 'regions', 'temples', 'char_dham', 'adventure_routes', 'wildlife_zoos', 'stadiums']
    for t in tables:
        c.execute(f"SELECT COUNT(*) FROM {t}")
        cnt = c.fetchone()[0]
        print(f"[PASS] Table {t:<22} Count: {cnt}")
        assert cnt > 0, f"Table {t} should not be empty!"

    # 3. Check Nutritional Data in Foods
    c.execute("SELECT name, calories, protein, carbs, fats, fiber, sugar_level, distance_km, destination_link FROM foods WHERE calories IS NOT NULL")
    foods_with_nutrition = c.fetchall()
    print(f"[PASS] Foods with full nutrition, sugar levels & map pins: {len(foods_with_nutrition)} / 10")
    assert len(foods_with_nutrition) >= 10, "All 10 foods must have nutrition data"

    # 4. Check Char Dham, Temples, Offroad, Zoos, Stadiums
    c.execute("SELECT name, distance_km FROM temples WHERE name LIKE '%Tungnath%'")
    tungnath = c.fetchone()
    print(f"[PASS] Verified Temple: {tungnath[0]} -> {tungnath[1]}")

    c.execute("SELECT name, distance_km FROM char_dham WHERE name LIKE '%Kedarnath%'")
    kedarnath_cd = c.fetchone()
    print(f"[PASS] Verified Char Dham: {kedarnath_cd[0]} -> {kedarnath_cd[1]}")

    c.execute("SELECT name, distance_km FROM adventure_routes WHERE name LIKE '%Mana Pass%'")
    mana_pass = c.fetchone()
    print(f"[PASS] Verified Adventure Route: {mana_pass[0]} -> {mana_pass[1]}")

    c.execute("SELECT name, distance_km FROM wildlife_zoos WHERE name LIKE '%Jim Corbett%'")
    corbett = c.fetchone()
    print(f"[PASS] Verified Wildlife / Zoo: {corbett[0]} -> {corbett[1]}")

    c.execute("SELECT name, capacity, distance_km FROM stadiums WHERE name LIKE '%Rajiv Gandhi%'")
    rg_stadium = c.fetchone()
    print(f"[PASS] Verified Cricket Stadium: {rg_stadium[0]} -> Cap: {rg_stadium[1]} | {rg_stadium[2]}")

    conn.close()

    # 5. Test Flask Client Routes
    client = app.test_client()

    # GET / (Homepage with everything in one page)
    res_home = client.get('/')
    assert res_home.status_code == 200, f"GET / failed with {res_home.status_code}"
    html_home = res_home.data.decode('utf-8')
    
    keywords_to_verify = [
        'Char Dham', 'Yamunotri', 'Gangotri', 'Kedarnath', 'Badrinath',
        'Tungnath', 'Golu Devta', 'Kainchi Dham', 'Naina Devi', 'Devprayag Sangam', 'Dhari Devi',
        'Mana Pass', 'Niti Valley', 'George Everest', 'Bikers',
        'Jim Corbett', 'Rajaji', 'Binsar', 'High Altitude Zoo',
        'Rajiv Gandhi International Cricket Stadium', 'Indira Gandhi', 'Ransi',
        'Garhwal', 'Kumaon', 'Jaunsar-Bawar',
        'Kafuli', 'Bal Mithai', 'kcal', 'Diabetic', 'sugar',
        'Triyuginarayan', 'Tirju Kinare'
    ]

    for kw in keywords_to_verify:
        assert kw in html_home, f"Keyword '{kw}' missing from homepage!"
    print(f"[PASS] Homepage verified with all {len(keywords_to_verify)} target components on single page!")

    # POST /recommend (Trip Planner with ML & new features)
    post_data = {
        'budget': 8000,
        'days': 4,
        'travelType': 'friends',
        'season': 'summer',
        'interest': 'adventure',
        'region_pref': 'garhwal',
        'trip_focus': 'offroad',
        'dietary_pref': 'high_protein',
        'nature': 5,
        'adventure': 5,
        'snow': 3
    }
    res_rec = client.post('/recommend', data=post_data, follow_redirects=True)
    assert res_rec.status_code == 200, f"POST /recommend failed with {res_rec.status_code}"
    html_rec = res_rec.data.decode('utf-8')
    assert 'Recommended Base Destinations' in html_rec
    assert 'Adventure & Expeditions' in html_rec or 'Off-Road' in html_rec
    assert 'Culinary & Nutrition Guide' in html_rec
    print("[PASS] ML Trip Planner recommendation verified with integrated temples, adventure routes, stadiums & foods!")

    # GET Other pages
    conn2 = sqlite3.connect('tourism.db')
    c2 = conn2.cursor()
    c2.execute("SELECT id FROM foods WHERE is_published=1 LIMIT 1")
    first_food_id = c2.fetchone()[0]
    conn2.close()
    assert client.get('/food').status_code == 200
    assert client.get(f'/food/{first_food_id}').status_code == 200
    assert client.get('/festivals').status_code == 200
    assert client.get('/weddings').status_code == 200
    print("[PASS] Food gallery, food details, festivals, and wedding routes verified successfully!")

    print("========================================")
    print("ALL TESTS PASSED WITH 100% SUCCESS!")
    print("========================================")

if __name__ == '__main__':
    run_tests()
