# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\scene_merge.pyc (Python 3.10)

'''Reduce scene over-segmentation before AI analysis.

PySceneDetect over-segments (a ~45min episode yields ~550 cuts, ~5s/scene). That
forces one AI call per ~10 scenes (dozens of serial calls) AND leaves many silent
micro-scenes with no dialogue â€” the AI receives only timing and analyzes blind.

This merges adjacent scenes greedily up to a duration cap, so short silent scenes
fold into neighboring dialogue scenes: far fewer AI calls and every coarse chunk
carries the surrounding dialogue as grounding context. Recap narration works at a
beat granularity (10-20s), not per-cut, so coarser scenes also read more coherently.

Kept deliberately simple (duration-cap accumulation): dialogue rides along with the
chunk it falls into; we only annotate how many originally-silent scenes got absorbed
for logging. True long silent stretches (>cap) stay separate â€” those are the genuine
action sequences that may later warrant vision description.
'''
import logging
from typing import Dict, List, Optional
logger = logging.getLogger('sidecar.pipelines.scene_merge')
DEFAULT_MAX_MERGED_SCENE_SEC = 20

def _scene_has_dialogue(start = None, end = None, transcript = None):
    '''True if any transcript segment overlaps [start, end).'''
    if not transcript:
        return False
    for seg in None:
        if seg.get('end', 0) > start and seg.get('start', 0) < end:
            return True
        return False


def merge_scenes_to_duration_cap(scenes = None, transcript = None, max_sec = None):
    '''Greedily merge consecutive scenes until extending the current chunk would
    exceed max_sec, then start a new chunk. Re-indexes scene_id from 1.

    Boundaries only â€” subtitles/keyframes are attached downstream, so they are
    reset to empty on the merged result.
    '''
    if not scenes:
        return []
    if None <= 0:
        max_sec = DEFAULT_MAX_MERGED_SCENE_SEC
    silent_before = None((lambda .0 = None: 