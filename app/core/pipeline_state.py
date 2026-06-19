# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\core\pipeline_state.pyc (Python 3.10)

import json
import logging
from pathlib import Path
logger = logging.getLogger(__name__)
EMPTY_STATE = {
    'completed_steps': [],
    'current_step': None,
    'failed_step': None,
    'step_outputs': { } }

def load_state(project_dir = None):
    '''Loads the current pipeline state for the specified project directory.'''
    path = project_dir / 'analysis' / 'pipeline_state.json'
# WARNING: Decompyle incomplete


def save_step_done(project_dir = None, step = None, outputs = None):
    '''Marks a pipeline step as successfully completed and saves its outputs.'''
    state = load_state(project_dir)
    if step not in state['completed_steps']:
        state['completed_steps'].append(step)
    state['current_step'] = None
    state['failed_step'] = None
    state['step_outputs'][step] = outputs
    _write(project_dir, state)


def save_step_failed(project_dir = None, step = None, error = None):
    '''Marks a pipeline step as failed and logs the error in the state.'''
    state = load_state(project_dir)
    state['current_step'] = None
    state['failed_step'] = step
    state['step_outputs'][step] = {
        'error': error }
    _write(project_dir, state)


def is_step_done(project_dir = None, step = None):
    '''Checks if a specific pipeline step has been marked as completed.'''
    return step in load_state(project_dir).get('completed_steps', [])


def _write(project_dir = None, state = None):
    '''Helper function to write pipeline state to pipeline_state.json.'''
    path = project_dir / 'analysis' / 'pipeline_state.json'
    path.parent.mkdir(True, True, **('parents', 'exist_ok'))
    path.write_text(json.dumps(state, False, 2, **('ensure_ascii', 'indent')), 'utf-8', **('encoding',))


# Decompilation Warnings/Errors:
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
