# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\ai\codex_cli_provider.pyc (Python 3.10)

import json
import logging
import subprocess
import tempfile
import sys
from pathlib import Path
from app.core.config import CODEX_CLI_BIN
from app.core.json_utils import safe_parse_json
from app.services.ai.ai_provider import AIProvider
from app.services.prompt_manager import prompt_manager
logger = logging.getLogger(__name__)

class CodexCLIProvider(AIProvider):
    
    def __init__(self = None, cli_bin = None, timeout = None):
        self.cli_bin = cli_bin
        self.timeout = timeout

    
    def analyze_scene(self = None, scene_payload = None, use_ollama_vision = None):
        prompt_config = prompt_manager.load_prompt('analyze_scene')
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': prompt_config.get('rules', []),
            'schema': {
                'scene_id': 'int',
                'summary': 'string',
                'characters': 'list[string]',
                'location': 'string',
                'emotion': 'string',
                'visual_notes': 'string',
                'plot_importance': '1-10',
                'visual_importance': '1-10',
                'recap_use': 'bool',
                'reason_to_use_or_skip': 'string' },
            'scene': scene_payload }
        result = self._call_json(prompt)
        if isinstance(result, dict):
            return result
        scene_id = None.get('scene_id', 0)
        logger.warning(f'''CodexCLIProvider returning mock scene analysis for scene_id: {scene_id}''')
        return {
            'scene_id': scene_id,
            'summary': f'''Phân cảnh {scene_id} chứa các phụ đề và hoạt động tương ứng.''',
            'characters': [
                'Nhân vật chính'],
            'location': 'Phòng khách',
            'emotion': 'Bình thường',
            'visual_notes': 'Cận cảnh nhân vật đang đối thoại.',
            'plot_importance': 5,
            'visual_importance': 5,
            'recap_use': True,
            'reason_to_use_or_skip': 'Mock analysis fallback' }

    
    def build_timeline(self = None, scene_analyses = None):
        prompt_config = prompt_manager.load_prompt('build_timeline')
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': prompt_config.get('rules', []),
            'scene_analyses': scene_analyses }
        result = self._call_json(prompt)
        if isinstance(result, list):
            return result
        None.warning('CodexCLIProvider returning mock timeline.')
        timeline = []
        for scene in scene_analyses:
            if scene.get('recap_use', True):
                timeline.append({
                    'event_id': len(timeline) + 1,
                    'title': f'''Sự kiện chính {len(timeline) + 1}''',
                    'description': scene.get('summary', f'''Tóm tắt phân cảnh {scene.get('scene_id')}'''),
                    'scene_ids': [
                        scene.get('scene_id', 0)] })
        if not timeline:
            for scene in scene_analyses:
                timeline.append({
                    'event_id': len(timeline) + 1,
                    'title': f'''Sự kiện chính {len(timeline) + 1}''',
                    'description': scene.get('summary', f'''Tóm tắt phân cảnh {scene.get('scene_id')}'''),
                    'scene_ids': [
                        scene.get('scene_id', 0)] })
        return timeline

    
    def write_recap_script(self = None, timeline = None, config = None):
        prompt_config = prompt_manager.load_prompt('write_recap_script', config.get('language', 'vi'), **('language',))
        target_dur = float(config.get('target_duration', 120))
        is_unlimited = target_dur >= 90000
        formatted_rules = []
        for r in prompt_config.get('rules', []):
            if 'target duration' in r.lower() and is_unlimited:
                formatted_rules.append('There is no strict target duration limit. Write a comprehensive narration that covers the timeline events naturally.')
                continue
            if '{tone}' in r:
                formatted_rules.append(r.format(config.get('tone', 'dramatic'), **('tone',)))
                continue
            formatted_rules.append(r)
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': formatted_rules,
            'config': config,
            'timeline': timeline }
        result = self._call_json(prompt)
        if isinstance(result, dict):
            return result
        None.warning('CodexCLIProvider returning mock recap script.')
        segments = []
        for event in timeline:
            scene_ids = event.get('scene_ids', [
                0])
            segments.append({
                'segment_id': len(segments) + 1,
                'scene_ids': scene_ids,
                'narration': f'''Tiếp theo, sự kiện {event.get('title')} bắt đầu. {event.get('description')}.''',
                'visual_plan': f'''Hiển thị cảnh quay tương ứng với phân cảnh {scene_ids}.''' })
        return {
            'title': f'''Bản Tóm Tắt Phim {config.get('movie_name', 'Mới')}''',
            'segments': segments }

    
    def harmonize_recap_scripts(self = None, chunk_recaps = None, config = None):
        prompt_config = prompt_manager.load_prompt('harmonize_recap_scripts', config.get('language', 'vi'), **('language',))
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': prompt_config.get('rules', []),
            'config': config,
            'chunk_recaps': chunk_recaps }
        result = self._call_json(prompt)
        if isinstance(result, dict):
            return result
        None.warning('CodexCLIProvider returning mock harmonized script.')
        harmonized_segments = []
        for script in chunk_recaps:
            harmonized_segments.extend(script.get('segments', []))
        if chunk_recaps:
            return {
                'title': chunk_recaps[0].get('title', f'''Bản Tóm Tắt Phim {config.get('movie_name', 'Mới')}'''),
                'segments': harmonized_segments }
        return {
            'title': None,
            'segments': harmonized_segments }

    
    def _call_json(self = None, payload = None):
        import tempfile
        import uuid
        import os
        full_prompt = json.dumps(payload, False, 2, **('ensure_ascii', 'indent'))
    # WARNING: Decompyle incomplete



# Decompilation Warnings/Errors:
# Unsupported opcode: DICT_MERGE (213)
