import os
import sys
import django
import random

# Setup Django Environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_project.settings')
django.setup()

from api.models import Patient

def seed_coordinates():
    # Base coordinate roughly mapping to Kerala, India layout
    BASE_LAT = 10.8505
    BASE_LNG = 76.2711

    # Fetch active patients
    patients = Patient.objects.filter(is_expired=False)[:5]

    count = 0
    for p in patients:
        # Add random scatter roughly within 10-15 miles
        # 1 deg lat is ~69 miles
        lat_offset = random.uniform(-0.05, 0.05)
        lng_offset = random.uniform(-0.05, 0.05)
        
        p.latitude = BASE_LAT + lat_offset
        p.longitude = BASE_LNG + lng_offset
        p.save()
        count += 1
        print(f"Assigned {{p.latitude}}, {{p.longitude}} to {{p.full_name}} (ID: {{p.id}})")

    print(f"\nSuccessfully seeded {{count}} patients with dummy coordinates.")

if __name__ == '__main__':
    seed_coordinates()
