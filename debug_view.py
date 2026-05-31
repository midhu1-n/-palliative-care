import os
import django
import sys
import json

# Setup
sys.path.append(r'c:\Users\josek\OneDrive\Desktop\palliative\palliative_project')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_project.settings')
django.setup()

from django.test import RequestFactory
from api.views import get_patient_images
from api.models import VisitImage

print("--- Testing API View ---")
# Get a patient ID that has images
img = VisitImage.objects.first()
if not img:
    print("No images to test with.")
    sys.exit()

patient_id = img.visit.patient.id
print(f"Testing for Patient ID: {patient_id}")

factory = RequestFactory()
request = factory.get(f'/api/patients/{patient_id}/images')

try:
    response = get_patient_images(request, patient_id)
    print(f"Status Code: {response.status_code}")
    print(f"Content: {response.content.decode('utf-8')}")
except Exception as e:
    print(f"CRASHED: {e}")
