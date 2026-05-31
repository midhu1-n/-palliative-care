
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_project.settings')
django.setup()

from api.models import Visit

try:
    latest_visit = Visit.objects.latest('id')
    print(f"Latest Visit ID: {latest_visit.id}")
    print(f"Patient: {latest_visit.patient.full_name}")
    print(f"Visit Date: {latest_visit.visit_date}")
    print(f"BP: '{latest_visit.bp}'")
    print(f"Sugar: '{latest_visit.sugar}'")
    print(f"Pulse: '{latest_visit.pulse}'")
    print(f"Completed: {latest_visit.is_completed}")
except Visit.DoesNotExist:
    print("No visits found.")
