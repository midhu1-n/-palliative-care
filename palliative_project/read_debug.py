import os
path = "error_debug.txt"
if os.path.exists(path):
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        print(f.read())
else:
    print("error_debug.txt not found")
