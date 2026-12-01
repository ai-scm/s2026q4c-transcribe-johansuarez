from contextlib import closing
from pathlib import Path
from typing import Iterator

from transcriber.audio import iter_audio_chunks
from transcriber.config import AudioConfig
from transcriber.whisper import (
    TranscriptionSegment,
    WhisperTranscriber,
)


class TranscriptionPipeline:
    def __init__(
        self,
        transcriber: WhisperTranscriber,
        audio_config: AudioConfig,
    ):
        self.transcriber = transcriber
        self.audio_config = audio_config

    def transcribe(
        self,
        path: str | Path,
    ) -> Iterator[TranscriptionSegment]:

        last_end = 0.0

        chunks = iter_audio_chunks(
            path,
            chunk_seconds=self.audio_config.chunk_seconds,
            overlap_seconds=self.audio_config.overlap_seconds,
        )

        with closing(chunks):
            for chunk in chunks:
                for segment in self.transcriber.transcribe(
                    chunk.samples
                ):
                    start = chunk.start + max(
                        0.0, segment.start
                    )

                    end = chunk.start + min(
                        chunk.duration, segment.end
                    )

                    if end <= start:
                        continue

                    midpoint = (start + end) / 2

                    if not (
                        chunk.core_start
                        <= midpoint
                        < chunk.core_end
                    ):
                        continue

                    start = max(start, last_end)

                    if end <= start:
                        continue

                    last_end = end

                    yield TranscriptionSegment(
                        start=start,
                        end=end,
                        text=segment.text,
                    )