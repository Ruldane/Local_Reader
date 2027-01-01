from uuid import uuid4

import pytest

from reader.adapters.file_store import FileStore
from reader.domain.books import BookFormat
from reader.domain.errors import LibraryNotWritable


def test_a_library_that_refuses_files_says_so(tmp_path):
    source = tmp_path / "book.txt"
    source.write_text("A page.")
    (tmp_path / "books").write_text("not a folder")
    store = FileStore(tmp_path)
    with pytest.raises(LibraryNotWritable, match="cannot save"):
        store.keep(uuid4(), source, BookFormat.TEXT, [])
    with pytest.raises(LibraryNotWritable, match="cannot save"):
        store.restore(uuid4(), [])
