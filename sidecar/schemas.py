# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\schemas.pyc (Python 3.10)

from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Optional, List, Dict, Literal
import re
SAFE_TEXT_FIELDS = ('citationId', 'siteLabel', 'title', 'snippet')

def _contains_local_path_or_secret(value = None):
    lower_value = value.lower()
    if re.search('[a-z]:\\\\', lower_value) and 'file://' in lower_value and '/home/' in lower_value and '/users/' in lower_value or '\\users\\' in lower_value:
        return True
    if None in value or 'aiza' in lower_value:
        return True
    return None(re.search('[a-fA-F0-9]{40,}', value))


class V2SourceMedia(BaseModel):
    fps: float = 'V2SourceMedia'
    resolution: Optional[Dict[(str, int)]] = None


class V2TimelineItem(BaseModel):
    durationMs: int = 'V2TimelineItem'
    sourceStartMs: Optional[int] = None
    sourceEndMs: Optional[int] = None
    text: Optional[str] = None
    volume: Optional[float] = None
    speed: Optional[float] = None
    voiceId: Optional[str] = None
    keyframes: Optional[List[str]] = None
    sceneIds: Optional[List[int]] = None
    speaker: Optional[str] = None


class V2TimelineTrack(BaseModel):
    name: str = 'V2TimelineTrack'
    locked: Optional[bool] = None
    items: List[V2TimelineItem] = None


class V2Timeline(BaseModel):
    tracks: List[V2TimelineTrack] = ConfigDict('forbid', **('extra',))


class V2MixerSettings(BaseModel):
    bgmPath: str = 'V2MixerSettings'


class V2EvidenceSource(BaseModel):
    __module__ = __name__
    title: str = 'V2EvidenceSource'
    snippet: str = Field(300, **('max_length',))
    retrievedAt: str = Field(0, 1, **('ge', 'le'))
    
    def validate_url(cls = None, v = field_validator('url')):
        if not v.startswith('https://'):
            raise ValueError('URL must start with https://')
        if _contains_local_path_or_secret(v):
            if 'sk-' in v and 'aiza' in v.lower() or re.search('[a-fA-F0-9]{40,}', v):
                raise ValueError('URL cannot contain API keys/secrets')
            raise ValueError('URL cannot contain local paths')
        return v

    validate_url = None(None(validate_url))
# WARNING: Decompyle incomplete


class V2StoryBeat(BaseModel):
    keywords: List[str] = 'V2StoryBeat'
    citation_ids: Optional[List[str]] = None


class V2StoryContextState(BaseModel):
    localOnly: bool = 'V2StoryContextState'
    wikiTitle: Optional[str] = None
    wikiLang: Optional[str] = None
    wikiUrl: Optional[str] = None
    evidenceSources: Optional[List[V2EvidenceSource]] = None
    beats: Optional[List[V2StoryBeat]] = None


class V2RecapArtifacts(BaseModel):
    storyContextMode: Literal[('A', 'B')] = 'V2RecapArtifacts'
    selectedSources: Optional[List[str]] = None
    pinnedSources: Optional[List[str]] = None
    citationIds: Optional[List[str]] = None
    mappingWarnings: List[str] = None
    durationParityWarnings: Optional[List[str]] = None


class V2DubbingArtifacts(BaseModel):
    voiceRenderSrtPath: str = 'V2DubbingArtifacts'
    originalSrtPath: Optional[str] = None
    gapAudioPaths: Optional[List[str]] = None
    voiceDubbedSyncPath: Optional[str] = None
    
    def validate_relative_artifact_path(cls = None, v = field_validator('vocalsPath', 'instrumentalPath', 'translatedSrtPath', 'voiceRenderSrtPath', 'originalSrtPath', 'voiceDubbedSyncPath')):
        if v is None:
            return v
        if None(v) and v.startswith('/') or '..' in v.replace('\\', '/').split('/'):
            raise ValueError('Artifact paths must be project-relative and cannot contain secrets')
        return v

    validate_relative_artifact_path = None(None(validate_relative_artifact_path))
    
    def validate_gap_audio_paths(cls = None, paths = field_validator('gapAudioPaths')):
        if paths is None:
            return paths
        for path in None:
            cls.validate_relative_artifact_path(path)
        return paths

    validate_gap_audio_paths = None(None(validate_gap_audio_paths))


class V2VoiceConfig(BaseModel):
    tone: str = 'V2VoiceConfig'
    gender: Optional[str] = None
    pitch: Optional[str] = None
    style: Optional[str] = None
    accent: Optional[str] = None
    instruction: Optional[str] = None


class V2ProjectState(BaseModel):
    timeline: V2Timeline = 'V2ProjectState'
    allScenes: Optional[List[V2TimelineItem]] = None
    storyContext: Optional[V2StoryContextState] = None
    mixerSettings: Optional[V2MixerSettings] = None
    voiceConfig: Optional[V2VoiceConfig] = None
    recapArtifacts: Optional[V2RecapArtifacts] = None
    dubbingArtifacts: Optional[V2DubbingArtifacts] = None


class V2RenderRequest(BaseModel):
    plan: dict = 'V2RenderRequest'
    playback_speed: Optional[float] = 1
    anti_copyright_active: Optional[bool] = False
    anti_copyright_keep: Optional[float] = 3
    anti_copyright_skip: Optional[float] = 10
    voice_config: Optional[V2VoiceConfig] = None
    
    def validate_plan(cls = None, plan = field_validator('plan')):
        operations = plan.get('operations', [])
        for op in operations:
            if not isinstance(op, dict):
                continue
            op_type = op.get('type', '')
            if op_type in ('command', 'execute', 'shell', 'run'):
                raise ValueError('Render plan contains forbidden command execution type')
            if 'cmd' in op and 'command' in op or 'shell' in op:
                raise ValueError('Render plan contains forbidden command fields')
            for value in op.values():
                if isinstance(value, str):
                    value_text = value.lower()
                    if 'subprocess' in value_text or 'os.system' in value_text:
                        raise ValueError('Render plan cannot contain direct FFmpeg commands or executable code')
            commandish_values = (lambda .0: [ value for key, value in .0 if key in frozenset({'subprocess', 'script', 'os_system', 'command_line'}) ])(op.items())
            for value in commandish_values:
                value_text = str(value).lower()
                if 'ffmpeg' in value_text and 'subprocess' in value_text or 'os.system' in value_text:
                    raise ValueError('Render plan cannot contain direct FFmpeg commands or executable code')
        return plan

    validate_plan = None(None(validate_plan))

