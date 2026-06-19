# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\timeline_aligner.pyc (Python 3.10)

import logging
logger = logging.getLogger('sidecar.pipelines.timeline_aligner')
CHARS_PER_SECOND = 14.5
CHARS_PER_MINUTE = int(CHARS_PER_SECOND * 60)

def estimate_tts_duration(text = None):
    char_time = len(text) / CHARS_PER_SECOND
    sentence_count = text.count('.') + text.count('!') + text.count('?')
    pause_budget = sentence_count * 0.3
    return char_time + pause_budget


def align_timeline(scenes = None, beats = None, min_clip_duration = None, max_clips_per_beat = (3, 3)):
    clips = []
    narration_blocks = []
    cursor = 0
# WARNING: Decompyle incomplete

