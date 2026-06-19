# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\routers\render.pyc (Python 3.10)

import asyncio
import logging
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from sidecar.services.beats_review import check_render_allowed
from sidecar.services.path_validation import validate_input_path, validate_output_path
logger = logging.getLogger('sidecar')

class RenderRequest(BaseModel):
    plan: dict = 'RenderRequest'


def create_render_router(workspace_dir = None, render_orchestrator = None):
    router = APIRouter()
    
    async def execute_render(request = None, http_request = None):
        logger.info('Executing render plan...')
    # WARNING: Decompyle incomplete

    execute_render = None(execute_render)
    return router

