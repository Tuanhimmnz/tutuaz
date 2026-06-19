import asyncio
import logging
import argparse
import sys
import os
from pathlib import Path
from typing import Optional, Dict, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Force stdout/stderr to UTF-8 encoding to prevent CP1252/charmap encode crashes on Windows
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Early breadcrumb so the desktop boot screen shows activity immediately, before
# the heavy AI library imports below (which can take 20-60s on a cold start).
print("[sidecar] Khởi động engine Python, đang nạp thư viện AI...", flush=True)

# Add the workspace root to sys.path so we can import app.services
def resolve_workspace_dir() -> Path:
    try:
        file_path = Path(__file__).resolve()
        for parent in [file_path] + list(file_path.parents):
            if (parent / "sidecar").is_dir() and (parent / "app").is_dir():
                return parent
    except Exception:
        pass
    try:
        exe_path = Path(sys.executable).resolve()
        for parent in [exe_path] + list(exe_path.parents):
            if (parent / "sidecar").is_dir() and (parent / "app").is_dir():
                return parent
            if parent.name == "src-tauri":
                return parent.parent
            if parent.name == "binaries":
                return parent.parent.parent
    except Exception:
        pass
    return Path(__file__).resolve().parents[1]

# Code root: where the bundled .py live (used for sys.path so `import app...`
# resolves). In prod this is the read-only resources dir.
code_root = resolve_workspace_dir()
if str(code_root) not in sys.path:
    sys.path.insert(0, str(code_root))

# Data root: storage/projects/cache live here. In prod the desktop shell points
# this at the user's writable workspace via MRT_WORKSPACE (separate from the
# read-only code root); in dev both are the repo root. All path validation +
# output paths resolve against this.
workspace_dir = Path(os.environ["MRT_WORKSPACE"]) if os.environ.get("MRT_WORKSPACE") else code_root

from sidecar.pipelines.scene_detection import detect_scenes
from sidecar.pipelines.whisper_align import extract_audio, WhisperTranscriber
from sidecar.pipelines.thumbnail_extractor import extract_keyframes_for_scenes
from sidecar.pipelines.story_context import build_story_context, generate_contextual_recap_beats, detect_intro_outro_boundaries
from sidecar.pipelines.render_prep import RenderOrchestrator
from sidecar.routers.dubbing import create_dubbing_router
from sidecar.routers.recap import create_recap_router
from sidecar.routers.render import create_render_router
from sidecar.routers.system import create_system_router
from sidecar.routers.tts import create_tts_router
from sidecar.routers.license import create_license_router, build_license_state
from sidecar.routers.update import create_update_router
from sidecar.routers.feedback import create_feedback_router
from sidecar.middlewares.license_guard import LicenseGuardMiddleware
from sidecar.services import path_validation as path_validation_service
from sidecar.services import project_lookup as project_lookup_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("sidecar")


class _SuppressClientDisconnectNoise(logging.Filter):
    """Drops the Windows Proactor 'connection_lost' ConnectionResetError spam.

    When an HTTP client (Tauri webview fetch) aborts a keep-alive connection,
    asyncio's proactor loop logs an ERROR while shutting down the already-reset
    socket (WinError 10054). The connection is gone either way; the record is
    pure noise that reads like a pipeline failure in the live log console.
    """
    def filter(self, record: logging.LogRecord) -> bool:
        if record.exc_info and isinstance(record.exc_info[1], (ConnectionResetError, ConnectionAbortedError)):
            return False
        msg = record.getMessage()
        return "_call_connection_lost" not in msg and "WinError 10054" not in msg


logging.getLogger("asyncio").addFilter(_SuppressClientDisconnectNoise())

from app.services.omnivoice_manager import OmnivoiceManager

omnivoice_manager = OmnivoiceManager()

