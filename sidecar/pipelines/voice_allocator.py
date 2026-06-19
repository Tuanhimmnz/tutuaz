# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\voice_allocator.pyc (Python 3.10)

import logging
import asyncio
from typing import List, Dict, Optional
from app.services.ai.ai_analysis_service import create_ai_service
logger = logging.getLogger('sidecar.pipelines.voice_allocator')

async def allocate_voices(speakers = None, available_presets = None, gender_hints = None):
    '''Allocates available voice presets to speakers based on gender hints or conversational analysis.'''
    if not speakers:
        return { }
    assignments = None
    if gender_hints:
        male_presets = (lambda .0: [ p for p in .0 if 'nam' in p.lower() ])(available_presets)
        female_presets = (lambda .0: [ p for p in .0 if 'nu' in p.lower() ])(available_presets)
        other_presets = (lambda .0 = None: [ p for p in .0 if p not in female_presets ])(available_presets)
        if not male_presets:
            male_presets = available_presets
        if not female_presets:
            female_presets = available_presets
        m_idx = 0
        f_idx = 0
        o_idx = 0
        for speaker in speakers:
            hint = gender_hints.get(speaker, '').lower()
            if 'female' in hint and 'ná»¯' in hint and 'woman' in hint or 'girl' in hint:
                assignments[speaker] = female_presets[f_idx % len(female_presets)]
                f_idx += 1
                continue
            if 'male' in hint and 'nam' in hint and 'man' in hint or 'boy' in hint:
                assignments[speaker] = male_presets[m_idx % len(male_presets)]
                m_idx += 1
                continue
            if other_presets:
                assignments[speaker] = other_presets[o_idx % len(other_presets)]
                o_idx += 1
                continue
            assignments[speaker] = available_presets[len(assignments) % len(available_presets)]
        return assignments
    for idx, speaker in None(speakers):
        preset = available_presets[idx % len(available_presets)] if available_presets else 'male_01'
        assignments[speaker] = preset
    return assignments

