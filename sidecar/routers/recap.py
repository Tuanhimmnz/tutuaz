import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Optional
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sidecar.pipelines.scene_detection import detect_scenes
from sidecar.pipelines.story_context import (
    WIKIPEDIA_EN_API,
    WIKIPEDIA_VI_API,
    detect_intro_outro_boundaries,
    generate_contextual_recap_beats,
    refine_story_beats,
    sanitize_movie_title,
)
from sidecar.pipelines.recap_v1_bridge import generate_recap_v1
from sidecar.pipelines.transcript_first_recap import generate_recap_transcript_first
from sidecar.pipelines.timeline_aligner import align_timeline
from sidecar.services.beats_review import (
    acknowledge_beats_review,
    read_beats_review_state,
    write_beats_review_state,
)
from sidecar.services.path_validation import (
    validate_input_video_path,
    validate_project_id,
)
from sidecar.services.project_lookup import get_active_project_data

logger = logging.getLogger("sidecar")


class DetectRequest(BaseModel):
    video_path: str
    content_type: str = "live_action"


class SearchWikiRequest(BaseModel):
    title: str
    year: Optional[int] = None


class BeatsRequest(BaseModel):
    title: str
    year: Optional[int] = None
    target_duration: int = 10
    beat_count: int = 12
    project_id: Optional[str] = None
    local_only: bool = False
    urls: Optional[list] = None
    reference_text: Optional[str] = None
    tone: Optional[str] = "dramatic"
    language: Optional[str] = "vi"
    ai_provider: Optional[str] = None
    use_ollama_vision: Optional[bool] = False


class RefineRequest(BaseModel):
    beats: list
    user_notes: str


class BeatsReviewRequest(BaseModel):
    project_id: str


class SegmentSuggestRequest(BaseModel):
    project_id: str
    narration: str
    position_ratio: Optional[float] = None


class RewriteNarrationRequest(BaseModel):
    project_id: str
    narration: str
    scene_ids: Optional[list] = None
    ai_provider: Optional[str] = None
    target_chars: Optional[int] = None
    language: Optional[str] = "vi"
    user_prompt: Optional[str] = None
    negative_prompt: Optional[str] = None


class AlignRequest(BaseModel):
    scenes: list
    beats: list
    min_clip_duration: float = 3.0
    max_clips_per_beat: int = 3


