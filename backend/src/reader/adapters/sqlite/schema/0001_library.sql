-- Identifiers and moments are text, JSON is text. `rows.py` turns them back into Python values.

CREATE TABLE books (
    id            TEXT PRIMARY KEY NOT NULL,
    title         TEXT NOT NULL,
    author        TEXT NOT NULL DEFAULT '',
    language      TEXT NOT NULL,
    format        TEXT NOT NULL CHECK (format IN ('epub', 'pdf', 'txt', 'md', 'html', 'docx')),
    space         TEXT NOT NULL DEFAULT 'books' CHECK (space IN ('books', 'documents')),
    file_name     TEXT NOT NULL,
    file_digest   TEXT NOT NULL UNIQUE,
    word_count    INTEGER NOT NULL,
    block_count   INTEGER NOT NULL,
    cover         TEXT,
    imported_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    opened_at     TEXT
) STRICT;

CREATE TABLE chapters (
    book_id       TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    number        INTEGER NOT NULL,
    title         TEXT NOT NULL,
    first_block   INTEGER NOT NULL,
    last_block    INTEGER NOT NULL,
    first_word    INTEGER NOT NULL,
    word_count    INTEGER NOT NULL,
    PRIMARY KEY (book_id, number)
) STRICT;

CREATE TABLE blocks (
    id            INTEGER PRIMARY KEY,
    book_id       TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    number        INTEGER NOT NULL,
    kind          TEXT NOT NULL,
    text          TEXT NOT NULL,
    marks         TEXT NOT NULL DEFAULT '[]',
    level         INTEGER NOT NULL DEFAULT 0,
    asset         TEXT,
    page          INTEGER,
    first_word    INTEGER NOT NULL,
    word_count    INTEGER NOT NULL,
    UNIQUE (book_id, number)
) STRICT;

-- The search index holds the root of each word, never the text itself. `word_roots` is a
-- function of the application, so every block is indexed however it arrives.
CREATE VIRTUAL TABLE block_search USING fts5 (
    roots, content='', contentless_delete=1, tokenize="unicode61 remove_diacritics 0"
);
CREATE TRIGGER block_added AFTER INSERT ON blocks BEGIN
    INSERT INTO block_search (rowid, roots)
    VALUES (new.id, word_roots(new.text, (SELECT language FROM books WHERE id = new.book_id)));
END;
CREATE TRIGGER block_removed AFTER DELETE ON blocks BEGIN
    DELETE FROM block_search WHERE rowid = old.id;
END;

CREATE TABLE shelves (
    id            TEXT PRIMARY KEY NOT NULL,
    name          TEXT NOT NULL,
    space         TEXT NOT NULL DEFAULT 'books' CHECK (space IN ('books', 'documents')),
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'))
) STRICT;
CREATE UNIQUE INDEX shelves_name ON shelves (space, lower(name));

CREATE TABLE shelf_books (
    shelf_id      TEXT NOT NULL REFERENCES shelves ON DELETE CASCADE,
    book_id       TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    added_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    PRIMARY KEY (shelf_id, book_id)
) STRICT;
CREATE INDEX shelf_books_book ON shelf_books (book_id);

CREATE TABLE progress (
    book_id       TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    kind          TEXT NOT NULL CHECK (kind IN ('visual', 'audio')),
    block         INTEGER NOT NULL,
    text_offset   INTEGER NOT NULL,
    revision      INTEGER NOT NULL,
    last_event_id TEXT NOT NULL,
    updated_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    PRIMARY KEY (book_id, kind)
) STRICT;

CREATE TABLE highlights (
    id            TEXT PRIMARY KEY NOT NULL,
    book_id       TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    start_block   INTEGER NOT NULL,
    start_offset  INTEGER NOT NULL,
    end_block     INTEGER NOT NULL,
    end_offset    INTEGER NOT NULL,
    quote         TEXT NOT NULL,
    color         TEXT NOT NULL,
    note          TEXT NOT NULL DEFAULT '',
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'))
) STRICT;
CREATE INDEX highlights_book ON highlights (book_id, start_block, start_offset);

