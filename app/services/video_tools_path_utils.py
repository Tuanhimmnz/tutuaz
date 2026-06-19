# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\video_tools_path_utils.pyc (Python 3.10)

import sys
from pathlib import Path

def escape_ffmpeg_filter_path(path = None):
    '''Escapes a path to be safely used inside an FFmpeg filter (like subtitles filter).
    
    Tries to convert the path to a relative path from the workspace BASE_DIR first
    to eliminate colons and drive letters completely on Windows.
    '''
    BASE_DIR = BASE_DIR
    import app.core.config
    abs_path = Path(path).resolve()
# WARNING: Decompyle incomplete


# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
