# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\voice_service.pyc (Python 3.10)

import hashlib
import logging
import shutil
import wave
import requests
from pathlib import Path
import app.core.config
config = config
core
from app.core.json_utils import save_json
from app.services.video_tools import VideoTools
logger = logging.getLogger(__name__)
VOICE_CACHE_DIR = config.VOICE_CACHE_DIR
OMNIVOICE_API_KEY = config.OMNIVOICE_API_KEY
OMNIVOICE_URL = config.OMNIVOICE_URL

class VoiceService:
    
    def __init__(self = None, video_tools = None):
        if not video_tools:
            pass
        self.video_tools = VideoTools()

    
    def generate_segments(self, recap_script, project_dir = None, voice_id = None, language = None, emotion = ('recap_script', dict, 'project_dir', Path, 'voice_id', str, 'language', str, 'emotion', str, 'return', dict)):
        '''
        Generates voice audio segment files using Omnivoice for each narration segment.
        Saves metadata to voice_segments.json and tracks timestamps.
        '''
        segment_dir = project_dir / 'audio' / 'segments'
        segment_dir.mkdir(True, True, **('parents', 'exist_ok'))
        project_config_path = project_dir / 'project_config.json'
        config_data = { }
    # WARNING: Decompyle incomplete

    
    def generate_segments_from_srt(self, srt_path = None, project_dir = None, voice_id = None, language = ('srt_path', Path, 'project_dir', Path, 'voice_id', str, 'language', str, 'return', dict)):
        '''
        Generates voice audio segment files using Omnivoice for each translated subtitle line.
        Saves metadata to voice_segments.json and tracks timestamps.
        '''
        import pysubs2
        segment_dir = project_dir / 'audio' / 'segments'
        segment_dir.mkdir(True, True, **('parents', 'exist_ok'))
        subs = pysubs2.load(str(srt_path), 'utf-8', **('encoding',))
        segments_out = []
        cursor = 0
        for idx, event in enumerate(subs):
            seg_id = idx + 1
            narration = event.text.strip()
            audio_rel = Path('audio') / 'segments' / f'''seg_{seg_id:03d}.wav'''
            audio_abs = project_dir / audio_rel
            result = self.generate_one(narration, voice_id, language, '', audio_abs, **('text', 'voice_id', 'language', 'emotion_tag', 'output_path'))
            if not result['success']:
                raise RuntimeError(result.get('error', f'''Omnivoice failed to generate audio for segment {seg_id}: {result.get('error')}'''))
            raw_duration = float(result['duration'])
            default_padding = 0.5
            self._append_silence_to_wav(audio_abs, default_padding)
            total_duration = raw_duration + default_padding
            segments_out.append({
                'segment_id': seg_id,
                'narration': narration,
                'audio_path': str(audio_rel).replace('\\', '/'),
                'start': round(cursor, 3),
                'end': round(cursor + total_duration, 3),
                'raw_duration': round(raw_duration, 3),
                'silent_padding': default_padding,
                'duration': round(total_duration, 3),
                'origin_start': round(event.start / 1000, 3),
                'origin_end': round(event.end / 1000, 3),
                'origin_duration': round((event.end - event.start) / 1000, 3) })
            cursor += total_duration
        doc = {
            'segments': segments_out,
            'concat_audio_path': 'audio/voice.wav' }
        save_json(doc, project_dir / 'analysis' / 'voice_segments.json')
        return doc

    
    def generate_one(self, text, voice_id = None, language = None, emotion_tag = None, output_path = ('', None, None), emotion = ('text', str, 'voice_id', str, 'language', str, 'emotion_tag', str, 'output_path', Path, 'emotion', str, 'return', dict)):
        """
        Generate audio for a single text fragment, checking Cache first.
        emotion_tag: Omnivoice inline tag like '[excited]', or '' to skip.
        Falls back to dummy wave file generation if Omnivoice key is missing.
        """
        if not emotion is not None and emotion_tag:
            emotion_tag = _resolve_emotion_tag(emotion)
        clean_text = _preprocess_tts_text(text)
        tts_text = clean_text
        if not OMNIVOICE_URL:
            pass
        omnivoice_url = ''
        if not OMNIVOICE_API_KEY:
            pass
        omnivoice_api_key = ''
        cache_key = self._make_cache_key(tts_text, voice_id, language, emotion_tag, omnivoice_url)
        cache_file = Path(VOICE_CACHE_DIR) / f'''{cache_key}.wav'''
        output_path.parent.mkdir(True, True, **('parents', 'exist_ok'))
        if cache_file.exists():
            shutil.copy(cache_file, output_path)
            return {
                'success': True,
                'audio_path': str(output_path),
                'from_cache': True,
                'duration': self._probe_duration(output_path) }
        if not None:
            estimated_duration = max(2, len(clean_text) / 15)
            logger.info(f'''Omnivoice not configured. Generating dummy WAV of {estimated_duration:.2f}s.''')
            self._generate_dummy_wav(output_path, estimated_duration)
            cache_file.parent.mkdir(True, True, **('parents', 'exist_ok'))
            shutil.copy(output_path, cache_file)
            return {
                'success': True,
                'audio_path': str(output_path),
                'from_cache': False,
                'duration': round(estimated_duration, 3) }
        voice_payload = None(voice_id)
        voice_name = voice_payload['voice_id']
    # WARNING: Decompyle incomplete

    
    def generate_single_segment(self, project_dir, segment_id, new_text = None, voice_id = None, language = None, emotion = ('project_dir', Path, 'segment_id', int, 'new_text', str, 'voice_id', str, 'language', str, 'emotion', str, 'return', dict)):
        """
        Regenerates a single audio segment's WAV file, recalculates the timeline offset
        for all active segments, saves updated metadata, and concats the full audio.
        """
        load_json = load_json
        import app.core.json_utils
        voice_segments_path = project_dir / 'analysis' / 'voice_segments.json'
        voice_doc = load_json(voice_segments_path)
        emotion_tag = _resolve_emotion_tag(emotion)
        cursor = 0
        for seg in voice_doc.get('segments', []):
            seg_id = int(seg['segment_id'])
            if seg_id == segment_id:
                seg['narration'] = new_text
                audio_rel = Path(seg['audio_path'])
                audio_abs = project_dir / audio_rel
                silent_padding = seg.get('silent_padding', 0)
                result = self.generate_one(new_text, voice_id, language, emotion_tag, audio_abs, **('text', 'voice_id', 'language', 'emotion_tag', 'output_path'))
                if not result['success']:
                    return {
                        'success': False,
                        'error': result.get('error', 'Omnivoice failed') }
                raw_duration = None(result['duration'])
                self._append_silence_to_wav(audio_abs, silent_padding)
                total_duration = raw_duration + silent_padding
                seg['raw_duration'] = round(raw_duration, 3)
                seg['silent_padding'] = silent_padding
                seg['duration'] = round(total_duration, 3)
            seg['start'] = round(cursor, 3)
            seg['end'] = round(cursor + seg['duration'], 3)
            cursor += seg['duration']
        save_json(voice_doc, voice_segments_path)
        concat_result = self.concat_segments(voice_doc, project_dir, self.video_tools)
        if not concat_result.get('success'):
            return {
                'success': False,
                'error': concat_result.get('error', 'Concat audio failed') }
        return {
            'success': None,
            'voice_doc': voice_doc }

    
    def concat_segments(self = None, voice_doc = None, project_dir = None, video_tools = ('voice_doc', dict, 'project_dir', Path, 'return', dict)):
        '''Concatenate all individual segment audio tracks into one unified voice.wav.'''
        inputs = (lambda .0 = None: [ str(project_dir / item['audio_path']) for item in .0 ])(voice_doc['segments'])
        output = project_dir / voice_doc['concat_audio_path']
        return video_tools.concat_audio(inputs, str(output))

    
    def _append_silence_to_wav(self = None, file_path = None, silence_duration = None):
        '''Appends digital silence (zeros) to the end of a 16-bit PCM WAV file.'''
        if silence_duration <= 0:
            return None
        with wave.open(str(file_path), 'rb') as r:
            params = r.getparams()
            nchannels = params.nchannels
            sampwidth = params.sampwidth
            framerate = params.framerate
            nframes = params.nframes
            data = r.readframes(nframes)
            None(None, None, None)
        with None:
            if not None:
                pass
        silence_frames = int(framerate * silence_duration)
        silence_data = b'\x00' * silence_frames * nchannels * sampwidth
        with wave.open(str(file_path), 'wb') as w:
            w.setparams(params)
            w.writeframes(data)
            w.writeframes(silence_data)
            None(None, None, None)
            return None
            with None:
                if not None:
                    pass
        :
            if silence_duration <= 0:
                return None
            with wave.open(str(file_path), 'rb') as r:
                params = r.getparams()
                nchannels = params.nchannels
                sampwidth = params.sampwidth
                framerate = params.framerate
                nframes = params.nframes
                data = r.readframes(nframes)
                None(None, None, None)
            with None:
                if not None:
                    pass
            silence_frames = int(framerate * silence_duration)
            silence_data = b'\x00' * silence_frames * nchannels * sampwidth
            with wave.open(str(file_path), 'wb') as w:
                w.setparams(params)
                w.writeframes(data)
                w.writeframes(silence_data)
                None(None, None, None)
                return None
                with None:
                    if not None:
                        pass
            
            return None
        return None
    # WARNING: Decompyle incomplete

    
    def update_silent_padding(self = None, project_dir = None, segment_id = None, padding = (True,), render_audio = ('project_dir', Path, 'segment_id', int, 'padding', float, 'render_audio', bool, 'return', dict)):
        '''
        Updates the silent padding of a single segment. Recalculates start/end times for all segments,
        saves to voice_segments.json. Optionally regenerates the WAV file and full voice.wav if render_audio=True.
        '''
        load_json = load_json
        save_json = save_json
        import app.core.json_utils
        voice_segments_path = project_dir / 'analysis' / 'voice_segments.json'
        if not voice_segments_path.exists():
            return {
                'success': False,
                'error': 'voice_segments.json not found' }
        voice_doc = None(voice_segments_path)
        project_config_path = project_dir / 'project_config.json'
        config_data = { }
    # WARNING: Decompyle incomplete

    
    def update_bulk_silent_padding(self = None, project_dir = None, paddings_map = None, render_audio = (True,)):
        '''
        Updates the silent padding of multiple segments at once. Recalculates offsets,
        saves to voice_segments.json. Optionally regenerates WAVs and re-concats voice.wav if render_audio=True.
        '''
        import shutil
        load_json = load_json
        save_json = save_json
        import app.core.json_utils
        voice_segments_path = project_dir / 'analysis' / 'voice_segments.json'
        if not voice_segments_path.exists():
            return {
                'success': False,
                'error': 'voice_segments.json not found' }
        voice_doc = None(voice_segments_path)
        project_config_path = project_dir / 'project_config.json'
        config_data = { }
    # WARNING: Decompyle incomplete

    
    def save_all_changes(self, project_dir, narrations_map, paddings_map = None, voice_id = None, language = None, emotion = ('project_dir', Path, 'narrations_map', dict, 'paddings_map', dict, 'voice_id', str, 'language', str, 'emotion', str, 'return', dict)):

# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# WARNING: Circular reference detected
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# PycBuffer::getByte(): Unexpected end of stream
