# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\recap_orchestrator.pyc (Python 3.10)

'''Duration-driven recap engine (map-reduce over the WHOLE movie).

Replaces the single-shot, 100-scene-sampled beats generator for new projects.
Pipeline (stages 2-4; stage 1 scene analysis and stage 5 alignment live
elsewhere):

  Stage 2  build_story_outline   chunk ALL scenes -> chapter synopses -> outline
  Stage 3  select_scenes         per-chapter key-scene pick, budget split by
                                  duration -> EVERY chapter is represented, so
                                  the tail of the film is never dropped
  Stage 4  write_narration       connected, viewer-facing narration per chapter,
                                  grounded in the chosen scenes + reference text

Output matches generate_contextual_recap_beats so align_timeline, the review
gate and the frontend stay unchanged.
'''
import asyncio
import logging
import os
from typing import List, Optional
from sidecar.pipelines.timeline_aligner import CHARS_PER_MINUTE
logger = logging.getLogger('sidecar.pipelines.recap_orchestrator')
CHUNK_SCENES = 35
MIN_CHAPTER_CHARS = 120

def _init_provider(provider = None, gemini_api_key = None, openai_api_key = None):
    GeminiProvider = GeminiProvider
    import app.services.ai.gemini_provider
    OpenAIProvider = OpenAIProvider
    import app.services.ai.openai_provider
    AntigravityCLIProvider = AntigravityCLIProvider
    import app.services.ai.antigravity_cli_provider
    CodexCLIProvider = CodexCLIProvider
    import app.services.ai.codex_cli_provider
    if provider == 'gemini':
        if gemini_api_key:
            return GeminiProvider(gemini_api_key, **('api_key',))
        return None()
    if None == 'openai':
        if openai_api_key:
            return OpenAIProvider(openai_api_key, **('api_key',))
        return None()
    if None == 'codex_cli':
        return CodexCLIProvider()
    return None()


def _ollama_chat_json(prompt = None, attempts = None):
    '''POST prompt to local Ollama /api/chat (gemma) and parse JSON. None on failure.

    Reuse the request/parse style of app/services/ai/ollama_scene_rescue.py.
    '''
    import json
    import requests
    get_ollama_host = get_ollama_host
    get_ollama_model = get_ollama_model
    import app.core.config
    safe_parse_json = safe_parse_json
    import app.core.json_utils
    sys_msg = 'You are a JSON API. Output ONLY raw JSON. No markdown, no prose.'
    body = {
        'model': get_ollama_model(),
        'stream': False,
        'format': 'json',
        'messages': [
            {
                'role': 'system',
                'content': sys_msg },
            {
                'role': 'user',
                'content': json.dumps(prompt, False, **('ensure_ascii',)) }],
        'keep_alive': os.getenv('MR_OLLAMA_KEEP_ALIVE', '10m') }
    timeout = float(os.getenv('MR_OLLAMA_TIMEOUT_SEC', '300'))
# WARNING: Decompyle incomplete


async def _call_json(provider = None, p = None, prompt = None, attempts = (3,)):
    '''One LLM JSON call with retry, normalized to a dict/list. Returns None on failure.'''
    safe_parse_json = safe_parse_json
    import app.core.json_utils
    if provider == 'ollama':
        await asyncio.to_thread(_ollama_chat_json, prompt)
        return <NODE:28>
# WARNING: Decompyle incomplete


def _chunk(scenes = None, size = None):
    return (lambda .0 = None: [ scenes[i:i + size] for i in .0 ])(range(0, len(scenes), size))


def _scene_brief(s = None):
    '''Compact, token-cheap view of a scene for chapter prompts. Keeps visual
    evidence (visual_notes) SEPARATE from summary so silent/action scenes stay
    grounded; keyframes carried as basenames only (no local paths in prompts).'''
    import os
    if not s.get('subtitles'):
        pass
    subs = []
    if not s.get('keyframes'):
        pass
    keyframes = []
    if not s.get('summary'):
        pass
    if not s.get('visual_notes'):
        pass
    if not s.get('plot_importance'):
        pass
    return {
        'scene_id': None,
        'start': None,
        'summary': None,
        'visual_notes': None,
        'dialogue': None,
        'keyframe_refs': (lambda .0 = None: [ os.path.basename(str(k)) for k in .0 if k ])(keyframes)[:4],
        'plot_importance': 1 }


async def build_story_outline(enriched_scenes, reference_text, synopsis = None, provider = None, light_provider = None, p = ('enriched_scenes', List[dict], 'reference_text', Optional[str], 'synopsis', Optional[str], 'provider', str, 'light_provider', str, 'return', dict)):
    '''Chunk the full timeline, summarize each chunk into a chapter, then merge
    into one ordered story outline. Chapters are summarized in parallel; every
    chunk is processed so the whole film is understood (no tail loss).'''
    chunks = _chunk(enriched_scenes)
    
    async def _summ(idx = None, chunk = None):
        ids = (lambda .0: [ s.get('scene_id') for s in .0 if s.get('scene_id') is not None ])(chunk)
        prompt = {
            'task': 'Summarize this chronological chunk of a film into one chapter synopsis (Vietnamese).',
            'instructions': [
                'Describe what actually happens in these scenes as a connected mini-narrative.',
                'Focus on plot events, character actions and turning points â€” not shot description.',
                'Return ONLY raw JSON: {"synopsis": "..."}. No markdown.'],
            'scenes': (lambda .0: [ _scene_brief(s) for s in .0 ])(chunk) }
        await _call_json(light_provider, p, prompt)
        res = <NODE:28>
        if not res and isinstance(res, dict) or res.get('synopsis'):
            logger.warning(f'''Light provider ({light_provider}) failed for chapter {idx}. Retrying with deep provider ({provider}).''')
            await _call_json(provider, p, prompt)
            res = <NODE:28>
        synopsis_txt = ''
        if isinstance(res, dict):
            if not res.get('synopsis'):
                pass
            synopsis_txt = str('').strip()
        return {
            'chapter_index': idx,
            'scene_id_start': ids[0] if ids else None,
            'scene_id_end': ids[-1] if ids else None,
            'scene_count': len(chunk),
            'synopsis': synopsis_txt }

# WARNING: Decompyle incomplete

ONESHOT_MAX_CHARS = int(os.getenv('MR_RECAP_ONESHOT_MAX_CHARS', '40000'))

def _transcript_text(transcript = None):
    if not transcript:
        return ''
    parts = None
    for seg in transcript:
        if isinstance(seg, dict):
            parts.append(f'''[{round(float(seg.get('start', 0)), 1)}] {seg.get('text', '')}''')
            continue
        if isinstance(seg, str):
            parts.append(seg)
    return '\n'.join(parts).strip()


def _valid_outline(outline = None, enriched_scenes = None):
    """One-shot outline is valid only if every chapter maps cleanly to its OWN
    chunk: exactly one chapter per chunk, contiguous indexes, and start/end scene
    ids that belong to that chunk (not merely 'exist somewhere in the video')."""
    chunks = _chunk(enriched_scenes)
    if not outline.get('chapters'):
        pass
    chapters = []
    if len(chapters) != len(chunks):
        return False
    for i, ch in None(chapters):
        if ch.get('chapter_index') != i:
            return False
        chunk_ids = (lambda 