"""Markdown, HTML and Word files. Books and documents kept apart."""

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.execute("ALTER TABLE books DROP CONSTRAINT books_format_check")
    op.execute(
        "ALTER TABLE books ADD CONSTRAINT books_format_check "
        "CHECK (format IN ('epub', 'pdf', 'txt', 'md', 'html', 'docx'))"
    )
    op.execute(
        """ALTER TABLE books ADD COLUMN space text NOT NULL DEFAULT 'books'
               CHECK (space IN ('books', 'documents'));
           ALTER TABLE shelves ADD COLUMN space text NOT NULL DEFAULT 'books'
               CHECK (space IN ('books', 'documents'));
           DROP INDEX shelves_name;
           CREATE UNIQUE INDEX shelves_name ON shelves (space, lower(name))"""
    )


def downgrade() -> None:
    op.execute(
        """ALTER TABLE books DROP COLUMN space;
           ALTER TABLE shelves DROP COLUMN space;
           CREATE UNIQUE INDEX shelves_name ON shelves (lower(name))"""
    )
    op.execute("ALTER TABLE books DROP CONSTRAINT books_format_check")
    op.execute(
        "ALTER TABLE books ADD CONSTRAINT books_format_check "
        "CHECK (format IN ('epub', 'pdf', 'txt'))"
    )
