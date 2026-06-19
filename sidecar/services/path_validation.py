# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\services\path_validation.pyc (Python 3.10)

from pathlib import Path
import re
from fastapi import HTTPException
SAFE_STORAGE_EXTENSIONS = {
    '.webp',
    '.webm',
    '.srt',
    '.json',
    '.mov',
    '.ogg',
    '.mkv',
    '.jpeg',
    '.wav',
    '.avi',
    '.mp3',
    '.mp4',
    '.png',
    '.jpg',
    '.txt'}
SAFE_VIDEO_EXTENSIONS = {
    '.webm',
    '.mov',
    '.mkv',
    '.avi',
    '.mp4'}
SENSITIVE_PATH_PATTERNS = [
    '/.ssh/',
    '\\.ssh\\',
    'windows/system32',
    'windows\\system32',
    'win.ini',
    'boot.ini',
    '/etc/passwd',
    '/etc/shadow']

def validate_project_id(project_id = None):
    if not re.match('^[a-zA-Z0-9_-]+$', project_id):
        raise HTTPException(400, 'Invalid project ID format.', **('status_code', 'detail'))


def resolve_workspace_path(workspace_dir = None, path_str = None):
    path = Path(path_str)
    if not path.is_absolute():
        return (workspace_dir / path).resolve()
    return None.resolve()


def is_inside_storage(workspace_dir = None, resolved_path = None):
    storage_root = workspace_dir / 'storage'
    for root in (storage_root / 'temp', storage_root / 'projects'):
        root_resolved = root.resolve()
        if resolved_path == root_resolved or root_resolved in resolved_path.parents:
            return True
        return False


def ensure_not_sensitive_path(resolved_path = None):
    lower_path = str(resolved_path).lower()
    for pattern in SENSITIVE_PATH_PATTERNS:
        if pattern in lower_path:
            raise HTTPException(400, 'Access denied to system/sensitive file paths.', **('status_code', 'detail'))


def validate_output_path(workspace_dir = None, path_str = None):
    resolved_path = resolve_workspace_path(workspace_dir, path_str)
    if not is_inside_storage(workspace_dir, resolved_path):
        raise HTTPException(400, 'Forbidden output path. Access is restricted to project storage.', **('status_code', 'detail'))
    if resolved_path.suffix.lower() not in SAFE_STORAGE_EXTENSIONS:
        raise HTTPException(400, 'Forbidden file extension.', **('status_code', 'detail'))
    return resolved_path


def validate_input_video_path(workspace_dir = None, path_str = None):
    resolved_path = resolve_workspace_path(workspace_dir, path_str)
    if not resolved_path.exists() or resolved_path.is_file():
        raise HTTPException(400, 'Requested video file does not exist.', **('status_code', 'detail'))
    if resolved_path.suffix.lower() not in SAFE_VIDEO_EXTENSIONS:
        raise HTTPException(400, 'Forbidden media file type.', **('status_code', 'detail'))
    ensure_not_sensitive_path(resolved_path)
    return resolved_path


def validate_input_path(workspace_dir = None, path_str = None, check_exists = None):
    resolved_path = resolve_workspace_path(workspace_dir, path_str)
    if check_exists:
        if not resolved_path.exists() or resolved_path.is_file():
            raise HTTPException(400, f'''Input file does not exist: {path_str}''', **('status_code', 'detail'))
    if is_inside_storage(workspace_dir, resolved_path):
        if resolved_path.suffix.lower() not in SAFE_STORAGE_EXTENSIONS:
            raise HTTPException(400, 'Forbidden file extension in storage.', **('status_code', 'detail'))
        return resolved_path
    if None.suffix.lower() not in SAFE_VIDEO_EXTENSIONS:
        raise HTTPException(400, 'Input file outside storage must be a valid video format.', **('status_code', 'detail'))
    ensure_not_sensitive_path(resolved_path)
    return resolved_path

