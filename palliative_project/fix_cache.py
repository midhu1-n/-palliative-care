import os
import glob

base_dir = r"c:\Users\josek\OneDrive\Desktop\palliative - Mobile\palliative"

for root, _, files in os.walk(base_dir):
    for file in files:
        if file.endswith('.html'):
            filepath = os.path.join(root, file)
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            new_content = content.replace(
                "fetch(`${API_BASE}/visits`)", 
                "fetch(`${API_BASE}/visits?t=${new Date().getTime()}`)"
            )
            new_content = new_content.replace(
                "fetch(`${API_BASE}/patients/${patientId}/visits`)",
                "fetch(`${API_BASE}/patients/${patientId}/visits?t=${new Date().getTime()}`)"
            )
            
            if new_content != content:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"Updated {filepath}")
