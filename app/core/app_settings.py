# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\core\app_settings.pyc (Python 3.10)

'''
app/core/app_settings.py

Quản lý cài đặt UI-level persistent (không phải project config).
Lưu tại: storage/config/app_settings.json
'''
import json
import logging
from pathlib import Path
logger = logging.getLogger(__name__)
_SETTINGS_PATH = Path('storage') / 'config' / 'app_settings.json'
_DEFAULTS: dict = {
    'ui_mode': 'advanced' }

def _load():
    '''Đọc settings từ disk, merge với defaults để không thiếu key.'''
    pass
# WARNING: Decompyle incomplete


def _save(data = None):
    '''Ghi settings xuống disk.'''
    pass
# WARNING: Decompyle incomplete


def get(key = None):
    '''Lấy một setting value theo key.'''
    return _load().get(key, _DEFAULTS.get(key))


def set(key = None, value = None):
    '''Ghi một setting value và persist xuống disk.'''
    data = _load()
    data[key] = value
    _save(data)


def is_advanced_mode():
    '''True nếu đang ở Advanced Mode (nay là mặc định duy nhất).'''
    return True


def set_mode(mode = None):
    '''Không thực hiện gì (Basic Mode đã bị loại bỏ).'''
    pass


# Decompilation Warnings/Errors:
# Unsupported opcode: DICT_UPDATE (214)
# Warning: Stack history is empty, something wrong might have happened
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
