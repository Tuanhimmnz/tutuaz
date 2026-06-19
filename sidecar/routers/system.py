import asyncio
import json
import logging
import os
import shutil
from pathlib import Path
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger("sidecar")
_VISION_FAMILY_HINTS = (
    "llava",
    "gemma",
    "qwen2-vl",
    "qwen2.5vl",
    "minicpm-v",
    "moondream",
    "bakllava",
    "llama3.2-vision",
)


class OllamaModelRequest(BaseModel):
    model: str


class OpenFolderRequest(BaseModel):
    path: str


def create_system_router(workspace_dir: Path) -> APIRouter:
    router = APIRouter()

    @router.get("/api/system/ollama/models")
    async def list_ollama_models():
        """Lists models installed on the local Ollama plus vision capability,
        so the setup UI can offer a dropdown instead of a hardcoded model."""
        from app.core.config import get_ollama_host, get_ollama_model

        host = get_ollama_host()
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                tags_resp = await client.get(f"{host}/api/tags")
                tags_resp.raise_for_status()
                raw_models = tags_resp.json().get("models", [])
                models = []
                for m in raw_models[:20]:
                    name = m.get("name", "")
                    size_gb = round(m.get("size", 0) / 1e9, 1)
                    vision = any(h in name.lower() for h in _VISION_FAMILY_HINTS)
                    try:
                        show_resp = await client.post(
                            f"{host}/api/show", json={"model": name}
                        )
                        if show_resp.status_code == 200:
                            caps = show_resp.json().get("capabilities", []) or []
                            if caps:
                                vision = "vision" in caps
                    except Exception:
                        pass
                    models.append({"name": name, "size_gb": size_gb, "vision": vision})
                return {
                    "status": "success",
                    "current": get_ollama_model(),
                    "models": models,
                }
        except Exception as e:
            logger.warning(f"Could not list Ollama models: {e}")
            return {
                "status": "error",
                "message": str(e),
                "current": get_ollama_model(),
                "models": [],
            }

    @router.post("/api/system/ollama/model")
    async def set_ollama_model(request: OllamaModelRequest):
        """Switches the active Ollama model at runtime and persists the choice
        to storage/app_settings.json (loaded into env on next startup)."""
        model = request.model.strip()
        if not model:
            raise HTTPException(
                status_code=400, detail="Model name must not be empty."
            )
        os.environ["OLLAMA_MODEL"] = model
        settings_path = workspace_dir / "storage" / "app_settings.json"
        settings = {}
        if settings_path.exists():
            try:
                settings = json.loads(settings_path.read_text(encoding="utf-8"))
            except Exception:
                settings = {}
        settings["OLLAMA_MODEL"] = model
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        settings_path.write_text(
            json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        logger.info(
            f"Ollama model switched to '{model}' (persisted to app_settings.json)"
        )
        return {"status": "success", "model": model}

    @router.get("/health")
    async def health_check():
        return {"status": "ok", "service": "movierecap-sidecar"}

    @router.post("/shutdown")
    async def shutdown():
        logger.info("Shutdown requested from Tauri Rust shell.")

        async def stop_server():
            await asyncio.sleep(0.5)
            logger.info("Exiting sidecar process.")
            os._exit(0)

        asyncio.create_task(stop_server())
        return {"status": "shutting_down"}

    @router.post("/api/system/open-folder")
    async def open_folder(request: OpenFolderRequest):
        """Reveals a rendered output (or any workspace file) in the OS file
        manager. Path must stay inside the workspace — no arbitrary paths."""
        import subprocess
        import sys as _sys

        try:
            target = Path(request.path)
            if not target.is_absolute():
                target = (workspace_dir / target).resolve()
            else:
                target = target.resolve()

            if (
                workspace_dir.resolve() not in target.parents
                and target != workspace_dir.resolve()
            ):
                raise HTTPException(
                    status_code=400, detail="Path is outside the workspace."
                )

            if not target.exists():
                raise HTTPException(
                    status_code=404, detail="File or folder does not exist."
                )

            if _sys.platform == "win32":
                if target.is_file():
                    subprocess.Popen(["explorer", "/select,", str(target)])
                else:
                    subprocess.Popen(["explorer", str(target)])
            elif _sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(target)])
            else:
                p = target.parent if target.is_file() else target
                subprocess.Popen(["xdg-open", str(p)])
            return {"status": "success"}
        except HTTPException as he:
            raise he
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @router.get("/api/cache/status")
    async def get_cache_status():
        temp_dir = workspace_dir / "storage" / "temp"
        projects_dir = workspace_dir / "storage" / "projects"

        def get_size(path: Path) -> int:
            total = 0
            if path.exists():
                for p in path.glob("**/*"):
                    if p.is_file():
                        total += p.stat().st_size
            return total

        return {
            "temp_size_bytes": get_size(temp_dir),
            "projects_size_bytes": get_size(projects_dir),
        }

    @router.post("/api/cache/clear")
    async def clear_cache():
        temp_dir = workspace_dir / "storage" / "temp"
        projects_dir = workspace_dir / "storage" / "projects"
        cleared_files = 0
        try:
            if temp_dir.exists():
                for p in temp_dir.iterdir():
                    if p.is_file():
                        p.unlink()
                        cleared_files += 1
                    elif p.is_dir():
                        shutil.rmtree(p)
                        cleared_files += 1
            if projects_dir.exists():
                for proj_path in projects_dir.iterdir():
                    if proj_path.is_dir():
                        render_dir = proj_path / "render"
                        if render_dir.exists():
                            shutil.rmtree(render_dir)
                            cleared_files += 1
            return {"status": "success", "cleared_items": cleared_files}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    return router
