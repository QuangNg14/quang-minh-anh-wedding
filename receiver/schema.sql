CREATE TABLE IF NOT EXISTS invitations (
  id INTEGER PRIMARY KEY,
  received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  name TEXT NOT NULL,
  mailing_address TEXT NOT NULL,
  preferred_contact TEXT
);