async def _license_recheck_loop(app: FastAPI):
    """Re-verifies the license every 5 minutes so revocation/expiry made
    server-side propagates without restarting the sidecar. Each tick first runs
    an offline-first online re-validate (rate-limited to ~1h inside) that can
    refresh or clear the local token, then rebuilds the cached state."""
    from app.services.licensing_manager import LicensingManager
    while True:
        await asyncio.sleep(300)
        try:
            await asyncio.to_thread(LicensingManager.online_revalidate)
            app.state.license = await asyncio.to_thread(build_license_state)
        except Exception:
            logger.exception("Periodic license re-check failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("MovieRecap Sidecar API starting up...")
    # Ensure temporary and project directories exist
    storage_dir = workspace_dir / "storage"
    for path in [storage_dir / "temp", storage_dir / "projects"]:
        path.mkdir(parents=True, exist_ok=True)

    # License gate: verify before serving anything. The guard middleware
    # reads app.state.license on every request; routers in
    # sidecar/routers/license.py refresh it after activation.
    try:
        # OFFLINE build only here (fast) so the server starts serving immediately
        # — do NOT block startup on any network call (that caused the frontend to
        # see "Sidecar mất kết nối" while a slow n8n call ran).
        app.state.license = await asyncio.to_thread(build_license_state)
        logger.info(
            "License status: %s (plan=%s)",
            app.state.license.get("status"), app.state.license.get("plan"),
        )
    except Exception:
        logger.exception("License verification failed at startup — locking")
        app.state.license = {"status": "UNACTIVATED", "plan": "full",
                             "message": "Không xác minh được bản quyền khi khởi động."}

    # Online re-validate runs in the BACKGROUND (offline-first) so a server-side
    # revoke/expiry is picked up shortly after boot without delaying startup.
    async def _boot_revalidate():
        try:
            from app.services.licensing_manager import LicensingManager
            if await asyncio.to_thread(LicensingManager.online_revalidate):
                app.state.license = await asyncio.to_thread(build_license_state)
        except Exception:
            logger.exception("Boot online re-validate failed")
    asyncio.create_task(_boot_revalidate())
    recheck_task = asyncio.create_task(_license_recheck_loop(app))

    # Start OmniVoice API Server in a background thread
    logger.info("Starting OmniVoice API Server via OmnivoiceManager...")
    try:
        asyncio.create_task(asyncio.to_thread(omnivoice_manager.start_server))
    except Exception as e:
        logger.exception("Failed to start OmniVoice API Server")

    yield

    recheck_task.cancel()
    
    logger.info("MovieRecap Sidecar API shutting down...")
    # Stop OmniVoice API Server
    try:
        omnivoice_manager.stop_server()
    except Exception as e:
        logger.exception("Failed to stop OmniVoice API Server")

app = FastAPI(title="MovieRecap Sidecar API", version="0.1.0", lifespan=lifespan)

# Allow CORS for the Tauri webview and the React dev server. The webview origin
# differs by platform/version (Windows v2 = http://tauri.localhost, macOS =
# tauri://localhost, dev = http://localhost:5173), so match them all by regex —
# a mismatch makes Starlette reject the preflight with 400 and the app hangs
# polling /api/license/status. The sidecar binds 127.0.0.1 only, so this is safe.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^(https?://(localhost|127\.0\.0\.1|tauri\.localhost)(:\d+)?|tauri://localhost)$",
    allow_methods=["*"],
    allow_headers=["*"],
)

whisper_transcriber = WhisperTranscriber()
render_orchestrator = RenderOrchestrator()

# License wall — must wrap every functional route (registered before routers
# is fine: middleware order is independent of router registration).
app.add_middleware(LicenseGuardMiddleware)

app.include_router(create_license_router())
app.include_router(create_update_router())
app.include_router(create_feedback_router())
app.include_router(create_system_router(workspace_dir))
app.include_router(create_recap_router(workspace_dir))
app.include_router(create_dubbing_router(workspace_dir))
app.include_router(create_render_router(workspace_dir, render_orchestrator))
app.include_router(create_tts_router(workspace_dir, render_orchestrator))

# --- Request Models ---

class IngestRequest(BaseModel):
    video_path: str
    project_id: str
    content_type: str = "live_action"
    frames_per_scene: int = 1
    skip_intro_sec: Optional[float] = None
    skip_outro_sec: Optional[float] = None
    mode: str = "recap"
    ai_provider: Optional[str] = None
    use_ollama_vision: Optional[bool] = False

class StoryContextRequest(BaseModel):
    movie_title: str
    gemini_api_key: Optional[str] = ""
    year: Optional[int] = None
    provider: Optional[str] = "gemini"
    openai_api_key: Optional[str] = ""

class RenderRequest(BaseModel):
    plan: dict

class TTSRequest(BaseModel):
    text: str
    voice_id: str
    output_path: str
    omnivoice_url: str
    api_key: Optional[str] = ""
    speed: float = 1.0

# --- Helper Validation Functions ---
from sidecar.services.path_validation import (
    validate_project_id,
    validate_output_path as _validate_output_path,
    validate_input_video_path as _validate_input_video_path,
    validate_input_path as _validate_input_path,
)
from sidecar.services.project_lookup import (
    find_project_id_by_title as _find_project_id_by_title,
    get_active_project_data as _get_active_project_data,
)

