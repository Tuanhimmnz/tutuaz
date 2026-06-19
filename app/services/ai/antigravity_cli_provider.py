import json
import logging
import os
import subprocess
import sys
import threading
import uuid
import base64
import requests
from pathlib import Path
from app.core.config import ANTIGRAVITY_CLI_BIN, ANTIGRAVITY_MAX_CONCURRENCY, TEMP_DIR, BASE_DIR, get_ollama_model, get_ollama_host
from app.core.json_utils import safe_parse_json
from app.services.ai.ai_provider import AIProvider
from app.services.prompt_manager import prompt_manager

logger = logging.getLogger(__name__)
AGY_TMP_DIR = TEMP_DIR / 'agy_tmp'
OLLAMA_VISION_TIMEOUT_SEC = 45
OLLAMA_VISION_MAX_ATTEMPTS = 3
KEYFRAME_MAX_DIM = 512
_AGY_SEMAPHORE = threading.Semaphore(max(1, ANTIGRAVITY_MAX_CONCURRENCY))


def check_ollama_model_available(host = None, model = None):
    """Probes the local Ollama server for the configured vision model.

    Returns {"available": bool, "warning": str, "host": str, "model": str}.
    Never raises — a dead server returns available=False with a warning.
    """
    if not host:
        host = get_ollama_host()
    if not model:
        model = get_ollama_model()
    try:
        resp = requests.get(f"{host}/api/tags", timeout=5)
        if resp.status_code != 200:
            return {
                "available": False,
                "host": host,
                "model": model,
                "warning": f"Ollama server responded with status {resp.status_code}."
            }
        models = [m.get('name', '') for m in resp.json().get('models', [])]
        base = model.split(':')[0]
        if any(m == model or m.split(':')[0] == base for m in models):
            return {
                "available": True,
                "host": host,
                "model": model,
                "warning": ""
            }
        return {
            "available": False,
            "host": host,
            "model": model,
            "warning": f"Model '{model}' is not installed on Ollama (found: {models[:5]})."
        }
    except Exception as e:
        return {
            "available": False,
            "host": host,
            "model": model,
            "warning": f"Ollama server unreachable at {host}: {e}"
        }


def _encode_keyframe_b64(image_path, max_dim=KEYFRAME_MAX_DIM):
    """Base64-encodes a keyframe, downscaling to max_dim px on the longest side
    to cut payload size and local-model VRAM use. Falls back to raw file bytes
    when OpenCV is unavailable or decoding fails."""
    try:
        import cv2
        img = cv2.imread(str(image_path))
        if img is not None:
            h, w = img.shape[:2]
            longest = max(h, w)
            if longest > max_dim:
                scale = max_dim / float(longest)
                img = cv2.resize(
                    img,
                    (max(1, int(w * scale)), max(1, int(h * scale))),
                    interpolation=cv2.INTER_AREA
                )
            ok, buf = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
            if ok:
                return base64.b64encode(buf.tobytes()).decode('utf-8')
    except Exception as e:
        logger.debug(f"OpenCV resize failed for {image_path}, using raw bytes: {e}")
        
    with open(image_path, 'rb') as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')


def _get_lang_names(lang_code):
    mapping = {
        'vi': ('Vietnamese', 'tiếng Việt'),
        'en': ('English', 'tiếng Anh'),
        'zh': ('Chinese', 'tiếng Trung'),
        'ja': ('Japanese', 'tiếng Nhật'),
        'ko': ('Korean', 'tiếng Hàn'),
        'fr': ('French', 'tiếng Pháp'),
        'es': ('Spanish', 'tiếng Tây Ban Nha'),
        'de': ('German', 'tiếng Đức'),
        'ru': ('Russian', 'tiếng Nga'),
        'th': ('Thai', 'tiếng Thái'),
        'id': ('Indonesian', 'tiếng Indonesia'),
        'ms': ('Malay', 'tiếng Mã Lai'),
        'pt': ('Portuguese', 'tiếng Bồ Đào Nha'),
        'it': ('Italian', 'tiếng Ý'),
        'tr': ('Turkish', 'tiếng Thổ Nhĩ Kỳ'),
        'ar': ('Arabic', 'tiếng Ả Rập'),
        'hi': ('Hindi', 'tiếng Hindi'),
        'nl': ('Dutch', 'tiếng Hà Lan')
    }
    return mapping.get(lang_code.lower(), (lang_code.upper(), f"tiếng {lang_code.upper()}"))


