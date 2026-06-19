# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\scene_mapping_validator.pyc (Python 3.10)

import logging
import re
logger = logging.getLogger(__name__)
REVIEW_TRIGGER_TYPES = {
    'invalid_scene_id',
    'text_only_fallback',
    'low_confidence',
    'out_of_chronological_order',
    'semantic_mismatch'}
LOW_CONFIDENCE_THRESHOLD = 0.6
LONG_SCENE_CLIP_WINDOW_THRESHOLD = 30

def _subtitle_text(subtitles = None):
    """Joins subtitle entries that may be dicts ({'text': ...}) or plain strings."""
    parts = []
    if not subtitles:
        pass
    for sub in []:
        if isinstance(sub, dict):
            parts.append(sub.get('text', ''))
            continue
        if isinstance(sub, str):
            parts.append(sub)
    return ' '.join((lambda .0: 
# Decompilation Warnings/Errors:
# PycBuffer::getByte(): Unexpected end of stream
