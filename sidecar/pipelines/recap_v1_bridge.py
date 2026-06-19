# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\recap_v1_bridge.pyc (Python 3.10)

'''Video-grounded recap via the V1 pipeline, adapted to the V2 beats schema.

Why this exists: the V2 duration-driven engine (recap_orchestrator + story_context
Mode A/B) drifted from the actual video because it leaned on a Wikipedia "global
synopsis" and abstracted scenes into chapter outlines. The V1 pipeline
(analyze_full_pipeline: scene analysis -> timeline -> recap_script) writes narration
ONLY from the video\'s own scenes + dialogue, with a per-scene anti-junk filter
(recap_use) and tight 1:1-ish scene grounding -> far more faithful.

This bridge runs that V1 flow and converts recap_script.segments into the beats dict
shape the V2 router/editor/review-gate already consume, so nothing downstream changes.
Faithfulness is double-checked with a cheap Jaccard gate (clip_finder.calculate_semantic_score):
a segment whose narration barely overlaps its mapped scenes is flagged for human review.

The full V2 engine is preserved on branch backup/v2-recap-engine.
'''
import asyncio
import logging
from typing import List, Optional
logger = logging.getLogger('sidecar.pipelines.recap_v1_bridge')

def _scene_subs(scene = None):
    out = []
    if not scene.get('subtitles'):
        pass
    for s in []:
        if isinstance(s, dict) and s.get('text'):
            out.append(s['text'])
            continue
        if isinstance(s, str) and s.strip():
            out.append(s)
    return out


def recap_script_to_beats(recap_script = None, scene_analyses = None):
    '''Convert V1 recap_script.segments -> V2 beats_data (final shape, with evidence).'''
    by_id = (lambda .0: pass# WARNING: Decompyle incomplete
)(scene_analyses)
    if not recap_script.get('segments'):
        pass
    segments = []
    n = len(segments)
    beats = []
# WARNING: Decompyle incomplete


def finalize_beats(recap_script = None, scene_analyses = None):
    '''Shared tail: recap_script.segments -> beats, then run the language-agnostic
    grounding guards (verify_beats_against_scenes + SceneMappingValidator) so the
    review gate keeps working. Used by both the V1 bridge and the transcript-first
    engine. Returns (beats, validation_issues).'''
    beats = recap_script_to_beats(recap_script, scene_analyses)
# WARNING: Decompyle incomplete


async def generate_recap_v1(scenes, transcript, target_duration = None, provider = None, tone = None, language = ('dramatic', 'vi', None), reference_text = ('scenes', List[dict], 'transcript', Optional[List[dict]], 'target_duration', int, 'provider', str, 'tone', str, 'language', str, 'reference_text', Optional[str], 'return', dict)):
    '''Video-only recap. Returns the same dict shape as
    generate_contextual_recap_beats: {status, beats, evidence_sources, mode, scenes,
    validation_issues}. No Wikipedia, no external plot.'''
    if not scenes:
        return {
            'status': 'success',
            'beats': [],
            'evidence_sources': [],
            'mode': 'B',
            'scenes': [],
            'validation_issues': [] }
    extract_scene_transcript = extract_scene_transcript
    import sidecar.pipelines.story_context
    enriched = []
    for s in scenes:
        e = dict(s)
        if not transcript:
            pass
        subs = extract_scene_transcript(s.get('start', 0), s.get('end', 0), [])
        e['subtitles'] = (lambda .0: [ x.get('text') for x in .0 if x.get('text') ])(subs)
        enriched.append(e)
    if not tone:
        pass
    if not target_duration:
        pass
    if not language:
        pass
    if not reference_text:
        pass
    config = {
        'tone': 'dramatic',
        'target_duration': max(1, int(1)) * 60,
        'language': 'vi',
        'reference_text': ''[:4000] }
    create_ai_service = create_ai_service
    import app.services.ai.ai_analysis_service
    ai_service = create_ai_service(provider)
    await asyncio.to_thread(ai_service.analyze_full_pipeline, enriched, config)
    result = <NODE:28>
    if not result.get('recap_script'):
        pass
    recap_script = {
        'segments': [] }
    if not result.get('scene_analyses'):
        pass
    scene_analyses = enriched
    (beats, validation_issues) = finalize_beats(recap_script, scene_analyses)
    flagged = sum((lambda .0: 