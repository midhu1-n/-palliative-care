import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_project.settings')
django.setup()

from api.models import Patient, Doctor
from django.contrib.auth.models import User

print("--- Doctors ---")
for d in Doctor.objects.all():
    print(f"Name: Dr. {d.name}, Username: {d.user.username if d.user else 'N/A'}")

print("\n--- Patients ---")
patients = Patient.objects.exclude(phone__isnull=True).exclude(phone='')
for p in patients[:5]:
    try:
        user = p.user
        username = user.username if user else "No user attached"
        print(f"Name: {p.full_name}, Phone (Login): {p.phone}, User: {username}")
    except Exception as e:
        print(f"Error for patient {p.full_name}: {e}")