def _ensure_agy_tmp():
    AGY_TMP_DIR.mkdir(parents=True, exist_ok=True)
    return AGY_TMP_DIR


def _resolve_agy_cmd():
    import shutil
    if shutil.which('agy'):
        return 'agy'
    user_profile = os.environ.get('USERPROFILE') or os.environ.get('HOME')
    if user_profile:
        fallback = os.path.join(user_profile, 'AppData', 'Local', 'agy', 'bin', 'agy.exe')
        if os.path.exists(fallback):
            return fallback
    return 'agy'


def _extract_json_by_bracket_counting(s):
    """
    Robust JSON extractor: tries all balanced [...] and {...} combinations.
    Ported from AudioBook-KJv2.1/visual_pipeline.py.
    """
    starts_arr = [i for i, c in enumerate(s) if c == '[']
    ends_arr = [i for i, c in enumerate(s) if c == ']']
    combos = sorted([(st, en) for st in starts_arr for en in ends_arr if st < en], key=lambda x: x[1] - x[0], reverse=True)
    for st, en in combos:
        try:
            val = json.loads(s[st:en + 1])
            return val
        except Exception:
            pass
            
    starts_obj = [i for i, c in enumerate(s) if c == '{']
    ends_obj = [i for i, c in enumerate(s) if c == '}']
    combos = sorted([(st, en) for st in starts_obj for en in ends_obj if st < en], key=lambda x: x[1] - x[0], reverse=True)
    for st, en in combos:
        try:
            val = json.loads(s[st:en + 1])
            return val
        except Exception:
            pass
            
    return None


def _build_action_scene_context(scenes):
    """
    Builds the scene context list for the AI payload.
    - Dialogue scenes: include full subtitle text.
    - Action/silent scenes (no subtitles): include a context_hint derived from
      the nearest preceding and following dialogue scenes so AI can infer
      what visual action is happening without explicit dialogue cues.
    """
    result = []
    for i, s in enumerate(scenes):
        has_dialogue = bool(s.get('subtitles'))
        subs_text = [sub['text'] for sub in s.get('subtitles', []) if sub.get('text')]
        entry = {
            'scene_id': s['scene_id'],
            'start': s['start'],
            'end': s['end'],
            'duration': round(float(s.get('end', 0)) - float(s.get('start', 0)), 2),
            'has_dialogue': has_dialogue,
            'subtitles': subs_text
        }
        if not has_dialogue:
            prev_text = ''
            for j in range(i - 1, max(i - 4, -1), -1):
                if scenes[j].get('subtitles'):
                    prev_text = ' '.join(sub['text'] for sub in scenes[j]['subtitles'] if sub.get('text'))[:120]
                    break
            next_text = ''
            for j in range(i + 1, min(i + 4, len(scenes))):
                if scenes[j].get('subtitles'):
                    next_text = ' '.join(sub['text'] for sub in scenes[j]['subtitles'] if sub.get('text'))[:120]
                    break
            parts = []
            if prev_text:
                parts.append(f"preceded by: '{prev_text}'")
            if next_text:
                parts.append(f"followed by: '{next_text}'")
            if parts:
                entry['context_hint'] = 'Silent action scene. ' + '; '.join(parts)
            else:
                entry['context_hint'] = 'Silent scene.'
        result.append(entry)
    return result