def create_recap_router(workspace_dir: Path) -> APIRouter:
    router = APIRouter()

    @router.post("/api/recap/scenes/detect")
    async def detect_recap_scenes(request: DetectRequest):
        try:
            video_path = validate_input_video_path(workspace_dir, request.video_path)
            logger.info(f"Detecting scenes for: {request.video_path}")
            scenes = await asyncio.to_thread(
                detect_scenes, str(video_path), request.content_type
            )
            return {"status": "success", "scenes": scenes}
        except Exception as e:
            logger.exception("Scene detection failed")
            raise HTTPException(status_code=500, detail=str(e))

    @router.post("/api/recap/wiki/search")
    async def search_wiki(request: SearchWikiRequest):
        try:
            title = sanitize_movie_title(request.title)
            year = request.year
            query = f"{title} film"
            if year:
                query += f" {year}"
            headers = {
                "User-Agent": "MovieRecapTool/1.1.3 (kentjuno@example.com) httpx/0.24"
            }
            results = []
            async with httpx.AsyncClient(timeout=10, headers=headers) as client:
                try:
                    en_resp = await client.get(
                        WIKIPEDIA_EN_API,
                        params={
                            "action": "query",
                            "list": "search",
                            "srsearch": query,
                            "srlimit": 3,
                            "format": "json",
                            "utf8": 1,
                        },
                    )
                    en_resp.raise_for_status()
                    en_search = en_resp.json().get("query", {}).get("search", [])
                    for item in en_search:
                        results.append(
                            {
                                "title": item["title"],
                                "lang": "en",
                                "snippet": item.get("snippet", ""),
                            }
                        )
                except Exception as e:
                    logger.warning(f"Failed to search English Wikipedia: {e}")

                try:
                    vi_resp = await client.get(
                        WIKIPEDIA_VI_API,
                        params={
                            "action": "query",
                            "list": "search",
                            "srsearch": query,
                            "srlimit": 3,
                            "format": "json",
                            "utf8": 1,
                        },
                    )
                    vi_resp.raise_for_status()
                    vi_search = vi_resp.json().get("query", {}).get("search", [])
                    for item in vi_search:
                        if not any(r["title"] == item["title"] for r in results):
                            results.append(
                                {
                                    "title": item["title"],
                                    "lang": "vi",
                                    "snippet": item.get("snippet", ""),
                                }
                            )
                except Exception as e:
                    logger.warning(f"Failed to search Vietnamese Wikipedia: {e}")
            return {"status": "success", "results": results}
        except Exception as e:
            logger.exception("Wikipedia search failed")
            return {"status": "error", "message": str(e), "results": []}

    @router.post("/api/recap/beats/generate")
    async def generate_recap_beats(request: BeatsRequest):
        logger.info(
            f"Generating beats for {request.title} (project: {request.project_id})"
        )
        try:
            from app.core.config import AI_PROVIDER, GEMINI_API_KEY, OPENAI_API_KEY

            project_id = request.project_id
            project_data = None
            if project_id:
                proj_dir = workspace_dir / "storage" / "projects" / project_id
                analysis_file = proj_dir / "analysis.json"
                if analysis_file.exists():
                    try:
                        with open(analysis_file, "r", encoding="utf-8") as f:
                            project_data = json.load(f)
                        logger.info(
                            f"Loaded active project data for explicit project_id '{project_id}'"
                        )
                    except Exception as e:
                        logger.warning(
                            f"Failed to load analysis for '{project_id}': {e}"
                        )
            if not project_data:
                project_id, project_data = get_active_project_data(
                    workspace_dir, request.title
                )

            scenes = None
            transcript = None
            if project_data:
                scenes = project_data.get("scenes")
                transcript = project_data.get("transcript")
                logger.info(
                    f"Loaded active project data for ID '{project_id}' ({len(scenes) if scenes else 0} scenes, {len(transcript) if transcript else 0} transcript segments)"
                )

            import os as _os

            _provider = request.ai_provider if request.ai_provider else AI_PROVIDER
            res = None
            if scenes and _os.getenv("MR_RECAP_TRANSCRIPT_FIRST", "1") != "0":
                try:
                    res = await generate_recap_transcript_first(
                        scenes=scenes,
                        transcript=transcript,
                        target_duration=request.target_duration,
                        provider=_provider,
                        tone=request.tone if request.tone else "dramatic",
                        language=request.language if request.language else "vi",
                        reference_text=request.reference_text,
                        use_ollama_vision=bool(request.use_ollama_vision),
                    )
                except Exception as tf_err:
                    logger.warning(
                        f"Transcript-first recap failed, falling back to V1 bridge: {tf_err}"
                    )
                    res = None

            if res is None:
                logger.info(
                    "Using per-scene V1 bridge (transcript-first disabled or failed)."
                )
                res = await generate_recap_v1(
                    scenes=scenes,
                    transcript=transcript,
                    target_duration=request.target_duration,
                    provider=_provider,
                    tone=request.tone if request.tone else "dramatic",
                    language=request.language if request.language else "vi",
                    reference_text=request.reference_text,
                )

            if project_id and res.get("status") == "success":
                try:
                    write_beats_review_state(
                        workspace_dir, project_id, res.get("beats", [])
                    )
                except Exception as re_err:
                    logger.warning(f"Failed to write beats review state: {re_err}")

            if project_id and res.get("status") == "success" and "scenes" in res:
                proj_dir = workspace_dir / "storage" / "projects" / project_id
                analysis_file = proj_dir / "analysis.json"
                if analysis_file.exists():
                    try:
                        with open(analysis_file, "r", encoding="utf-8") as f:
                            cached_data = json.load(f)
                        cached_data["scenes"] = res["scenes"]
                        with open(analysis_file, "w", encoding="utf-8") as f:
                            json.dump(cached_data, f, ensure_ascii=False, indent=2)
                        logger.info(
                            f"Successfully cached analyzed scenes back to {analysis_file}"
                        )

                        from sidecar.pipelines.scene_cards import (
                            build_scene_cards,
                            write_scene_cards,
                        )

                        cards_doc = build_scene_cards(
                            project_id=project_id,
                            scenes=res["scenes"],
                            transcript=cached_data.get("transcript"),
                            use_ollama_vision=bool(request.use_ollama_vision),
                        )
                        write_scene_cards(proj_dir, cards_doc)
                    except Exception as ce:
                        logger.warning(
                            f"Failed to cache analyzed scenes back to project: {ce}"
                        )

            return res
        except Exception as e:
            logger.exception("Failed to generate story beats")
            return {"status": "error", "message": str(e), "beats": []}

    @router.post("/api/recap/beats/refine")
    async def refine_recap_beats(request: RefineRequest):
        logger.info("Refining story beats with notes")
        try:
            from app.core.config import AI_PROVIDER, GEMINI_API_KEY, OPENAI_API_KEY

            refined_beats = await refine_story_beats(
                beats=request.beats,
                user_notes=request.user_notes,
                gemini_api_key=GEMINI_API_KEY,
                provider=AI_PROVIDER,
                openai_api_key=OPENAI_API_KEY,
            )
            return {"status": "success", "beats": refined_beats}
        except Exception as e:
            logger.exception("Failed to refine beats, returning input")
            return {"status": "success", "beats": request.beats}

    @router.post("/api/recap/timeline/align")
    async def align_recap_timeline(request: AlignRequest):
        logger.info("Aligning recap timeline tracks using greedy aligner")
        try:
            res = align_timeline(
                scenes=request.scenes,
                beats=request.beats,
                min_clip_duration=request.min_clip_duration,
                max_clips_per_beat=request.max_clips_per_beat,
            )
            return {
                "status": "success",
                "video_clips": res["video_clips"],
                "narration_clips": res["narration_clips"],
                "total_duration_ms": res["total_duration_ms"],
            }
        except Exception as e:
            logger.exception("Timeline alignment failed")
            raise HTTPException(status_code=500, detail=str(e))

    def _load_scene_cards(project_id: str) -> list:
        """Loads scene cards (subtitles/visual/keyframes per scene) for a project."""
        cards_file = (
            workspace_dir
            / "storage"
            / "projects"
            / project_id
            / "analysis"
            / "scene_cards.json"
        )
        if cards_file.exists():
            try:
                with open(cards_file, "r", encoding="utf-8") as f:
                    return json.load(f).get("cards", [])
            except Exception as e:
                logger.warning(f"Failed to load scene_cards for {project_id}: {e}")

        analysis_file = (
            workspace_dir / "storage" / "projects" / project_id / "analysis.json"
        )
        if analysis_file.exists():
            try:
                with open(analysis_file, "r", encoding="utf-8") as f:
                    return json.load(f).get("scenes", [])
            except Exception:
                return []
        return []

    @router.post("/api/recap/segment/suggest-scenes")
    async def suggest_segment_scenes(request: SegmentSuggestRequest):
        """Ranks scenes by relevance to a (possibly user-edited) narration so
        the review assistant can recommend a better mapping per segment."""
        try:
            from sidecar.pipelines.scene_retrieval import rank_candidate_scenes

            cards = _load_scene_cards(request.project_id)
            ranked = rank_candidate_scenes(
                request.narration,
                cards,
                top_k=8,
                position_ratio=request.position_ratio,
            )
            by_id = {
                c.get("scene_id"): c for c in cards if c.get("scene_id") is not None
            }
            candidates = []
            for r in ranked:
                card = by_id.get(r["scene_id"]) or {}
                summary_val = card.get("summary") or card.get("visual_notes") or ""
                candidates.append(
                    {
                        "scene_id": r["scene_id"],
                        "score": r["score"],
                        "summary": summary_val,
                        "keyframes": card.get("keyframes", []),
                    }
                )

            if candidates:
                reason = f"Đề xuất theo độ khớp từ khóa lời thoại với phụ đề/hành động của {len(cards)} cảnh."
            else:
                reason = "Không tìm thấy cảnh nào khớp rõ với lời thoại hiện tại."
            return {
                "status": "success",
                "candidates": candidates,
                "reason": reason,
            }
        except Exception as e:
            logger.exception("suggest-scenes failed")
            return {"status": "error", "message": str(e), "candidates": []}

    @router.post("/api/recap/segment/rewrite-narration")
    async def rewrite_segment_narration(request: RewriteNarrationRequest):
        """Rewrites a segment's narration to match the mapped scenes' actual
        dialogue/visual content, grounded in the scene cards. Output language
        follows the project's voiceover language."""
        try:
            from app.core.config import AI_PROVIDER, GEMINI_API_KEY, OPENAI_API_KEY
            from app.core.json_utils import safe_parse_json
            from app.services.ai.gemini_provider import GeminiProvider
            from app.services.ai.openai_provider import OpenAIProvider
            from app.services.ai.antigravity_cli_provider import AntigravityCLIProvider
            from app.services.ai.codex_cli_provider import CodexCLIProvider

            provider = request.ai_provider if request.ai_provider else AI_PROVIDER
            cards = _load_scene_cards(request.project_id)
            wanted = set(request.scene_ids) if request.scene_ids else set()

            scene_ctx = []
            for c in cards:
                if c.get("scene_id") in wanted:
                    scene_ctx.append(
                        {
                            "scene_id": c.get("scene_id"),
                            "subtitles": c.get("subtitles", []),
                            "visual_actions": c.get("visual_actions", []),
                            "summary": c.get("summary") or c.get("visual_notes") or "",
                        }
                    )

            target = (
                request.target_chars
                if request.target_chars
                else max(60, len(request.narration))
            )

            lang_names = {
                "vi": "Vietnamese",
                "en": "English",
                "zh": "Chinese",
                "ja": "Japanese",
                "ko": "Korean",
                "fr": "French",
                "es": "Spanish",
                "de": "German",
                "ru": "Russian",
                "th": "Thai",
                "id": "Indonesian",
                "ms": "Malay",
                "pt": "Portuguese",
                "it": "Italian",
                "tr": "Turkish",
                "ar": "Arabic",
                "hi": "Hindi",
                "nl": "Dutch",
            }
            lang_code = (request.language if request.language else "vi").lower()
            lang_name = lang_names.get(lang_code, lang_code.upper())

            instructions = [
                f"Write natural {lang_name} voiceover narration (language code: {lang_code}).",
                "Describe ONLY what actually happens in the provided scenes (their subtitles and visual actions).",
                "Do not invent events outside these scenes.",
                f"Keep the length close to {target} characters so timing stays similar.",
                'Return ONLY raw JSON: {"narration": "..."}. No markdown.',
            ]
            if request.user_prompt and request.user_prompt.strip():
                instructions.insert(
                    1, f"User guidance to follow: {request.user_prompt.strip()}"
                )
            if request.negative_prompt and request.negative_prompt.strip():
                instructions.insert(
                    2,
                    f"AVOID the following (negative prompt): {request.negative_prompt.strip()}",
                )

            prompt = {
                "task": f"Rewrite the recap narration in {lang_name} so it accurately matches the given scenes.",
                "instructions": instructions,
                "current_narration": request.narration,
                "scenes": scene_ctx,
                "output_schema": {"narration": "string"},
            }

            res = None
            if provider == "gemini":
                p = (
                    GeminiProvider(api_key=GEMINI_API_KEY)
                    if GEMINI_API_KEY
                    else GeminiProvider()
                )
                res = await asyncio.to_thread(p._call_gemini, prompt)
            elif provider == "openai":
                p = (
                    OpenAIProvider(api_key=OPENAI_API_KEY)
                    if OPENAI_API_KEY
                    else OpenAIProvider()
                )
                res = await asyncio.to_thread(p._call_openai, prompt)
            elif provider == "codex_cli":
                res = await asyncio.to_thread(CodexCLIProvider()._call_json, prompt)
            else:
                res = await asyncio.to_thread(
                    AntigravityCLIProvider()._call_json_file, prompt
                )

            parsed = safe_parse_json(res) if isinstance(res, str) else res
            new_text = ""
            if isinstance(parsed, dict):
                new_text = str(parsed.get("narration") or "").strip()
            elif isinstance(parsed, str):
                new_text = parsed.strip()

            if not new_text:
                return {
                    "status": "error",
                    "message": "AI không trả về lời thoại hợp lệ.",
                    "narration": request.narration,
                }
            return {"status": "success", "narration": new_text}
        except Exception as e:
            logger.exception("rewrite-narration failed")
            return {
                "status": "error",
                "message": str(e),
                "narration": request.narration,
            }

    @router.post("/api/recap/beats/review-status")
    async def beats_review_status(request: BeatsReviewRequest):
        try:
            validate_project_id(request.project_id)
            state = read_beats_review_state(workspace_dir, request.project_id)
            return {"status": "success", **state}
        except HTTPException as he:
            raise he
        except Exception as e:
            logger.exception("Failed to read beats review status")
            raise HTTPException(status_code=500, detail=str(e))

    @router.post("/api/recap/beats/acknowledge-review")
    async def beats_acknowledge_review(request: BeatsReviewRequest):
        try:
            validate_project_id(request.project_id)
            state = acknowledge_beats_review(workspace_dir, request.project_id)
            return {"status": "success", **state}
        except HTTPException as he:
            raise he
        except Exception as e:
            logger.exception("Failed to acknowledge beats review")
            raise HTTPException(status_code=500, detail=str(e))

    return router
