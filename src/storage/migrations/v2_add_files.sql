-- Add file tracking and state snapshots (Version 2)

-- Files edited table
CREATE TABLE IF NOT EXISTS files_edited (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT,
    file_path TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    action TEXT NOT NULL,
    diff TEXT,
    agent TEXT,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_files_conversation ON files_edited(conversation_id);
CREATE INDEX IF NOT EXISTS idx_files_path ON files_edited(file_path);
CREATE INDEX IF NOT EXISTS idx_files_timestamp ON files_edited(timestamp);
CREATE INDEX IF NOT EXISTS idx_files_agent ON files_edited(agent);

-- State snapshots table
CREATE TABLE IF NOT EXISTS state_snapshots (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    snapshot_type TEXT NOT NULL,
    agent_name TEXT,
    state_data TEXT NOT NULL,
    description TEXT
);

CREATE INDEX IF NOT EXISTS idx_snapshots_created ON state_snapshots(created_at);
CREATE INDEX IF NOT EXISTS idx_snapshots_type ON state_snapshots(snapshot_type);
