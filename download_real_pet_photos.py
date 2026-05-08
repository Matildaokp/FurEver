import sqlite3
import os
import requests
import random
import time
from urllib.parse import urlparse
from PIL import Image
from io import BytesIO

def download_real_pet_photos():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")
    static_dir = os.path.join(BASE_DIR, "static")
    
    # Create static directory if it doesn't exist
    if not os.path.exists(static_dir):
        os.makedirs(static_dir)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all pet IDs and their types
    cursor.execute("SELECT id_питомца, кличка, вид FROM Питомец")
    pets = cursor.fetchall()
    conn.close()
    
    # Dog API (free, no API key needed)
    dog_api = "https://dog.ceo/api/breeds/image/random"
    
    # Cat API (free, no API key needed for limited usage)
    cat_api = "https://api.thecatapi.com/v1/images/search"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    }
    
    downloaded = 0
    failed = 0
    
    print("🐕 🐱 Downloading real pet photos...")
    print("="*50)
    
    for pet_id, name, vid in pets:
        img_path = os.path.join(static_dir, f"{pet_id}.png")
        
        # Check if we already have a real image (not placeholder)
        # Skip if image exists and is larger than 10KB (real photo)
        if os.path.exists(img_path):
            file_size = os.path.getsize(img_path)
            if file_size > 10000:  # Real photos are usually >10KB
                print(f"⏭️ {name} already has a real photo, skipping...")
                continue
        
        try:
            # Download based on pet type
            if vid == "Собака":
                # Get dog image
                response = requests.get(dog_api, headers=headers, timeout=10)
                if response.status_code == 200:
                    img_url = response.json()["message"]
                    img_response = requests.get(img_url, headers=headers, timeout=10)
                    
                    if img_response.status_code == 200:
                        # Open and resize image
                        img = Image.open(BytesIO(img_response.content))
                        
                        # Convert to RGB if needed (some images are RGBA)
                        if img.mode in ('RGBA', 'LA', 'P'):
                            img = img.convert('RGB')
                        
                        # Resize to square
                        img = img.resize((400, 400))
                        img.save(img_path, 'PNG')
                        print(f"✅ Downloaded dog photo for: {name}")
                        downloaded += 1
                        
            elif vid == "Кошка":
                # Get cat image
                response = requests.get(cat_api, headers=headers, timeout=10)
                if response.status_code == 200:
                    img_url = response.json()[0]["url"]
                    img_response = requests.get(img_url, headers=headers, timeout=10)
                    
                    if img_response.status_code == 200:
                        img = Image.open(BytesIO(img_response.content))
                        
                        if img.mode in ('RGBA', 'LA', 'P'):
                            img = img.convert('RGB')
                        
                        img = img.resize((400, 400))
                        img.save(img_path, 'PNG')
                        print(f"✅ Downloaded cat photo for: {name}")
                        downloaded += 1
            else:
                # For other types, use a default animal image
                print(f"⚠️ Unknown type for {name}, skipping...")
                
            # Small delay to avoid hitting API limits
            time.sleep(0.5)
            
        except Exception as e:
            print(f"❌ Failed to download photo for {name}: {e}")
            failed += 1
            # Keep existing placeholder if download fails
    
    print("\n" + "="*50)
    print(f"📊 DOWNLOAD SUMMARY:")
    print(f"   ✅ Downloaded: {downloaded} real photos")
    print(f"   ❌ Failed: {failed}")
    print(f"   📁 Location: {static_dir}")
    print("="*50)

if __name__ == "__main__":
    # Install required packages if not already installed
    # pip install pillow requests
    
    download_real_pet_photos()
    