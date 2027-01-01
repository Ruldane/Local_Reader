"""The models themselves. Only the worker process loads them."""

import io
import re
import wave
from functools import cache
from pathlib import Path
from typing import Any

THREADS = 4
_BATCH = 16
_BEAM = 4


def speak(folder: str, text: str) -> bytes:
    """One WAV file. Speed is the business of whoever plays it."""
    output = io.BytesIO()
    with wave.open(output, "wb") as sound:
        _voice(folder).synthesize_wav(text, sound)
    return output.getvalue()


def translate(folder: str, sentences: list[str]) -> list[str]:
    """One translation per sentence. These models drop text when given two at once."""
    translator, source, target = _translator(folder)
    pieces = [source.encode(sentence, out_type=str) for sentence in sentences]
    results = translator.translate_batch(pieces, beam_size=_BEAM, max_batch_size=_BATCH)
    return [
        join_hyphens(sentence, target.decode(result.hypotheses[0]))
        for sentence, result in zip(sentences, results, strict=True)
    ]


def join_hyphens(source: str, translation: str) -> str:
    """The French model writes "quatre - vingt - dix". A real dash is in the source too."""
    if " - " in source:
        return translation
    return re.sub(r"(?<=\w) - (?=\w)", "-", translation)


@cache
def _voice(folder: str) -> Any:
    import json

    import onnxruntime
    from piper_tts import PiperConfig, PiperVoice

    model = Path(folder) / "voice.onnx"
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = THREADS
    session = onnxruntime.InferenceSession(
        str(model), sess_options=options, providers=["CPUExecutionProvider"]
    )
    settings = json.loads(model.with_suffix(".onnx.json").read_text(encoding="utf-8"))
    return PiperVoice(config=PiperConfig.from_dict(settings), session=session)


@cache
def _translator(folder: str) -> tuple[Any, Any, Any]:
    from ctranslate2 import Translator
    from sentencepiece import SentencePieceProcessor

    return (
        Translator(f"{folder}/model", compute_type="int8", intra_threads=THREADS),
        SentencePieceProcessor(f"{folder}/source.spm"),
        SentencePieceProcessor(f"{folder}/target.spm"),
    )
