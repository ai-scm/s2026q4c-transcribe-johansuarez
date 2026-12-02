import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Generator

import numpy as np


SAMPLE_RATE = 16000
BYTES_PER_SAMPLE = 2


@dataclass(frozen=True)
class AudioChunk:
    samples: np.ndarray
    start: float
    core_start: float
    core_end: float

    @property
    def duration(self) -> float:
        return len(self.samples) / SAMPLE_RATE


def iter_audio_chunks(
    path: str | Path,
    chunk_seconds: int = 60,
    overlap_seconds: int = 2,
) -> Generator[AudioChunk, None, None]:

    if chunk_seconds <= 0:
        raise ValueError("La duración del bloque debe ser positiva")

    if not 0 <= overlap_seconds < chunk_seconds:
        raise ValueError("Solapamiento inválido")

    chunk_bytes = (
        chunk_seconds * SAMPLE_RATE * BYTES_PER_SAMPLE
    )

    overlap_bytes = (
        overlap_seconds * SAMPLE_RATE * BYTES_PER_SAMPLE
    )

    command = [
        "ffmpeg",
        "-nostdin",
        "-loglevel", "error",
        "-i", str(path),
        "-map", "0:a:0",
        "-vn",
        "-sn",
        "-dn",
        "-ac", "1",
        "-ar", str(SAMPLE_RATE),
        "-f", "s16le",
        "pipe:1",
    ]

    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
    )

    try:
        if process.stdout is None:
            raise RuntimeError("No se pudo abrir el pipe de audio")

        previous_tail = b""
        processed_samples = 0

        current = process.stdout.read(chunk_bytes)

        while current:
            following = process.stdout.read(chunk_bytes)

            next_head = following[:overlap_bytes]

            raw_audio = previous_tail + current + next_head

            samples = np.frombuffer(
                raw_audio,
                dtype="<i2",
            ).astype(np.float32)

            samples /= 32768.0

            core_samples = len(current) // BYTES_PER_SAMPLE

            left_samples = (
                len(previous_tail) // BYTES_PER_SAMPLE
            )

            yield AudioChunk(
                samples=samples,
                start=(
                    processed_samples - left_samples
                ) / SAMPLE_RATE,
                core_start=processed_samples / SAMPLE_RATE,
                core_end=(
                    processed_samples + core_samples
                ) / SAMPLE_RATE,
            )

            processed_samples += core_samples

            previous_tail = (
                current[-overlap_bytes:]
                if overlap_bytes
                else b""
            )

            current = following

        return_code = process.wait()

        if return_code != 0:
            raise RuntimeError(
                f"FFmpeg terminó con código {return_code}"
            )

    finally:
        if process.stdout is not None:
            process.stdout.close()

        if process.poll() is None:
            process.terminate()

            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()