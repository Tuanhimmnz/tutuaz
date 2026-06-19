import re
data = open(r'E:\MovieRecapTool_2.0.1_x64-setup\extracted\movie-recap-tool.exe', 'rb').read()
urls = re.findall(b'/api/[a-zA-Z0-9_/]+', data)
decoded = []
for u in urls:
    try:
        decoded.append(u.decode('ascii'))
    except Exception:
        pass
print("\n".join(sorted(list(set(decoded)))))
