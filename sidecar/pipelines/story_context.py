# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\story_context.pyc (Python 3.10)

import re
import httpx
import json
import logging
import asyncio
from typing import Optional, List
from pydantic import BaseModel, Field
import google.generativeai as genai
from google.generativeai.types import GenerationConfig
from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.openai_provider import OpenAIProvider
from app.services.ai.antigravity_cli_provider import AntigravityCLIProvider
from app.services.ai.codex_cli_provider import CodexCLIProvider
logger = logging.getLogger('sidecar.pipelines.story_context')

class StoryBeat(BaseModel):
    beat_id: str = 'StoryBeat'
    keywords: List[str] = Field('Setup | Inciting Incident | Rising Action | Midpoint | Dark Night of Soul | Climax | Resolution', **('description',))


class StoryBeatsResult(BaseModel):
    movie_title: str = 'StoryBeatsResult'
    raw_synopsis: str = None

VALID_EVIDENCE_QUALITIES = {
    'subtitle',
    'fallback',
    'visual',
    'metadata'}

def _normalize_beat_evidence(raw = None):
    """Normalizes an AI-returned evidence object into the BeatEvidence contract.

    Returns (evidence, needs_review_default). A missing/invalid evidence object
    falls back to confidence 0.5, quality 'fallback', and forces human review.
    """
    if not isinstance(raw, dict):
        return ({
            'visual_actions': [],
            'subtitle_quotes': [],
            'keyframe_refs': [],
            'confidence': 0.5,
            'evidence_quality': 'fallback' }, True)
    