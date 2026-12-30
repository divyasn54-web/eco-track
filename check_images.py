import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE','green_city.settings')
django.setup()
from newcity.models import EcoProduct
for p in EcoProduct.objects.all():
    print(p.name, p.image.url if p.image else 'no image')
