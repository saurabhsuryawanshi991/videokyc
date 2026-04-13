#!/usr/bin/env python
"""
Fix the incorrect foreign key constraint on session_recordings table.
The FK was incorrectly pointing to django_session instead of kyc_sessions.
"""
import os
import sys
import django
import shutil
from datetime import datetime

# Setup Django
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from django.db import connection

# Backup the database first
db_path = os.path.join(os.path.dirname(__file__), 'backend', 'db.sqlite3')
backup_path = f"{db_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
print(f"Creating backup at: {backup_path}")
shutil.copy2(db_path, backup_path)
print("Backup created successfully!")

cursor = connection.cursor()

print("\n" + "=" * 60)
print("STEP 1: Checking current state")
print("=" * 60)

# Check current FK
cursor.execute("PRAGMA foreign_key_list('session_recordings')")
fks = cursor.fetchall()
print("Current FKs on session_recordings:")
for fk in fks:
    print(f"  {fk}")

# Check if there's data
cursor.execute("SELECT COUNT(*) FROM session_recordings")
count = cursor.fetchone()[0]
print(f"\nCurrent recordings count: {count}")

print("\n" + "=" * 60)
print("STEP 2: Creating new table with correct FK")
print("=" * 60)

# Create new table with correct FK
cursor.execute("""
CREATE TABLE session_recordings_new (
    id VARCHAR(32) PRIMARY KEY,
    status VARCHAR(20),
    file_path VARCHAR(500),
    file_size BIGINT,
    file_format VARCHAR(20),
    file_hash_sha256 VARCHAR(64),
    encryption_key_id VARCHAR(100),
    is_encrypted BOOLEAN,
    duration_seconds INTEGER,
    video_width INTEGER,
    video_height INTEGER,
    video_bitrate INTEGER,
    audio_bitrate INTEGER,
    started_at DATETIME,
    ended_at DATETIME,
    total_chunks INTEGER,
    chunks_received INTEGER,
    access_count INTEGER,
    last_accessed_at DATETIME,
    is_archived BOOLEAN,
    archived_at DATETIME,
    archive_storage_path VARCHAR(500),
    retention_until DATE,
    is_immutable BOOLEAN,
    metadata TEXT,
    created_at DATETIME,
    updated_at DATETIME,
    last_accessed_by_id VARCHAR(32),
    session_id VARCHAR(32) NOT NULL,
    unique_id VARCHAR(255),
    FOREIGN KEY (session_id) REFERENCES kyc_sessions(id) ON DELETE NO ACTION,
    FOREIGN KEY (last_accessed_by_id) REFERENCES users(id) ON DELETE SET NULL
)
""")
print("Created new table with correct FK!")

print("\n" + "=" * 60)
print("STEP 3: Copying data to new table")
print("=" * 60)

# Copy data from old table to new table
cursor.execute("""
INSERT INTO session_recordings_new 
SELECT id, status, file_path, file_size, file_format, file_hash_sha256,
       encryption_key_id, is_encrypted, duration_seconds, video_width,
       video_height, video_bitrate, audio_bitrate, started_at, ended_at,
       total_chunks, chunks_received, access_count, last_accessed_at,
       is_archived, archived_at, archive_storage_path, retention_until,
       is_immutable, metadata, created_at, updated_at, last_accessed_by_id,
       session_id, unique_id
FROM session_recordings
""")
print(f"Copied {count} records!")

print("\n" + "=" * 60)
print("STEP 4: Replacing old table with new table")
print("=" * 60)

# Drop old table and rename new
cursor.execute("DROP TABLE session_recordings")
cursor.execute("ALTER TABLE session_recordings_new RENAME TO session_recordings")
print("Table replaced!")

print("\n" + "=" * 60)
print("STEP 5: Verifying the fix")
print("=" * 60)

# Verify the new FK
cursor.execute("PRAGMA foreign_key_list('session_recordings')")
fks = cursor.fetchall()
print("New FKs on session_recordings:")
for fk in fks:
    print(f"  {fk}")

# Check if kyc_sessions FK exists
fk_to_kyc = [f for f in fks if f[2] == 'kyc_sessions']
if fk_to_kyc:
    print("\n✓ SUCCESS: FK to kyc_sessions is now present!")
else:
    print("\n✗ ERROR: FK to kyc_sessions is missing!")

# Test insert
print("\n" + "=" * 60)
print("STEP 6: Testing the fix")
print("=" * 60)

try:
    import uuid
    test_id = uuid.uuid4().hex
    cursor.execute("""
        INSERT INTO session_recordings 
        (id, session_id, status, file_path, created_at, updated_at)
        VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
    """, [test_id, '4e0657b1a3e14ff48a8348d9676294c1', 'TEST', '/tmp/test'])
    print("✓ Test INSERT succeeded!")
    
    # Clean up test record
    cursor.execute("DELETE FROM session_recordings WHERE id = ?", [test_id])
    print("✓ Test record cleaned up!")
except Exception as e:
    print(f"✗ Test INSERT failed: {e}")

print("\n" + "=" * 60)
print("FIX COMPLETE!")
print("=" * 60)
