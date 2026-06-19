import asyncio
import logging
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sidecar.services.path_validation import validate_output_path

logger = logging.getLogger('sidecar.routers.tts')

class TTSRequest(BaseModel):
    text: str
    voice_id: str
    output_path: str
    omnivoice_url: str
    api_key: Optional[str] = ''
    speed: float = 1.0
    language: Optional[str] = None
    instruct: Optional[str] = None

def create_tts_router(workspace_dir: Path, render_orchestrator):
    router = APIRouter()
    
    @router.post('/api/tts/generate')
    async def generate_single_voiceover(request: TTSRequest):
        try:
            safe_output_path = validate_output_path(workspace_dir, request.output_path)
            res = await asyncio.to_thread(
                render_orchestrator.generate_single_tts,
                text=request.text,
                voice_id=request.voice_id,
                output_path=str(safe_output_path),
                omnivoice_url=request.omnivoice_url,
                api_key=request.api_key,
                speed=request.speed,
                language=request.language,
                instruct=request.instruct
            )
            if res.get('success'):
                return {
                    'status': 'success',
                    'output_path': res.get('output_path'),
                    'duration': res.get('duration', 0)
                }
            else:
                raise HTTPException(status_code=500, detail=res.get('error'))
        except HTTPException as he:
            raise he
        except Exception as e:
            logger.exception('TTS generation failed')
            raise HTTPException(status_code=500, detail=str(e))
            
    return router
