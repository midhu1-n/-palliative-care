import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_project.settings')
django.setup()

from api.models import Visit

visits = Visit.objects.all().order_by('-id')[:5]
for v in visits:
    print(f"Visit ID: {v.id}, Patient: {v.patient_id}, Completed: {v.is_completed}, Scheduled: {v.scheduled_date}, Visit Date: {v.visit_date}, BP: {v.bp}")
