"""Books, shelves, bookmarks, highlights, preferences, sessions and notes."""

from alembic import op

revision = "0001"
down_revision = None

TABLES = """
CREATE TABLE books (
    id            uuid PRIMARY KEY,
    title         text NOT NULL,
    author        text NOT NULL DEFAULT '',
    language      text NOT NULL,
    format        text NOT NULL CHECK (format IN ('epub', 'pdf', 'txt')),
    file_name     text NOT NULL,
    file_digest   text NOT NULL UNIQUE,
    word_count    integer NOT NULL,
    block_count   integer NOT NULL,
    cover         text,
    imported_at   timestamptz NOT NULL DEFAULT now(),
    opened_at     timestamptz
);

CREATE TABLE chapters (
    book_id       uuid NOT NULL REFERENCES books ON DELETE CASCADE,
    number        integer NOT NULL,
    title         text NOT NULL,
    first_block   integer NOT NULL,
    last_block    integer NOT NULL,
    first_word    integer NOT NULL,
    word_count    integer NOT NULL,
    PRIMARY KEY (book_id, number)
);

CREATE TABLE blocks (
    book_id       uuid NOT NULL REFERENCES books ON DELETE CASCADE,
    number        integer NOT NULL,
    kind          text NOT NULL,
    text          text NOT NULL,
    marks         jsonb NOT NULL DEFAULT '[]',
    level         integer NOT NULL DEFAULT 0,
    asset         text,
    page          integer,
    first_word    integer NOT NULL,
    word_count    integer NOT NULL,
    search_config regconfig NOT NULL,
    search        tsvector GENERATED ALWAYS AS (to_tsvector(search_config, text)) STORED,
    PRIMARY KEY (book_id, number)
);
CREATE INDEX blocks_search ON blocks USING gin (search);

CREATE TABLE shelves (
    id            uuid PRIMARY KEY,
    name          text NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX shelves_name ON shelves (lower(name));

CREATE TABLE shelf_books (
    shelf_id      uuid NOT NULL REFERENCES shelves ON DELETE CASCADE,
    book_id       uuid NOT NULL REFERENCES books ON DELETE CASCADE,
    added_at      timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (shelf_id, book_id)
);

CREATE TABLE progress (
    book_id       uuid NOT NULL REFERENCES books ON DELETE CASCADE,
    kind          text NOT NULL CHECK (kind IN ('visual', 'audio')),
    block         integer NOT NULL,
    text_offset   integer NOT NULL,
    revision      integer NOT NULL,
    last_event_id uuid NOT NULL,
    updated_at    timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (book_id, kind)
);

CREATE TABLE highlights (
    id            uuid PRIMARY KEY,
    book_id       uuid NOT NULL REFERENCES books ON DELETE CASCADE,
    start_block   integer NOT NULL,
    start_offset  integer NOT NULL,
    end_block     integer NOT NULL,
    end_offset    integer NOT NULL,
    quote         text NOT NULL,
    color         text NOT NULL,
    note          text NOT NULL DEFAULT '',
    created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX highlights_book ON highlights (book_id, start_block, start_offset);

CREATE TABLE preferences (
    scope         text NOT NULL CHECK (scope IN ('everywhere', 'shelf', 'book')),
    shelf_id      uuid REFERENCES shelves ON DELETE CASCADE,
    book_id       uuid REFERENCES books ON DELETE CASCADE,
    chosen        jsonb NOT NULL,
    CHECK ((scope = 'shelf') = (shelf_id IS NOT NULL)),
    CHECK ((scope = 'book') = (book_id IS NOT NULL)),
    UNIQUE NULLS NOT DISTINCT (scope, shelf_id, book_id)
);

CREATE TABLE sessions (
    id            uuid PRIMARY KEY,
    book_id       uuid NOT NULL REFERENCES books ON DELETE CASCADE,
    number        integer NOT NULL,
    started_at    timestamptz NOT NULL DEFAULT now(),
    finished_at   timestamptz,
    UNIQUE (book_id, number)
);
CREATE UNIQUE INDEX sessions_one_open ON sessions (book_id) WHERE finished_at IS NULL;

CREATE TABLE passages_read (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id    uuid NOT NULL REFERENCES sessions ON DELETE CASCADE,
    channel       text NOT NULL CHECK (channel IN ('eyes', 'voice')),
    start_block   integer NOT NULL,
    start_offset  integer NOT NULL,
    end_block     integer NOT NULL,
    end_offset    integer NOT NULL,
    first_word    integer NOT NULL,
    last_word     integer NOT NULL,
    seconds       real NOT NULL,
    recorded_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX passages_read_session ON passages_read (session_id);

CREATE TABLE notes (
    id            uuid PRIMARY KEY,
    book_id       uuid NOT NULL REFERENCES books ON DELETE CASCADE,
    session_id    uuid NOT NULL UNIQUE REFERENCES sessions ON DELETE CASCADE,
    title         text NOT NULL,
    file_name     text NOT NULL,
    markdown      text NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);
"""


def upgrade() -> None:
    op.execute(TABLES)


def downgrade() -> None:
    op.execute(
        "DROP TABLE notes, passages_read, sessions, preferences, highlights, progress, "
        "shelf_books, shelves, blocks, chapters, books"
    )
