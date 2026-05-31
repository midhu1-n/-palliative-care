import requests
import json

try:
    res = requests.get('http://127.0.0.1:8000/api/visits')
    visits = res.json()
    print(f"Total visits: {len(visits)}")
    
    # Sort by ID descending to get the newest created
    visits.sort(key=lambda x: x['id'], reverse=True)
    
    if visits:
        latest = visits[0]
        print("Latest Visit:")
        print(json.dumps(latest, indent=2))
    else:
        print("No visits found.")

except Exception as e:
    print(f"Error: {e}")
