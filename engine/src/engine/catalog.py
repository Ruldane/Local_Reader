"""The packs a reader can install. Every file is pinned by address, size and fingerprint."""

from dataclasses import dataclass
from enum import StrEnum

_VOICES = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29"
)
_OPUS = "https://object.pouta.csc.fi/OPUS-MT-models"


class Kind(StrEnum):
    VOICE = "voice"
    TRANSLATION = "translation"


@dataclass(frozen=True)
class File:
    name: str
    url: str
    size: int
    sha256: str


@dataclass(frozen=True)
class Pack:
    id: str
    kind: Kind
    name: str
    language: str  # what the voice speaks, or what is translated
    target: str | None  # the language translations are written in
    credit: str
    files: tuple[File, ...]

    @property
    def download_size(self) -> int:
        return sum(file.size for file in self.files)


def _voice(path: str, model: tuple[int, str], settings: tuple[int, str]) -> tuple[File, ...]:
    return (
        File("voice.onnx", f"{_VOICES}/{path}", *model),
        File("voice.onnx.json", f"{_VOICES}/{path}.json", *settings),
    )


PACKS = {
    pack.id: pack
    for pack in (
        Pack(
            "voice-fr-siwis",
            Kind.VOICE,
            "Siwis",
            "fr",
            None,
            "Piper voice made from the SIWIS French Speech Synthesis Database, CC BY 4.0",
            _voice(
                "fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx",
                (63_221_984, "b1d946fd68d0347155fa59bce0a018924abbef3c1561181db45ca463d83963ef"),
                (6_369, "3b3efdbcdcae930c40d8255527170ec5c87bf05e510b67f53d75fd028df40f43"),
            ),
        ),
        Pack(
            "voice-en-ljspeech",
            Kind.VOICE,
            "LJ Speech",
            "en",
            None,
            "Piper voice made from the LJ Speech Dataset, public domain",
            _voice(
                "en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx",
                (63_531_379, "6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22"),
                (4_972, "141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860"),
            ),
        ),
        Pack(
            "translate-en-fr",
            Kind.TRANSLATION,
            "English to French",
            "en",
            "fr",
            "OPUS MT, by the Language Technology group of the University of Helsinki, CC BY 4.0",
            (
                File(
                    "opus.zip",
                    f"{_OPUS}/en-fr/opus-2020-02-26.zip",
                    278_401_790,
                    "fc0a109e336ccfe13a32d9f5a55cbb318bb917a0e7ecd1a6e2ea63ee0a6cb1b4",
                ),
            ),
        ),
        Pack(
            "translate-fr-en",
            Kind.TRANSLATION,
            "French to English",
            "fr",
            "en",
            "OPUS MT, by the Language Technology group of the University of Helsinki, CC BY 4.0",
            (
                File(
                    "opus.zip",
                    f"{_OPUS}/fr-en/opus-2020-02-26.zip",
                    278_218_856,
                    "508e16007f690a8342875a745a034bac592d35e33d535f02454ec3706c5672bd",
                ),
            ),
        ),
    )
}
