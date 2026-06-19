import re
import sys

# Force UTF-8 output
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

data = open(r'E:\MovieRecapTool_2.0.1_x64-setup\extracted\movie-recap-tool.exe', 'rb').read()

print("=== Searching for language dropdown patterns ===")
for pattern in [
    b'Ti\xe1\xba\xbfng Vi\xe1\xbb\x87t',  # Tiếng Việt in UTF-8
    b'English',
    b'Bahasa',
]:
    matches = list(re.finditer(pattern, data))
    if matches:
        print(f"\nFound pattern {len(matches)} times")
        for m in matches[:3]:
            start = max(0, m.start() - 200)
            end = min(len(data), m.end() + 200)
            chunk = data[start:end]
            # Only show ASCII-safe printable chars
            printable = ''.join(c if (c.isascii() and c.isprintable()) else '.' for c in chunk.decode('utf-8', 'ignore'))
            print(f"  offset {m.start()}: ...{printable[:300]}...")

print("\n=== Searching for sidecar_url / fetch patterns ===")
for pattern in [b'sidecar', b'18765', b'8088', b'localhost']:
    matches = list(re.finditer(pattern, data))
    if matches:
        pname = pattern.decode('ascii', 'ignore')
        print(f"\nFound '{pname}' {len(matches)} times")
        for m in matches[:3]:
            start = max(0, m.start() - 100)
            end = min(len(data), m.end() + 100)
            chunk = data[start:end]
            printable = ''.join(c if (c.isascii() and c.isprintable()) else '.' for c in chunk.decode('utf-8', 'ignore'))
            print(f"  offset {m.start()}: ...{printable[:250]}...")

print("\n=== Searching for Tauri invoke/command patterns ===")
for pattern in [b'invoke', b'get_supported', b'get_languages', b'supported_languages', b'dubbing_config']:
    matches = list(re.finditer(pattern, data, re.IGNORECASE))
    if matches:
        pname = pattern.decode('ascii', 'ignore')
        print(f"\nFound '{pname}' {len(matches)} times")
        for m in matches[:5]:
            start = max(0, m.start() - 80)
            end = min(len(data), m.end() + 80)
            chunk = data[start:end]
            printable = ''.join(c if (c.isascii() and c.isprintable()) else '.' for c in chunk.decode('utf-8', 'ignore'))
            print(f"  offset {m.start()}: ...{printable[:200]}...")

print("\n=== Searching for Tauri Rust command names ===")
for pattern in [b'check_sidecar', b'get_project_state', b'get_app_config', b'get_settings', b'translate_mode', b'dub_mode']:
    matches = list(re.finditer(pattern, data, re.IGNORECASE))
    if matches:
        pname = pattern.decode('ascii', 'ignore')
        print(f"\nFound '{pname}' {len(matches)} times")
        for m in matches[:3]:
            start = max(0, m.start() - 100)
            end = min(len(data), m.end() + 100)
            chunk = data[start:end]
            printable = ''.join(c if (c.isascii() and c.isprintable()) else '.' for c in chunk.decode('utf-8', 'ignore'))
            print(f"  offset {m.start()}: ...{printable[:250]}...")

# Search for Tauri command registration patterns
print("\n=== Searching for tauri::generate_handler patterns ===")
for pattern in [b'generate_handler', b'__cmd__', b'tauri_command']:
    matches = list(re.finditer(pattern, data))
    if matches:
        pname = pattern.decode('ascii', 'ignore')
        print(f"\nFound '{pname}' {len(matches)} times")
        for m in matches[:5]:
            start = max(0, m.start() - 50)
            end = min(len(data), m.end() + 80)
            chunk = data[start:end]
            printable = ''.join(c if (c.isascii() and c.isprintable()) else '.' for c in chunk.decode('utf-8', 'ignore'))
            print(f"  offset {m.start()}: {printable[:180]}")
