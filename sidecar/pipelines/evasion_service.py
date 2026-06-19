# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\sidecar\pipelines\evasion_service.pyc (Python 3.10)

import hashlib
import random
from dataclasses import dataclass
EvasionProfile = dataclass(<NODE:12>)

def build_profile_from_seed(seed_str = None):
    sha = hashlib.sha256(seed_str.encode()).hexdigest()
    seed = int(sha[:8], 16)
    rng = random.Random(seed)
    return EvasionProfile(seed, rng.uniform(1.01, 1.03), rng.random() < 0.5, rng.uniform(-0.03, 0.03), rng.uniform(0.97, 1.03), rng.uniform(0.96, 1.04), rng.uniform(-2.5, 2.5), rng.uniform(5, 10), rng.choice([
        0,
        2,
        4,
        6]), rng.random() < 0.7, rng.uniform(0.98, 1.02), rng.uniform(-1, 1), **('seed', 'scale_factor', 'flip_h', 'brightness', 'contrast', 'saturation', 'hue_shift', 'noise_strength', 'border_px', 'vignette', 'speed_factor', 'audio_pitch_semitones'))


def build_video_filter(p = None, w = None, h = None):
    '''Táº¡o chuá»—i filter -vf cá»§a FFmpeg.'''
    filters = []
    scaled_w = int(w * p.scale_factor / 2) * 2
    scaled_h = int(h * p.scale_factor / 2) * 2
    filters.append(f'''scale={scaled_w}:{scaled_h}''')
    filters.append(f'''crop={w}:{h}''')
    if p.flip_h:
        filters.append('hflip')
    filters.append(f'''eq=brightness={p.brightness:.4f}:contrast={p.contrast:.4f}:saturation={p.saturation:.4f}''')
    if abs(p.hue_shift) > 0.1:
        filters.append(f'''hue=h={p.hue_shift:.2f}''')
    if p.noise_strength > 0:
        filters.append(f'''noise=alls={p.noise_strength:.1f}:allf=t+u''')
    if p.border_px > 0:
        bpx = p.border_px
        filters.append(f'''pad={w + bpx * 2}:{h + bpx * 2}:{bpx}:{bpx}:color=black''')
        filters.append(f'''scale={w}:{h}''')
    if p.vignette:
        filters.append('vignette=PI/5')
    return ','.join(filters)


def build_audio_filter(p = None, speed = None):
    '''Táº¡o chuá»—i filter -af cá»§a FFmpeg cho Ă¢m thanh phim gá»‘c.'''
    filters = []
    if abs(p.audio_pitch_semitones) > 0.05:
        ratio = 2 ** (p.audio_pitch_semitones / 12)
        filters.append(f'''rubberband=pitch={ratio:.6f}:tempo={speed:.6f}''')
    elif abs(speed - 1) > 0.001:
        filters.append(f'''atempo={speed:.6f}''')
    if filters:
        return ','.join(filters)

