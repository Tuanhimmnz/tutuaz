# Source Reconstructed from Bytecode Disassembly
# Target File: app/services/ai/ai_analysis_service.py (Python 3.10)

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.core.config import AI_PARALLEL_WORKERS, AI_SCENE_BATCH_SIZE, TIMELINE_CHUNK_SIZE, AI_PROVIDER
from app.services.ai.ai_provider import AIProvider
from app.services.ai.codex_cli_provider import CodexCLIProvider
from app.services.ai.antigravity_cli_provider import AntigravityCLIProvider
from app.services.ai.openai_provider import OpenAIProvider
from app.services.ai.gemini_provider import GeminiProvider

logger = logging.getLogger(__name__)


def _get_lang_names(lang_code: str) -> tuple[str, str]:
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


SLANG_MAP = {
    'vi': "'cảm lạnh', 'out trình', 'xiên', 'pressing', 'chúa hề'",
    'en': "'outplayed', 'cooking', 'salty', 'clown', 'slay', 'rent-free'",
    'zh': "'社死' (social death), '躺平' (lying flat), '给力' (awesome), '吃瓜' (spectator), 'YYDS' (GOAT)",
    'ja': "'草' (lol), '神回' (god tier episode), 'オワコン' (outdated), 'エモい' (emotional/nostalgic)",
    'ko': "'대박' (awesome), '헐' (oh my god), '킹받네' (annoying but funny), '팩폭' (fact bomb)"
}


