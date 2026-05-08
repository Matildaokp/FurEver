import sqlite3
import os
from PIL import Image, ImageDraw, ImageFont
import random
import sys

def get_font(size):
    """Get a font that works on macOS"""
    # Try different font paths for macOS
    font_paths = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/SFNSText.ttf",
        "/Library/Fonts/Arial.ttf",
        "/Library/Fonts/Helvetica.ttf",
    ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, size)
            except:
                continue
    
    # Fallback to default font
    return ImageFont.load_default()

def generate_placeholder_images():
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(BASE_DIR, "pet_selection.db")
    static_dir = os.path.join(BASE_DIR, "static")
    
    # Create static directory if it doesn't exist
    if not os.path.exists(static_dir):
        os.makedirs(static_dir)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get all pet IDs
    cursor.execute("SELECT id_питомца, кличка, вид FROM Питомец")
    pets = cursor.fetchall()
    conn.close()
    
    # Colors for different pet types
    dog_colors = ['#8B6914', '#CD853F', '#D2691E', '#8B4513', '#A0522D', '#C19A6B']
    cat_colors = ['#808080', '#A9A9A9', '#696969', '#FF8C00', '#FFA500', '#F4A460']
    
    # Get fonts
    large_font = get_font(80)
    name_font = get_font(28)
    species_font = get_font(18)
    
    generated_count = 0
    skipped_count = 0
    
    for pet_id, name, vid in pets:
        img_path = os.path.join(static_dir, f"{pet_id}.png")
        
        # Skip if image already exists
        if os.path.exists(img_path):
            print(f"⏭️ Image for {name} already exists, skipping...")
            skipped_count += 1
            continue
        
        try:
            # Create image
            img_size = (400, 400)
            img = Image.new('RGB', img_size, color='white')
            draw = ImageDraw.Draw(img)
            
            # Choose background color based on pet type
            if vid == "Собака":
                bg_color = random.choice(dog_colors)
            else:
                bg_color = random.choice(cat_colors)
            
            # Draw colored background circle
            circle_center = (200, 200)
            circle_radius = 150
            draw.ellipse(
                [circle_center[0] - circle_radius, circle_center[1] - circle_radius,
                 circle_center[0] + circle_radius, circle_center[1] + circle_radius],
                fill=bg_color
            )
            
            # Draw emoji in center
            emoji = "🐶" if vid == "Собака" else "🐱"
            
            # Get text position for emoji
            bbox = draw.textbbox((0, 0), emoji, font=large_font)
            emoji_width = bbox[2] - bbox[0]
            draw.text((200 - emoji_width // 2, 140), emoji, fill='white', font=large_font)
            
            # Draw pet name
            # Truncate name if too long
            display_name = name if len(name) <= 15 else name[:12] + "..."
            
            # Get text size and center it
            bbox = draw.textbbox((0, 0), display_name, font=name_font)
            text_width = bbox[2] - bbox[0]
            draw.text(((400 - text_width) // 2, 260), display_name, fill='white', font=name_font)
            
            # Draw species
            bbox = draw.textbbox((0, 0), vid, font=species_font)
            species_width = bbox[2] - bbox[0]
            draw.text(((400 - species_width) // 2, 310), vid, fill='rgba(255,255,255,0.8)', font=species_font)
            
            # Save image
            img.save(img_path)
            print(f"✅ Generated image for {name} (ID: {pet_id})")
            generated_count += 1
            
        except Exception as e:
            print(f"❌ Error generating image for {name}: {e}")
            # Create a simple fallback image without text
            try:
                img = Image.new('RGB', (400, 400), color='#f8f9fa')
                draw = ImageDraw.Draw(img)
                draw.ellipse([100, 100, 300, 300], fill=bg_color)
                draw.text((170, 170), emoji, fill='white', font=large_font)
                img.save(img_path)
                print(f"   ↳ Created simple fallback for {name}")
                generated_count += 1
            except:
                print(f"   ↳ Failed to create fallback for {name}")
    
    print("\n" + "="*50)
    print(f"📊 SUMMARY:")
    print(f"   ✅ Generated: {generated_count} new images")
    print(f"   ⏭️ Skipped: {skipped_count} existing images")
    print(f"   📁 Location: {static_dir}")
    print("="*50)

if __name__ == "__main__":
    generate_placeholder_images()