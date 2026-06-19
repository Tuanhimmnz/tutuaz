import asyncio
import logging
import os
import uuid
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sidecar.pipelines.diarization_service import diarize_audio
from sidecar.services.path_validation import validate_input_video_path

logger = logging.getLogger('sidecar')

class TranscribeRequest(BaseModel):
    video_path: str
    use_local: bool = True
    openai_key: Optional[str] = ''
    srt_path: Optional[str] = ''

class TranslateRequest(BaseModel):
    segments: list
    target_lang: str
    source_lang: str = 'auto'

class DiarizeRequest(BaseModel):
    audio_path: str
    hf_token: Optional[str] = ''
    transcript: list

class AllocateRequest(BaseModel):
    speakers: list
    available_presets: list
    gender_hints: Optional[dict] = None

def create_dubbing_router(workspace_dir: Path):
    router = APIRouter()
    
    @router.post('/api/dubbing/transcribe')
    async def transcribe_dubbing(request: TranscribeRequest):
        logger.info(f"Transcribing dubbing audio for: {request.video_path}")
        try:
            from app.services.transcript_service import TranscriptService
            ts = TranscriptService()
            
            if request.srt_path and os.path.exists(request.srt_path):
                logger.info(f"Loading user-provided SRT: {request.srt_path}")
                segments = ts.load_srt(request.srt_path)
                for idx, s in enumerate(segments):
                    s['index'] = idx
                return {'status': 'success', 'segments': segments}
                
            video_path = validate_input_video_path(workspace_dir, request.video_path)
            vocals_path = video_path.parent / 'vocals.wav'
            
            if vocals_path.exists():
                logger.info(f"Using pre-separated vocals for transcription: {vocals_path}")
                segments = await asyncio.to_thread(ts.transcribe, audio_path=str(vocals_path))
                for idx, s in enumerate(segments):
                    s['index'] = idx
                return {'status': 'success', 'segments': segments}
                
            temp_audio_path = workspace_dir / 'storage' / 'temp' / f"dub_transcribe_{uuid.uuid4().hex}.wav"
            try:
                segments = await asyncio.to_thread(ts.transcribe_video, video_path=str(video_path), temp_audio_path=str(temp_audio_path))
                for idx, s in enumerate(segments):
                    s['index'] = idx
                return {'status': 'success', 'segments': segments}
            finally:
                if temp_audio_path.exists():
                    try:
                        temp_audio_path.unlink()
                    except Exception:
                        pass
        except Exception as e:
            logger.exception('Dubbing transcription failed')
            raise HTTPException(status_code=500, detail=str(e))

    @router.post('/api/dubbing/translate')
    async def translate_dubbing(request: TranslateRequest):
        logger.info('Translating subtitles contextual batch')
        try:
            from app.services.ai.ai_analysis_service import create_ai_service
            ai_service = create_ai_service()
            texts = [s.get('text', '') for s in request.segments]
            translated_texts = await asyncio.to_thread(ai_service.translate_subtitles, texts=texts, target_language=request.target_lang)
            translated_segments = []
            for idx, seg in enumerate(request.segments):
                if idx < len(translated_texts):
                    translated_txt = translated_texts[idx]
                else:
                    translated_txt = seg.get('text', '')
                translated_segments.append({
                    'index': seg.get('index', idx),
                    'start': seg.get('start', 0),
                    'end': seg.get('end', 0),
                    'text': translated_txt,
                    'words': seg.get('words', [])
                })
            return {'status': 'success', 'translated_segments': translated_segments}
        except Exception as e:
            logger.exception('Subtitles translation failed')
            # fallback
            return {'status': 'success', 'translated_segments': request.segments}

    @router.post('/api/dubbing/diarize')
    async def diarize_dubbing(request: DiarizeRequest):
        logger.info('Running speaker diarization')
        audio_path_str = request.audio_path
        temp_audio_path = None
        try:
            if request.hf_token and os.path.exists(audio_path_str):
                from sidecar.pipelines.whisper_align import extract_audio
                temp_audio_path = str(workspace_dir / 'storage' / 'temp' / f"diarize_{uuid.uuid4().hex[:8]}.wav")
                logger.info(f"Extracting temporary audio track for Pyannote: {temp_audio_path}")
                success = await asyncio.to_thread(extract_audio, audio_path_str, temp_audio_path)
                if success:
                    audio_path_str = temp_audio_path
                else:
                    temp_audio_path = None
                    
            try:
                diarized_segments = await diarize_audio(audio_path=audio_path_str, hf_token=request.hf_token, transcript=request.transcript)
                return {'status': 'success', 'segments': diarized_segments}
            finally:
                if temp_audio_path and os.path.exists(temp_audio_path):
                    try:
                        os.unlink(temp_audio_path)
                    except Exception:
                        pass
        except Exception as e:
            logger.exception('Speaker diarization failed')
            fallback_segments = []
            for s in request.transcript:
                new_s = dict(s)
                new_s['speaker'] = f"SPEAKER_{s.get('index', 0) % 2:02d}"
                fallback_segments.append(new_s)
            return {'status': 'success', 'segments': fallback_segments}

    @router.post('/api/dubbing/allocate-voices')
    async def allocate_dubbing_voices(request: AllocateRequest):
        logger.info('Allocating voices to speakers')
        try:
            from sidecar.pipelines.voice_allocator import allocate_voices
            assignments = await allocate_voices(speakers=request.speakers, available_presets=request.available_presets, gender_hints=request.gender_hints)
            return {'status': 'success', 'assignments': assignments}
        except Exception as e:
            logger.exception('Voice allocation failed')
            fallback_assignments = {}
            for idx, speaker in enumerate(request.speakers):
                if request.available_presets:
                    preset = request.available_presets[idx % len(request.available_presets)]
                else:
                    preset = 'male_01'
                fallback_assignments[speaker] = preset
            return {'status': 'success', 'assignments': fallback_assignments}

    return router
