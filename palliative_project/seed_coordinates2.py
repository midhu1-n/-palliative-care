import os
import django
import random

# Configure Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_project.settings')
django.setup()

from api.models import Patient

def randomize_patient_locations():
    # Base coordinates provided by the user
    # 9.667504653989921 76.62053449219125
    base_lat = 9.667504653989921
    base_lon = 76.62053449219125

    patients = Patient.objects.all()
    count = 0
    
    for patient in patients:
        # Generate a small random offset to scatter patients
        # roughly within a few kilometers
        # 1 degree of latitude is ~111km, so 0.01 is ~1.1km
        lat_offset = random.uniform(-0.02, 0.02)
        lon_offset = random.uniform(-0.02, 0.02)
        
        patient.latitude = base_lat + lat_offset
        patient.longitude = base_lon + lon_offset
        patient.save()
        
        count += 1

    print(f"Successfully updated locations for {count} patients.")

if __name__ == '__main__':
    randomize_patient_locations()
