import os
import django
from django.core.files import File

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'green_city.settings')
django.setup()

from newcity.models import EcoProduct

# Sample eco-friendly products with rupee pricing
sample_products = [
    {
        'name': 'Bamboo Toothbrush Set',
        'description': 'Sustainable bamboo toothbrushes with biodegradable bristles. Perfect for daily use and eco-conscious oral care.',
        'price': 199.00,
        'category': 'personal',
        'stock_quantity': 50,
    },
    {
        'name': 'Reusable Shopping Bags',
        'description': 'Set of 5 durable cotton canvas bags. Strong, foldable, and perfect for grocery shopping or daily errands.',
        'price': 299.00,
        'category': 'accessories',
        'stock_quantity': 30,
    },
    {
        'name': 'Organic Cotton T-Shirt',
        'description': 'Comfortable, fair-trade organic cotton t-shirt. Soft, breathable, and environmentally friendly.',
        'price': 349.00,
        'category': 'clothing',
        'stock_quantity': 25,
    },
    {
        'name': 'Compostable Trash Bags',
        'description': 'Pack of 50 plant-based compostable trash bags. Eco-friendly alternative to plastic bags.',
        'price': 259.00,
        'category': 'home',
        'stock_quantity': 40,
    },
    {
        'name': 'Beeswax Food Wraps',
        'description': 'Set of 3 reusable beeswax wraps for food storage. Natural, plastic-free alternative to cling film.',
        'price': 279.00,
        'category': 'home',
        'stock_quantity': 35,
    },
    {
        'name': 'Recycled Paper Notebook',
        'description': 'Eco-friendly notebook made from 100% recycled paper. Perfect for notes, sketches, and journaling.',
        'price': 149.00,
        'category': 'accessories',
        'stock_quantity': 60,
    },
    {
        'name': 'Natural Loofah Sponge',
        'description': 'Organic loofah sponge for natural exfoliation. Biodegradable and grown without pesticides.',
        'price': 99.00,
        'category': 'personal',
        'stock_quantity': 45,
    },
    {
        'name': 'Solar-Powered Phone Charger',
        'description': 'Portable solar charger for phones and small devices. Harness renewable energy on the go.',
        'price': 499.00,
        'category': 'accessories',
        'stock_quantity': 20,
    },
    {
        'name': 'Stainless Steel Straws (Set of 8)',
        'description': 'Reusable stainless steel straws with cleaning brush. A zero-waste alternative to plastic straws.',
        'price': 129.00,
        'category': 'accessories',
        'stock_quantity': 80,
    },
    {
        'name': 'Bamboo Cutlery Set',
        'description': 'Portable bamboo cutlery (fork, spoon, knife) in cloth pouch. Ideal for lunch on-the-go.',
        'price': 199.00,
        'category': 'accessories',
        'stock_quantity': 60,
    },
    {
        'name': 'Reusable Water Bottle',
        'description': 'Insulated stainless steel water bottle keeps drinks cold or hot for hours.',
        'price': 349.00,
        'category': 'accessories',
        'stock_quantity': 50,
    },
    {
        'name': 'Bamboo Coffee Cup',
        'description': 'Eco-friendly bamboo cup with silicone lid — perfect for coffee on the go.',
        'price': 249.00,
        'category': 'accessories',
        'stock_quantity': 40,
    },
    {
        'name': 'Recycled Plastic Sunglasses',
        'description': 'Stylish sunglasses made from recycled plastics. UV protection with a sustainable look.',
        'price': 299.00,
        'category': 'accessories',
        'stock_quantity': 35,
    },
    {
        'name': 'Plant-Based Lip Balm Set',
        'description': 'Set of 3 natural lip balms in zero-waste paper tubes. Gentle, nourishing, and plastic-free.',
        'price': 159.00,
        'category': 'accessories',
        'stock_quantity': 45,
    },
    {
        'name': 'Organic Soap Bar (Lavender)',
        'description': 'Handmade organic soap bar with natural essential oils. Plastic-free packaging.',
        'price': 89.00,
        'category': 'personal',
        'stock_quantity': 100,
    },
]

# Delete existing products first
EcoProduct.objects.all().delete()
print("Cleared existing eco products.")

# Create new products
for product_data in sample_products:
    product = EcoProduct.objects.create(
        name=product_data['name'],
        description=product_data['description'],
        price=product_data['price'],
        category=product_data['category'],
        stock_quantity=product_data['stock_quantity'],
        is_available=True,
    )
    # assign local placeholder image for every product
    from django.core.files import File as DjangoFile
    with open('static/images/eco_placeholder.png','rb') as f:
        product.image.save(product.name.lower().replace(' ','_') + '.png', DjangoFile(f), save=True)
    print(f"✅ Created: {product.name}")

print(f"\n✨ Total eco products created: {EcoProduct.objects.count()}")
print("Visit: http://127.0.0.1:8000/eco-products/")