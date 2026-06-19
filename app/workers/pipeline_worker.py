# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\workers\pipeline_worker.pyc (Python 3.10)

import logging
import shutil
import copy
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from app.core import pipeline_state as state_mgr
from app.core.config import PROJECTS_DIR
from app.core.json_utils import save_json, load_json
from app.services.video_tools import VideoTools
from app.services.transcript_service import TranscriptService
from app.services.subtitle_scene_mapper import map_subtitles_to_scenes
from app.services.scene_detection_service import SceneDetectionService
from app.services.keyframe_service import KeyframeService
from app.services.ai import create_ai_service
from app.services.clip_finder import ClipFinder
from app.services.subtitle_importance_selector import SubtitleImportanceSelector
from app.services.voice_service import VoiceService
from app.services.subtitle_sync_service import SubtitleSyncService
from app.services.render_plan_builder import RenderPlanBuilder
logger = logging.getLogger(__name__)
ANALYSIS_STEPS = [
    'proxy',
    'metadata',
    'transcript',
    'scene_detect',
    'subtitle_map',
    'keyframes',
    'ai_full',
    'clip_find',
    'voice_segments',
    'voice_concat',
    'voice_srt',
    'render_plan']
RENDER_STEPS = [
    'render']

class PipelineWorker(QThread):
    progress = Signal(str, float)
    step_done = Signal(str, dict)
    pipeline_done = Signal(str)
    error = Signal(str, str)
    
    def __init__(self = None, project_id = None, run_render = None, project_config = None, custom_output_path = None):
        super().__init__()
        self.project_id = project_id
        self.run_render = run_render
        self.custom_output_path = custom_output_path
        self.project_dir = PROJECTS_DIR / project_id
        self.project_dir.mkdir(True, True, **('parents', 'exist_ok'))
        self.config_path = self.project_dir / 'project_config.json'
        if project_config:
            self.config = project_config
            save_json(self.config, self.config_path)
        elif self.config_path.exists():
            self.config = load_json(self.config_path)
        else:
            self.config = { }
        self._init_services()

    
    def _init_services(self):
        '''Lazy loads or initializes all backend services.'''
        self.video_tools = VideoTools()
        self.transcript_service = TranscriptService()
        self.map_subtitles_to_scenes = map_subtitles_to_scenes
        self.scene_detection_service = SceneDetectionService()
        self.keyframe_service = KeyframeService()
        self.ai_service = create_ai_service(self.config.get('ai_provider'))
        self.clip_finder = ClipFinder()
        self.subtitle_importance_selector = SubtitleImportanceSelector()
        self.voice_service = VoiceService(self.video_tools)
        self.subtitle_sync_service = SubtitleSyncService()
        self.render_plan_builder = RenderPlanBuilder()

    
    def run(self):
        is_dubbing = self.config.get('mode') == 'dubbing'
        if is_dubbing:
            steps = [
                'metadata',
                'audio_separate',
                'transcript',
                'subtitle_translate',
                'voice_segments',
                'voice_concat',
                'render_plan']
        else:
            steps = ANALYSIS_STEPS
        if self.run_render:
            steps = steps + RENDER_STEPS
    # WARNING: Decompyle incomplete

    
    def _execute_step(self = None, step = None):
        '''Executes a single step in the pipeline worker.'''
        logger.info(f'''Executing step: {step}''')
        source_video = self.config.get('source_video')
        if not source_video:
            raise ValueError("Configuration key 'source_video' is missing")
        source_path = Path(source_video)
        if step == 'proxy':
            proxy_path = self.project_dir / 'proxy.mp4'
            res = None(None, None, (lambda pct = None: self.progress.emit(step, pct)), **('input_path', 'output_path', 'on_progress'))
            if not res.get('success'):
                raise RuntimeError(res.get('error', 'Proxy creation failed'))
            return {
                'proxy_path': 'proxy.mp4' }
        if None == 'metadata':
            meta = self.video_tools.probe(str(source_path))
            if not meta.get('success'):
                raise RuntimeError(meta.get('error', 'Metadata probe failed'))
            save_json(meta, self.project_dir / 'analysis' / 'metadata.json')
            return meta
        if None == 'audio_separate':
            AudioSeparator = AudioSeparator
            import app.services.audio_separator
            separator = AudioSeparator()
            (vocals_path, instrumental_path) = separator.separate_vocals(source_path, self.project_dir / 'audio', **('audio_path', 'output_dir'))
            return {
                'vocals_path': 'audio/vocals.wav',
                'instrumental_path': 'audio/instrumental.wav' }
        if None == 'subtitle_translate':
            SubtitleTranslator = SubtitleTranslator
            import app.services.subtitle_translator
            translator = SubtitleTranslator(self.ai_service)
            input_srt = self.project_dir / 'subtitles' / 'source.srt'
            output_srt = self.project_dir / 'subtitles' / 'translated.srt'
            target_lang = self.config.get('subtitle_language', 'vi')
            if target_lang == 'match':
                target_lang = self.config.get('language', 'vi')
            translator.translate_srt(input_srt, output_srt, target_lang, **('input_srt_path', 'output_srt_path', 'target_language'))
            return {
                'translated_srt_path': 'subtitles/translated.srt' }
    # WARNING: Decompyle incomplete

    
    def _make_plan_absolute(self = None, plan = None):
        '''Converts all relative path references in the plan back to absolute paths.'''
        abs_plan = copy.deepcopy(plan)
        for op in abs_plan.get('operations', []):
            for key in ('input', 'output', 'video', 'audio', 'srt', 'voice', 'music'):
                if key in op:
                    p = Path(op[key])
                    if not p.is_absolute():
                        op[key] = str((self.project_dir / p).resolve())
            if 'inputs' in op:
                abs_inputs = []
                for val in op['inputs']:
                    p = Path(val)
                    if not p.is_absolute():
                        abs_inputs.append(str((self.project_dir / p).resolve()))
                        continue
                    abs_inputs.append(str(p.resolve()))
                op['inputs'] = abs_inputs
        return abs_plan

    __classcell__ = None


# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
