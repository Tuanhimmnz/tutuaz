# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\workers\tts_worker.pyc (Python 3.10)

import logging
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from app.services.voice_service import VoiceService
logger = logging.getLogger(__name__)

class TTSWorker(QThread):
    finished = Signal(dict)
    error = Signal(str)
    
    def __init__(self = None, voice_service = None, project_dir = None, segment_id = None, new_text = None, voice_id = None, language = None, emotion = None):
        super().__init__()
        self.voice_service = voice_service
        self.project_dir = project_dir
        self.segment_id = segment_id
        self.new_text = new_text
        self.voice_id = voice_id
        self.language = language
        self.emotion = emotion

    
    def run(self):
        pass
    # WARNING: Decompyle incomplete

    __classcell__ = None


# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
