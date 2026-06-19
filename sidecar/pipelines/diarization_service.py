import logging
import asyncio
from typing import List, Dict, Optional
from app.services.ai.ai_analysis_service import create_ai_service

logger = logging.getLogger('sidecar.pipelines.diarization_service')

async def run_llm_diarization(transcript = None):
    """Uses LLM to diarize subtitle dialogue lines based on turn-taking and context."""
    if not transcript:
        return []
    dialogue_data = []
    for s in transcript:
        dialogue_data.append({
            'index': s.get('index', 0),
            'text': s.get('text', '')
        })
    prompt = {
        'task': 'diarize_dialogue',
        'instructions': [
            'Analyze the conversation context, turn-taking, and semantic flow of the dialogue lines.',
            'Assign consistent speaker labels (SPEAKER_00, SPEAKER_01, SPEAKER_02, etc.) to each dialogue line.',
            "Return a JSON object with a 'diarized_segments' key containing a list of objects.",
            "Each object in 'diarized_segments' must have 'index' and the assigned 'speaker' label.",
            'Make sure the speaker labels match the characters speaking. Maintain consistency across the script.',
            'Do not include markdown code block formatting (like ```json).'
        ],
        'dialogue': dialogue_data,
        'output_schema': {
            'diarized_segments': [
                {
                    'index': 0,
                    'speaker': 'SPEAKER_00'
                }
            ]
        }
    }
    
    try:
        ai_service = create_ai_service()
        result = await asyncio.to_thread(ai_service._execute_with_failover, 'diarize_dialogue', prompt)
        diarized_list = None
        if isinstance(result, dict):
            if 'diarized_segments' in result:
                diarized_list = result['diarized_segments']
            elif 'translations' in result:
                diarized_list = result['translations']
        elif isinstance(result, list):
            diarized_list = result
            
        if diarized_list:
            speaker_map = {}
            for item in diarized_list:
                if isinstance(item, dict) and 'index' in item and 'speaker' in item:
                    speaker_map[int(item['index'])] = str(item['speaker'])
            output_segments = []
            for s in transcript:
                idx = s.get('index', 0)
                speaker = speaker_map.get(idx)
                if not speaker:
                    speaker = f"SPEAKER_{idx % 2:02d}"
                new_seg = dict(s)
                new_seg['speaker'] = speaker
                output_segments.append(new_seg)
            return output_segments
    except Exception as e:
        logger.error(f"LLM diarization failed: {e}")
        
    logger.info('Applying default alternating speaker tags fallback')
    output_segments = []
    for s in transcript:
        new_seg = dict(s)
        new_seg['speaker'] = f"SPEAKER_{s.get('index', 0) % 2:02d}"
        output_segments.append(new_seg)
    return output_segments

async def diarize_audio(audio_path = None, hf_token = None, transcript = None):
    """Runs speaker diarization on audio, falling back to LLM script diarization if pyannote is unavailable."""
    if not transcript:
        return []
    if hf_token:
        try:
            logger.info('Attempting Pyannote audio-based diarization...')
            from pyannote.audio import Pipeline
            import torch
            device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            pipeline = Pipeline.from_pretrained('pyannote/speaker-diarization-3.1', use_auth_token=hf_token)
            pipeline.to(device)
            diarization = await asyncio.to_thread(pipeline, audio_path)
            diarized_segments = []
            for s in transcript:
                start = s.get('start', 0)
                end = s.get('end', 0)
                midpoint = (start + end) / 2
                assigned_speaker = None
                best_overlap = 0
                for turn, _, speaker in diarization.itertracks(yield_label=True):
                    overlap_start = max(start, turn.start)
                    overlap_end = min(end, turn.end)
                    overlap_dur = max(0, overlap_end - overlap_start)
                    if overlap_dur > best_overlap:
                        best_overlap = overlap_dur
                        assigned_speaker = speaker
                if not assigned_speaker:
                    min_dist = float('inf')
                    for turn, _, speaker in diarization.itertracks(yield_label=True):
                        dist = min(abs(midpoint - turn.start), abs(midpoint - turn.end))
                        if dist < min_dist:
                            min_dist = dist
                            assigned_speaker = speaker
                new_seg = dict(s)
                new_seg['speaker'] = assigned_speaker if assigned_speaker else 'SPEAKER_00'
                diarized_segments.append(new_seg)
            logger.info('Successfully completed Pyannote speaker diarization.')
            return diarized_segments
        except Exception as e:
            logger.warning(f"Audio-based diarization failed: {e}. Falling back to LLM-based transcript diarization.")
            
    return await run_llm_diarization(transcript)
