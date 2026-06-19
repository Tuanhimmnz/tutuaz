# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\transcript_service.pyc (Python 3.10)

import logging
import shutil
import sys
from pathlib import Path
from typing import Callable
import pysubs2
from app.core.json_utils import save_json
logger = logging.getLogger(__name__)

class TranscriptService:
    
    def __init__(self):
        self._model = None

    
    def _get_model(self):
        '''Lazy loads the WhisperModel instance to save startup time and memory.'''
        pass
    # WARNING: Decompyle incomplete

    
    def load_srt(self = None, srt_path = None):
        '''Loads and parses subtitles (SRT, ASS, VTT) using pysubs2.
        
        Returns a list of normalized segment dicts.
        '''
        pass
    # WARNING: Decompyle incomplete

    
    def align_srt(self = None, video_path = None, srt_path = None, output_path = ('video_path', str, 'srt_path', str, 'output_path', str, 'return', str)):
        """Aligns subtitles to the video's audio track using ffsubsync.
        
        Falls back to copying the original subtitle if ffsubsync fails or is unavailable.
        """
        import subprocess
        python_bin = Path(sys.executable)
        ffsubsync_bin = python_bin.parent / 'ffsubsync'
        if sys.platform.startswith('win'):
            ffsubsync_bin = python_bin.parent / 'ffsubsync.exe'
            if not ffsubsync_bin.exists():
                ffsubsync_bin = python_bin.parent / 'ffs.exe'
        cmd = [
            str(ffsubsync_bin) if ffsubsync_bin.exists() else 'ffsubsync',
            str(Path(video_path).resolve()),
            '-i',
            str(Path(srt_path).resolve()),
            '-o',
            str(Path(output_path).resolve())]
        logger.info('Aligning subtitle with command: %s', ' '.join(cmd))
    # WARNING: Decompyle incomplete

    
    def transcribe(self = None, audio_path = None, language = None, on_progress = (None, None)):
        '''Transcribes the given audio file using faster-whisper.
        
        Word timestamps are extracted, and progress is reported dynamically based on end times.
        '''
        model = self._get_model()
        logger.info('Starting transcription of %s', audio_path)
    # WARNING: Decompyle incomplete

    
    def transcribe_video(self = None, video_path = None, temp_audio_path = None, language = (None, None), on_progress = ('video_path', str, 'temp_audio_path', str | Path, 'language', str | None, 'on_progress', Callable[([
        float], None)], 'return', list[dict])):
        '''Extracts the audio track from the video first, then transcribes it using Whisper.'''
        VideoTools = VideoTools
        import app.services.video_tools
        logger.info('Extracting audio from video %s to %s', video_path, temp_audio_path)
        vt = VideoTools()
        res = vt.extract_audio(video_path, str(temp_audio_path))
        if not res.get('success'):
            raise RuntimeError(f'''Failed to extract audio from video: {res.get('error')}''')
        return self.transcribe(str(temp_audio_path), language, on_progress, **('language', 'on_progress'))

    
    def export_srt(self = None, segments = None, output_path = None):
        '''Exports the normalized segments list to an SRT subtitle file.'''
        subs = pysubs2.SSAFile()
        for index, seg in enumerate(segments):
            event = pysubs2.SSAEvent(int(seg['start'] * 1000), int(seg['end'] * 1000), seg['text'], **('start', 'end', 'text'))
            subs.append(event)
        out_p = Path(output_path).resolve()
        out_p.parent.mkdir(True, True, **('parents', 'exist_ok'))
        subs.save(str(out_p), 'utf-8', **('encoding',))
        logger.info('Exported SRT to %s', output_path)

    
    def export_json(self = None, segments = None, output_path = None):
        '''Exports the normalized segments list to a JSON file.'''
        save_json(segments, output_path)
        logger.info('Exported JSON to %s', output_path)



# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
