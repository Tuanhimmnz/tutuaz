# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\scene_detection.pyc (Python 3.10)

import logging
from pathlib import Path
from typing import List, Dict
from scenedetect import SceneManager, open_video, ContentDetector, AdaptiveDetector
logger = logging.getLogger('sidecar.pipelines.scene_detection')
MIN_SCENE_DURATION = 2

def detect_scenes(video_path = None, content_type = None):
    '''Detects scenes from the video file using PySceneDetect and merges short scenes.'''
    logger.info(f'''Starting scene detection for {video_path} (content_type: {content_type})''')
# WARNING: Decompyle incomplete

