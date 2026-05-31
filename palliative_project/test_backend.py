
import json
import urllib.request

url = "http://127.0.0.1:8000/api/visits/32"
data = {
    "bp": "120/80",
    "sugar": "140",
    "pulse": "72",
    "is_completed": True
}
json_data = json.dumps(data).encode('utf-8')

req = urllib.request.Request(url, data=json_data, method='PUT')
req.add_header('Content-Type', 'application/json')

try:
    with urllib.request.urlopen(req) as response:
        print(f"Status: {response.status}")
        print(response.read().decode('utf-8'))
except Exception as e:
    print(f"Error: {e}")
