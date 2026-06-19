# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\services\prompt_manager.pyc (Python 3.10)

import json
import logging
from pathlib import Path
logger = logging.getLogger(__name__)
DEFAULTS_PATH = Path(__file__).resolve().parent.parent / 'core' / 'prompts_default.json'
CUSTOM_PATH = Path(__file__).resolve().parent.parent.parent / 'storage' / 'config' / 'prompts_custom.json'

class PromptManager:
    
    def __init__(self = None, defaults_path = None, custom_path = None):
        self.defaults_path = defaults_path
        self.custom_path = custom_path
        self._ensure_paths()

    
    def _ensure_paths(self):
        '''Creates parent directories if missing.'''
        self.custom_path.parent.mkdir(True, True, **('parents', 'exist_ok'))

    
    def _load_defaults(self = None):
        '''Loads default prompts from prompts_default.json.'''
        if not self.defaults_path.exists():
            logger.error('Default prompts file missing at: %s', self.defaults_path)
            return { }
        :
            if not self.defaults_path.exists():
                logger.error('Default prompts file missing at: %s', self.defaults_path)
                return { }
            
            return json.loads(self.defaults_path.read_text('utf-8', **('encoding',)))
        return json.loads(self.defaults_path.read_text('utf-8', **('encoding',)))
    # WARNING: Decompyle incomplete

    
    def _load_customs(self = None):
        '''Loads custom prompts from prompts_custom.json.'''
        if not self.custom_path.exists():
            return { }
        :
            if not self.custom_path.exists():
                return { }
            
            return json.loads(self.custom_path.read_text('utf-8', **('encoding',)))
        return json.loads(self.custom_path.read_text('utf-8', **('encoding',)))
    # WARNING: Decompyle incomplete

    
    def load_prompt(self = None, task_name = None, language = None):
        '''Loads a merged prompt configuration for a specific task.'''
        defaults = self._load_defaults()
        customs = self._load_customs()
        task_defaults = defaults.get(task_name, { })
        task_customs = customs.get(task_name, { })
        if not task_customs.get('task'):
            pass
        merged = {
            'title': task_defaults.get('title', task_name),
            'description': task_defaults.get('description', ''),
            'task': task_defaults.get('task', ''),
            'rules': task_customs.get('rules') if 'rules' in task_customs else task_defaults.get('rules', []) }
    # WARNING: Decompyle incomplete

    
    def save_custom_prompt(self = None, task_name = None, task = None, rules = ('task_name', str, 'task', str, 'rules', list[str], 'return', bool)):
        '''Saves a custom prompt setting override for a specific task.'''
        pass
    # WARNING: Decompyle incomplete

    
    def reset_to_default(self = None, task_name = None):
        '''Removes custom override for a task to revert to defaults.'''
        pass
    # WARNING: Decompyle incomplete

    
    def export_presets(self = None, file_path = None):
        '''Exports all active prompts (merged view) to a backup file.'''
        pass
    # WARNING: Decompyle incomplete

    
    def import_presets(self = None, file_path = None):
        '''Imports prompt settings from an exported preset file, validating its layout.'''
        pass
    # WARNING: Decompyle incomplete


prompt_manager = PromptManager()

# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# WARNING: Circular reference detected
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# WARNING: Circular reference detected
# Unsupported opcode: MAP_ADD (188)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
