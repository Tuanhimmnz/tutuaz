import os
import sys
import logging
import uuid
from pathlib import Path
from typing import Dict, Callable

def resolve_workspace_dir():
    try:
        file_path = Path(__file__).resolve()
        for parent in [file_path] + list(file_path.parents):
            if (parent / "sidecar").is_dir() and (parent / "app").is_dir():
                return parent
    except Exception:
        pass
    try:
        exe_path = Path(sys.executable).resolve()
        for parent in [exe_path] + list(exe_path.parents):
            if (parent / "sidecar").is_dir() and (parent / "app").is_dir():
                return parent
            if parent.name == "src-tauri":
                return parent.parent
            if parent.name == "binaries":
                return parent.parent.parent
    except Exception:
        pass
    return Path(__file__).resolve().parents[2]

code_root = resolve_workspace_dir()
if str(code_root) not in sys.path:
    sys.path.insert(0, str(code_root))
    
workspace_dir = Path(os.environ['MRT_WORKSPACE']) if os.environ.get('MRT_WORKSPACE') else code_root
from app.services.video_tools import VideoTools
logger = logging.getLogger('sidecar.pipelines.render_prep')

def create_silence_wav(output_path, duration, sample_rate=44100, channels=2):
    import wave
    output_path.parent.mkdir(parents=True, exist_ok=True)
    num_samples = int(sample_rate * duration)
    silence_data = b'\x00' * num_samples * channels * 2
    with wave.open(str(output_path), 'wb') as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(silence_data)

