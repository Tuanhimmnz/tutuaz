# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\scene_captioner.pyc (Python 3.10)

"""Caption scenes with Ollama vision at INGEST (cached into scene.visual_notes).

When the user enables vision, each scene's keyframe is described once here so the
recap engine (pass-1, transcript-first) can map narration to scenes by image
content inside its single reliable call â€” no separate, hang-prone agy match pass.

Captions are cached: a scene that already has visual_notes is skipped, so
re-ingest/re-generate does not re-pay the (slow) per-image vision cost.
"""
import logging
from typing import List, Optional
logger = logging.getLogger('sidecar.pipelines.scene_captioner')

def caption_scenes(scenes = None, provider = None, on_progress = None):
    """Set scene['visual_notes'] from an Ollama vision caption of its first keyframe.
    Mutates/returns scenes. Never raises; scenes without keyframes or that fail to
    caption are left as-is (recap falls back to timestamp/dialogue mapping)."""
    fn = getattr(provider, 'describe_scene_with_vision_detailed', None)
    if fn is None:
        logger.warning('Provider has no vision captioner; skipping scene captioning.')
        return scenes
    total = None(scenes)
    done = 0
# WARNING: Decompyle incomplete

