try:
    with open('error.log', 'r', encoding='utf-16le', errors='ignore') as f:
        lines = f.readlines()
        for line in lines[-20:]:
            print(line.strip())
except Exception as e:
    print(f"Failed to read with utf-16le: {e}")
    try:
        with open('error.log', 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
            for line in lines[-20:]:
                print(line.strip())
    except:
        pass
