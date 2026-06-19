# Source Reconstructed from Bytecode Disassembly
# Target File: app/services/ai/ai_provider.py (Python 3.10)

from abc import ABC, abstractmethod

class AIProvider(ABC):
    
    @abstractmethod
    def analyze_scene(self, scene_payload: dict, use_ollama_vision: bool = False) -> dict:
        """
        Analyze an individual scene for a movie recap.
        
        Args:
            scene_payload: Dict containing scene details (e.g. scene_id, subtitles, keyframe paths).
            
        Returns:
            Dict containing scene analysis metrics (characters, location, plot/visual importance, etc.)
        """
        pass

    def analyze_scenes_batch(self, scenes: list[dict], use_ollama_vision: bool = False) -> list[dict]:
        """
        Analyze multiple scenes. Default implementation loops analyze_scene so
        every provider (incl. failover targets) keeps working unchanged.

        Providers where each call has heavy fixed cost (e.g. spawning a CLI
        agent process) should override this to analyze many scenes in a single
        call, amortizing that cost. Returns a list of analysis dicts; the list
        may be partial — the caller maps results back by scene_id and fills any
        missing scene with its own fallback. A single scene raising is skipped
        (not propagated) so it never dooms its siblings in the batch.
        """
        analyses = []
        for s in scenes:
            try:
                analyses.append(self.analyze_scene(s, use_ollama_vision))
            except Exception:
                continue
        return analyses

    @abstractmethod
    def build_timeline(self, scene_analyses: list[dict]) -> list[dict]:
        """
        Build a chronological timeline from the individual scene analyses.
        
        Args:
            scene_analyses: List of scene analysis dicts.
            
        Returns:
            List of timeline event dicts.
        """
        pass

    @abstractmethod
    def write_recap_script(self, timeline: list[dict], config: dict) -> dict:
        """
        Generate a movie recap script from the timeline.
        
        Args:
            timeline: List of timeline events.
            config: Script configuration parameters (e.g. style, language, etc.)
            
        Returns:
            Dict containing the title and script segments.
        """
        pass

    @abstractmethod
    def harmonize_recap_scripts(self, chunk_recaps: list[dict], config: dict) -> dict:
        """
        Harmonize multiple chunk-level recap scripts into a single master recap script.
        
        Args:
            chunk_recaps: List of recap script dicts from chunk-level generations.
            config: Script configuration parameters.
            
        Returns:
            Dict containing the final harmonized title and script segments.
        """
        pass

    def regenerate_segment(self, payload: dict) -> dict:
        """
        Regenerates a single script segment using the active provider's underlying JSON model.
        Falls back to gemini, openai, or CLI JSON file dispatchers automatically.
        """
        if hasattr(self, '_call_gemini'):
            return self._call_gemini(payload)
        if hasattr(self, '_call_openai'):
            return self._call_openai(payload)
        if hasattr(self, '_call_json_file'):
            return self._call_json_file(payload)
        if hasattr(self, '_call_json'):
            return self._call_json(payload)
        if payload.get('scene_candidates'):
            return {
                'narration': payload.get('current_narration', 'Tiếp theo, phân đoạn mới được tạo tự động.'),
                'scene_ids': [s['scene_id'] for s in payload.get('scene_candidates', [])[:2]]
            }
        return {
            'narration': payload.get('current_narration', 'Tiếp theo, phân đoạn mới được tạo tự động.'),
            'scene_ids': []
        }

    def diarize_dialogue(self, payload: dict) -> dict:
        """
        Generic JSON dispatch for speaker diarization prompts. Mirrors
        translate_subtitles so every provider supports it without overrides.
        """
        if hasattr(self, '_call_gemini'):
            return self._call_gemini(payload)
        if hasattr(self, '_call_openai'):
            return self._call_openai(payload)
        if hasattr(self, '_call_json_file'):
            return self._call_json_file(payload)
        if hasattr(self, '_call_json'):
            return self._call_json(payload)
        return {
            'diarized_segments': []
        }

    def translate_subtitles(self, payload: dict) -> dict:
        """
        Translates a list of subtitle narration texts using the active provider's underlying JSON model.
        """
        if hasattr(self, '_call_gemini'):
            return self._call_gemini(payload)
        if hasattr(self, '_call_openai'):
            return self._call_openai(payload)
        if hasattr(self, '_call_json_file'):
            return self._call_json_file(payload)
        if hasattr(self, '_call_json'):
            return self._call_json(payload)
        return {
            'translations': payload.get('texts', [])
        }
