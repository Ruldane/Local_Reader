import pytest

from reader.adapters.drive import Drive
from reader.domain.errors import NotFound


@pytest.fixture
def place(tmp_path):
    for name in ("Books/Sea/ferry.EPUB", "notes.md", "photo.jpg", "sheet.gdoc", ".hidden/a.pdf"):
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"content")
    return tmp_path


def look(drive: Drive) -> list[str]:
    thread = drive.look()
    assert thread
    thread.join(10)
    assert not drive.is_looking
    return sorted(file.path.name for file in drive.files())


def test_it_finds_what_the_reader_can_open_in_every_folder(place):
    drive = Drive(find=lambda: [place])
    assert look(drive) == ["ferry.EPUB", "notes.md"]
    ferry = next(file for file in drive.files() if file.path.suffix == ".EPUB")
    assert ferry.folder == "Books/Sea"
    assert drive.file(ferry.id) == ferry


def test_looking_again_forgets_what_is_gone(place):
    drive = Drive([place], find=lambda: [])
    look(drive)
    gone = next(file for file in drive.files() if file.path.name == "notes.md")
    gone.path.unlink()
    assert look(drive) == ["ferry.EPUB"]
    with pytest.raises(NotFound):
        drive.file(gone.id)


def test_a_pc_without_drive(tmp_path):
    drive = Drive([tmp_path / "missing"], find=lambda: [])
    assert drive.places() == []
    assert look(drive) == []
