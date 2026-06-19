import os
import sys
import shutil
import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler
from dotenv import load_dotenv
load_dotenv()

def resolve_base_dir():
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parents[2]

BASE_DIR = resolve_base_dir()
_WORKSPACE = os.environ.get('MRT_WORKSPACE')
STORAGE_DIR = Path(_WORKSPACE) / 'storage' if _WORKSPACE else BASE_DIR / 'storage'
PROJECTS_DIR = STORAGE_DIR / 'projects'
TEMP_DIR = STORAGE_DIR / 'temp'
VOICE_CACHE_DIR = STORAGE_DIR / 'voice_cache'
RESOURCES_DIR = BASE_DIR / 'resources'
SETTINGS_PATH = STORAGE_DIR / 'app_settings.json'

# --- Ensure Directories ---
def ensure_dirs():
    '''Ensures all standard storage directories exist.'''
    for directory in [STORAGE_DIR, PROJECTS_DIR, TEMP_DIR, VOICE_CACHE_DIR, RESOURCES_DIR, STORAGE_DIR / 'logs']:
        directory.mkdir(parents=True, exist_ok=True)

# --- Logging ---
LOGS_DIR = STORAGE_DIR / 'logs'
LOG_FILE = LOGS_DIR / 'app.log'

def setup_logging(attach_qt_bridge=False):
    '''Configures root logging.'''
    log_format = '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    formatter = logging.Formatter(log_format, date_format)
    
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.handlers.clear()
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # Ensure logs folder exists before creating handler
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(LOG_FILE, maxBytes=10485760, backupCount=5, encoding='utf-8')
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    for noisy in ['urllib3', 'requests', 'faster_whisper', 'scenedetect', 'PIL', 'matplotlib', 'asyncio', 'httpx', 'httpcore', 'numba', 'filelock', 'huggingface_hub']:
        logging.getLogger(noisy).setLevel(logging.WARNING)
        
    qt_handler = None
    if attach_qt_bridge:
        try:
            from app.gui.logging.qt_log_bridge import QtLogHandler
            qt_handler = QtLogHandler()
            qt_handler.setFormatter(formatter)
            qt_handler.setLevel(logging.DEBUG)
            root_logger.addHandler(qt_handler)
        except ImportError:
            pass
    return qt_handler

# --- Resolve FFmpeg / FFprobe ---
def _resolve_ff_binary(env_name: str, exe: str, fallback: str) -> str:
    env_val = os.environ.get(env_name)
    if env_val:
        p = Path(env_val)
        if p.is_dir() and (p / exe).exists():
            return str(p / exe)
        if p.is_file():
            return str(p)
            
    bundled = RESOURCES_DIR / exe
    if bundled.exists():
        return str(bundled)
    return fallback

FFMPEG_BIN = _resolve_ff_binary('FFMPEG_BIN', 'ffmpeg.exe', 'ffmpeg')
FFPROBE_BIN = _resolve_ff_binary('FFPROBE_BIN', 'ffprobe.exe', 'ffprobe')

def check_ffmpeg() -> bool:
    ffmpeg_ok = shutil.which(FFMPEG_BIN) is not None or Path(FFMPEG_BIN).exists()
    ffprobe_ok = shutil.which(FFPROBE_BIN) is not None or Path(FFPROBE_BIN).exists()
    
    if not ffmpeg_ok:
        logger = logging.getLogger(__name__)
        logger.error(f"FFmpeg not found: '{FFMPEG_BIN}' is not executable and not in system PATH.")
    else:
        logger = logging.getLogger(__name__)
        logger.info(f"FFmpeg location: {shutil.which(FFMPEG_BIN) or FFMPEG_BIN}")
        
    if not ffprobe_ok:
        logger = logging.getLogger(__name__)
        logger.error(f"FFprobe not found: '{FFPROBE_BIN}' is not executable and not in system PATH.")
    else:
        logger = logging.getLogger(__name__)
        logger.info(f"FFprobe location: {shutil.which(FFPROBE_BIN) or FFPROBE_BIN}")
        
    return ffmpeg_ok and ffprobe_ok

# --- App Settings ---
PROXY_HEIGHT = 480
MIN_SCENE_DURATION = 2.0

# --- AI Configuration ---
AI_PARALLEL_WORKERS = int(os.getenv('AI_PARALLEL_WORKERS', '6'))
AI_SCENE_BATCH_SIZE = int(os.getenv('AI_SCENE_BATCH_SIZE', '10'))
SCENE_MERGE_MAX_SEC = float(os.getenv('SCENE_MERGE_MAX_SEC', '20'))
TIMELINE_CHUNK_SIZE = 35
WHISPER_MODEL_SIZE = 'medium'

AI_PROVIDER = os.getenv('AI_PROVIDER', 'antigravity_cli')
CODEX_CLI_BIN = os.getenv('CODEX_CLI_BIN', 'codex')
ANTIGRAVITY_CLI_BIN = os.getenv('ANTIGRAVITY_CLI_BIN', 'antigravity')
ANTIGRAVITY_MAX_CONCURRENCY = int(os.getenv('ANTIGRAVITY_MAX_CONCURRENCY', '1'))
AI_MODEL = os.getenv('AI_MODEL', '')

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
OMNIVOICE_API_KEY = os.getenv('OMNIVOICE_API_KEY', '')
OMNIVOICE_URL = os.getenv('OMNIVOICE_URL', 'http://127.0.0.1:8088/v1/tts')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'gemma4')

def _normalize_ollama_host(raw: str) -> str:
    if not raw:
        return ''
    raw = raw.strip().rstrip('/')
    raw = raw.replace('://', 'http://')
    if '0.0.0.0' in raw:
        raw = raw.replace('0.0.0.0', '127.0.0.1')
    if not raw.startswith('http://') and not raw.startswith('https://'):
        raw = 'http://' + raw
    return raw

OLLAMA_HOST = _normalize_ollama_host(os.getenv('OLLAMA_HOST', 'http://127.0.0.1:11434'))

def get_ollama_model() -> str:
    return OLLAMA_MODEL

def get_ollama_host() -> str:
    return OLLAMA_HOST

APP_VERSION = 'v2.0.1'
GITHUB_RELEASE_URL = 'https://api.github.com/repos/kentjuno/MovieRecapTool-Landing/releases/latest'
FEEDBACK_SUBMIT_URL = os.environ.get('N8N_FEEDBACK_URL', 'https://n8n.kentjuno.com/webhook/feedback')
