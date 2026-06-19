# Source Reconstructed from Bytecode Disassembly
# Target File: app/services/ai/gemini_provider.py (Python 3.10)

import json
import logging
from app.core.config import GEMINI_API_KEY
from app.services.ai.ai_provider import AIProvider
from app.core.json_utils import safe_parse_json
from app.services.prompt_manager import prompt_manager

logger = logging.getLogger(__name__)


class GeminiProvider(AIProvider):
    
    def __init__(self, api_key: str = GEMINI_API_KEY, model: str = 'gemini-1.5-flash'):
        self.api_key = api_key
        self.model_name = model
        self.model = None
        if self.api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel(self.model_name)
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini GenerativeModel: {e}. GeminiProvider will run in mock mode.")

    def analyze_scene(self, scene_payload: dict, use_ollama_vision: bool = False) -> dict:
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
                'reason_to_use_or_skip': 'string'
            },
            'scene': scene_payload
        }
        result = self._call_gemini(prompt)
        if isinstance(result, dict):
            return result
        scene_id = scene_payload.get('scene_id', 0)
        logger.info(f"GeminiProvider returning mock scene analysis for scene_id: {scene_id}")
        return {
            'scene_id': scene_id,
            'summary': f"Phân cảnh {scene_id} chứa các phụ đề và hoạt động tương ứng (Gemini Mock).",
            'characters': ['Nhân vật chính'],
            'location': 'Phòng khách',
            'emotion': 'Bình thường',
            'visual_notes': 'Cận cảnh nhân vật đang đối thoại.',
            'plot_importance': 5,
            'visual_importance': 5,
            'recap_use': True,
            'reason_to_use_or_skip': 'Mock analysis fallback'
        }

    def build_timeline(self, scene_analyses: list[dict]) -> list[dict]:
        prompt_config = prompt_manager.load_prompt('build_timeline')
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': prompt_config.get('rules', []),
            'scene_analyses': scene_analyses
        }
        result = self._call_gemini(prompt)
        if isinstance(result, list):
            return result
        logger.info('GeminiProvider returning mock timeline.')
        timeline = []
        for idx, scene in enumerate(scene_analyses):
            if scene.get('recap_use', True):
                timeline.append({
                    'event_id': len(timeline) + 1,
                    'title': f"Sự kiện chính {len(timeline) + 1}",
                    'description': scene.get('summary', f"Tóm tắt phân cảnh {scene.get('scene_id')}"),
                    'scene_ids': [scene.get('scene_id', 0)]
                })
        if not timeline:
            for scene in scene_analyses:
                timeline.append({
                    'event_id': len(timeline) + 1,
                    'title': f"Sự kiện chính {len(timeline) + 1}",
                    'description': scene.get('summary', f"Tóm tắt phân cảnh {scene.get('scene_id')}"),
                    'scene_ids': [scene.get('scene_id', 0)]
                })
        return timeline

    def write_recap_script(self, timeline: list[dict], config: dict) -> dict:
        prompt_config = prompt_manager.load_prompt('write_recap_script', config.get('language', 'vi'))
        target_dur = float(config.get('target_duration', 120))
        is_unlimited = target_dur >= 90000
        formatted_rules = []
        for r in prompt_config.get('rules', []):
            if 'target duration' in r.lower() and is_unlimited:
                formatted_rules.append('There is no strict target duration limit. Write a comprehensive narration that covers the timeline events naturally.')
                continue
            if '{tone}' in r:
                formatted_rules.append(r.format(tone=config.get('tone', 'dramatic')))
                continue
            formatted_rules.append(r)
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': formatted_rules,
            'config': config,
            'timeline': timeline
        }
        result = self._call_gemini(prompt)
        if isinstance(result, dict):
            return result
        logger.info('GeminiProvider returning mock recap script.')
        segments = []
        for event in timeline:
            scene_ids = event.get('scene_ids', [0])
            segments.append({
                'segment_id': len(segments) + 1,
                'scene_ids': scene_ids,
                'narration': f"Tiếp theo, sự kiện {event.get('title')} bắt đầu. {event.get('description')}.",
                'visual_plan': f"Hiển thị cảnh quay tương ứng với phân cảnh {scene_ids}."
            })
        return {
            'title': f"Bản Tóm Tắt Phim {config.get('movie_name', 'Mới')}",
            'segments': segments
        }

    def harmonize_recap_scripts(self, chunk_recaps: list[dict], config: dict) -> dict:
        prompt_config = prompt_manager.load_prompt('harmonize_recap_scripts', config.get('language', 'vi'))
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': prompt_config.get('rules', []),
            'config': config,
            'chunk_recaps': chunk_recaps
        }
        result = self._call_gemini(prompt)
        if isinstance(result, dict):
            return result
        logger.info('GeminiProvider returning mock harmonized script.')
        harmonized_segments = []
        for script in chunk_recaps:
            harmonized_segments.extend(script.get('segments', []))
        if chunk_recaps:
            return {
                'title': chunk_recaps[0].get('title', f"Bản Tóm Tắt Phim {config.get('movie_name', 'Mới')}"),
                'segments': harmonized_segments
            }
        return {
            'title': 'Bản Tóm Tắt Phim Harmonized',
            'segments': harmonized_segments
        }

    def _call_gemini(self, payload: dict) -> dict | list | None:
        if not self.model:
            return None
        try:
            import google.generativeai as genai
            prompt_str = json.dumps(payload, ensure_ascii=False)
            generation_config = genai.types.GenerationConfig(response_mime_type='application/json')
            response = self.model.generate_content(prompt_str, generation_config=generation_config)
            return safe_parse_json(response.text)
        except Exception as e:
            logger.exception("Gemini API call failed: %s", e)
            return None
