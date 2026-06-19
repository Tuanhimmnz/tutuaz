# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\scene_retrieval.pyc (Python 3.10)

'''Keyword-based scene retrieval used to verify AI beat-to-scene mappings.

Scores candidate scenes for a narration text using subtitle keyword overlap,
visual action/notes overlap, plot importance, and chronological proximity.
Beats whose mapped scenes score far below the best candidates get flagged
for human review with suggested alternatives.
'''
import logging
import re
logger = logging.getLogger('sidecar.pipelines.scene_retrieval')
TOP_K_CANDIDATES = 5
WEAK_MAPPING_RATIO = 0.5
_STOPWORDS = {
    'cá»§a',
    'vá»›i',
    'ba',
    'Ä‘Æ°á»£c',
    'trĂªn',
    'anh',
    'Ä‘ang',
    'há»',
    'thĂ¬',
    'and',
    'kia',
    'a',
    'are',
    'ráº±ng',
    'trong',
    'Ä‘Ă£',
    'of',
    'lĂ ',
    'cho',
    'bá»‹',
    'in',
    'vĂ o',
    'mĂ ',
    'cĂ¡c',
    'hai',
    'Ä‘Ă³',
    'to',
    'the',
    'nĂªn',
    'Ä‘á»ƒ',
    'dÆ°á»›i',
    'is',
    'nhá»¯ng',
    'vĂ ',
    'an',
    'má»™t',
    'cĂ´',
    'vĂ¬',
    'khĂ´ng',
    'khi',
    'nĂ y',
    'ra',
    'cĂ³',
    'sáº½',
    'nhÆ°ng'}

def _keywords(text = None):
    if not text:
        return set()
    return (lambda 