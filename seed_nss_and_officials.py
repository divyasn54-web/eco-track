import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'green_city.settings')
django.setup()

from newcity.models import Volunteer, GovernmentOfficial

# Clear existing data
Volunteer.objects.all().delete()
GovernmentOfficial.objects.all().delete()

print("Creating sample volunteers and NSS groups...")

# Sample NSS and Volunteer data
volunteers_data = [
    {
        'name': 'NSS Unit - Delhi University',
        'email': 'nss.du@mail.com',
        'phone': '+91-11-2765-6000',
        'volunteer_type': 'community_organizer',
        'organization': 'National Service Scheme (NSS)',
        'location': 'Delhi, India',
        'latitude': 28.5355,
        'longitude': 77.0193,
        'description': 'Active NSS unit conducting environmental awareness drives, cleanup campaigns, and tree plantation initiatives across Delhi.',
        'experience_years': 5
    },
    {
        'name': 'Dr. Rajesh Kumar',
        'email': 'rajesh.cleanup@ngo.com',
        'phone': '+91-98123-45678',
        'volunteer_type': 'cleanup_coordinator',
        'organization': 'Green Earth Foundation',
        'location': 'Mumbai, Maharashtra',
        'latitude': 19.0760,
        'longitude': 72.8777,
        'description': 'Coordinates cleanup drives and waste management projects in Mumbai. Over 500+ volunteers trained.',
        'experience_years': 12
    },
    {
        'name': 'Priya Sharma',
        'email': 'priya.awareness@env.org',
        'phone': '+91-80223-11234',
        'volunteer_type': 'awareness_educator',
        'organization': 'Environmental Education Society',
        'location': 'Bangalore, Karnataka',
        'latitude': 12.9716,
        'longitude': 77.5946,
        'description': 'Environmental educator conducting workshops in schools and communities on pollution awareness and sustainable living.',
        'experience_years': 8
    },
    {
        'name': 'Ananya Rao',
        'email': 'ananya.rao@greenlens.org',
        'phone': '+91-98860-45678',
        'volunteer_type': 'community_organizer',
        'organization': 'GreenLens Bangalore',
        'location': 'Bangalore, Karnataka',
        'latitude': 12.9719,
        'longitude': 77.6412,
        'description': 'Photographer and climate storyteller mobilizing communities with visual campaigns for plastic-free lakes and green walks.',
        'experience_years': 6
    },
    {
        'name': 'Siddharth Menon',
        'email': 'siddharth.urban@natureconnect.in',
        'phone': '+91-98450-11223',
        'volunteer_type': 'cleanup_coordinator',
        'organization': 'Nature Connect',
        'location': 'Bangalore, Karnataka',
        'latitude': 12.9756,
        'longitude': 77.5964,
        'description': 'Leads urban gardening and lake cleanup crews; has converted multiple tea estate sites into community food forests.',
        'experience_years': 7
    },
    {
        'name': 'Sahana Reddy',
        'email': 'sahana.plasticfree@bkce.org',
        'phone': '+91-97315-67890',
        'volunteer_type': 'awareness_educator',
        'organization': 'Bengaluru Zero Waste Collective',
        'location': 'Bangalore, Karnataka',
        'latitude': 12.9718,
        'longitude': 77.6411,
        'description': 'Plastic-free campaigner working with cafes and markets to reduce single-use plastic in central Bangalore.',
        'experience_years': 5
    },
    {
        'name': 'Rohit Shetty',
        'email': 'rohit.shetty@greenstreet.in',
        'phone': '+91-98867-12345',
        'volunteer_type': 'cleanup_coordinator',
        'organization': 'Green Street Bangalore',
        'location': 'Bangalore, Karnataka',
        'latitude': 12.9662,
        'longitude': 77.5930,
        'description': 'Coordinates neighborhood cleanup teams and park restoration projects in eastern Bangalore.',
        'experience_years': 7
    },
    {
        'name': 'Maya Nair',
        'email': 'maya.nair@ecoaction.org',
        'phone': '+91-98455-33441',
        'volunteer_type': 'community_organizer',
        'organization': 'EcoAction Bangalore',
        'location': 'Bangalore, Karnataka',
        'latitude': 12.9388,
        'longitude': 77.6101,
        'description': 'Organizes youth volunteer groups for tree planting, lake cleanup, and waste segregation awareness.',
        'experience_years': 4
    },
    {
        'name': 'Kavya Srinivas',
        'email': 'kavya.srinivas@urbangreen.org',
        'phone': '+91-99721-55440',
        'volunteer_type': 'awareness_educator',
        'organization': 'Urban Green Initiative',
        'location': 'Bangalore, Karnataka',
        'latitude': 12.9892,
        'longitude': 77.6264,
        'description': 'Runs environmental education sessions in schools and markets across north Bangalore.',
        'experience_years': 5
    },
    {
        'name': 'Ramesh Patel',
        'email': 'ramesh.field@org.com',
        'phone': '+91-79998-76543',
        'volunteer_type': 'field_worker',
        'organization': 'City Cleanup Initiative',
        'location': 'Ahmedabad, Gujarat',
        'latitude': 23.0225,
        'longitude': 72.5714,
        'description': 'Field worker monitoring pollution levels and organizing ground-level cleanup activities.',
        'experience_years': 6
    },
    {
        'name': 'Dr. Anil Singh',
        'email': 'anil.research@university.edu',
        'phone': '+91-124-4392-000',
        'volunteer_type': 'researcher',
        'organization': 'Institute of Environmental Science',
        'location': 'Noida, Uttar Pradesh',
        'latitude': 28.5355,
        'longitude': 77.3910,
        'description': 'Environmental researcher studying air and water pollution impacts. Published 20+ research papers.',
        'experience_years': 15
    },
    {
        'name': 'NSS Unit - IIT Bombay',
        'email': 'nss.iitb@iitb.ac.in',
        'phone': '+91-22-2576-7000',
        'volunteer_type': 'community_organizer',
        'organization': 'NSS - IIT Bombay',
        'location': 'Mumbai, Maharashtra',
        'latitude': 19.1334,
        'longitude': 73.0173,
        'description': 'Student-led NSS unit focused on environmental conservation, waste segregation, and pollution awareness.',
        'experience_years': 4
    }
]