class AntigravityCLIProvider(AIProvider):

    def __init__(self, cli_bin=None, timeout=None):
        self.cli_bin = cli_bin if cli_bin else ANTIGRAVITY_CLI_BIN
        if timeout is None:
            try:
                self.timeout = int(os.environ.get('MR_AGY_TIMEOUT_SEC', '600'))
            except (ValueError, TypeError):
                self.timeout = 600
        else:
            self.timeout = timeout

    def describe_scene_with_vision_detailed(self, keyframe_paths, context_hint):
        """Calls the local Ollama multimodal model to analyze keyframes for a scene.

        Returns a structured status dict:
            {"ok": bool, "description": str, "warning": str, "model": str, "attempts": int}
        Retries up to OLLAMA_VISION_MAX_ATTEMPTS with OLLAMA_VISION_TIMEOUT_SEC each.
        Never raises.
        """
        ollama_model = get_ollama_model()
        result = {
            'ok': False,
            'description': '',
            'warning': '',
            'model': ollama_model,
            'attempts': 0
        }
        if not keyframe_paths:
            result['warning'] = 'No keyframe image data available.'
            return result
            
        images_b64 = []
        for p in keyframe_paths:
            full_path = Path(p)
            if not full_path.is_absolute():
                full_path = Path(BASE_DIR) / p
            if full_path.exists():
                try:
                    images_b64.append(_encode_keyframe_b64(full_path))
                except Exception as e:
                    logger.warning(f"Failed to encode keyframe {p} to base64: {e}")
            else:
                logger.warning(f"Keyframe file not found: {full_path}")
                
        if not images_b64:
            result['warning'] = 'Keyframe files missing or unreadable.'
            return result
            
        url = f"{get_ollama_host()}/api/chat"
        prompt = f"Here are {len(images_b64)} keyframes representing a single video scene. Context from surrounding dialogue: {context_hint or 'None'}\n\nDescribe exactly what is happening in this scene in 1 or 2 concise sentences. Focus on physical action, characters present, setting, and emotions. Only describe what is factually visible; do not infer plot beyond the dialogue context. Respond with ONLY the brief description."
        
        payload = {
            'model': ollama_model,
            'messages': [
                {
                    'role': 'user',
                    'content': prompt,
                    'images': images_b64
                }
            ],
            'options': {
                'temperature': 0.2
            },
            'stream': False
        }
        
        last_warning = ''
        for attempt in range(1, OLLAMA_VISION_MAX_ATTEMPTS + 1):
            result['attempts'] = attempt
            try:
                logger.info(f"Calling Ollama Vision ({ollama_model}) attempt {attempt}/{OLLAMA_VISION_MAX_ATTEMPTS} with {len(images_b64)} keyframes...")
                response = requests.post(url, json=payload, timeout=OLLAMA_VISION_TIMEOUT_SEC)
                if response.status_code == 200:
                    res_json = response.json()
                    description = res_json.get('message', {}).get('content', '').strip()
                    if description:
                        logger.info(f"Ollama Vision response: {description}")
                        result['ok'] = True
                        result['description'] = description
                        return result
                    else:
                        last_warning = 'Ollama returned an empty description.'
                else:
                    last_warning = f"Ollama returned status code {response.status_code}: {response.text[:200]}"
                logger.warning(last_warning)
            except Exception as e:
                last_warning = f"Ollama Vision API request failed: {e}"
                logger.warning(last_warning)
                
        result['warning'] = last_warning or 'Ollama Vision failed after retries.'
        return result

    def describe_scene_with_vision(self, keyframe_paths, context_hint):
        """String-only wrapper kept for backward compatibility."""
        res = self.describe_scene_with_vision_detailed(keyframe_paths, context_hint)
        if res['ok']:
            return res['description']
        if 'No keyframe' in res['warning'] or 'missing or unreadable' in res['warning']:
            return res['warning']
        return 'Image analysis unavailable (Ollama error).'

    def analyze_full(self, scenes, config):
        """
        Single agy call for the full pipeline:
        scene analysis + timeline + recap script.

        Returns:
            {
                "scene_analyses": [...],
                "timeline": [...],
                "recap_script": {"title": str, "segments": [...]}
            }
        """
        all_scenes_context = _build_action_scene_context(scenes)
        tone = config.get('tone', 'dramatic')
        lang = config.get('language', 'vi')
        lang_en, lang_vi = _get_lang_names(lang)
        
        target_duration = float(config.get('target_duration', 120))
        is_unlimited = target_duration >= 90000
        
        if is_unlimited:
            dur_instruction = f"Step 3: Write a comprehensive {lang_en} recap script capturing all major plot points without any strict duration limit."
        else:
            dur_instruction = f"Step 3: Write a {lang_en} recap script lasting ~{int(target_duration)} seconds total."
            
        movie_name = config.get('movie_name', 'Phim')
        
        recap_rules = []
        try:
            recap_prompt = prompt_manager.load_prompt('write_recap_script', language=lang)
            if recap_prompt and 'rules' in recap_prompt:
                recap_rules = recap_prompt['rules']
        except Exception as e:
            logger.warning(f"Could not load write_recap_script prompt rules dynamically: {e}")
            
        instructions = [
            "Step 1: Analyze each scene in 'all_scenes_context' — identify key events, characters, emotions.",
            "  - Scenes with has_dialogue=True have subtitle text for direct reading.",
            "  - Scenes with has_dialogue=False are silent action scenes. Use their 'context_hint' to understand what visual action is happening based on surrounding dialogue.",
            "Step 2: Build a chronological timeline of the most important events.",
            dur_instruction,
            f"Narration tone MUST be: '{tone}'.",
            "segment_id MUST be a unique, sequential integer starting from 1. Never reset.",
            "scene_ids in each segment MUST come from the provided scene list.",
            "CRITICAL — SCENE MAPPING RULE: When narration describes a physical action (fighting, running, escaping, dying, kissing, explosion), map scene_ids to the silent action scenes (has_dialogue=False) that occur AFTER the related dialogue — NOT to the dialogue scene that precedes the action. Dialogue scenes announce; action scenes show. Map to the SHOW, not the announcement.",
            "For each segment, include a brief 'mapping_reason' explaining why those scene_ids were chosen.",
            "Return ONLY raw JSON matching the output_schema. No markdown, no explanation."
        ] + recap_rules
        
        output_schema = {
            "scene_analyses": [
                {
                    "scene_id": "int",
                    "summary": "string — 1 sentence",
                    "plot_importance": "int 1-10",
                    "recap_use": "bool"
                }
            ],
            "timeline": [
                {
                    "event_id": "int",
                    "title": "string",
                    "description": "string",
                    "scene_ids": ["int"]
                }
            ],
            "recap_script": {
                "title": "string",
                "segments": [
                    {
                        "segment_id": "int — sequential, never reset",
                        "scene_ids": ["int"],
                        "narration": f"string — {lang_en}, tone='{tone}'",
                        "start": "float — clip start timestamp",
                        "end": "float — clip end timestamp",
                        "mapping_reason": "string — brief explanation of why these scene_ids were chosen",
                        "evidence": {
                            "visual_actions": "string — description of actions seen in the keyframes matching the narration",
                            "keyframe_refs": ["string — paths of the keyframes used as evidence"],
                            "confidence": "float — matching confidence between 0.0 and 1.0"
                        }
                    }
                ]
            }
        }
        
        payload = {
            "task": "full_movie_recap_pipeline",
            "instructions": instructions,
            "config": {
                "tone": tone,
                "language": lang,
                "target_duration_seconds": target_duration,
                "movie_name": movie_name
            },
            "all_scenes_context": all_scenes_context,
            "output_schema": output_schema
        }
        
        result = self._call_json_file(payload)
        if isinstance(result, dict):
            if 'recap_script' in result:
                return result
            if 'segments' in result:
                return {
                    'scene_analyses': [],
                    'timeline': [],
                    'recap_script': result
                }
                
        logger.warning('AntigravityCLIProvider.analyze_full: AI did not return valid structure. Using mock fallback.')
        return self._mock_full_result(scenes, config)

    def analyze_scene(self, scene_payload, use_ollama_vision):
        """Single-scene analysis (legacy / fallback path)."""
        clean_scene = {k: v for k, v in scene_payload.items() if k != 'keyframes'}
        clean_scene['keyframes_count'] = len(scene_payload.get('keyframes', []))
        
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
            'scene': clean_scene
        }
        
        result = self._call_json_file(prompt)
        
        if use_ollama_vision:
            subs_text = ' '.join(sub.get('text', '') for sub in scene_payload.get('subtitles', []) if sub.get('text'))
            if subs_text:
                context_hint = f"Subtitles: {subs_text}"
            else:
                context_hint = "Silent/action scene."
                
            vision_res = self.describe_scene_with_vision_detailed(scene_payload.get('keyframes', []), context_hint)
            if isinstance(result, dict):
                if vision_res.get('ok'):
                    result['visual_notes'] = vision_res['description']
                    result['visual_importance'] = max(result.get('visual_importance', 5), 7)
                    result['evidence_quality'] = 'visual'
                else:
                    result['vision_warning'] = vision_res.get('warning')
            elif vision_res.get('ok'):
                scene_id = scene_payload.get('scene_id', 0)
                logger.warning(f"AntigravityCLIProvider CLI call failed, using Ollama Vision fallback for scene_id: {scene_id}")
                return {
                    'scene_id': scene_id,
                    'summary': f"Phân cảnh {scene_id}: {vision_res['description']}",
                    'characters': [],
                    'location': 'Không rõ',
                    'emotion': 'Bình thường',
                    'visual_notes': vision_res['description'],
                    'plot_importance': 5,
                    'visual_importance': 7,
                    'recap_use': True,
                    'evidence_quality': 'visual',
                    'reason_to_use_or_skip': 'Ollama Vision fallback'
                }
                
        if isinstance(result, dict):
            return result
            
        scene_id = scene_payload.get('scene_id', 0)
        logger.warning(f"AntigravityCLIProvider returning mock scene analysis for scene_id: {scene_id}")
        return {
            'scene_id': scene_id,
            'summary': f"Phân cảnh {scene_id} (Antigravity Mock).",
            'characters': [],
            'location': 'Không rõ',
            'emotion': 'Bình thường',
            'visual_notes': '',
            'plot_importance': 5,
            'visual_importance': 5,
            'recap_use': True,
            'reason_to_use_or_skip': 'Mock fallback'
        }

    def analyze_scenes_batch(self, scenes, use_ollama_vision):
        """Analyze many scenes in ONE agy CLI call to amortize process spawn cost.

        Antigravity is ALWAYS the primary engine for text analysis (it is fast on
        the user's plan and far faster per call than a local gemma on consumer
        hardware). Ollama is a SAFETY NET only:
          - text rescue when agy returns nothing for the batch, and
          - optional vision enrichment for silent/action scenes (when enabled).
        It is never the primary profiler — routing everything through local gemma
        was the bottleneck.
        """
        if not scenes:
            return []
            
        prompt_config = prompt_manager.load_prompt('analyze_scene')
        clean_scenes = []
        for sp in scenes:
            cs = {k: v for k, v in sp.items() if k != 'keyframes'}
            cs['keyframes_count'] = len(sp.get('keyframes', []))
            clean_scenes.append(cs)
            
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': prompt_config.get('rules', []) + [
                "Analyze EACH scene in the 'scenes' list independently.",
                "Return a JSON ARRAY where each object is the analysis of one input scene.",
                "Each object MUST include the matching 'scene_id' copied from the input scene.",
                "Do not merge scenes; return exactly one object per input scene."
            ],
            'instructions': [
                "Analyze EACH scene in the 'scenes' list independently.",
                "Return a JSON ARRAY where each object is the analysis of one input scene.",
                "Each object MUST include the matching 'scene_id' copied from the input scene.",
                "Do not merge scenes; return exactly one object per input scene."
            ],
            'item_schema': {
                'scene_id': 'int (must match the input scene_id)',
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
            'scenes': clean_scenes
        }
        
        result = self._call_json_file(prompt)
        analyses = []
        if isinstance(result, list):
            analyses = [r for r in result if isinstance(r, dict)]
        elif isinstance(result, dict):
            for key in ('scenes', 'analyses', 'results', 'scene_analyses'):
                val = result.get(key)
                if isinstance(val, list):
                    analyses = [r for r in val if isinstance(r, dict)]
                    break
            if not analyses and 'scene_id' in result:
                analyses = [result]
                
        if not analyses:
            from app.services.ai.ollama_scene_rescue import ollama_analyze_scenes_batch
            analyses = ollama_analyze_scenes_batch(scenes)
            
        if not analyses:
            logger.warning(f"AntigravityCLIProvider.analyze_scenes_batch: no parseable analyses for {len(scenes)} scenes; caller will apply per-scene fallback.")
            return []
            
        if use_ollama_vision:
            self._enrich_with_vision(scenes, analyses, only_silent=True)
            
        return analyses

    def _enrich_with_vision(self, scenes, analyses, only_silent):
        """Adds Ollama Vision descriptions to analyses (matched by scene_id).

        only_silent=True restricts vision calls to scenes without dialogue —
        subtitles already describe dialogue scenes, so this is where vision
        adds the most value per second spent.
        """
        by_id = {a.get('scene_id'): a for a in analyses if a.get('scene_id') is not None}
        for sp in scenes:
            analysis = by_id.get(sp.get('scene_id'))
            if not isinstance(analysis, dict):
                continue
            subs_text = ' '.join(sub.get('text', '') for sub in sp.get('subtitles', []) if sub.get('text'))
            if only_silent and subs_text.strip():
                continue
            if subs_text:
                context_hint = f"Subtitles: {subs_text}"
            else:
                context_hint = "Silent/action scene."
                
            vision_res = self.describe_scene_with_vision_detailed(sp.get('keyframes', []), context_hint)
            if vision_res.get('ok'):
                analysis['visual_notes'] = vision_res['description']
                analysis['visual_importance'] = max(analysis.get('visual_importance', 5), 7)
                analysis['evidence_quality'] = 'visual'
            else:
                analysis['vision_warning'] = vision_res.get('warning')

    def build_timeline(self, scene_analyses):
        prompt_config = prompt_manager.load_prompt('build_timeline')
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': prompt_config.get('rules', []),
            'scene_analyses': scene_analyses
        }
        result = self._call_json_file(prompt)
        if isinstance(result, list):
            return result
        logger.warning('AntigravityCLIProvider returning mock timeline.')
        return [
            {
                'event_id': i + 1,
                'title': f"Sự kiện {i + 1}",
                'description': s.get('summary', ''),
                'scene_ids': [s.get('scene_id', 0)]
            }
            for i, s in enumerate(scene_analyses)
            if s.get('recap_use', True)
        ]

    def write_recap_script(self, timeline, config):
        prompt_config = prompt_manager.load_prompt('write_recap_script', language=config.get('language', 'vi'))
        target_dur = float(config.get('target_duration', 120))
        is_unlimited = target_dur >= 90000
        formatted_rules = []
        for r in prompt_config.get('rules', []):
            if 'target duration' in r.lower() and is_unlimited:
                formatted_rules.append('There is no strict target duration limit. Write a comprehensive narration that covers the timeline events naturally.')
            elif '{tone}' in r:
                formatted_rules.append(r.format(tone=config.get('tone', 'dramatic')))
            else:
                formatted_rules.append(r)
                
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': formatted_rules,
            'config': config,
            'timeline': timeline
        }
        result = self._call_json_file(prompt)
        if isinstance(result, dict):
            return result
            
        logger.warning('AntigravityCLIProvider returning mock recap script.')
        segments = []
        for event in timeline:
            scene_ids = event.get('scene_ids', [0])
            segments.append({
                'segment_id': len(segments) + 1,
                'scene_ids': scene_ids,
                'narration': f"Tiếp theo, {event.get('description', '')}",
                'visual_plan': f"Cảnh {scene_ids}."
            })
            
        title = f"Bản Tóm Tắt {config.get('movie_name', 'Phim')}"
        return {
            'title': title,
            'segments': segments
        }

    def harmonize_recap_scripts(self, chunk_recaps, config):
        prompt_config = prompt_manager.load_prompt('harmonize_recap_scripts', language=config.get('language', 'vi'))
        prompt = {
            'task': prompt_config.get('task', ''),
            'rules': prompt_config.get('rules', []),
            'config': config,
            'chunk_recaps': chunk_recaps
        }
        result = self._call_json_file(prompt)
        if isinstance(result, dict):
            return result
            
        logger.warning('AntigravityCLIProvider returning mock harmonized script.')
        harmonized_segments = []
        for script in chunk_recaps:
            harmonized_segments.extend(script.get('segments', []))
            
        if chunk_recaps:
            title = chunk_recaps[0].get('title', 'Bản Tóm Tắt Phim')
        else:
            title = 'Bản Tóm Tắt Phim'
            
        return {
            'title': title,
            'segments': harmonized_segments
        }

    def generate_json(self, payload, image_dirs=None):
        """Public single-call entry: send an arbitrary structured payload to agy
        and return the parsed JSON it writes (or None on failure). Used by the
        transcript-first recap engine for its one-shot whole-episode call.

        image_dirs: directories to grant agy read access via --add-dir so it can
        OPEN image files referenced in the payload (multimodal). agy reads PNG/JPG;
        WebP hangs the CLI, so callers must convert to PNG first.
        """
        return self._call_json_file(payload, add_dirs=image_dirs)

    def _call_json_file(self, payload, add_dirs=None):
        """
        File-in/File-out pattern (ported from AudioBook-KJv2.1):
        1. Write full payload to temp input file
        2. Tell agy to read it and write JSON output to temp output file
        3. Read output file — no stdout parsing needed
        4. Cleanup both temp files

        add_dirs: extra directories passed as --add-dir so agy can open files
        (e.g. keyframe images) referenced in the payload for multimodal calls.
        """
        if self.cli_bin and self.cli_bin != 'antigravity':
            agy_cmd = self.cli_bin
        else:
            agy_cmd = _resolve_agy_cmd()
            
        tmp_dir = _ensure_agy_tmp()
        run_id = uuid.uuid4().hex
        
        temp_in = tmp_dir / f"in_{run_id}.txt"
        temp_out = tmp_dir / f"out_{run_id}.json"
        
        payload_str = json.dumps(payload, ensure_ascii=False, indent=2)
        full_instruction = payload_str + f"\n\nCRITICAL INSTRUCTION: You MUST use your write_to_file tool to save the EXACT final JSON output to this absolute file path: {temp_out}. Do NOT output the JSON in your conversational response. Output ONLY valid raw JSON matching the output_schema above."
        
        try:
            temp_in.write_text(full_instruction, encoding='utf-8')
        except Exception as e:
            logger.error(f"Failed to write agy input file: {e}")
            return None
            
        prompt_to_cli = f"Please read all instructions from this file: {temp_in}\nFollow ALL instructions inside it carefully and write the JSON result to the path specified."
        
        cmd_args = [
            agy_cmd,
            '--print',
            prompt_to_cli,
            '--dangerously-skip-permissions',
            '--print-timeout',
            f"{int(self.timeout)}s"
        ]
        
        if add_dirs:
            for d in add_dirs:
                if d:
                    cmd_args.extend(['--add-dir', str(d)])
                    
        kwargs = {
            'stdin': subprocess.DEVNULL,
            'stdout': subprocess.PIPE,
            'stderr': subprocess.STDOUT,
            'text': True,
            'encoding': 'utf-8',
            'errors': 'replace',
            'bufsize': 1,
            'cwd': str(tmp_dir)
        }
        if sys.platform == 'win32':
            kwargs['creationflags'] = 134217728
            
        import os as _os
        import re as _re
        stream_live = _os.getenv('MR_AGY_STREAM', '1') != '0'
        _ansi = _re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        
        stdout_data = ''
        stderr_data = ''
        returncode = None
        
        try:
            with _AGY_SEMAPHORE:
                proc = subprocess.Popen(cmd_args, **kwargs)
                lines = []
                
                def _drain():
                    try:
                        for line in proc.stdout:
                            lines.append(line)
                            if stream_live:
                                s = _ansi.sub('', line).rstrip()
                                if s:
                                    logger.info(f"[agy] {s[:300]}")
                    except Exception:
                        pass
                        
                drainer = threading.Thread(target=_drain, daemon=True)
                drainer.start()
                
                try:
                    proc.wait(timeout=self.timeout)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    drainer.join(timeout=2)
                    logger.error(f"Antigravity CLI timeout after {self.timeout}s (input kept: {temp_in})")
                    return None
                    
                drainer.join(timeout=3)
                
            returncode = proc.returncode
            stdout_data = ''.join(lines)
            
        except FileNotFoundError:
            logger.error(f"Antigravity CLI not found: {agy_cmd}")
            return None
        except Exception as e:
            logger.error(f"Antigravity CLI unexpected error: {e}")
            return None
            
        all_output = f"{stdout_data}\n{stderr_data}"
        if any(kw in all_output.lower() for kw in ('usage limit', 'upgrade to pro', 'rate limit', 'credits')):
            raise RuntimeError(f"Antigravity CLI quota/limit hit: {all_output.strip()[:200]}")
            
        result = None
        if temp_out.exists():
            try:
                try:
                    output_data = temp_out.read_text(encoding='utf-8', errors='ignore').strip()
                    result = safe_parse_json(output_data) or _extract_json_by_bracket_counting(output_data)
                    if result is not None:
                        logger.info(f"Antigravity CLI: successfully read output from file {temp_out.name}")
                except Exception as e:
                    logger.warning(f"Failed to read agy output file: {e}")
            finally:
                try:
                    temp_out.unlink()
                except Exception:
                    pass
                    
        if result is None and stdout_data:
            logger.warning("agy did not write output file. Attempting stdout parse as fallback.")
            import re
            ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
            clean_stdout = ansi_escape.sub('', stdout_data)
            extracted = clean_stdout.strip()
            for sep in ('--------\r\nassistant\r\n', '--------\nassistant\n'):
                if sep in clean_stdout:
                    extracted = clean_stdout.rsplit(sep, 1)[-1].strip()
                    
            result = safe_parse_json(extracted) or _extract_json_by_bracket_counting(extracted)
            if result is None:
                result = safe_parse_json(clean_stdout) or _extract_json_by_bracket_counting(clean_stdout)
                
        if result is None:
            logger.warning(f"Antigravity CLI did not produce valid JSON (exit code {returncode}).\nSTDOUT (first 500): {stdout_data[:500]}\nSTDERR (first 300): {stderr_data[:300]}\nInput kept for replay: {temp_in}")
            return result
            
        try:
            if temp_in.exists():
                temp_in.unlink()
        except Exception:
            pass
            
        return result

    def _mock_full_result(self, scenes, config):
        """Emergency mock when AI completely fails."""
        tone = config.get('tone', 'dramatic')
        movie_name = config.get('movie_name', 'Phim')
        
        scenes_with_subs = [s for s in scenes if s.get('subtitles')]
        
        scene_analyses = [
            {
                "scene_id": s["scene_id"],
                "summary": f"Phân cảnh {s['scene_id']}",
                "plot_importance": 5,
                "recap_use": True
            }
            for s in scenes_with_subs[:20]
        ]
        
        timeline = [
            {
                "event_id": i + 1,
                "title": f"Sự kiện {i + 1}",
                "description": a["summary"],
                "scene_ids": [a["scene_id"]]
            }
            for i, a in enumerate(scene_analyses)
        ]
        
        segments = [
            {
                "segment_id": i + 1,
                "scene_ids": ev["scene_ids"],
                "narration": f"[Mock] {ev['description']}",
                "start": next((s["start"] for s in scenes if s["scene_id"] == ev["scene_ids"][0]), 0),
                "end": next((s["end"] for s in scenes if s["scene_id"] == ev["scene_ids"][0]), 5)
            }
            for i, ev in enumerate(timeline)
        ]
        
        return {
            "scene_analyses": scene_analyses,
            "timeline": timeline,
            "recap_script": {
                "title": f"Mock Recap — {movie_name}",
                "segments": segments
            }
        }
