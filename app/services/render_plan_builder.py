# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\render_plan_builder.pyc (Python 3.10)

import logging
from pathlib import Path
from app.core.json_utils import save_json
logger = logging.getLogger(__name__)

class RenderPlanBuilder:
    
    def _to_rel(self = None, path = None, base = None):
        '''
        Convert path to relative string with forward slashes (POSIX style)
        from base to ensure portability. Fallbacks to absolute as_posix.
        '''
        p = Path(path)
    # WARNING: Decompyle incomplete

    
    def build(self, recap_script, clip_candidates, voice_segments_doc, source_video, project_dir, aspect_ratio, style_preset, background_music, anti_copyright_active, anti_copyright_keep, anti_copyright_skip, video_volume = None, voice_volume = None, music_volume = None, ducking_threshold = (None, None, None, False, 3, 10, 0, 1, 0.4, 0.08, 1), playback_speed = ('recap_script', dict, 'clip_candidates', list[dict], 'voice_segments_doc', dict, 'source_video', Path, 'project_dir', Path, 'aspect_ratio', str, 'style_preset', str, 'background_music', str, 'anti_copyright_active', bool, 'anti_copyright_keep', float, 'anti_copyright_skip', float, 'video_volume', float, 'voice_volume', float, 'music_volume', float, 'ducking_threshold', float, 'playback_speed', float, 'return', dict)):
        '''
        Builds the render plan (operations list) and saves it to render_plan.json.
        No direct FFmpeg rendering is performed.
        '''
        import json
        clips_dir = project_dir / 'render' / 'clips'
        render_dir = project_dir / 'render'
        clips_dir.mkdir(True, True, **('parents', 'exist_ok'))
        render_dir.mkdir(True, True, **('parents', 'exist_ok'))
        scenes_file = project_dir / 'analysis' / 'scenes.json'
        scenes_data = { }
    # WARNING: Decompyle incomplete

    
    def build_dubbing_plan(self, translated_srt_path, voice_segments_doc, source_video, project_dir, instrumental_audio, aspect_ratio, style_preset, anti_copyright_active, video_volume = None, voice_volume = None, music_volume = None, background_music = (None, None, False, 0.5, 1, 0, None, 0.08), ducking_threshold = ('translated_srt_path', Path | str, 'voice_segments_doc', dict, 'source_video', Path, 'project_dir', Path, 'instrumental_audio', Path, 'aspect_ratio', str, 'style_preset', str, 'anti_copyright_active', bool, 'video_volume', float, 'voice_volume', float, 'music_volume', float, 'background_music', str, 'ducking_threshold', float, 'return', dict)):
        '''
        Builds a dubbing-specific render plan.
        Aligns visual clips with translated subtitle timings, dynamically adjusts playback speed 
        (down to 0.85x) and injects freeze frames to sync with TTS duration.
        Mixes dubbed voice over the separated instrumental track (and optional background music).
        '''
        import json
        import pysubs2
        VideoTools = VideoTools
        import app.services.video_tools
        video_tools = VideoTools()
        clips_dir = project_dir / 'render' / 'clips'
        render_dir = project_dir / 'render'
        clips_dir.mkdir(True, True, **('parents', 'exist_ok'))
        render_dir.mkdir(True, True, **('parents', 'exist_ok'))
        srt_path = Path(translated_srt_path)
        if not srt_path.exists():
            raise FileNotFoundError(f'''Translated SRT file not found: {srt_path}''')
        subs = pysubs2.load(str(srt_path), 'utf-8', **('encoding',))
        voice_map = (lambda .0: pass# WARNING: Decompyle incomplete
)(voice_segments_doc.get('segments', []))
        sample_rate = 44100
        channels = 1
        if voice_map:
            first_seg = list(voice_map.values())[0]
            first_seg_path = project_dir / first_seg['audio_path']
            if first_seg_path.exists():
                probe_res = video_tools.probe(str(first_seg_path))
                if probe_res.get('success'):
                    audio_stream = next((lambda .0: 
# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Warning: Stack history is empty, something wrong might have happened
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: MAP_ADD (188)
# PycBuffer::getByte(): Unexpected end of stream
