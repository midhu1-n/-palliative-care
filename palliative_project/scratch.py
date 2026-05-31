import json
import urllib.request

url = "http://127.0.0.1:8000/api/visits/1"
data = {"is_completed": True, "service_performed": "Test"}
req = urllib.request.Request(url, data=json.dumps(data).encode('utf-8'), method='PUT')
req.add_header('Content-Type', 'application/json')

try:
    with urllib.request.urlopen(req) as response:
        print("PUT Status:", response.status)
        print("PUT Response:", response.read().decode('utf-8'))
        
    req2 = urllib.request.Request(url, method='GET')
    with urllib.request.urlopen(req2) as response2:
        print("GET Status:", response2.status)
        visit_data = json.loads(response2.read().decode('utf-8'))
        print("is_completed is:", visit_data.get('is_completed'))
except Exception as e:
    print(f"Error: {e}")
