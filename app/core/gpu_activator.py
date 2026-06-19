# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\core\gpu_activator.pyc (Python 3.10)

import os
import sys
import logging
import ctypes
import urllib.request as urllib
import json
import zipfile
import shutil
from pathlib import Path
from PySide6.QtCore import QThread, Signal
logger = logging.getLogger(__name__)
from app.core.config import BASE_DIR, STORAGE_DIR
CUDA_LIBS_DIR = STORAGE_DIR / 'cuda_libs'

def setup_cuda_dll_directory():
    '''Adds the custom cuda_libs folder and app root to the Python DLL search path if it exists.'''
    pass
# WARNING: Decompyle incomplete


def check_gpu_status():
    '''Checks the NVIDIA GPU driver presence and whether CUDA DLLs are active.
    
    Returns:
        dict: {
            "has_nvidia_driver": bool,
            "is_activated": bool,
            "dll_location": str (where the DLLs are/should be)
        }
    '''
    has_nvidia_driver = False
    is_activated = False
# WARNING: Decompyle incomplete


class GPUDownloadWorker(QThread):
    progress = Signal(int, str)
    finished = Signal(bool, str)
    
    def run(self):
        temp_dir = STORAGE_DIR / 'temp_gpu'
    # WARNING: Decompyle incomplete



# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
