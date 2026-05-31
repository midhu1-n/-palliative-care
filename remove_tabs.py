import os, re

dir_path = r"c:\Users\josek\OneDrive\Desktop\palliative - Mobile\palliative"

for root, dirs, files in os.walk(dir_path):
    if "www" in dirs:
        dirs.remove("www")
    for file in files:
        if file.endswith(".html"):
            filepath = os.path.join(root, file)
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            new_content = re.sub(r'\s*<button class="tab-btn" onclick="showTab\(\'inventory\'\)">Inventory</button>', '', content)
            new_content = re.sub(r'\s*<a href="voice\.html[^>]*>.*?Voice.*?</a>', '', new_content, flags=re.IGNORECASE | re.DOTALL)

            if new_content != content:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(new_content)
                print(f"Updated {file}")
print("Cleanup complete.")
