BEGIN;

CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY,
    mode TEXT NOT NULL CHECK (mode IN ('traceback', 'incident')),
    fingerprint TEXT NOT NULL,
    fingerprint_version INTEGER NOT NULL DEFAULT 1,
    title TEXT NOT NULL,
    first_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (mode, fingerprint_version, fingerprint)
);

CREATE TABLE IF NOT EXISTS occurrences (
    id INTEGER PRIMARY KEY,
    issue_id INTEGER NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
    masked_input TEXT NOT NULL,
    error_type TEXT,
    message TEXT,
    filename TEXT,
    function_name TEXT,
    line_number INTEGER CHECK (line_number > 0),
    component TEXT,
    failure_category TEXT,
    likely_cause TEXT,
    confidence TEXT CHECK (confidence IN ('high', 'medium', 'low', 'unknown')),
    analysis_json TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (issue_id, id)
);

CREATE TABLE IF NOT EXISTS incident_events (
    id INTEGER PRIMARY KEY,
    occurrence_id INTEGER NOT NULL REFERENCES occurrences(id) ON DELETE CASCADE,
    line_start INTEGER NOT NULL CHECK (line_start > 0),
    line_end INTEGER NOT NULL CHECK (line_end >= line_start),
    timestamp TEXT,
    level TEXT,
    component TEXT,
    request_id TEXT,
    masked_message TEXT NOT NULL,
    group_key TEXT,
    classification TEXT CHECK (classification IN ('candidate', 'symptom', 'context'))
);

-- Composite keys keep feedback attached to the same issue as its occurrence.
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY,
    issue_id INTEGER NOT NULL,
    occurrence_id INTEGER NOT NULL,
    description TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('worked', 'failed')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (issue_id, occurrence_id) REFERENCES occurrences(issue_id, id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS resolutions (
    id INTEGER PRIMARY KEY,
    issue_id INTEGER NOT NULL,
    occurrence_id INTEGER NOT NULL,
    confirmed_cause TEXT NOT NULL,
    confirmed_fix TEXT NOT NULL,
    confirmed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (issue_id, occurrence_id) REFERENCES occurrences(issue_id, id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS issues_recent ON issues(last_seen);
CREATE INDEX IF NOT EXISTS occurrences_history ON occurrences(issue_id, created_at);
CREATE INDEX IF NOT EXISTS events_order ON incident_events(occurrence_id, line_start);
CREATE INDEX IF NOT EXISTS attempts_history ON attempts(issue_id, occurrence_id);
CREATE INDEX IF NOT EXISTS resolutions_history ON resolutions(issue_id, occurrence_id);

COMMIT;
