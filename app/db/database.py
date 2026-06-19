# Source Generated with Decompyle++
# File: C:\Users\linzi\Downloads\MovieRecapTool_2.0.1_x64-setup\extracted\resources\app\db\database.pyc (Python 3.10)

import sqlite3
import logging
from pathlib import Path
from app.core.config import STORAGE_DIR, ensure_dirs
logger = logging.getLogger(__name__)
ensure_dirs()
DB_PATH = STORAGE_DIR / 'app.db'

def get_db_connection():
    '''Returns a new SQLite connection with dict-like row parsing and foreign key constraints enabled.'''
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn


def init_db():
    '''Initializes the SQLite database tables idempotently.'''
    logger.info(f'''Initializing database at: {DB_PATH}''')
    conn = get_db_connection()
# WARNING: Decompyle incomplete

init_db()

# Decompilation Warnings/Errors:
# Warning: Stack history is empty, something wrong might have happened
# Unsupported opcode: JUMP_IF_NOT_EXC_MATCH (210)
