# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\omnivoice_manager.pyc (Python 3.10)

import ctypes
import ctypes.wintypes as ctypes
import logging
import os
import sys
import subprocess
import time
from pathlib import Path
from typing import Optional
import requests
logger = logging.getLogger(__name__)
_kernel32 = ctypes.WinDLL('kernel32', True, **('use_last_error',))
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 8192
_JOB_OBJECT_EXTENDED_LIMIT_INFO_CLASS = 9

class _BasicLimitInfo(ctypes.Structure):
    _fields_ = [
        ('PerProcessUserTimeLimit', ctypes.c_int64),
        ('PerJobUserTimeLimit', ctypes.c_int64),
        ('LimitFlags', ctypes.wintypes.DWORD),
        ('MinimumWorkingSetSize', ctypes.c_size_t),
        ('MaximumWorkingSetSize', ctypes.c_size_t),
        ('ActiveProcessLimit', ctypes.wintypes.DWORD),
        ('Affinity', ctypes.c_size_t),
        ('PriorityClass', ctypes.wintypes.DWORD),
        ('SchedulingClass', ctypes.wintypes.DWORD)]


class _IoCounters(ctypes.Structure):
    _fields_ = (lambda .0: [ (f, ctypes.c_uint64) for f in .0 ])(('ReadOperationCount', 'WriteOperationCount', 'OtherOperationCount', 'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount'))


class _ExtendedLimitInfo(ctypes.Structure):
    _fields_ = [
        ('BasicLimitInformation', _BasicLimitInfo),
        ('IoInfo', _IoCounters),
        ('ProcessMemoryLimit', ctypes.c_size_t),
        ('JobMemoryLimit', ctypes.c_size_t),
        ('PeakProcessMemoryUsed', ctypes.c_size_t),
        ('PeakJobMemoryUsed', ctypes.c_size_t)]

STATUS_STOPPED = 'STOPPED'
STATUS_STARTING = 'STARTING'
STATUS_RUNNING = 'RUNNING'
STATUS_ERROR = 'ERROR'

def get_install_dir():
    '''Returns the main installation directory of MovieRecapTool.'''
    if bool(getattr(sys, 'frozen', False)):
        return Path(sys.executable).parent
    return None(__file__).resolve().parents[2]


def _is_prod_runtime():
    '''Prod (Tauri shell) runs the sidecar under the workspace runtime python,
    marked via MRT_RELEASE/MRT_WORKSPACE. In prod, torch + omnivoice live in that
    same runtime (sys.executable), so OmniVoice reuses it instead of a dedicated venv.'''
    if not os.environ.get('MRT_RELEASE') == '1':
        pass
    return bool(os.environ.get('MRT_WORKSPACE'))


def omnivoice_python(server_dir = None):
    '''Interpreter used to launch the OmniVoice server: the shared workspace
    runtime in prod, the dedicated omnivoice-api-server/venv in dev.'''
    if _is_prod_runtime():
        return Path(sys.executable)
    return None / 'venv' / 'Scripts' / 'python.exe'


class OmnivoiceManager:
    '''
    Manages the OmniVoice API local server.
    Starts, stops and monitors the background Uvicorn server.
    Uses a Windows Job Object to guarantee process termination when parent exits.
    '''
    
    def __init__(self = None, port = None, startup_timeout = None):
        self.port = port
        self.health_url = f'''http://127.0.0.1:{port}/health'''
        self.startup_timeout = startup_timeout
        self._proc = None
        self._job_handle = None
        self._log_file_handle = None
        self._log_file_path = None
        self._status = STATUS_STOPPED

    
    def status(self = None):
        return self._status

    status = None(status)
    
    def is_server_running(self = None):
        '''Probes the health endpoint to see if the server is alive and model is loaded.'''
        pass
    # WARNING: Decompyle incomplete

    
    def _is_system_gpu_capable(self = None):
        '''Detects if the system has a CUDA-capable NVIDIA GPU.'''
        nvidia_smi_bin = 'nvidia-smi'
    # WARNING: Decompyle incomplete

    
    def check_setup_status(self = None):
        '''
        Determines the setup and running state of OmniVoice server.
        Returns:
            "RUNNING_GLOBALLY" -> Server is already running (owned by this or another process).
            "PORT_CONFLICT"    -> Port is occupied by a non-OmniVoice process.
            "STOPPED"          -> Venv is in