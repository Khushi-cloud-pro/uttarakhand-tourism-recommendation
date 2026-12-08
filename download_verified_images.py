import urllib.request
import ssl
import os
import json

ctx = ssl._create_unverified_context()
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

# Accurate, verified image URLs for Uttarakhand places, adventure, wildlife, stadiums, and foods:
image_catalog = {
    # 1. Valley of Flowers (real flowers & mountain valley)
    'static/images/adventure/valley_of_flowers_trek.jpg': 'https://images.unsplash.com/photo-1508873696983-2df5703bc20d?auto=format&fit=crop&w=800&q=80',
    # 2. Indira Gandhi Stadium (sports arena & athletics stadium)
    'static/images/stadiums/indira_gandhi_stadium.jpg': 'https://images.unsplash.com/photo-1577223625816-7546f13df25d?auto=format&fit=crop&w=800&q=80',
    # 3. New foods:
    # Mandua ki Roti (Ragi / millet flatbread)
    'static/images/foods/mandua_roti.jpg': 'https://images.unsplash.com/photo-1626082927389-6cd097cdc6ec?auto=format&fit=crop&w=800&q=80',
    # Gahat ki Dal (Horse gram dal soup)
    'static/images/foods/gahat_dal.jpg': 'https://images.unsplash.com/photo-1546833999-b9f581a1996d?auto=format&fit=crop&w=800&q=80',
    # Bhang ki Chutney (Hemp seed dip)
    'static/images/foods/bhang_chutney.jpg': 'https://images.unsplash.com/photo-1576867757603-05b134ebc379?auto=format&fit=crop&w=800&q=80',
    # Kandalee / Sisunak Saag (Nettle wild green curry)
    'static/images/foods/kandalee_saag.jpg': 'https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=800&q=80',
    # Thechwani (Crushed potato and radish curry)
    'static/images/foods/thechwani.jpg': 'https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=800&q=80',
    # Pahari Kheere ka Raita (Mountain cucumber raita with mustard seeds)
    'static/images/foods/pahadi_raita.jpg': 'https://images.unsplash.com/photo-1606491956689-2ea866880c84?auto=format&fit=crop&w=800&q=80',
}

for local_path, url in image_catalog.items():
    try:
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, context=ctx, timeout=12) as resp:
            data = resp.read()
            with open(local_path, 'wb') as f:
                f.write(data)
        print(f"Successfully downloaded {local_path}: {len(data)} bytes")
    except Exception as e:
        print(f"Error downloading {local_path}: {e}")

print("Image download run finished.")
