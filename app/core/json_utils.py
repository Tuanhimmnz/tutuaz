# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\core\json_utils.pyc (Python 3.10)

import json
from pathlib import Path

def load_json(path = None):
    '''Loads and parses JSON from the specified file path.'''
    with open(path, 'utf-8', **('encoding',)) as f:
        None(None, None, None)
        return json.load(f)
        with None:
            if not None:
                pass


def save_json(data = None, path = None, indent = None):
    '''Saves the given data as JSON to the specified file path, creating directories if needed.'''
    path = Path(path)
    path.parent.mkdir(True, True, **('parents', 'exist_ok'))
    with open(path, 'w', 'utf-8', **('encoding',)) as f:
        json.dump(data, f, False, indent, **('ensure_ascii', 'indent'))
        None(None, None, None)
        return None
        with None:
            if not None:
                pass


def safe_parse_json(raw = None):
    '''Safely parses a JSON string, stripping markdown code blocks and repairing malformed JSON if needed.'''
    text = raw.strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[-1].rsplit('```', 1)[0].strip()
        if text.startswith('json\n') or text.startswith('json\r\n'):
            text = text.split('\n', 1)[-1].strip()
# WARNING: Decompyle incomplete


# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