# Sample Government Official data
officials_data = [
    {
        'name': 'Shri. Ajay Kumar Singh',
        'position': 'Chief Secretary',
        'email': 'cs.delhi@gov.in',
        'phone': '011-2338-8000',  # Delhi Helpline
        'department': 'environmental_protection',
        'office_location': 'Secretariat, Delhi, New Delhi - 110001',
        'latitude': 28.6072,
        'longitude': 77.2206,
        'jurisdiction_area': 'Delhi NCR Region',
        'description': 'Oversees all environmental protection initiatives and pollution control measures in Delhi NCR. Direct helpline for environmental complaints.',
        'designation_date': '2022-03-15'
    },
    {
        'name': 'Dr. Mahesh Pathak',
        'position': 'Secretary, Pollution Control Board',
        'email': 'secretary.pcb@maharashtra.gov.in',
        'phone': '020-2527-0000',  # Maharashtra PCB
        'department': 'pollution_control',
        'office_location': 'Parivesh Bhawan, Pune, Maharashtra - 411001',
        'latitude': 18.5204,
        'longitude': 73.8567,
        'jurisdiction_area': 'Maharashtra State',
        'description': 'Head of Pollution Control Board monitoring air, water, and noise pollution. Manages pollution complaint cell and environmental violations.',
        'designation_date': '2021-07-20'
    },
    {
        'name': 'Smt. Deepa Sharma',
        'position': 'Commissioner, Municipal Corporation',
        'email': 'commissioner.kmc@bengaluru.gov.in',
        'phone': '080-2225-5000',  # Bangalore Helpline
        'department': 'waste_management',
        'office_location': 'Vidhana Soudha, Bangalore - 560001',
        'latitude': 12.9797,
        'longitude': 77.5905,
        'jurisdiction_area': 'Bangalore City',
        'description': 'Manages municipal waste management, sanitation, and clean city initiatives. Coordinates with residents on waste segregation.',
        'designation_date': '2020-11-10'
    },
    {
        'name': 'Dr. Vikram Rao',
        'position': 'Director, Environmental Science Institute',
        'email': 'director@esi.org.in',
        'phone': '033-2403-6000',  # Kolkata
        'department': 'environmental_science',
        'office_location': 'Science City Complex, Kolkata - 700046',
        'latitude': 22.5355,
        'longitude': 88.3793,
        'jurisdiction_area': 'Eastern India Research Hub',
        'description': 'Conducts environmental research and provides scientific basis for pollution control policies.',
        'designation_date': '2019-06-01'
    },
    {
        'name': 'Shri. Harpreet Singh',
        'position': 'Chief Inspector, Health Department',
        'email': 'hi.health@punjab.gov.in',
        'phone': '0172-2701-000',  # Chandigarh
        'department': 'public_health',
        'office_location': 'Health Department Building, Chandigarh - 160001',
        'latitude': 30.7333,
        'longitude': 76.7794,
        'jurisdiction_area': 'Punjab & Chandigarh Union Territory',
        'description': 'Monitors health impacts of pollution. Coordinates medical response to environmental hazards.',
        'designation_date': '2021-01-15'
    },
    {
        'name': 'Ms. Neha Gupta',
        'position': 'Urban Planner & Policy Maker',
        'email': 'neha.planning@hyderabad.gov.in',
        'phone': '040-2340-0000',  # Hyderabad
        'department': 'urban_development',
        'office_location': 'Municipal Building, Hyderabad - 500063',
        'latitude': 17.3850,
        'longitude': 78.4867,
        'jurisdiction_area': 'Hyderabad Metropolitan Area',
        'description': 'Develops green city policies, sustainable urban development plans, and environmental standards for construction.',
        'designation_date': '2022-02-20'
    }
]

# Create Volunteers
for vol_data in volunteers_data:
    volunteer = Volunteer.objects.create(**vol_data, is_active=True)
    print(f"✅ Created volunteer: {volunteer.name}")

# Create Government Officials
for off_data in officials_data:
    official = GovernmentOfficial.objects.create(**off_data, is_active=True)
    print(f"✅ Created official: {official.name} - {official.position}")

print(f"\n✨ Total volunteers created: {Volunteer.objects.count()}")
print(f"✨ Total government officials created: {GovernmentOfficial.objects.count()}")
print("\nVisit: http://127.0.0.1:8000/volunteers/")
print("Visit: http://127.0.0.1:8000/government/")
