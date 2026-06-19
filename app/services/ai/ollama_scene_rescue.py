# Source Reconstructed from Bytecode Disassembly
# Target File: app/services/ai/ollama_scene_rescue.py (Python 3.10)

"""Local Ollama text rescue for scene analysis.

When the primary Antigravity CLI returns nothing (silent exit, quota, crash),
this module produces REAL subtitle-grounded scene analyses on the local Ollama
model instead of letting the pipeline degrade to empty mock fallbacks. It is
an assist layer: Antigravity stays the primary engine.
"""

import json
import logging
import os
import requests
from app.core.config import get_ollama_host, get_ollama_model
from app.core.json_utils import safe_parse_json

logger = logging.getLogger(__name__)
RESCUE_TIMEOUT_SEC = float(os.getenv('MR_OLLAMA_TIMEOUT_SEC', '300'))


def _compact_scene(scene: dict) -> dict:
    """Minimal per-scene context the local model needs."""
    subs = []
    raw_subs = scene.get('subtitles', []) or []
    for sub in raw_subs:
        if isinstance(sub, dict) and sub.get('text'):
            subs.append(sub['text'])
        elif isinstance(sub, str) and sub.strip():
            subs.append(sub)
    return {
        'scene_id': scene.get('scene_id'),
        'start': scene.get('start', 0),
        'end': scene.get('end', 0),
        'subtitles': subs
    }


def ollama_analyze_scenes_batch(scenes: list[dict]) -> list[dict]:
    """Analyzes a batch of scenes from subtitles/timing via local Ollama.

    Returns a (possibly partial) list of analysis dicts keyed by scene_id, or
    [] when Ollama is unavailable or fails — caller applies its own fallback.
    Never raises.
    """
    if not scenes:
        return []
    
    prompt = {
        'task': 'Analyze each movie scene from its dialogue subtitles and timing.',
        'instructions': [
            'For EVERY input scene return one analysis object with the matching scene_id.',
            'Base the summary only on the given subtitles and timing; do not invent plot.',
            'Scenes without subtitles are silent action scenes: give a neutral summary.',
            'Respond with ONE JSON object: {"analyses": [ ... ]} and nothing else.'
        ],
        'item_schema': {
            'scene_id': 'int (must match input)',
            'summary': 'string (1 sentence)',
            'characters': 'list[string]',
            'location': 'string',
            'emotion': 'string',
            'visual_notes': 'string',
            'plot_importance': 'int 1-10',
            'visual_importance': 'int 1-10',
            'recap_use': 'bool',
            'reason_to_use_or_skip': 'string'
        },
        'scenes': [_compact_scene(s) for s in scenes]
    }
    
    ollama_model = get_ollama_model()
    payload = {
        'model': ollama_model,
        'messages': [
            {
                'role': 'user',
                'content': json.dumps(prompt, ensure_ascii=False)
            }
        ],
        'format': 'json',
        'options': {
            'temperature': 0.2
        },
        'stream': False,
        'keep_alive': os.getenv('MR_OLLAMA_KEEP_ALIVE', '10m')
    }

    try:
        logger.info(f"Ollama text rescue: analyzing {len(scenes)} scenes on {ollama_model}...")
        resp = requests.post(
            f"{get_ollama_host()}/api/chat",
            json=payload,
            timeout=RESCUE_TIMEOUT_SEC
        )
        if resp.status_code != 200:
            logger.warning(f"Ollama text rescue HTTP {resp.status_code}: {resp.text[:200]}")
            return []
        
        content = resp.json().get('message', {}).get('content', '')
        parsed = safe_parse_json(content)
    except Exception as e:
        logger.warning(f"Ollama text rescue failed: {e}")
        return []

    analyses = []
    if isinstance(parsed, dict):
        raw = parsed.get('analyses')
        if isinstance(raw, list):
            analyses = [a for a in raw if isinstance(a, dict)]
        elif 'scene_id' in parsed:
            analyses = [parsed]
    elif isinstance(parsed, list):
        analyses = [a for a in parsed if isinstance(a, dict)]

    for a in analyses:
        a['analysis_source'] = 'ollama_local'
        a.setdefault('evidence_quality', 'subtitle')

    if analyses:
        logger.info(f"Ollama text rescue produced {len(analyses)}/{len(scenes)} scene analyses.")
        return analyses
    else:
        logger.warning("Ollama text rescue returned no parseable analyses.")
        return analyses
