import json
import urllib.request

url = "http://127.0.0.1:8000/api/visits/49"
data = {
    "symptoms_malayalam": "",
    "symptoms_english": "",
    "notes_malayalam": "",
    "notes_english": "",
    "service_malayalam": "",
    "service_english": "",
    "time_spent": "45 mins",
    "condition_assessment": "Stable",
    "bp": "120/80",
    "sugar": "95",
    "pulse": "75",
    "is_completed": True,
    "visit_date": "2026-05-06"
}

req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), method='PUT')
req.add_header('Content-Type', 'application/json')

try:
    with urllib.request.urlopen(req) as response:
        print("PUT Status:", response.status)
        print("PUT Response:", response.read().decode('utf-8'))
except urllib.error.HTTPError as e:
    print(f"HTTP Error {e.code}: {e.read().decode('utf-8')}")
except Exception as e:
    print(f"Error: {e}")
