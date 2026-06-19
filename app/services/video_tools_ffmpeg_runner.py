# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\video_tools_ffmpeg_runner.pyc (Python 3.10)

import re
import logging
import subprocess
from pathlib import Path
from typing import Callable
logger = logging.getLogger(__name__)

def parse_time_to_seconds(time_str = None):
    '''Converts HH:MM:SS.xx or decimal seconds format to float seconds.'''
    pass
# WARNING: Decompyle incomplete


def run_ffmpeg_command(cmd = None, total_duration = None, on_progress = None):
    '''Executes an FFmpeg command and reports progress if a callback is provided.
    
    Returns:
        dict: {"success": bool, "stdout": str, "stderr": str, "error": str | None}
    '''
    logger.info('Executing command: %s', ' '.join(cmd))
# WARNING: Decompyle incomplete


# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
