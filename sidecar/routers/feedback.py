# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\routers\feedback.pyc (Python 3.10)

'''In-app feedback / log-report submission endpoint.

POST /api/feedback/submit  -> builds a scrubbed log+metadata zip and uploads it
to the configured n8n webhook. Free (no license gate) so testers can always
report. Returns the report_id for the user to quote to support.
'''
import json
import asyncio
import logging
from typing import Optional
import requests
from fastapi import APIRouter, Request
from pydantic import BaseModel
from sidecar.services.log_bundle import build_feedback_bundle
logger = logging.getLogger('sidecar.feedback')

class FeedbackRequest(BaseModel):
    note: str = ''
    context: Optional[dict] = None


def create_feedback_router():
    router = APIRouter()
    
    async def submit_feedback(req = None, http_request = None):
        if not getattr(http_request.app.state, 'license', None):
            pass
        license_state = { }
        await asyncio.to_thread(build_feedback_bundle, req.note, req.context, license_state)
        (zip_bytes, meta) = <NODE:28>
        report_id = meta['report_id']
        FEEDBACK_SUBMIT_URL = FEEDBACK_SUBMIT_URL
        import app.core.config
        
        def _upload():
            return requests.post(FEEDBACK_SUBMIT_URL, {
                'metadata': json.dumps(meta, False, **('ensure_ascii',)) }, {
                'report': (f'''report_{report_id}.zip''', zip_bytes, 'application/zip') }, 30, **('data', 'files', 'timeout'))

    # WARNING: Decompyle incomplete

    submit_feedback = None(submit_feedback)
    return router

