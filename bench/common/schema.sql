-- E2EE files table
CREATE TABLE IF NOT EXISTS files (
  id TEXT PRIMARY KEY, -- UUID
  name TEXT NOT NULL, -- varchar(255)
  dec_key BLOB NOT NULL, -- 32 bytes random
  belong_to TEXT NOT NULL, -- UUID (owner)
  belong_to_idx BLOB -- optional indexable selector (e.g., HMAC or deterministic enc)
);

-- indexes for lookups
CREATE INDEX IF NOT EXISTS idx_files_belong_to ON files(belong_to);
CREATE INDEX IF NOT EXISTS idx_files_belong_to_idx ON files(belong_to_idx);
CREATE INDEX IF NOT EXISTS idx_files_name ON files(name);

