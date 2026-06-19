# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\db\project_storage.pyc (Python 3.10)

import datetime
import logging
from pathlib import Path
from app.core.config import PROJECTS_DIR
from app.core.json_utils import save_json, load_json
from app.core.pipeline_state import EMPTY_STATE
from app.db.database import get_db_connection
logger = logging.getLogger(__name__)

class ProjectStorage:
    
    def create_project(self = None, config = None):
        '''
        Creates the project folder structure, metadata files,
        pipeline state, and inserts record into the SQLite database.
        '''
        project_id = config.get('id')
        if not project_id:
            raise ValueError("Configuration must contain a unique 'id' field")
        project_dir = PROJECTS_DIR / project_id
        subfolders = [
            'input',
            'proxy',
            'metadata',
            'frames',
            'analysis',
            'subtitles',
            'audio/segments',
            'render/clips']
        for folder in subfolders:
            (project_dir / folder).mkdir(True, True, **('parents', 'exist_ok'))
        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
        project_data = {
            'id': project_id,
            'name': config.get('name', 'Unnamed Project'),
            'input_path': config.get('input_path', ''),
            'content_type': config.get('content_type', 'live_action'),
            'language': config.get('language', 'vi'),
            'status': config.get('status', 'created'),
            'created_at': config.get('created_at', now_str),
            'updated_at': now_str }
        save_json(project_data, project_dir / 'metadata' / 'project.json')
    # WARNING: Decompyle incomplete

    
    def get_project_dir(self = None, project_id = None):
        '''Returns the project directory path.'''
        return PROJECTS_DIR / project_id

    
    def load_project(self = None, project_id = None):
        '''Loads project configuration from SQLite database.'''
        conn = get_db_connection()
        
        try:
            row = conn.execute('SELECT * FROM projects WHERE id = ?', (project_id,)).fetchone()
            if not row:
                raise ValueError(f'''Project with ID \'{project_id}\' not found in database''')
        finally:
            conn.close()
            return None
            conn.close()


    
    def update_status(self = None, project_id = None, status = None):
        '''Updates project status inside SQLite database and metadata file synchronously.'''
        now_str = datetime.datetime.now(datetime.timezone.utc).isoformat()
        conn = get_db_connection()
    # WARNING: Decompyle incomplete



# Decompilation Warnings/Errors:
# Unsupported opcode: DICT_UPDATE (214)
# Warning: Stack history is not empty!
# Warning: block stack is not empty!
# Warning: Stack history is empty, something wrong might have happened
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
