# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\clip_finder.pyc (Python 3.10)

from dataclasses import dataclass, asdict
import re
ClipCandidate = dataclass(<NODE:12>)

def calculate_semantic_score(narration = None, scene = None):
    '''
    Calculate semantic overlap score between narration and scene subtitles (Jaccard keyword overlap).
    If subtitles exist but zero relevant keywords overlap, lowers the score to flag mismatch.
    '''
    if not narration or scene:
        return 0.9
    subtitles = None.get('subtitles', [])
    if not subtitles:
        return 0.9
    sub_text = None.join((lambda .0: for sub in .0:
sub.get('text', ''))(subtitles)).lower()
    sub_words = set(re.findall('\\w+', sub_text))
    if not sub_words:
        return 0.9
    narr_words = None(re.findall('\\w+', narration.lower()))
    if not narr_words:
        return 0.9
    overlap = None.intersection(sub_words)
    vietnamese_particles = {
        'la',
        'co',
        'do',
        'duoi',
        'ba',
        'ma',
        'bi',
        'voi',
        'tren',
        'kia',
        'trong',
        'duoc',
        'cho',
        'de',
        'khong',
        'hai',
        'thi',
        'mot',
        'nay',
        'cua',
        'va',
        'cac',
        'nhung'}
    overlap_filtered = overlap - vietnamese_particles
    if len(overlap_filtered) >= 1:
        return 0.95


class ClipFinder:
    
    def from_ai_timeline(self = None, timeline = None, scenes = None):
        '''
        Extract clip candidates from the AI timeline events.
        Deduplicates scenes, prioritizes higher scores, and sorts chronologically.
        '''
        scene_map = (lambda .0: pass# WARNING: Decompyle incomplete
)(scenes)
        candidate_map = { }
    # WARNING: Decompyle incomplete

    
    def to_json(self = None, candidates = None):
        return (lambda .0: [ asdict(c) for c in .0 ])(candidates)

    
    def _resolve_action_lookahead(self, scene_ids = None, scene_map = None, scenes_sorted = None, max_lookahead = (3, 30), max_lookahead_seconds = ('scene_ids', list[int], 'scene_map', dict, 'scenes_sorted', list[dict], 'max_lookahead', int, 'max_lookahead_seconds', float, 'return', list[int])):
        '''
        For each dialogue scene in scene_ids, appends immediately following silent/action
        scenes (no subtitles) as additional visual candidates.

        Fixes the common pattern where AI maps narration about an action to the preceding
        dialogue scene, and the actual action (next silent scene) is never included.

        Returns extended list of scene_ids (original + lookahead), deduped, order preserved.
        '''
        scene_index = (lambda .0: pass# WARNING: Decompyle incomplete
)(enumerate(scenes_sorted))
        result = list(scene_ids)
        seen = set(scene_ids)
        for sid in scene_ids:
            scene = scene_map.get(sid)
            if not scene or scene.get('subtitles'):
                continue
            pos = scene_index.get(sid)
            if pos is None:
                continue
            lookahead_count = 0
            lookahead_seconds = 0
            for next_pos in range(pos + 1, len(scenes_sorted)):
                next_scene = scenes_sorted[next_pos]
                next_id = next_scene['scene_id']
                if next_scene.get('subtitles'):
                    pass
                elif lookahead_count >= max_lookahead:
                    pass
                else:
                    scene_dur = float(next_scene.get('end', 0)) - float(next_scene.get('start', 0))
                    if lookahead_seconds + scene_dur > max_lookahead_seconds:
                        pass
                    elif next_id not in seen:
                        result.append(next_id)
                        seen.add(next_id)
                    lookahead_count += 1
                    lookahead_seconds += scene_dur
                return result

    
    def from_recap_script(self = None, recap_script = None, scenes = None, target_duration = ('recap_script', dict, 'scenes', list[dict], 'target_duration', float, 'return', list[ClipCandidate])):
        '''
        Build clip candidates from recap_script segments.
        Preserve per-segment identity so repeated scene usage does not collapse.
        Applies action lookahead: dialogue scenes are extended with immediately following
        silent/action scenes so the video shows the action, not just the announcement.
        '''
        scene_map = (lambda .0: pass# WARNING: Decompyle incomplete
)(scenes)
        scenes_sorted = sorted(scenes, (lambda s: float(s.get('start', 0))), **('key',))
        segments = recap_script.get('segments', [])
        candidates = []
        total_duration = 0
    # WARNING: Decompyle incomplete

    
    def find_best_clips(self, timeline = None, scenes = None, target_duration = None, fallback_selector = ('timeline', list[dict], 'scenes', list[dict], 'target_duration', float, 'return', list[ClipCandidate])):
        '''
        Combine AI timeline selections and SubtitleImportanceSelector fallback/backfill.
        Resolves conflicts by updating score and prioritizing AI source.
        '''
        ai_candidates = self.from_ai_timeline(timeline, scenes)
        for ac in ai_candidates:
            for s in scenes:
                if s.get('scene_id') == ac.scene_id:
                    sub_score = fallback_selector.score_scene(s)
                    ac.score = max(ac.score, sub_score)
                
                if not ai_candidates:
                    return fallback_selector.select(scenes, target_duration)
                ai_duration = None((lambda .0: for c in .0:
c.end - c.start)(ai_candidates))
                if ai_duration >= target_duration:
                    return sorted(ai_candidates, (lambda c: c.start), **('key',))
                remaining_duration = None - ai_duration
                ai_scene_ids = (lambda .0: pass# WARNING: Decompyle incomplete
)(ai_candidates)
                remaining_scenes = (lambda .0 = None: [ s for s in .0 if s.get('scene_id') not in ai_scene_ids ])(scenes)
                sub_candidates = fallback_selector.select(remaining_scenes, remaining_duration)
                return sorted(ai_candidates + sub_candidates, (lambda c: c.start), **('key',))



# Decompilation Warnings/Errors:
# Unsupported Node type: 12
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: MAP_ADD (188)
# Warning: block stack is not empty!
# Unsupported opcode: MAP_ADD (188)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: MAP_ADD (188)
# Warning: block stack is not empty!
# Unsupported opcode: SET_ADD (187)
