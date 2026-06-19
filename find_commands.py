import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

data = open(r'E:\MovieRecapTool_2.0.1_x64-setup\extracted\movie-recap-tool.exe', 'rb').read()

# Search for "plan" related strings in the binary
print("=== Searching for plan-related strings ===")
for pattern_str in [b'plan', b'"free"', b'"full"', b'free_plan', b'full_plan', b'dubbing_only', b'thuyet_minh', b'recap_mode']:
    # Find in regular content
    count = 0
    for m in re.finditer(pattern_str, data, re.IGNORECASE):
        start = max(0, m.start() - 50)
        end = min(len(data), m.end() + 50)
        chunk = data[start:end]
        printable = ''.join(c if (c.isascii() and c.isprintable()) else '.' for c in chunk.decode('utf-8', 'ignore'))
        # Only show entries that look like actual app code, not random data
        if any(kw in printable.lower() for kw in ['license', 'recap', 'dub', 'mode', 'status', 'activate']):
            if count < 5:
                print(f"  '{pattern_str.decode()}' at {m.start()}: {printable}")
            count += 1
    if count > 0:
        print(f"  -> Total relevant: {count}")

# Search for the specific text shown in UI
print("\n=== Searching for UI text strings ===")
for text in [b'Mien phi', b'chi Thuyet minh', b'Recap', b'watermark']:
    matches = list(re.finditer(text, data, re.IGNORECASE))
    if matches:
        print(f"\n  '{text.decode()}': {len(matches)} occurrences")
        for m in matches[:3]:
            start = max(0, m.start() - 80)
            end = min(len(data), m.end() + 80)
            chunk = data[start:end]
            printable = ''.join(c if (c.isascii() and c.isprintable()) else '.' for c in chunk.decode('utf-8', 'ignore'))
            print(f"    offset {m.start()}: {printable[:200]}")

# Search for the select_srt_file and restart_sidecar commands mentioned earlier
# to understand the full command set
print("\n=== Full Tauri command list ===")
# Extract all strings from the command region 
start = 10242100
end = 10243800
chunk = data[start:end]
# Look for sequences of printable ASCII
import re
strings = re.findall(rb'[a-zA-Z_]{4,}', chunk)
for s in strings:
    try:
        print(f"  {s.decode('ascii')}")
    except:
        pass
