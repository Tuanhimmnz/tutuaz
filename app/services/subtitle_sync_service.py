# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\subtitle_sync_service.pyc (Python 3.10)

import logging
from pathlib import Path
import pysubs2
from faster_whisper import WhisperModel
from app.core.config import WHISPER_MODEL_SIZE
logger = logging.getLogger(__name__)

class SubtitleSyncService:
    _model = None
    
    def get_model(cls = None):
        '''Lazy loads and caches the WhisperModel instance to prevent reload overhead.'''
        pass
    # WARNING: Decompyle incomplete

    get_model = None(get_model)
    
    def transcribe_voice(self = None, voice_wav_path = None, language = None, on_progress = (None, None)):
        '''
        Transcribes the concatenated audio file word-by-word using faster-whisper.
        Feeds progress reports to callback.
        '''
        model = self.get_model()
    # WARNING: Decompyle incomplete

    
    def export_srt(self = None, segments = None, output_path = None):
        '''Exports parsed transcript segments to standard SubRip (.srt) file.'''
        subs = pysubs2.SSAFile()
        for seg in segments:
            subs.append(pysubs2.SSAEvent(int(seg['start'] * 1000), int(seg['end'] * 1000), seg['text'], **('start', 'end', 'text')))
        output_path.parent.mkdir(True, True, **('parents', 'exist_ok'))
        subs.save(str(output_path))

    
    def export_srt_from_segments(self = None, segments = None, output_path = None):
        '''
        Exports SubRip (.srt) directly from the pre-calculated timings in voice_segments.json.
        Subtracts silent_padding from the end duration to ensure subtitle disappears during silence.
        '''
        subs = pysubs2.SSAFile()
        for seg in segments:
            start_ms = int(float(seg['start']) * 1000)
            raw_dur = float(seg.get('raw_duration', 0))
            if raw_dur <= 0.01:
                dur = float(seg.get('duration', 0))
                pad = float(seg.get('silent_padding', 0.5))
                raw_dur = max(0.1, dur - pad)
            end_ms = start_ms + int(raw_dur * 1000)
            subs.append(pysubs2.SSAEvent(start_ms, end_ms, seg.get('narration', '').strip(), **('start', 'end', 'text')))
        output_path.parent.mkdir(True, True, **('parents', 'exist_ok'))
        subs.save(str(output_path), 'utf-8', **('encoding',))



# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
