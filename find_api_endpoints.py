import re

data = open(r'E:\MovieRecapTool_2.0.1_x64-setup\extracted\movie-recap-tool.exe', 'rb').read()

# Search for API endpoints in both UTF-8 and UTF-16LE
patterns = [
    rb'api/[a-zA-Z0-9_/\-\.]+',
    rb'a\x00p\x00i\x00/\x00[a-zA-Z0-9_/\x00\-\.]+',
]

print("=== UTF-8 API endpoints ===")
matches = re.findall(rb'api/[a-zA-Z0-9_/\-\.]+', data)
for m in sorted(set(m.decode('ascii', 'ignore') for m in matches)):
    if len(m) > 5:
        print(m)

print("\n=== UTF-16LE API endpoints ===")
# Search for "api/" in UTF-16LE
utf16_pattern = rb'a\x00p\x00i\x00/\x00'
for match in re.finditer(utf16_pattern, data):
    start = match.start()
    chunk = data[start:start+200]
    # Decode UTF-16LE
    try:
        decoded = chunk.decode('utf-16-le')
        # Take until first non-printable
        clean = ''
        for c in decoded:
            if c.isprintable() or c in ' \t':
                clean += c
            else:
                break
        if clean.startswith('api/') and len(clean) > 5:
            print(clean)
    except:
        pass

print("\n=== Searching for 'dubbing' context ===")
for match in re.finditer(rb'dubbing', data, re.IGNORECASE):
    start = max(0, match.start() - 100)
    end = min(len(data), match.end() + 100)
    chunk = data[start:end]
    try:
        decoded = chunk.decode('utf-8', 'ignore')
        printable = ''.join(c if c.isprintable() or c in ' \n' else '.' for c in decoded)
        print(f"  offset {match.start()}: ...{printable}...")
    except:
        pass

print("\n=== Searching for 'target_lang' or 'source_lang' or 'voiceLang' or 'subLang' ===")
for pattern_str in [b'target_lang', b'source_lang', b'voiceLang', b'subLang', b'voice_lang', b'sub_lang', b'readLanguage', b'subtitleLanguage']:
    matches = list(re.finditer(pattern_str, data, re.IGNORECASE))
    if matches:
        print(f"  Found '{pattern_str.decode()}' {len(matches)} times")
        for m in matches[:5]:
            start = max(0, m.start() - 50)
            end = min(len(data), m.end() + 50)
            chunk = data[start:end]
            printable = ''.join(c if c.isprintable() else '.' for c in chunk.decode('utf-8', 'ignore'))
            print(f"    offset {m.start()}: {printable}")
