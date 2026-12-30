from PIL import Image
import os
path = 'media/eco_products/organic_soap_bar_lavender_MMSk0y2.png'
print('exists', os.path.exists(path), os.path.getsize(path))
img = Image.open(path)
print('format', img.format, 'size', img.size, 'mode', img.mode)
pixels = list(img.getdata())
print('first pixels', pixels[:10])
print('unique', len(set(pixels)))