CREATE TABLE preferences (
    scope         TEXT NOT NULL CHECK (scope IN ('everywhere', 'shelf', 'book')),
    shelf_id      TEXT REFERENCES shelves ON DELETE CASCADE,
    book_id       TEXT REFERENCES books ON DELETE CASCADE,
    chosen        TEXT NOT NULL,
    CHECK ((scope = 'shelf') = (shelf_id IS NOT NULL)),
    CHECK ((scope = 'book') = (book_id IS NOT NULL))
) STRICT;
CREATE UNIQUE INDEX preferences_scope
    ON preferences (scope, coalesce(shelf_id, ''), coalesce(book_id, ''));

CREATE TABLE sessions (
    id            TEXT PRIMARY KEY NOT NULL,
    book_id       TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    number        INTEGER NOT NULL,
    started_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    finished_at   TEXT,
    UNIQUE (book_id, number)
) STRICT;
CREATE UNIQUE INDEX sessions_one_open ON sessions (book_id) WHERE finished_at IS NULL;

CREATE TABLE passages_read (
    id            INTEGER PRIMARY KEY,
    session_id    TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
    channel       TEXT NOT NULL CHECK (channel IN ('eyes', 'voice')),
    start_block   INTEGER NOT NULL,
    start_offset  INTEGER NOT NULL,
    end_block     INTEGER NOT NULL,
    end_offset    INTEGER NOT NULL,
    first_word    INTEGER NOT NULL,
    last_word     INTEGER NOT NULL,
    seconds       REAL NOT NULL,
    recorded_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now'))
) STRICT;
CREATE INDEX passages_read_session ON passages_read (session_id);

-- The note made by rules stays in `markdown`. The written one never replaces it.
CREATE TABLE notes (
    id               TEXT PRIMARY KEY NOT NULL,
    book_id          TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    session_id       TEXT NOT NULL UNIQUE REFERENCES sessions ON DELETE CASCADE,
    title            TEXT NOT NULL,
    file_name        TEXT NOT NULL,
    markdown         TEXT NOT NULL,
    created_at       TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    written_markdown TEXT,
    summary          TEXT,
    written_by       TEXT
) STRICT;
CREATE INDEX notes_book ON notes (book_id);

-- Sentences already translated, so that no sentence is translated twice.
CREATE TABLE translations (
    book_id       TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    target        TEXT NOT NULL,
    digest        TEXT NOT NULL,
    text          TEXT NOT NULL,
    made_by       TEXT NOT NULL DEFAULT 'local',
    PRIMARY KEY (book_id, target, digest)
) STRICT;

CREATE TABLE options (
    only_row        INTEGER PRIMARY KEY DEFAULT 1 CHECK (only_row = 1),
    translate_with  TEXT NOT NULL DEFAULT 'local',
    summarize_with  TEXT NOT NULL DEFAULT 'local'
) STRICT;
INSERT INTO options DEFAULT VALUES;

CREATE TABLE requests (
    id            TEXT PRIMARY KEY NOT NULL,
    book_id       TEXT NOT NULL REFERENCES books ON DELETE CASCADE,
    note_id       TEXT REFERENCES notes ON DELETE CASCADE,
    chapter       INTEGER,
    target        TEXT,
    sentences     TEXT,
    writer        TEXT NOT NULL,
    state         TEXT NOT NULL DEFAULT 'waiting'
                  CHECK (state IN ('waiting', 'working', 'done', 'failed')),
    problem       TEXT,
    cost          REAL,
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    changed_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00', 'now')),
    CHECK ((note_id IS NULL) <> (sentences IS NULL))
) STRICT;
CREATE INDEX requests_book ON requests (book_id);
-- Asking twice for the same thing would pay for it twice.
CREATE UNIQUE INDEX one_summary_at_a_time ON requests (note_id)
    WHERE state IN ('waiting', 'working');
CREATE UNIQUE INDEX one_translation_at_a_time ON requests (book_id, chapter, target)
    WHERE state IN ('waiting', 'working') AND note_id IS NULL;
