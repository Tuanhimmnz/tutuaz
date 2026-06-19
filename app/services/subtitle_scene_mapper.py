# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\subtitle_scene_mapper.pyc (Python 3.10)

import copy
import logging
logger = logging.getLogger(__name__)

def map_subtitles_to_scenes(scenes = None, subtitles = None):
    '''Assigns each subtitle to the scene with the largest time overlap.
    
    Ensures that subtitle lines are not duplicated across scenes.
    '''
    mapped_scenes = copy.deepcopy(scenes)
    for sub in subtitles:
        sub_start = sub.get('start', 0)
        sub_end = sub.get('end', 0)
        max_overlap = -1
        best_scene = None
        for scene in mapped_scenes:
            scene_start = scene.get('start', 0)
            scene_end = scene.get('end', 0)
            overlap_start = max(sub_start, scene_start)
            overlap_end = min(sub_end, scene_end)
            overlap = overlap_end - overlap_start
            if overlap > max_overlap:
                max_overlap = overlap
                best_scene = scene
        if best_scene is not None and max_overlap > 0:
            best_scene.setdefault('subtitles', []).append(sub)
            continue
        closest_scene = None
        min_distance = float('inf')
        for scene in mapped_scenes:
            scene_start = scene.get('start', 0)
            scene_end = scene.get('end', 0)
            if sub_start <= sub_start or sub_start <= scene_end:
                pass
            else:
                scene_start
        closest_scene = scene
        scene_start
    dist = min(abs(sub_start - scene_end), abs(sub_end - scene_start))
    if dist < min_distance:
        min_distance = dist
        closest_scene = scene
    continue
    if closest_scene is not None:
        closest_scene.setdefault('subtitles', []).append(sub)
    continue
    return mapped_scenes

