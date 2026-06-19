# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\transcript_first_recap.pyc (Python 3.10)

"""Transcript-first single-call recap engine.

Instead of analyzing every scene with the AI (one call per ~10 scenes, dozens of
serial calls), this feeds the whole transcript + lightweight scene metadata to the
AI in ONE call. The model reads the full story, writes a duration-budgeted recap,
and maps each narration segment to scene_ids by timestamp â€” far faster (1 call)
and more coherent (single global pass, no chunk-stitching). Grounding stays
video-only (transcript + the video's own scenes); no Wikipedia plot.

Validated empirically: a 52-min / 179-scene episode â‰ˆ 22k input tokens, one agy
call ~71s producing a full, coherent, character-accurate recap.

Returns None when the single call fails so the caller can fall back to the
per-scene V1 bridge (generate_recap_v1) â€” a flaky response never blanks the recap.
"""
import asyncio
import logging
import os
from typing import List, Optional
logger = logging.getLogger('sidecar.pipelines.transcript_first_recap')
LONG_SILENT_SEC = 8
WORDS_PER_MIN = 150
_LANG_NAMES = {
    'vi': 'tiáº¿ng Viá»‡t',
    'en': 'English',
    'zh': 'ä¸­æ–‡',
    'ja': 'æ—¥æœ¬èª',
    'ko': 'í•œêµ­́–´',
    'fr': 'franĂ§ais',
    'es': 'espaĂ±ol',
    'th': 'à¸ à¸²à¸©à¸²à¹„à¸—à¸¢' }

def _has_dialogue(start = None, end = None, transcript = None):
    if not transcript:
        pass
    for seg in []:
        if seg.get('end', 0) > start and seg.get('start', 0) < end:
            return True
        return False


def build_scene_meta(scenes = None, transcript = None, total_duration = None):
    '''Lightweight per-scene signals for the model to rank/select scenes.'''
    meta = []
    for s in scenes:
        st = round(float(s.get('start', 0)), 2)
        en = round(float(s.get('end', 0)), 2)
        dur = round(en - st, 2)
        dlg = _has_dialogue(st, en, transcript)
        if not dlg:
            pass
        entry = {
            'scene_id': s.get('scene_id'),
            'start': st,
            'end': en,
            'duration': dur,
            'has_dialogue': dlg,
            'is_long_silent': dur >= LONG_SILENT_SEC,
            'position_ratio': round(st / total_duration, 3) if total_duration else 0 }
        if not s.get('visual_notes'):
            pass
        cap = ''.strip()
        if cap:
            entry['caption'] = cap[:200]
        meta.append(entry)
    return meta

SEG_SECONDS = 11
_TONE_GUIDE = {
    'dramatic': 'Ká»CH TĂNH: nháº¥n cÄƒng tháº³ng & cao trĂ o, tá»« ngá»¯ máº¡nh, ngáº¯t nhá»‹p há»“i há»™p.',
    'funny': 'HĂ€I HÆ¯á»C: dĂ­ dá»m, chĂ¢m biáº¿m nháº¹, vĂ­ von vui â€” Ä‘á»«ng nghiĂªm trá»ng hoĂ¡.',
    'horror': 'KINH Dá»: u Ă¡m, rĂ¹ng rá»£n, nháº¥n chi tiáº¿t ghĂª sá»£, nhá»‹p cháº­m táº¡o báº¥t an.',
    'emotional': 'Cáº¢M Äá»˜NG: láº¯ng Ä‘á»ng, giĂ u cáº£m xĂºc, nháº¥n ná»™i tĂ¢m nhĂ¢n váº­t, áº¥m Ă¡p/xĂ³t xa.',
    'normal': 'TRUNG TĂNH: rĂµ rĂ ng, máº¡ch láº¡c, khĂ´ng cÆ°á»ng Ä‘iá»‡u.' }

