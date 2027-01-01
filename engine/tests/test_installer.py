import hashlib
import io

import pytest

from engine.catalog import PACKS, File, Kind, Pack
from engine.installer import Installer, State

CONTENT = b"a very small voice" * 1000


def pack_of(content: bytes) -> Pack:
    file = File("voice.onnx", "https://x", len(content), hashlib.sha256(content).hexdigest())
    return Pack("tiny", Kind.VOICE, "Tiny", "en", None, "", (file,))


def install(tmp_path, arrives: bytes, prepare=lambda pack, folder: None) -> Installer:
    installer = Installer(tmp_path, prepare, lambda url: io.BytesIO(arrives))
    installer.install(pack_of(CONTENT)).join(5)
    return installer


def test_a_checked_pack_is_ready_and_stays_after_a_restart(tmp_path):
    pack = pack_of(CONTENT)
    assert install(tmp_path, CONTENT).progress(pack).state is State.READY
    restarted = Installer(tmp_path, lambda pack, folder: None)
    assert restarted.progress(pack).state is State.READY
    assert (restarted.folder(pack) / "voice.onnx").read_bytes() == CONTENT
    assert restarted.install(pack) is None, "installing twice downloads nothing"
    assert restarted.remove(pack)
    assert restarted.progress(pack).state is State.ABSENT
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("arrives", [CONTENT[:-1], CONTENT + b"!", b"b" + CONTENT[1:], b""])
def test_a_changed_download_is_never_kept(tmp_path, arrives):
    progress = install(tmp_path, arrives).progress(pack_of(CONTENT))
    assert progress.state is State.FAILED
    assert "not kept" in progress.problem
    assert list(tmp_path.iterdir()) == []


def test_a_pack_that_cannot_be_prepared_leaves_nothing(tmp_path):
    def fail(pack, folder):
        raise ValueError

    installer = install(tmp_path, CONTENT, fail)
    assert installer.progress(pack_of(CONTENT)).state is State.FAILED
    assert list(tmp_path.iterdir()) == []
    assert installer.install(pack_of(CONTENT)) is not None, "trying again is possible"


def test_the_catalog_is_pinned():
    for pack in PACKS.values():
        for file in pack.files:
            assert file.url.startswith("https://")
            assert len(file.sha256) == 64
