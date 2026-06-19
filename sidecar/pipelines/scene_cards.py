# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\scene_cards.pyc (Python 3.10)

'''SceneVisualCard artifact builder.

Builds a durable per-scene evidence document written to
storage/projects/{project_id}/analysis/scene_cards.json. Downstream stages
(beat generation, retrieval, editor Evidence Panel) read evidence from here
instead of scattering ad hoc fields across analysis.json.
'''
import logging
from pathlib import Path
from app.core.json_utils import save_json
from app.services.ai.antigravity_cli_provider import check_ollama_model_available
logger = logging.getLogger('sidecar.pipelines.scene_cards')
SCENE_CARDS_SCHEMA_VERSION = '1.0'
FALLBACK_CONFIDENCE_CAP = 0.4
CONFIDENCE_BY_QUALITY = {
    'visual': 0.8,
    'subtitle': 0.65,
    'metadata': 0.4,
    'fallback': FALLBACK_CONFIDENCE_CAP }

def _scene_subtitle_texts(scene = None, transcript = None):
    '''Collects subtitle texts overlapping the scene. Accepts pre-attached
    subtitles (dicts or strings) or derives them from the Whisper transcript.'''
    subs = scene.get('subtitles')
    if isinstance(subs, list) and subs:
        texts = []
        for sub in subs:
            if isinstance(sub, dict) and sub.get('text'):
                texts.append(str(sub['text']))
                continue
            if isinstance(sub, str) and sub.strip():
                texts.append(sub)
        return texts
    extract_scene_transcript = extract_scene_transcript
    import sidecar.pipelines.story_context
    if not transcript:
        pass
    matched = extract_scene_transcript(scene.get('start', 0), scene.get('end', 0), [])
    return (lambda .0: [ s['text'] for s in .0 if s.get('text') ])(matched)


def build_scene_cards(project_id = None, scenes = None, transcript = None, use_ollama_vision = (None, False, None), ollama_status = ('project_id', str, 'scenes', list, 'transcript', list, 'use_ollama_vision', bool, 'ollama_status', dict, 'return', dict)):
    '''Builds the SceneVisualCard document for a project.

    visionMode resolution:
      - vision off                          -> "text_only"
      - vision on, Ollama model available   -> "ollama_vision"
      - vision on, Ollama down/model absent -> "text_only_fallback" (warning, confidence cap)
    '''
    if use_ollama_vision and ollama_status is None:
        ollama_status = check_ollama_model_available()
    if not use_ollama_vision:
        vision_mode = 'text_only'
        ollama_doc = {
            'enabled': False,
            'host': '',
            'model': '',
            'available': False,
            'warning': '' }
    elif ollama_status and ollama_status.get('available'):
        vision_mode = 'ollama_vision'
        ollama_doc = {
            'enabled': True,
            'host': ollama_status.get('host', ''),
            'model': ollama_status.get('model', ''),
            'available': True,
            'warning': '' }
    else:
        vision_mode = 'text_only_fallback'
        if not ollama_status:
            pass
        if not { }.get('warning'):
            pass
        warning = 'Ollama Vision unavailable.'
        if not ollama_status:
            pass
        if not ollama_status:
            pass
        ollama_doc = {
            'enabled': True,
            'host': { }.get('host', ''),
            'model': { }.get('model', ''),
            'available': False,
            'warning': warning }
        logger.warning(f'''Ollama Vision Assist requested but unavailable: {warning}. Falling back to text-only scene cards.''')
    cards = []
    if not scenes:
        pass
# WARNING: Decompyle incomplete


def write_scene_cards(project_storage = None, cards_doc = None):
    '''Persists the scene cards document under {project}/analysis/scene_cards.json.'''
    out_path = Path(project_storage) / 'analysis' / 'scene_cards.json'
    save_json(cards_doc, out_path)
    logger.info(f'''Scene cards written: {out_path} ({len(cards_doc.get('cards', []))} cards, mode={cards_doc.get('visionMode')})''')
    return out_path

