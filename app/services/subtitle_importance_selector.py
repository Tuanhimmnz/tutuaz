# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\subtitle_importance_selector.pyc (Python 3.10)

import math
from app.services.clip_finder import ClipCandidate

class SubtitleImportanceSelector:
    
    def score_scene(self = None, scene = None):
        '''
        Evaluate importance score for a scene based on:
        - Subtitle count (dialog density)
        - Subtitle density (lines per second)
        - Keyword hits ( Vietnamese action/emotion keywords)
        - Scene duration sanity penalties (short or extremely long scenes)
        '''
        subtitles = scene.get('subtitles', [])
        duration = float(scene.get('end', 0)) - float(scene.get('start', 0))
        if duration <= 0:
            return 0
        count = None(subtitles)
        subtitle_texts = (lambda .0: [ sub.get('text', '') for sub in .0 if isinstance(sub, dict) ])(subtitles)
        full_text = ' '.join(subtitle_texts).lower()
        count_score = 1 - math.exp(-count / 5) if count > 0 else 0
        density = count / duration
        density_score = 1 - math.exp(-density / 0.3)
        keywords = [
            'bắn',
            'chạy',
            'cứu',
            'chết',
            'nguy hiểm',
            'máu',
            'khóc',
            'yêu',
            'thù',
            'giết',
            'bí mật',
            'phát hiện',
            'cảnh sát',
            'bất ngờ',
            'sự thật',
            'tại sao',
            'không thể',
            'nhanh lên',
            'chạy mau',
            'nguy kịch',
            'cảnh cáo',
            'đặc biệt',
            'khẩn cấp']
        keyword_hits = None((lambda .0 = None: for kw in .0:
full_text.count(kw))(keywords))
        keyword_score = 1 - math.exp(-keyword_hits / 2) if keyword_hits > 0 else 0
        if duration < 2:
            duration_mult = 0.1
        elif duration <= 30:
            duration_mult = 1
        elif duration <= 60:
            duration_mult = 1 - 0.5 * ((duration - 30) / 30)
        else:
            duration_mult = 0.2
        raw_score = count_score * 0.3 + density_score * 0.3 + keyword_score * 0.4
        return float(raw_score * duration_mult)

    
    def select(self = None, scenes = None, target_duration = None):
        '''
        Select candidate scenes greedily based on subtitle importance scores
        to fill the target_duration budget.
        '''
        scored_scenes = []
        for scene in scenes:
            if 'scene_id' not in scene:
                continue
            dur = float(scene.get('end', 0)) - float(scene.get('start', 0))
            if dur <= 0:
                continue
            score = self.score_scene(scene)
            scored_scenes.append((score, scene, dur))
        scored_scenes.sort((lambda x: x[0]), True, **('key', 'reverse'))
        selected_scenes = []
        total_duration = 0
        for score, scene, dur in scored_scenes:
            if total_duration >= target_duration:
                pass
            else:
                selected_scenes.append((score, scene))
                total_duration += dur
            candidates = []
            for score, scene in selected_scenes:
                subtitles = scene.get('subtitles', [])
                duration = float(scene['end']) - float(scene['start'])
                density = len(subtitles) / duration if duration > 0 else 0
                reason = f'''Subtitle NLP: {len(subtitles)} lines, density {density:.2f} l/s.'''
                candidates.append(ClipCandidate(scene['scene_id'], float(scene['start']), float(scene['end']), reason, score, 'subtitle_nlp', **('scene_id', 'start', 'end', 'reason', 'score', 'source')))
            candidates.sort((lambda c: c.start), **('key',))
            return candidates



# Decompilation Warnings/Errors:
# Warning: block stack is not empty!
