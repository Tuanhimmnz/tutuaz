import os
import subprocess
import logging
from pathlib import Path
from typing import List, Dict
logger = logging.getLogger('sidecar.pipelines.thumbnail_extractor')

def get_ffmpeg_bin():
    try:
        from app.core.config import FFMPEG_BIN
        return FFMPEG_BIN
    except Exception:
        return 'ffmpeg'

def extract_jpg_thumbnail(video_path = None, timestamp = None, output_path = None):
    ffmpeg_bin = get_ffmpeg_bin()
    out_p = Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg_bin,
        '-y',
        '-ss',
        f"{timestamp:.3f}",
        '-i',
        str(Path(video_path).resolve()),
        '-vf',
        'scale=384:-2',
        '-vframes',
        '1',
        '-q:v',
        '3',
        str(out_p)
    ]
    startupinfo = None
    if os.name == 'nt':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0
    try:
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, startupinfo=startupinfo, timeout=15)
        if res.returncode == 0 and out_p.exists():
            return True
        logger.error(f"FFmpeg thumbnail extraction failed: {res.stderr.decode('utf-8', errors='ignore')}")
        return False
    except Exception as e:
        logger.error(f"Error extracting thumbnail at {timestamp}s: {e}")
        return False

def extract_keyframes_for_scenes(video_path = None, scenes = None, project_id = None, frames_per_scene = 1):
    """Extracts JPEG keyframe thumbnails for all scenes.

    Saves them under storage/projects/{project_id}/thumbnails/
    and adds the list of relative keyframe paths to the scene dictionaries.
    JPEG (not WebP) so agy's vision can read the frames directly.
    """
    _ws = os.environ.get('MRT_WORKSPACE')
    workspace_dir = Path(_ws) if _ws else Path(__file__).resolve().parents[2]
    output_dir = workspace_dir / 'storage' / 'projects' / project_id / 'thumbnails'
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Extracting JPEG thumbnails for {len(scenes)} scenes under {output_dir}")
    for scene in scenes:
        scene_id = scene.get('scene_id')
        start = float(scene.get('start', 0))
        end = float(scene.get('end', 0))
        duration = end - start
        keyframes = []
        if duration > 0:
            if frames_per_scene == 3:
                fractions = [0.2, 0.5, 0.8]
            else:
                fractions = [float(i) / (frames_per_scene + 1) for i in range(1, frames_per_scene + 1)]
            for i, fraction in enumerate(fractions, 1):
                timestamp = round(start + fraction * duration, 3)
                filename = f"scene_{scene_id:03d}_{i:02d}.jpg"
                out_file_path = output_dir / filename
                success = extract_jpg_thumbnail(video_path, timestamp, str(out_file_path))
                if success:
                    rel_path = f"storage/projects/{project_id}/thumbnails/{filename}"
                    keyframes.append(rel_path)
        scene['keyframes'] = keyframes
    return scenes
