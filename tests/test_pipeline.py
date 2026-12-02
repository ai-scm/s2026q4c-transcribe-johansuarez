import numpy as np

from transcriber.audio import AudioChunk
from transcriber.config import AudioConfig
from transcriber.pipeline import TranscriptionPipeline
from transcriber.whisper import TranscriptionSegment


class FakeTranscriber:
    def __init__(self):
        self.results = iter([
            [
                TranscriptionSegment(0.5, 1.5, "Primero"),
                TranscriptionSegment(2.1, 2.5, "Descartar"),
            ],
            [
                TranscriptionSegment(0.1, 0.5, "Descartar"),
                TranscriptionSegment(1.1, 2.0, "Segundo"),
            ],
        ])

    def transcribe(self, audio):
        yield from next(self.results)


def test_global_timestamps(monkeypatch):
    chunks = [
        AudioChunk(
            samples=np.zeros(16000 * 3, dtype=np.float32),
            start=0,
            core_start=0,
            core_end=2,
        ),
        AudioChunk(
            samples=np.zeros(16000 * 3, dtype=np.float32),
            start=1,
            core_start=2,
            core_end=4,
        ),
    ]

    monkeypatch.setattr(
        "transcriber.pipeline.iter_audio_chunks",
        lambda *args, **kwargs: (chunk for chunk in chunks),
    )

    pipeline = TranscriptionPipeline(
        transcriber=FakeTranscriber(),
        audio_config=AudioConfig(
            chunk_seconds=2,
            overlap_seconds=1,
        ),
    )

    segments = list(pipeline.transcribe("test.mp3"))

    assert len(segments) == 2

    assert segments[0] == TranscriptionSegment(
        0.5, 1.5, "Primero"
    )

    assert segments[1] == TranscriptionSegment(
        2.1, 3.0, "Segundo"
    )