class RenderOrchestrator:
    def __init__(self):
        self.video_tools = VideoTools()

    def _execute_merge_voiceovers(self, op: dict):
        inputs = op.get('inputs', [])
        output_path_p = Path(op.get('output'))
        if not output_path_p.is_absolute():
            output_path = (workspace_dir / output_path_p).resolve()
        else:
            output_path = output_path_p.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if not inputs:
            create_silence_wav(output_path, 1)
            return
            
        sorted_inputs = sorted(inputs, key=lambda x: float(x['start']))
        audio_files = []
        last_end = 0
        sample_rate = 44100
        channels = 2
        
        first_input_path_p = Path(sorted_inputs[0]['path'])
        if not first_input_path_p.is_absolute():
            first_input_path = (workspace_dir / first_input_path_p).resolve()
        else:
            first_input_path = first_input_path_p.resolve()
            
        if first_input_path.exists():
            probe_res = self.video_tools.probe(str(first_input_path))
            if probe_res.get('success'):
                audio_stream = next((s for s in probe_res.get('streams', []) if s.get('codec_type') == 'audio'), None)
                if audio_stream:
                    sample_rate = int(audio_stream.get('sample_rate', 44100))
                    channels = int(audio_stream.get('channels', 2))
                    
        temp_dir = output_path.parent / f"temp_silence_{uuid.uuid4().hex[:6]}"
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        current_concat_duration = 0
        
        for idx, item in enumerate(sorted_inputs):
            start = float(item['start'])
            path = item['path']
            p = Path(path)
            if not p.is_absolute():
                resolved_input_path = (workspace_dir / p).resolve()
            else:
                resolved_input_path = p.resolve()
                
            if start > current_concat_duration + 0.001:
                gap_dur = start - current_concat_duration
                gap_file = temp_dir / f"silence_{idx}.wav"
                create_silence_wav(gap_file, gap_dur, sample_rate, channels)
                audio_files.append(str(gap_file))
                current_concat_duration += gap_dur
                
            audio_files.append(str(resolved_input_path))
            file_dur = self.video_tools.probe_audio_duration(str(resolved_input_path))
            current_concat_duration += file_dur
            
        total_duration = op.get('total_duration')
        if total_duration:
            if float(total_duration) > current_concat_duration + 0.05:
                gap_dur = float(total_duration) - current_concat_duration
                gap_file = temp_dir / 'silence_final.wav'
                create_silence_wav(gap_file, gap_dur, sample_rate, channels)
                audio_files.append(str(gap_file))
                current_concat_duration += gap_dur
                
        res = self.video_tools.concat_audio(audio_files, str(output_path))
        
        for f in temp_dir.glob('*.wav'):
            try:
                f.unlink()
            except Exception:
                pass
        try:
            temp_dir.rmdir()
        except Exception:
            pass
            
        if not res.get('success'):
            error_details = f"{res.get('error')}. Stderr: {res.get('stderr')}"
            logger.error(f"FFmpeg concat_audio failed: {error_details}")
            raise RuntimeError(f"Failed to compile voiceover track: {error_details}")

    def run_render_plan(self, plan: dict, on_progress = None) -> dict:
        """Executes the video compilation render plan using VideoTools."""
        logger.info("Starting execution of render plan...")
        try:
            global_srt = plan.get('srt_content')
            global_srt_path = None
            if global_srt:
                temp_dir = workspace_dir / 'storage' / 'temp'
                temp_dir.mkdir(parents=True, exist_ok=True)
                global_srt_path = temp_dir / f"subs_global_{uuid.uuid4().hex[:8]}.srt"
                global_srt_path.write_text(global_srt, encoding='utf-8')
                logger.info(f"Wrote global srt_content to temporary file: {global_srt_path}")
                
            operations = plan.get('operations', [])
            for op in operations:
                if op.get('type') == 'burn_subtitles':
                    if op.get('srt_content'):
                        temp_dir = workspace_dir / 'storage' / 'temp'
                        temp_dir.mkdir(parents=True, exist_ok=True)
                        op_srt_path = temp_dir / f"subs_op_{uuid.uuid4().hex[:8]}.srt"
                        op_srt_path.write_text(op['srt_content'], encoding='utf-8')
                        op['srt'] = str(op_srt_path)
                        logger.info(f"Wrote operation srt_content to temporary file: {op_srt_path}")
                    elif global_srt_path and not op.get('srt'):
                        op['srt'] = str(global_srt_path)
                        
            path_keys = ['input', 'video', 'audio', 'voice', 'music', 'instrumental', 'srt', 'src', 'output', 'dst']
            
            for op in operations:
                for key in path_keys:
                    val = op.get(key)
                    if val and isinstance(val, str):
                        p = Path(val)
                        if not p.is_absolute():
                            op[key] = str((workspace_dir / p).resolve())
                        else:
                            op[key] = str(p.resolve())
                            
                inputs = op.get('inputs', [])
                resolved_inputs = []
                for inp in inputs:
                    if isinstance(inp, str):
                        p = Path(inp)
                        if not p.is_absolute():
                            resolved_inputs.append(str((workspace_dir / p).resolve()))
                        else:
                            resolved_inputs.append(str(p.resolve()))
                    elif isinstance(inp, dict) and 'path' in inp:
                        p = Path(inp['path'])
                        if not p.is_absolute():
                            inp['path'] = str((workspace_dir / p).resolve())
                        else:
                            inp['path'] = str(p.resolve())
                        resolved_inputs.append(inp)
                    else:
                        resolved_inputs.append(inp)
                if inputs:
                    op['inputs'] = resolved_inputs
                    
            filtered_operations = []
            for op in operations:
                if op.get('type') == 'merge_voiceovers':
                    self._execute_merge_voiceovers(op)
                else:
                    filtered_operations.append(op)
                    
            plan['operations'] = filtered_operations
            res = self.video_tools.execute_render_plan(plan, on_progress=on_progress)
            return res
        except Exception as e:
            logger.exception('Failed to execute render plan')
            return {'success': False, 'error': str(e)}

    def generate_single_tts(self, text: str, voice_id: str, output_path: str, omnivoice_url: str, api_key: str, speed: float, language: str, instruct: str) -> Dict:
        """Queries the OmniVoice server to generate TTS audio for a single voiceover item."""
        import httpx
        logger.info(f"Generating TTS for text: '{text[:30]}...' (voice: {voice_id}, lang: {language}, speed: {speed})")
        payload = {
            'text': text,
            'voice_id': voice_id,
            'speed': speed
        }
        if language:
            payload['language'] = language
        if instruct:
            payload['instruct'] = instruct
            
        headers = {}
        if api_key:
            headers['Authorization'] = f"Bearer {api_key}"
            
        try:
            # Note: Timeout is set to 120 seconds to prevent 500 timeouts when OmniVoice loads/downloads model on first call
            resp = httpx.post(omnivoice_url, json=payload, headers=headers, timeout=120.0)
            if resp.status_code == 200:
                out_path_p = Path(output_path)
                if not out_path_p.is_absolute():
                    out_p = (workspace_dir / out_path_p).resolve()
                else:
                    out_p = out_path_p.resolve()
                out_p.parent.mkdir(parents=True, exist_ok=True)
                with open(out_p, 'wb') as f:
                    f.write(resp.content)
                try:
                    duration = self.video_tools.probe_audio_duration(str(out_p))
                except Exception:
                    duration = 0
                return {
                    'success': True,
                    'output_path': str(out_p),
                    'duration': duration
                }
            else:
                return {
                    'success': False,
                    'error': f"OmniVoice returned status {resp.status_code}: {resp.text}"
                }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }