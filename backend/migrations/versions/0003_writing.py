"""Who writes summaries and translations, what was asked of them, and what they wrote."""

from alembic import op

revision = "0003"
down_revision = "0002"

TABLES = """
CREATE TABLE options (
    only_row        boolean PRIMARY KEY DEFAULT true CHECK (only_row),
    translate_with  text NOT NULL DEFAULT 'local',
    summarize_with  text NOT NULL DEFAULT 'local'
);
INSERT INTO options DEFAULT VALUES;

-- The note made by rules stays in `markdown`. The written one never replaces it.
ALTER TABLE notes
    ADD COLUMN written_markdown text,
    ADD COLUMN summary          jsonb,
    ADD COLUMN written_by       text;

ALTER TABLE translations ADD COLUMN made_by text NOT NULL DEFAULT 'local';

CREATE TABLE requests (
    id          uuid PRIMARY KEY,
    book_id     uuid NOT NULL REFERENCES books ON DELETE CASCADE,
    note_id     uuid REFERENCES notes ON DELETE CASCADE,
    chapter     int,
    target      text,
    sentences   jsonb,
    writer      text NOT NULL,
    state       text NOT NULL DEFAULT 'waiting'
                CHECK (state IN ('waiting', 'working', 'done', 'failed')),
    problem     text,
    cost        double precision,
    created_at  timestamptz NOT NULL DEFAULT now(),
    changed_at  timestamptz NOT NULL DEFAULT now(),
    CHECK ((note_id IS NULL) <> (sentences IS NULL))
);
-- Asking twice for the same thing would pay for it twice.
CREATE UNIQUE INDEX one_summary_at_a_time ON requests (note_id)
    WHERE state IN ('waiting', 'working');
CREATE UNIQUE INDEX one_translation_at_a_time ON requests (book_id, chapter, target)
    WHERE state IN ('waiting', 'working') AND note_id IS NULL;
"""


def upgrade() -> None:
    op.execute(TABLES)


def downgrade() -> None:
    op.execute(
        """DROP TABLE requests, options;
           ALTER TABLE translations DROP COLUMN made_by;
           ALTER TABLE notes DROP COLUMN written_markdown, DROP COLUMN summary,
               DROP COLUMN written_by"""
    )
