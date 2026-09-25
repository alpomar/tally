-- .claude/jobs/schema.sql
-- Tally: schema for capturing Claude Code sessions and their derived metrics.

CREATE TABLE session (
    id             NVARCHAR(100) PRIMARY KEY,
    timestamp      NVARCHAR(50)  NOT NULL,
    username       NVARCHAR(255) NOT NULL,
    code_assistant NVARCHAR(100) NOT NULL,
    raw_content    NVARCHAR(MAX) NOT NULL
);

CREATE TABLE session_insight (
    session_id            NVARCHAR(100) PRIMARY KEY REFERENCES session(id),
    username              NVARCHAR(255) NOT NULL,
    code_assistant        NVARCHAR(100) NOT NULL,
    model                 NVARCHAR(100),
    session_duration_mins INTEGER,
    feature_ids           NVARCHAR(1000),  -- comma-separated, e.g. PROJ-123,PROJ-456
    input_tokens          INTEGER,
    output_tokens         INTEGER,
    cache_read_tokens     INTEGER,
    cache_write_tokens    INTEGER,
    token_consumption     INTEGER,         -- input + output + cache_write
    estimated_cost        DECIMAL(18,6)    -- $, weighted estimate: see README for the formula and how to tune it
);