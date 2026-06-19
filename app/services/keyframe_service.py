# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\keyframe_service.pyc (Python 3.10)

import logging
from pathlib import Path
from typing import Callable
from app.core.config import BASE_DIR
from app.services.video_tools import VideoTools
logger = logging.getLogger(__name__)

class KeyframeService:
    
    def extract_for_scene(self = None, video_path = None, scene = None, output_dir = (3,), n_frames = ('video_path', str, 'scene', dict, 'output_dir', str, 'n_frames', int, 'return', list[str])):
        '''Extracts n_frames representative keyframes for a single scene.
        
        Saves them to output_dir and returns a list of relative keyframe paths.
        '''
        scene_id = scene.get('scene_id', 0)
        start = float(scene.get('start', 0))
        end = float(scene.get('end', 0))
        duration = end - start
        if duration <= 0:
            logger.warning('Skipping frame extraction for scene %d with zero or negative duration', scene_id)
            return []
        out_dir_path = None(output_dir).resolve()
        out_dir_path.mkdir(True, True, **('parents', 'exist_ok'))
        vt = VideoTools()
        extracted_paths = []
    # WARNING: Decompyle incomplete

    
    def extract_all(self, video_path = None, scenes = None, output_dir = None, n_frames = (3, None), on_progress = ('video_path', str, 'scenes', list[dict], 'output_dir', str, 'n_frames', int, 'on_progress', Callable[([
        float], None)], 'return', list[dict])):
        """Extracts keyframes for all scenes in the list.
        
        Updates each scene's 'keyframes' list and reports progress.
        """
        total_scenes = len(scenes)
        if total_scenes == 0:
            if on_progress:
                on_progress(100)
            return scenes
        None.info('Starting batch keyframe extraction for %d scenes', total_scenes)
        for idx, scene in enumerate(scenes):
            keyframes = self.extract_for_scene(video_path, scene, output_dir, n_frames, **('video_path', 'scene', 'output_dir', 'n_frames'))
            scene['keyframes'] = keyframes
            if on_progress:
                pct = ((idx + 1) / total_scenes) * 100
                on_progress(pct)
        logger.info('Batch keyframe extraction completed')
        return scenes



# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
