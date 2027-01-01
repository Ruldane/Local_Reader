"""Sentences already translated, so that no sentence is translated twice."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute(
        """CREATE TABLE translations (
               book_id  uuid NOT NULL REFERENCES books ON DELETE CASCADE,
               target   text NOT NULL,
               digest   text NOT NULL,
               text     text NOT NULL,
               PRIMARY KEY (book_id, target, digest)
           )"""
    )


def downgrade() -> None:
    op.execute("DROP TABLE translations")
