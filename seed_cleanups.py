import os
import django
from datetime import datetime, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'green_city.settings')
django.setup()

from django.contrib.auth.models import User
from newcity.models import PollutionReport, CleanupChallenge
from django.core.files.base import ContentFile
from PIL import Image
from io import BytesIO

# Get or create test user
admin_user = User.objects.filter(username='admin').first()
if not admin_user:
    admin_user = User.objects.create_superuser('admin', 'admin@test.com', 'admin')
    print("Created admin user")
else:
    print(f"Using existing admin user: {admin_user.username}")

# Check existing pollution reports
reports = PollutionReport.objects.all()
print(f"\nTotal pollution reports in database: {reports.count()}")

if reports.count() == 0:
    print("\n⚠️  No pollution reports found!")
    print("Create some pollution reports first by going to:")
    print("  1. http://127.0.0.1:8000/report_pollution/")
    print("  2. Fill in and submit a report with an image")
    print("Then run this script again to create cleanup challenges.")
else:
    print("\n✅ Found pollution reports. Creating cleanup challenges...")
    
    # Clear existing cleanups
    CleanupChallenge.objects.all().delete()
    print("Cleared existing cleanups.")
    
    # Create sample images programmatically
    def create_sample_image(color_name, color_rgb):
        """Create a simple colored image"""
        img = Image.new('RGB', (400, 300), color=color_rgb)
        img_io = BytesIO()
        img.save(img_io, format='JPEG')
        img_io.seek(0)
        return ContentFile(img_io.read(), name=f'{color_name}_cleanup.jpg')
    
    # Use first 3 reports for cleanup challenges
    for i, report in enumerate(reports[:3]):
        before_img = create_sample_image('before', (139, 69, 19))  # Brown
        after_img = create_sample_image('after', (34, 139, 34))    # Green
        
        cleanup = CleanupChallenge(
            initial_report=report,
            user=admin_user,
            before_photo=before_img,
            after_photo=after_img,
            completion_date=datetime.now().date() - timedelta(days=i),
            improvement_note=f'Removed litter and debris from {report.location}. Area now clean and green!',
            verification_status='verified',
            verified_at=datetime.now()
        )
        cleanup.save()
        print(f"✅ Created cleanup #{i+1} for report: {report.location}")
    
    print(f"\n✨ Total cleanups created: {CleanupChallenge.objects.count()}")
    print("\nNow visit: http://127.0.0.1:8000/cleanups/")
