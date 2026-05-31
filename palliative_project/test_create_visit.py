
import json
import urllib.request
import datetime

url = "http://127.0.0.1:8000/api/visits"
data = {
    "patient_id": 1, # Assuming patient 1 exists
    "visit_date": datetime.date.today().strftime("%Y-%m-%d"),
    "service_performed": "Test Service",
    "condition_assessment": "Stable",
    "bp": "110/70",
    "sugar": "95",
    "pulse": "68",
    "is_completed": True
}
json_data = json.dumps(data).encode('utf-8')

req = urllib.request.Request(url, data=json_data, method='POST')
req.add_header('Content-Type', 'application/json')

try:
    with urllib.request.urlopen(req) as response:
        print(f"Status: {response.status}")
        resp_data = json.loads(response.read().decode('utf-8'))
        print(f"Response: {resp_data}")

        # Check DB
        import os
        import django
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'palliative_project.settings')
        django.setup()
        from api.models import Visit
        v = Visit.objects.get(pk=resp_data['id'])
        print(f"DB Verification: ID={v.id}, BP='{v.bp}', Completed={v.is_completed}")

except Exception as e:
    print(f"Error: {e}")
