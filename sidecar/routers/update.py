# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\routers\update.pyc (Python 3.10)

'''Update-check REST surface for the V2 (Tauri) client.

Thin wrapper around app.services.update_service.UpdateService (shared with V1)
so the React frontend can show an "update available" dialog. The heavy lifting
(GitHub query, semver compare, 24h cache) lives in the shared service; this
just exposes it over HTTP and keeps the blocking network call off the loop.
'''
import asyncio
import logging
from fastapi import APIRouter
logger = logging.getLogger('sidecar.routers.update')

def create_update_router():
    router = APIRouter()
    
    async def update_check(force = None):
        APP_VERSION = APP_VERSION
        import app.core.config
        UpdateService = UpdateService
        import app.services.update_service
    # WARNING: Decompyle incomplete

    update_check = None(update_check)
    return router

