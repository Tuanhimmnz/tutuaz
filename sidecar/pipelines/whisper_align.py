# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\whisper_align.pyc (Python 3.10)

import logging
import sys
import os
import subprocess
from pathlib import Path
from typing import List, Dict, Optional
logger = logging.getLogger('sidecar.pipelines.whisper_align')
WHISPER_MODEL_SIZE = 'medium'

def get_ffmpeg_bin():
    pass
# WARNING: Decompyle incomplete


def extract_audio(video_path = None, output_audio_path = None):
    ffmpeg_bin = get_ffmpeg_bin()
    out_p = Path(output_audio_path).resolve()
    out_p.parent.mkdir(True, True, **('parents', 'exist_ok'))
    cmd = [
        ffmpeg_bin,
        '-y',
        '-i',
        str(Path(video_path).resolve()),
        '-vn',
        '-acodec',
        'pcm_s16le',
        '-ar',
        '16000',
        '-ac',
        '1',
        str(out_p)]
    startupinfo = None
    if os.name == 'nt':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0
# WARNING: Decompyle incomplete


class WhisperTranscriber:
    
    def __init__(self):
        self._model = None

    
    def _get_model(self):
        pass
    # WARNING: Decompyle incomplete

    
    def transcribe(self = None, audio_path = None, language = None):
        model = self._get_model()
        logger.info(f'''Transcribing audio {audio_path}...''')
    # WARNING: Decompyle incomplete