def build_payload(transcript, scene_meta = None, target_min = None, tone = None, language = (None,), reference_text = ('return', dict)):
    if not language:
        pass
    lang_name = _LANG_NAMES.get('vi'.lower(), language)
    target_words = int(max(1, target_min) * WORDS_PER_MIN)
    target_segments = max(6, round(max(1, target_min) * 60 / SEG_SECONDS))
    min_segments = max(5, int(target_segments * 0.85))
    min_words = int(target_words * 0.85)
    has_caption = any((lambda .0: for s in .0:
s.get('caption'))(scene_meta))
    if not transcript:
        pass
    tr = (lambda .0: [ {
'start': round(t.get('start', 0), 2),
'end': round(t.get('end', 0), 2),
'text': t.get('text', '') } for t in .0 if t.get('text') ])([])
    if not tone:
        pass
    tone_guide = _TONE_GUIDE.get(''.lower().strip(), '')
    rules = [
        f'''Viáº¿t lá»i recap báº±ng {lang_name}.''',
        f'''PHONG CĂCH Báº®T BUá»˜C ({tone}) â€” {tone_guide} ToĂ n bá»™ narration pháº£i nháº¥t quĂ¡n giá»ng nĂ y.''' if tone_guide else f'''Giá»ng ká»ƒ: {tone}.''',
        f'''Äá»˜ DĂ€I Báº®T BUá»˜C ~{target_min} phĂºt khi Ä‘á»c to: Tá»”NG narration pháº£i â‰¥ {min_words} tá»« (má»¥c tiĂªu ~{target_words}). TUYá»†T Äá»I KHĂ”NG ngáº¯n hÆ¡n â€” recap ngáº¯n lĂ  Lá»–I.''',
        f'''Báº®T BUá»˜C táº¡o ĂT NHáº¤T {min_segments} Ä‘oáº¡n narration (má»¥c tiĂªu ~{target_segments}, má»—i Ä‘oáº¡n ~{SEG_SECONDS}s â‰ˆ 2-4 cĂ¢u). Tráº£ Ă­t Ä‘oáº¡n hÆ¡n {min_segments} lĂ  SAI.''',
        'PHá»¦ toĂ n bá»™ máº¡ch truyá»‡n tá»« Ä‘áº§u Ä‘áº¿n cuá»‘i táº­p theo trĂ¬nh tá»± thá»i gian; chia nhá» Ä‘á»u cĂ¡c diá»…n biáº¿n â€” Ä‘á»«ng dá»“n nhiá»u sá»± kiá»‡n vĂ o 1 Ä‘oáº¡n.',
        'NĂ‰N NHá»P (gá»™p/bá» cáº£nh láº·p, quáº£ng cĂ¡o, vá»¥n váº·t) â€” KHĂ”NG nĂ©n Ná»˜I DUNG; khĂ´ng bá» tĂ¬nh tiáº¿t chĂ­nh.',
        'Má»—i Ä‘oáº¡n map 1-3 scene_ids khá»›p ná»™i dung, dá»±a trĂªn timestamp transcript + metadata cáº£nh.',
        'Æ¯u tiĂªn cáº£nh dĂ i/cao trĂ o; cáº£nh is_long_silent thÆ°á»ng lĂ  action quan trá»ng â€” cĂ¢n nháº¯c Ä‘Æ°a vĂ o.',
        'CHá»ˆ dĂ¹ng sá»± kiá»‡n cĂ³ trong transcript/cáº£nh; KHĂ”NG bá»‹a.']
    if has_caption:
        rules.append("Má»—i cáº£nh cĂ³ 'caption' = mĂ´ táº£ HĂŒNH áº¢NH thá»±c táº¿ cá»§a cáº£nh. Khi chá»n scene_ids, Æ°u tiĂªn cáº£nh cĂ³ caption KHá»P ná»™i dung narration (hĂ¬nh áº£nh Ä‘Ăºng vá»›i Ä‘iá»u Ä‘ang ká»ƒ).")
    if not reference_text:
        pass
    ref = ''.strip()[:6000]
    if ref:
        rules.append('reference_text dĂ¹ng Ä‘á»ƒ Láº¤Y ÄĂNG TĂN nhĂ¢n váº­t/Ä‘á»‹a danh + bá»‘i cáº£nh; KHĂ”NG thĂªm sá»± kiá»‡n ngoĂ i transcript/video.')
    if not language:
        pass
    if not ref:
        pass
    return {
        'task': f'''Báº¡n lĂ  biĂªn ká»‹ch recap phim. Äá»c TOĂ€N Bá»˜ transcript Ä‘á»ƒ hiá»ƒu cá»‘t truyá»‡n, rá»“i viáº¿t recap DĂ€I ~{target_min} phĂºt phá»§ trá»n táº­p (Ä‘áº§uâ†’cuá»‘i) vĂ  map má»—i Ä‘oáº¡n vĂ o scene_ids.''',
        'language': 'vi',
        'target_duration_min': target_min,
        'target_word_count': target_words,
        'target_segment_count': target_segments,
        'tone': tone,
        'rules': rules,
        'reference_text': None,
        'transcript': tr,
        'scenes': scene_meta,
        'output_schema': {
            'title': 'string',
            'segments': [
                {
                    'narration': 'string',
                    'scene_ids': '[int]',
                    'start': 'float',
                    'end': 'float' }] } }


async def generate_recap_transcript_first(scenes, transcript, target_duration, provider = None, tone = None, language = None, reference_text = ('dramatic', 'vi', None, False), use_ollama_vision = ('scenes', List[dict], 'transcript', Optional[List[dict]], 'target_duration', int, 'provider', str, 'tone', str, 'language', str, 'reference_text', Optional[str], 'use_ollama_vision', bool, 'return', Optional[dict])):
    '''One-call transcript-first recap. Returns the standard recap dict shape
    {status, beats, evidence_sources, mode, scenes, validation_issues, title}, or
    None on failure (caller falls back to generate_recap_v1).'''
    if not scenes:
        return {
            'status': 'success',
            'beats': [],
            'evidence_sources': [],
            'mode': 'B',
            'scenes': [],
            'validation_issues': [] }
    total_duration = None((lambda .0: for s in .0:
float(s.get('end', 0)))(scenes), 0, **('default',))
    scene_meta = build_scene_meta(scenes, transcript, total_duration)
    if not target_duration:
        pass
    if not tone:
        pass
    if not language:
        pass
    payload = build_payload(transcript, scene_meta, int(10), 'dramatic', 'vi', reference_text)
    create_ai_service = create_ai_service
    import app.services.ai.ai_analysis_service
    ai_service = create_ai_service(provider)
    if not hasattr(ai_service, 'generate_json'):
        logger.warning('Provider %s has no generate_json; transcript-first unavailable.', provider)
        return None
    await None.to_thread(ai_service.generate_json, payload)
    result = <NODE:28>
    if not isinstance(result, dict) or result.get('segments'):
        logger.warning('Transcript-first single call returned no usable segments; signaling fallback.')
        return None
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
    finalize_beats = finalize_beats
    import sidecar.pipelines.recap_v1_bridge
    (beats, validation_issues) = finalize_beats({
        'segments': result['segments'] }, enriched)
    flagged = sum((lambda .0: 