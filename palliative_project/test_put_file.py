import json
import urllib.request

url = "http://127.0.0.1:8000/api/visits/49"
data = {
    "is_completed": True,
    "visit_image": {}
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
