from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import numpy as np
from faster_whisper import WhisperModel

from transcriber.config import WhisperConfig


@dataclass(frozen=True)
class TranscriptionSegment:
    start: float
    end: float
    text: str


class WhisperTranscriber:
    def __init__(self, config: WhisperConfig):
        self.config = config

        self.model = WhisperModel(
            config.model,
            device=config.device,
            compute_type=config.compute_type,
            download_root=config.model_dir,
            local_files_only=config.local_files_only,
        )

    def transcribe(
        self,
        audio: str | Path | np.ndarray,
    ) -> Iterator[TranscriptionSegment]:

        if isinstance(audio, Path):
            audio = str(audio)

        segments, _ = self.model.transcribe(
            audio,
            language=self.config.language,
            beam_size=self.config.beam_size,
            task="transcribe",
            vad_filter=True,
        )

        for segment in segments:
            text = segment.text.strip()

            if not text:
                continue

            yield TranscriptionSegment(
                start=segment.start,
                end=segment.end,
                text=text,
            )