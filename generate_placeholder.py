from PIL import Image
import os
os.makedirs('static/images', exist_ok=True)
img = Image.new('RGB', (600, 400), (173, 216, 230))  # Light blue color
img.save('static/images/eco_placeholder.png')
print('placeholder created at static/images/eco_placeholder.png')