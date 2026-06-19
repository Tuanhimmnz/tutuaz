# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\services\log_bundle.pyc (Python 3.10)

'''Collect logs + machine info into a scrubbed zip for in-app feedback reports.

The desktop shell writes logs to <workspace>/logs and <workspace>/runtime; this
gathers the tails of those, plus app/OS/GPU/license metadata, scrubs secrets
(license keys, API tokens), and returns an in-memory zip ready to upload.
'''
import io
import os
import re
import sys
import json
import uuid
import zipfile
import subprocess
from pathlib import Path
from typing import Optional
MAX_LINES = 2000
MAX_BYTES = 524288
_SCRUB = [
    (re.compile('MR-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}', re.I), 'MR-****-****-****'),
    (re.compile('\\bsk-[A-Za-z0-9]{16,}'), 'sk-***'),
    (re.compile('\\bAIza[0-9A-Za-z_\\-]{10,}'), 'AIza***'),
    (re.compile('(?i)(authorization|bearer|api[_-]?key|token|secret)\\s*[:=]\\s*\\S+'), '\\1=***')]

def _scrub(text = None):
    for pattern, repl in _SCRUB:
        text = pattern.sub(repl, text)
    return text


def _tail(path = None):
    '''Return the scrubbed tail of a log file (last MAX_LINES, capped MAX_BYTES).'''
    pass
# WARNING: Decompyle incomplete


def _detect_gpu():
    pass
# WARNING: Decompyle incomplete


def _torch_info():
    pass
# WARNING: Decompyle incomplete


def build_metadata(note = None, context = None, license_state = None):
    APP_VERSION = APP_VERSION
    import app.core.config
# WARNING: Decompyle incomplete


def build_feedback_bundle(note = None, context = None, license_state = None):
    '''Return (zip_bytes, metadata_dict). Bundle = metadata.json + logs/*.txt.'''
    meta = build_metadata(note, context, license_state)
    ws = os.environ.get('MRT_WORKSPACE')
    workspace = Path(ws) if ws else Path(__file__).resolve().parents[2]
    log_dir = workspace / 'logs'
    runtime_dir = workspace / 'runtime'
    log_files = {
        'tauri.log': log_dir / 'tauri.log',
        'sidecar.log': log_dir / 'sidecar.log',
        'omnivoice_server.log': log_dir / 'omnivoice_server.log',
        'setup_runtime.log': runtime_dir / 'setup_runtime.log',
        'pip_torch.log': runtime_dir / 'pip_torch.log',
        'pip_requirements.log': runtime_dir / 'pip_requirements.log' }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('metadata.json', json.dumps(meta, False, 2, **('ensure_ascii', 'indent')))
        for name, path in log_files.items():
            if path.exists():
                zf.writestr(f'''logs/{name}''', _tail(path))
        None(None, None, None)
    with None:
        if not None:
            pass
    buf.seek(0)
    return (buf.getvalue(), meta)