def validate_output_path(path_str: str) -> Path:
    return _validate_output_path(workspace_dir, path_str)

def validate_input_video_path(path_str: str) -> Path:
    return _validate_input_video_path(workspace_dir, path_str)

def validate_input_path(path_str: str, check_exists: bool = True) -> Path:
    return _validate_input_path(workspace_dir, path_str, check_exists=check_exists)

def find_project_id_by_title(title: str) -> Optional[str]:
    return _find_project_id_by_title(workspace_dir, title)

def get_active_project_data(title: str) -> tuple[Optional[str], Optional[dict]]:
    return _get_active_project_data(workspace_dir, title)

# --- Routes ---

@app.post("/api/omnivoice/restart")
async def omnivoice_restart():
    """Restart the OmniVoice voice engine (repair button): stop + start; the model
    reloads and falls back to CPU automatically if CUDA is unusable."""
    try:
        await asyncio.to_thread(omnivoice_manager.stop_server)
        ok = await asyncio.to_thread(omnivoice_manager.start_server)
        return {"success": bool(ok), "status": omnivoice_manager.status}
    except Exception as e:
        logger.exception("OmniVoice restart failed")
        return {"success": False, "error": str(e)}

@app.get("/api/omnivoice/status")
async def omnivoice_status():
    return {"status": omnivoice_manager.status, "running": omnivoice_manager.is_server_running()}