class AIAnalysisService:
    
    def __init__(self, provider=None, provider_name=None):
        self.provider = provider
        class_name = type(provider).__name__
        if provider_name:
            self.provider_name = provider_name
        elif class_name == 'CodexCLIProvider':
            self.provider_name = 'codex_cli'
        elif class_name == 'AntigravityCLIProvider':
            self.provider_name = 'antigravity_cli'
        elif class_name == 'OpenAIProvider':
            self.provider_name = 'openai'
        elif class_name == 'GeminiProvider':
            self.provider_name = 'gemini'
        else:
            self.provider_name = class_name
        self.failover_chain = []
        self._init_failover_chain()

    def _init_failover_chain(self):
        all_options = [
            'codex_cli',
            'antigravity_cli',
            'openai',
            'gemini'
        ]
        if self.provider_name in all_options:
            all_options.remove(self.provider_name)
            self.failover_chain = [self.provider_name] + all_options
            return
        self.failover_chain = [self.provider_name]

    def generate_json(self, payload: dict, image_dirs: list = None):
        """Single-call structured generation delegated to the active provider
        (used by the transcript-first recap engine). image_dirs (optional) grant
        the provider read access to image folders for multimodal calls. Returns
        None if the current provider doesn't support a generic JSON call."""
        fn = getattr(self.provider, 'generate_json', None)
        if fn is None:
            return None
        try:
            return fn(payload, image_dirs=image_dirs)
        except TypeError:
            return fn(payload)

    def _create_provider_by_name(self, name: str) -> AIProvider:
        if name == 'antigravity_cli':
            return AntigravityCLIProvider()
        if name == 'openai':
            return OpenAIProvider()
        if name == 'gemini':
            return GeminiProvider()
        return CodexCLIProvider()

    def _execute_with_failover(self, method_name: str, *args, **kwargs):
        """
        Executes a provider method with dynamic provider failover/auto-swapping.
        If a provider fails or hits usage/rate limits, it dynamically swaps to the next
        provider in the failover chain.
        """
        import threading
        if not hasattr(self, '_failover_lock'):
            self._failover_lock = threading.Lock()
        current_idx = 0
        try:
            with self._failover_lock:
                current_idx = self.failover_chain.index(self.provider_name)
        except ValueError:
            current_idx = 0
        
        last_error = None
        for idx in range(current_idx, len(self.failover_chain)):
            target_provider_name = self.failover_chain[idx]
            with self._failover_lock:
                if self.provider_name != target_provider_name:
                    logger.info(f"Syncing thread to newly swapped provider: {target_provider_name}")
                    self.provider = self._create_provider_by_name(target_provider_name)
                    self.provider_name = target_provider_name
            try:
                method = getattr(self.provider, method_name)
                res = method(*args, **kwargs)
                if isinstance(res, dict) and "Mock analysis fallback" in str(res.get('summary', '')):
                    raise RuntimeError('Fell back to mock due to API limits')
                return res
            except Exception as e:
                last_error = e
                logger.warning(f"Provider '{target_provider_name}' failed during '{method_name}': {e}")
                if idx + 1 < len(self.failover_chain):
                    next_provider_name = self.failover_chain[idx + 1]
                    logger.warning(f"Auto-swapping failover: '{target_provider_name}' -> '{next_provider_name}'")
                    with self._failover_lock:
                        self.provider = self._create_provider_by_name(next_provider_name)
                        self.provider_name = next_provider_name
                else:
                    logger.error('All AI providers in failover chain exhausted!')
        if last_error:
            raise last_error
        return None

    def analyze_full_pipeline(self, scenes: list[dict], config: dict, on_progress=None) -> dict:
        """
        Full AI pipeline executed as a staged contract:
        scene analysis -> timeline -> recap script.

        Returns:
            {
                "scene_analyses": [...],
                "timeline": [...],
                "recap_script": {"title": str, "segments": [...]}
            }
        """
        if not scenes:
            return {
                'scene_analyses': [],
                'timeline': [],
                'recap_script': {
                    'title': '',
                    'segments': []
                }
            }

        def _emit_progress(value):
            if on_progress:
                try:
                    on_progress(value)
                except Exception:
                    pass

        _emit_progress(0.05)

        def _scene_progress(pct):
            _emit_progress(0.05 + pct * 0.45)

        use_ollama_vision = config.get('use_ollama_vision', False)
        scene_analyses = self.analyze_all_scenes(scenes, on_progress=_scene_progress, use_ollama_vision=use_ollama_vision)
        _emit_progress(0.55)
        
        usable = [s for s in scene_analyses if s.get('recap_use', True)]
        if usable:
            dropped = len(scene_analyses) - len(usable)
            if dropped:
                logger.info(f"recap_use filter: dropped {dropped}/{len(scene_analyses)} non-content scenes (ads/intro/outro).")
            scene_analyses = usable
        else:
            logger.warning('recap_use filter would drop ALL scenes; keeping originals as fallback.')
            
        timeline = self.build_timeline_chunked(scene_analyses)
        _emit_progress(0.75)
        
        recap_script = self.write_recap_script(timeline, config)
        if isinstance(recap_script, dict):
            segments = recap_script.get('segments', [])
            if isinstance(segments, list):
                for i, seg in enumerate(segments):
                    if isinstance(seg, dict):
                        seg['segment_id'] = i + 1
                        
        _emit_progress(1.0)
        
        if isinstance(recap_script, dict):
            return {
                'scene_analyses': scene_analyses,
                'timeline': timeline,
                'recap_script': recap_script
            }
        return {
            'scene_analyses': scene_analyses,
            'timeline': timeline,
            'recap_script': {
                'title': '',
                'segments': []
            }
        }

    @staticmethod
    def _scene_fallback(scene: dict, scene_id, error: str = None) -> dict:
        """Default analysis used when a scene could not be analyzed (provider
        error, or the batch response omitted this scene_id)."""
        fb = {
            'scene_id': scene_id,
            'summary': f"Không thể phân tích phân cảnh {scene_id}. Phân cảnh kéo dài từ {scene.get('start', 0)} đến {scene.get('end', 0)}.",
            'characters': [],
            'location': 'Không rõ',
            'emotion': 'Không rõ',
            'visual_notes': 'Không có thông tin mô tả visual.',
            'plot_importance': 1,
            'visual_importance': 1,
            'recap_use': False
        }
        if error:
            fb['error'] = error
        return fb

    def analyze_all_scenes(self, scenes: list[dict], on_progress=None, use_ollama_vision: bool = False) -> list[dict]:
        """
        Analyze all scenes using batched, parallel provider calls.

        Scenes are grouped into chunks of AI_SCENE_BATCH_SIZE; each chunk is one
        provider call (amortizing CLI process spawn cost), and chunks run in
        parallel across AI_PARALLEL_WORKERS workers. Results are mapped back by
        scene_id; any scene missing from a batch response falls back to a
        default analysis so one bad batch never blanks out its whole chunk.
        Preserves original scene order.
        """
        if not scenes:
            return []
        results = [None] * len(scenes)
        batch_size = max(1, AI_SCENE_BATCH_SIZE)
        index_chunks = [list(range(i, min(i + batch_size, len(scenes)))) for i in range(0, len(scenes), batch_size)]
        total_batches = len(index_chunks)

        def _analyze_batch_with_retry(batch_scenes, idxs):
            try:
                batch_res = self._execute_with_failover('analyze_scenes_batch', batch_scenes, use_ollama_vision=use_ollama_vision)
                if isinstance(batch_res, list) and batch_res:
                    return batch_res
            except Exception as exc:
                logger.warning(f"AI scene analysis batch first attempt failed for scenes {idxs[0]}..{idxs[-1]}: {exc}")
            
            logger.info(f"Retrying AI scene analysis batch for scenes {idxs[0]}..{idxs[-1]} (attempt 2)...")
            try:
                batch_res = self._execute_with_failover('analyze_scenes_batch', batch_scenes, use_ollama_vision=use_ollama_vision)
                if isinstance(batch_res, list) and batch_res:
                    return batch_res
                return []
            except Exception as exc:
                logger.warning(f"AI scene analysis batch retry failed for scenes {idxs[0]}..{idxs[-1]}: {exc}")
                return []

        with ThreadPoolExecutor(max_workers=AI_PARALLEL_WORKERS) as ex:
            futures = {ex.submit(_analyze_batch_with_retry, [scenes[i] for i in idxs], idxs): idxs for idxs in index_chunks}
            done_batches = 0
            for future in as_completed(futures):
                idxs = futures[future]
                batch_res = future.result()
                if not isinstance(batch_res, list):
                    batch_res = []
                by_id = {a['scene_id']: a for a in batch_res if isinstance(a, dict) and a.get('scene_id') is not None}
                missing = 0
                for i in idxs:
                    scene = scenes[i]
                    scene_id = scene.get('scene_id', i)
                    analysis = by_id.get(scene_id)
                    if isinstance(analysis, dict):
                        analysis['scene_id'] = scene_id
                        results[i] = analysis
                    else:
                        results[i] = self._scene_fallback(scene, scene_id, error='missing_in_batch_response')
                        missing += 1
                done_batches += 1
                logger.info(f"AI scene analysis progress: batch {done_batches}/{total_batches} done ({len(idxs)} scenes, {missing} fallback)")
                if on_progress:
                    try:
                        on_progress(done_batches / total_batches)
                    except Exception as prog_exc:
                        logger.warning(f"Progress callback failed: {prog_exc}")

        total_fallback = sum(1 for r in results if r and 'error' in r)
        total_scenes = len(scenes)
        logger.info(f"scene analysis: {total_fallback}/{total_scenes} used fallback")
        return results

    def build_timeline_chunked(self, scene_analyses: list[dict]) -> list[dict]:
        """
        Builds the chronological timeline, chunking scenes if they exceed TIMELINE_CHUNK_SIZE.
        """
        if len(scene_analyses) <= TIMELINE_CHUNK_SIZE:
            return self._execute_with_failover('build_timeline', scene_analyses)
        chunks = [scene_analyses[i:i + TIMELINE_CHUNK_SIZE] for i in range(0, len(scene_analyses), TIMELINE_CHUNK_SIZE)]
        merged = []
        event_id = 1
        for chunk in chunks:
            chunk_timeline = self._execute_with_failover('build_timeline', chunk)
            if isinstance(chunk_timeline, list):
                for event in chunk_timeline:
                    if isinstance(event, dict):
                        event['event_id'] = event_id
                        merged.append(event)
                        event_id += 1
        return merged

    def write_recap_script(self, timeline: list[dict], config: dict) -> dict:
        """
        Generates the movie recap script from the timeline events.
        If timeline length exceeds TIMELINE_CHUNK_SIZE, we perform chunk-level generation
        and then run a two-pass harmonization (Option A) to combine them into a single script.
        Additionally guarantees a viral attention-grabbing hook at the start of the narration.
        """
        import copy
        augmented_config = copy.deepcopy(config)
        augmented_config['viral_hook_instruction'] = "MANDATORY: Start the narration of the first segment with an extremely dramatic, suspenseful, or curiosity-inducing opening line (viral hook) to grab the audience's attention in the first 5 seconds."
        if len(timeline) <= TIMELINE_CHUNK_SIZE:
            script = self._execute_with_failover('write_recap_script', timeline, augmented_config)
        else:
            chunks = [timeline[i:i + TIMELINE_CHUNK_SIZE] for i in range(0, len(timeline), TIMELINE_CHUNK_SIZE)]
            chunk_recaps = []
            for chunk in chunks:
                chunk_script = self._execute_with_failover('write_recap_script', chunk, augmented_config)
                if isinstance(chunk_script, dict):
                    chunk_recaps.append(chunk_script)
            if not chunk_recaps:
                script = {
                    'title': '',
                    'segments': []
                }
            else:
                script = self._execute_with_failover('harmonize_recap_scripts', chunk_recaps, augmented_config)
        if isinstance(script, dict) and script.get('segments'):
            for i, seg in enumerate(script['segments']):
                seg['segment_id'] = i + 1
        if isinstance(script, dict) and script.get('segments'):
            first_seg = script['segments'][0]
            narr = first_seg.get('narration', '').strip()
            if narr.startswith('Tiếp theo, sự kiện') or 'bắt đầu' in narr[:30] or not narr:
                lang = config.get('language', 'vi')
                if lang == 'vi':
                    hook = 'Không một ai có thể ngờ rằng, bí ẩn kinh hoàng đằng sau sự việc này lại đáng sợ đến thế! '
                else:
                    hook = 'No one could have ever guessed the dark, shocking truth hidden behind this moment! '
                first_seg['narration'] = hook + narr
        return script

    def regenerate_segment(
        self,
        segment_id: int,
        narration: str,
        scene_candidates: list[dict] = None,
        event_title: str = None,
        event_desc: str = None,
        tone: str = 'vi',
        language: str = 'vi'
    ) -> dict:
        """
        Runs a highly focused AI segment re-analysis to write fresh narration and pick optimal scene IDs.
        """
        compact_scenes = []
        for s in scene_candidates:
            subs = [sub['text'] for sub in s.get('subtitles', []) if sub.get('text')]
            compact_scenes.append({
                'scene_id': s['scene_id'],
                'start': s['start'],
                'end': s['end'],
                'duration': s.get('end', 0) - s.get('start', 0),
                'summary': s.get('summary', ''),
                'visual_notes': s.get('visual_notes', ''),
                'subtitles': subs
            })
        (lang_en, lang_vi) = _get_lang_names(language)
        slangs = SLANG_MAP.get(language.lower(), 'creative slang, modern internet terms, and idioms of that language')
        payload = {
            'task': 'regenerate_single_script_segment',
            'instructions': [
                f"We are writing a movie recap script in {lang_en}. We need to regenerate Segment #{segment_id} because its current mapping or narration is mismatched.",
                f"The segment corresponds to Event '{event_title}': '{event_desc}'.",
                'Your task is to re-analyze the detailed scene candidates below and:',
                '1. Select the exact, most visually high-importance or dialogue-rich scene IDs (choose only 1 to 3 best matching scene IDs from the candidate list). Avoid grouping generic/irrelevant scenes.',
                f"2. Refine and optimize the {lang_en} narration segment based on the 'current_narration' provided below.",
                f"CRITICAL STYLE PRESERVATION RULES FOR {lang_en.upper()} NARRATION:",
                f"  - You MUST strictly preserve the exact creative slang, humor, metaphors, terminology, and funny internet catchphrases of the 'current_narration' (e.g. phrases like {slangs} if they are present).",
                '  - Do NOT shorten, simplify, or dumb down the narration to a dry, generic, or simple summary. Keep the rich length and energetic flow of the original script.',
                '  - Only tweak the wording slightly if absolutely necessary to align with the visual activities of the selected scene IDs. If the current narration is already excellent and matches well, keep it identical.',
                'Return ONLY raw JSON matching the output_schema below. No explanation, no markdown.'
            ],
            'current_narration': narration,
            'tone': tone,
            'language': language,
            'scene_candidates': compact_scenes,
            'output_schema': {
                'narration': f"string — spoken {lang_en}",
                'scene_ids': ['int — list of selected scene_ids']
            }
        }
        result = self._execute_with_failover('regenerate_segment', payload)
        if isinstance(result, dict) and 'narration' in result and 'scene_ids' in result:
            return result
        if scene_candidates:
            return {
                'narration': None,
                'scene_ids': [s['scene_id'] for s in scene_candidates[:2]]
            }
        return {
            'narration': None,
            'scene_ids': None
        }

    def translate_subtitles(self, texts: list[str], target_language: str) -> list[str]:
        """
        Translates a list of subtitle narration texts into the target language in batch.
        Uses failover execution for reliability.
        """
        if not texts:
            return []
        (lang_en, lang_vi) = _get_lang_names(target_language)
        payload = {
            'task': 'translate_subtitles',
            'instructions': [
                f"Translate the following list of subtitle lines into {lang_en} ({lang_vi}).",
                'CRITICAL REQUIREMENTS:',
                '1. Keep the exact same number of items in the output array as the input array.',
                '2. Maintain a natural, engaging, spoken translation suitable for movie recap subtitles.',
                '3. Preserve proper nouns, character names, and key plot points consistently.',
                "4. Return ONLY a JSON object with a 'translations' key containing the list of translated strings. Do not include markdown code block syntax."
            ],
            'texts': texts,
            'target_language': target_language,
            'output_schema': {
                'translations': ['string — translated text in order']
            }
        }
        try:
            result = self._execute_with_failover('translate_subtitles', payload)
            if isinstance(result, dict) and 'translations' in result:
                translations = result['translations']
                if len(translations) == len(texts):
                    return translations
                logger.warning(
                    f"Translation count mismatch: expected {len(texts)}, got {len(translations)}. Falling back to original."
                )
                return texts
            logger.warning('Invalid translation result format. Falling back to original.')
            return texts
        except Exception as e:
            logger.error(f"Subtitle translation failed: {e}. Falling back to original.")
            return texts


def create_ai_service(provider_name: str = None) -> AIAnalysisService:
    """
    Factory function to initialize AIAnalysisService with the configured AIProvider.
    """
    p_name = provider_name or AI_PROVIDER
    if p_name == 'codex_cli':
        provider = CodexCLIProvider()
    elif p_name == 'openai':
        provider = OpenAIProvider()
    elif p_name == 'gemini':
        provider = GeminiProvider()
    else:
        provider = AntigravityCLIProvider()
    return AIAnalysisService(provider, provider_name=p_name)
