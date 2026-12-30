from PIL import Image
from pathlib import Path

# Paths
BASE = Path(__file__).resolve().parent.parent
SRC = BASE / 'newcity' / 'static' / 'images' / 'image1.webp'
OUT = BASE / 'newcity' / 'static' / 'images'

sizes = {
    'hero-desktop.webp': 1920,
    'hero-medium.webp': 1200,
    'hero-thumb.webp': 600,
    'icon-128.png': 128,
    'icon-64.png': 64,
}

print(f"Source: {SRC}")
if not SRC.exists():
    print('Source image not found:', SRC)
    raise SystemExit(1)

OUT.mkdir(parents=True, exist_ok=True)

with Image.open(SRC) as im:
    for name, width in sizes.items():
        # maintain aspect ratio
        w_percent = (width / float(im.size[0]))
        hsize = int((float(im.size[1]) * float(w_percent)))
        resized = im.resize((width, hsize), Image.LANCZOS)
        out_path = OUT / name
        if out_path.suffix.lower() in ('.webp', '.jpg', '.jpeg'):
            resized.save(out_path, quality=85, optimize=True)
        else:
            # for icons, save PNG
            resized.save(out_path, format='PNG', optimize=True)
        print('Saved', out_path)