@app.post("/api/ingest")
async def ingest_media(request: IngestRequest):
    try:
        validate_project_id(request.project_id)
        video_path = validate_input_video_path(request.video_path)
            
        logger.info(f"Ingesting media: {request.video_path} for project {request.project_id}")
        
        # Define paths
        project_storage = workspace_dir / "storage" / "projects" / request.project_id
        project_storage.mkdir(parents=True, exist_ok=True)
        temp_audio_path = workspace_dir / "storage" / "temp" / f"{request.project_id}_audio.wav"
        
        # 1. Probe video metadata
        from app.services.video_tools import VideoTools
        vt = VideoTools()
        probe_res = await asyncio.to_thread(vt.probe, str(video_path))
        if not probe_res.get("success"):
            raise HTTPException(status_code=500, detail=f"FFprobe metadata probe failed: {probe_res.get('error')}")
            
        metadata = {
            "duration": probe_res.get("duration"),
            "width": probe_res.get("width"),
            "height": probe_res.get("height"),
            "fps": probe_res.get("fps")
        }
        
        # 2. Extract audio for Whisper
        logger.info("Extracting audio track...")
        success = await asyncio.to_thread(extract_audio, str(video_path), str(temp_audio_path))
        if not success:
            raise HTTPException(status_code=500, detail="Failed to extract audio track from video.")
            
        transcribe_audio_path = temp_audio_path
        if request.mode == "dubbing":
            logger.info("Running AudioSeparator for dubbing mode...")
            from app.services.audio_separator import AudioSeparator
            separator = AudioSeparator()
            vocals_path, instrumental_path = await asyncio.to_thread(
                separator.separate_vocals, temp_audio_path, project_storage
            )
            transcribe_audio_path = vocals_path
            
        # 3. Transcribe audio using faster-whisper (offloaded to thread)
        logger.info(f"Transcribing audio via Whisper from {transcribe_audio_path}...")
        transcript = await asyncio.to_thread(whisper_transcriber.transcribe, str(transcribe_audio_path))
        
        # Clean up temp audio file
        if temp_audio_path.exists():
            try:
                temp_audio_path.unlink()
            except Exception:
                pass
                
        # Resolve manual skip boundaries (user-entered seconds only). We no longer
        # auto-detect intro/outro via LLM, nor physically trim (re-encode) the
        # video. Instead: ad/intro/outro scenes are excluded at the content level
        # by the per-scene recap_use flag, and a manual skip simply filters the
        # scene + transcript list by timestamp below (virtual trim, no re-encode).
        # The video file stays whole; render reads clips by ORIGINAL timestamps.
        skip_intro_sec = request.skip_intro_sec if (request.skip_intro_sec and request.skip_intro_sec > 0) else 0.0
        skip_outro_sec = request.skip_outro_sec if (request.skip_outro_sec and request.skip_outro_sec > 0) else 0.0

        original_duration = metadata["duration"]
        if skip_intro_sec + skip_outro_sec >= original_duration:
            logger.warning(
                f"Manual skip ({skip_intro_sec:.1f}s + {skip_outro_sec:.1f}s) >= duration "
                f"{original_duration:.1f}s; ignoring."
            )
            skip_intro_sec = 0.0
            skip_outro_sec = 0.0
        if skip_intro_sec > 0 or skip_outro_sec > 0:
            logger.info(f"Virtual skip (no re-encode): intro {skip_intro_sec:.1f}s, outro {skip_outro_sec:.1f}s.")
        trimmed_video_exists = False  # never physically trim — virtual filter only

        # 3.5 Build a 480p proxy ONLY to speed up scene detection (which scans
        # every frame). Keyframe extraction and render still use the full-res
        # video, so visual quality for AI/vision + thumbnails + output is kept.
        # A proxy keeps fps + duration, so scene timestamps map 1:1 to the
        # original. Falls back to the full-res video if proxy creation fails.
        detect_source = str(video_path)
        if os.getenv("MR_PROXY_DETECT", "1") != "0":
            try:
                proxy_path = project_storage / "proxy.mp4"
                proxy_res = await asyncio.to_thread(
                    vt.create_proxy, str(video_path), str(proxy_path), 480
                )
                if proxy_res.get("success"):
                    detect_source = str(proxy_path)
                    logger.info("Scene detection on 480p proxy (full-res kept for keyframes/render).")
                else:
                    logger.warning(f"Proxy creation failed ({proxy_res.get('error')}); detecting on full-res.")
            except Exception as pe:
                logger.warning(f"Proxy creation error: {pe}; detecting on full-res.")

        # 4. Detect scenes (offloaded to thread) — on the proxy when available.
        logger.info("Running scene detection...")
        scenes = await asyncio.to_thread(detect_scenes, detect_source, request.content_type)

        # Apply boundaries to filter and crop the detected scenes
        filtered_scenes = []
        video_duration = metadata["duration"]
        if trimmed_video_exists:
            # Scenes are already relative to the trimmed video, no need to crop/filter
            for s in scenes:
                s_copy = dict(s)
                s_copy["start"] = round(s["start"], 3)
                s_copy["end"] = round(s["end"], 3)
                s_copy["duration"] = round(s["end"] - s["start"], 3)
                filtered_scenes.append(s_copy)
        else:
            # Fallback virtual trim (original video)
            for s in scenes:
                start = s["start"]
                end = s["end"]
                if end <= skip_intro_sec:
                    continue
                if start >= (video_duration - skip_outro_sec):
                    continue
                if start < skip_intro_sec:
                    start = skip_intro_sec
                if end > (video_duration - skip_outro_sec):
                    end = video_duration - skip_outro_sec
                duration = end - start
                if duration > 0.1:
                    s_copy = dict(s)
                    s_copy["start"] = start
                    s_copy["end"] = end
                    s_copy["duration"] = duration
                    filtered_scenes.append(s_copy)
                
        # Apply boundaries to filter and crop the transcript segments
        filtered_transcript = []
        for seg in transcript:
            start = seg.get("start", 0.0)
            end = seg.get("end", 0.0)
            if end <= skip_intro_sec or start >= (original_duration - skip_outro_sec):
                continue
            if start < skip_intro_sec:
                start = skip_intro_sec
            if end > (original_duration - skip_outro_sec):
                end = original_duration - skip_outro_sec
            seg_copy = dict(seg)
            if trimmed_video_exists:
                # Shift timestamps relative to the trimmed video start
                seg_copy["start"] = max(0.0, start - skip_intro_sec)
                seg_copy["end"] = max(0.0, end - skip_intro_sec)
            else:
                seg_copy["start"] = start
                seg_copy["end"] = end
            filtered_transcript.append(seg_copy)
            
        # Fallback if filtered scenes is empty: disable boundaries
        if not filtered_scenes and scenes:
            logger.warning("Intro/outro filtering cropped out ALL scenes. Disabling intro/outro cropping.")
            skip_intro_sec = 0.0
            skip_outro_sec = 0.0
            filtered_scenes = []
            for s in scenes:
                s_copy = dict(s)
                s_copy["start"] = round(s["start"], 3)
                s_copy["end"] = round(s["end"], 3)
                s_copy["duration"] = round(s["end"] - s["start"], 3)
                filtered_scenes.append(s_copy)
            filtered_transcript = transcript

        # Re-index filtered scenes
        for idx, s in enumerate(filtered_scenes):
            s["scene_id"] = idx + 1
            
        scenes = filtered_scenes
        transcript = filtered_transcript

        # 4b. Reduce over-segmentation: merge adjacent scenes up to a duration cap so
        # silent micro-scenes fold into neighboring dialogue (fewer AI calls + every
        # chunk carries dialogue grounding). Runs before keyframe extraction so we
        # only extract frames for the merged scene set.
        from app.core.config import SCENE_MERGE_MAX_SEC
        if SCENE_MERGE_MAX_SEC and SCENE_MERGE_MAX_SEC > 0:
            from sidecar.pipelines.scene_merge import merge_scenes_to_duration_cap
            scenes = merge_scenes_to_duration_cap(scenes, transcript, SCENE_MERGE_MAX_SEC)

        # 5. Extract WebP Thumbnails (offloaded to thread)
        logger.info("Extracting scene keyframe thumbnails...")
        frames_per_scene = 3 if request.use_ollama_vision else request.frames_per_scene
        scenes_with_keyframes = await asyncio.to_thread(
            extract_keyframes_for_scenes,
            str(video_path),
            scenes,
            request.project_id,
            frames_per_scene
        )
        
        # 5b. Vision captions (opt-in): describe each scene's keyframe with Ollama
        # vision and cache into scene.visual_notes, so the recap engine maps narration
        # to scenes by image content inside its single call (no hang-prone agy match
        # pass). Slow (~10s/scene) but once, cached. Skipped when vision is off.
        if request.use_ollama_vision:
            try:
                from sidecar.pipelines.scene_captioner import caption_scenes
                from app.services.ai.ai_analysis_service import create_ai_service
                from app.core.config import AI_PROVIDER
                _prov = getattr(create_ai_service(AI_PROVIDER), "provider", None)
                if _prov is not None:
                    logger.info(f"Captioning {len(scenes_with_keyframes)} scenes via Ollama vision...")
                    scenes_with_keyframes = await asyncio.to_thread(
                        caption_scenes, scenes_with_keyframes, _prov)
            except Exception as cap_err:
                logger.warning(f"Scene captioning skipped: {cap_err}")

        # 6. Build durable SceneVisualCard artifact (analysis/scene_cards.json)
        from sidecar.pipelines.scene_cards import build_scene_cards, write_scene_cards
        scene_cards_doc = build_scene_cards(
            project_id=request.project_id,
            scenes=scenes_with_keyframes,
            transcript=transcript,
            use_ollama_vision=bool(request.use_ollama_vision),
        )
        write_scene_cards(project_storage, scene_cards_doc)

        response_data = {
            "metadata": metadata,
            "scenes": scenes_with_keyframes,
            "transcript": transcript,
            "video_path": str(video_path),
            "use_ollama_vision": request.use_ollama_vision,
            "vision_mode": scene_cards_doc["visionMode"],
            "ollama": scene_cards_doc["ollama"]
        }

        # Cache analysis results
        analysis_cache = project_storage / "analysis.json"
        import json
        with open(analysis_cache, "w", encoding="utf-8") as f:
            json.dump(response_data, f, ensure_ascii=False, indent=2)

        logger.info(f"Ingestion successful. Cache saved to {analysis_cache}")
        return response_data
        
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.exception("Media ingestion pipeline failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/story-context")
async def get_story_context(request: StoryContextRequest):
    logger.info(f"Generating story context beats for '{request.movie_title}' using {request.provider}...")
    try:
        res = await build_story_context(
            movie_title=request.movie_title,
            gemini_api_key=request.gemini_api_key,
            year=request.year,
            provider=request.provider,
            openai_api_key=request.openai_api_key
        )
        return res.model_dump()
    except HTTPException as he:
        raise he
    except Exception as e:
        logger.exception("Story context pipeline failed")
        raise HTTPException(status_code=500, detail=str(e))

# --- Unified Recap & Dubbing API Endpoints stubs ---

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

class RefineRequest(BaseModel):
    beats: list
    user_notes: str

class AlignRequest(BaseModel):
    scenes: list
    beats: list
    min_clip_duration: float = 3.0
    max_clips_per_beat: int = 3

class TranscribeRequest(BaseModel):
    video_path: str
    use_local: bool = True
    openai_key: Optional[str] = ""
    srt_path: Optional[str] = ""

class TranslateRequest(BaseModel):
    segments: list
    target_lang: str
    source_lang: str = "auto"

class DiarizeRequest(BaseModel):
    audio_path: str
    hf_token: Optional[str] = ""
    transcript: list

class AllocateRequest(BaseModel):
    speakers: list
    available_presets: list
    gender_hints: Optional[dict] = None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MovieRecap Python Sidecar Backend")
    parser.add_argument("--port", type=int, default=18765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()

    logger.info(f"Running FastAPI on http://{args.host}:{args.port}")
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level="info"
    )

