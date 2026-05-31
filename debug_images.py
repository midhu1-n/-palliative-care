import os
import django
import sys

# Setup Django environment
sys.path.append(r'c:\Users\josek\OneDrive\Desktop\palliative\palliative_project')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_project.settings')
django.setup()

from api.models import VisitImage, Visit, Patient

print("--- Debugging Images ---")
print(f"Total VisitImages: {VisitImage.objects.count()}")

for img in VisitImage.objects.all():
    print(f"Image ID: {img.id}")
    print(f"  Url: {img.image.url}")
    print(f"  Visit ID: {img.visit.id}")
    print(f"  Patient: {img.visit.patient.full_name}")
    print(f"  Type: {img.image_type}")
    print(f"  Summary: {img.summary[:50]}...")

if VisitImage.objects.count() == 0:
    print("No images found in database.")
