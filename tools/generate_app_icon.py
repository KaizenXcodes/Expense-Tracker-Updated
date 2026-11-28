from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import sys

# Create an app icon and save as .ico in user's .expense_tracker folder
app_data = Path.home() / '.expense_tracker'
app_data.mkdir(parents=True, exist_ok=True)
icon_path = app_data / 'app_icon.ico'

# Create a 512x512 image with a simple wallet/money symbol
size = (512, 512)
img = Image.new('RGBA', size, (255, 255, 255, 0))
d = ImageDraw.Draw(img)

# draw rounded rectangle background
bg_color = (33, 150, 243, 255)  # blue
radius = 40
x0, y0, x1, y1 = 20, 20, size[0]-20, size[1]-20

# rounded rectangle helper
try:
    d.rounded_rectangle([(x0,y0),(x1,y1)], radius=radius, fill=bg_color)
except Exception:
    # fallback for very old pillow
    d.rectangle([(x0,y0),(x1,y1)], fill=bg_color)

# draw wallet strap
strap_color = (255, 235, 59, 255)
strap_h = 80
d.rectangle([(x0+40, y0+60), (x1-40, y0+60+strap_h)], fill=strap_color)

# draw currency symbol in center
symbol = '\u20B9'  # default INR symbol
try:
    fnt = ImageFont.truetype('arial.ttf', 180)
except Exception:
    fnt = ImageFont.load_default()

# get text size robustly across Pillow versions
try:
    bbox = d.textbbox((0,0), symbol, font=fnt)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
except Exception:
    try:
        w, h = fnt.getsize(symbol)
    except Exception:
        w, h = (120, 120)

d.text(((size[0]-w)/2, (size[1]-h)/2 + 40), symbol, font=fnt, fill=(33,33,33,255))

# Save as ico (Pillow will include multiple sizes)
img.save(icon_path, format='ICO')
print(str(icon_path))

if __name__ == '__main__':
    pass
