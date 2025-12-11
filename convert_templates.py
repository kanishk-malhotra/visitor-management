import os

template_dir = './templates'  # your templates folder

for root, _, files in os.walk(template_dir):
    for file in files:
        if file.endswith('.html'):
            path = os.path.join(root, file)
            with open(path, 'rb') as f:
                content = f.read()
            try:
                content.decode('utf-8')  # check if already utf-8
            except UnicodeDecodeError:
                # convert from windows-1252 to utf-8
                content = content.decode('windows-1252').encode('utf-8')
                with open(path, 'wb') as f:
                    f.write(content)
                print(f"Converted {path} to UTF-8")
