# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\audio_separator.pyc (Python 3.10)

import sys
import wave
import logging
import subprocess
from pathlib import Path
from app.core.config import FFMPEG_BIN
logger = logging.getLogger(__name__)
_CREATE_NO_WINDOW = 134217728 if sys.platform.startswith('win') else 0

class AudioSeparator:
    '''
    Splits vocals (speech/voice) from instrumental (background music/SFX) using
    FFmpeg DSP filters.

    This is a lightweight, dependency-free separation (bandpass for the voice
    band + center-channel cancellation for the backing track). It is not full ML
    source separation, but it is fast and runs entirely through the bundled
    FFmpeg binary, so it works in the packaged app where FFmpeg is not on PATH.
    '''
    
    def __init__(self = None, models_dir = None):
        if models_dir:
            self.models_dir = Path(models_dir)
            return None
        self.models_dir = None('resources/models')

    
    def separate_vocals(self = None, audio_path = None, output_dir = None):
        '''
        Separates vocals and instrumentals from the source media.

        Args:
            audio_path: Path to the source audio/video file.
            output_dir: Directory where vocals.wav and instrumental.wav are written.

        Returns:
            tuple[Path, Path]: Paths to (vocals_path, instrumental_path).
        '''
        src_path = Path(audio_path)
        out_dir = Path(output_dir)
        out_dir.mkdir(True, True, **('parents', 'exist_ok'))
        vocals_path = out_dir / 'vocals.wav'
        instrumental_path = out_dir / 'instrumental.wav'
        if not src_path.exists():
            raise FileNotFoundError(f'''Source audio file not found: {src_path}''')
        self._run_ffmpeg_separation(src_path, vocals_path, instrumental_path)
        return (vocals_path, instrumental_path)

    
    def _run_ffmpeg_separation(self = None, src_path = None, vocals_path = None, instrumental_path = ('src_path', Path, 'vocals_path', Path, 'instrumental_path', Path)):
        '''
        Uses FFmpeg filters to split voice and backing track:
        - Vocals: bandpass around the human speech band (~200Hz-3000Hz) + denoise.
        - Instrumental: center-channel (mid) subtraction to reduce panned-center vocals.
        '''
        logger.info(f'''Running FFmpeg separation for: {src_path}''')
        cmd_vocals = [
            FFMPEG_BIN,
            '-y',
            '-i',
            str(src_path),
            '-af',
            'bandpass=f=1600:width_type=h:width=2800,afftdn',
            '-acodec',
            'pcm_s16le',
            '-ar',
            '44100',
            '-ac',
            '1',
            str(vocals_path)]
        cmd_inst = [
            FFMPEG_BIN,
            '-y',
            '-i',
            str(src_path),
            '-af',
            'pan=stereo|c0=c0-0.5*c1|c1=c1-0.5*c0,highpass=f=80,lowpass=f=15000',
            '-acodec',
            'pcm_s16le',
            '-ar',
            '44100',
            '-ac',
            '2',
            str(instrumental_path)]
    # WARNING: Decompyle incomplete

    
    def _write_dummy_wav(self = None, path = None, channels = None):
        '''Writes a 1-second silent WAV file as a last resort.'''
        framerate = 44100
        silence = b'\x00\x00' * channels * framerate
        with wave.open(str(path), 'wb') as w:
            w.setnchannels(channels)
            w.setsampwidth(2)
            w.setframerate(framerate)
            w.writeframes(silence)
            None(None, None, None)
            return None
            with None:
                if not None:
                    pass



# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
