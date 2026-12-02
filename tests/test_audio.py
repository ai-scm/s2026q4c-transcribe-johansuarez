import wave

import numpy as np
import pytest

from transcriber.audio import iter_audio_chunks


def test_audio_chunks_with_overlap(tmp_path):
    audio_path = tmp_path / "audio.wav"

    with wave.open(str(audio_path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(16000)
        file.writeframes(b"\x00\x00" * 16000 * 5)

    chunks = list(
        iter_audio_chunks(
            audio_path,
            chunk_seconds=2,
            overlap_seconds=1,
        )
    )

    assert len(chunks) == 3

    assert [c.start for c in chunks] == [0, 1, 3]
    assert [c.core_start for c in chunks] == [0, 2, 4]
    assert [c.core_end for c in chunks] == [2, 4, 5]
    assert [c.duration for c in chunks] == [3, 4, 2]

    for chunk in chunks:
        assert chunk.samples.dtype == np.float32
        assert np.all(chunk.samples == 0)


@pytest.mark.parametrize(
    "chunk_seconds,overlap_seconds",
    [
        (0, 0),
        (60, -1),
        (60, 60),
    ],
)
def test_invalid_audio_configuration(
    chunk_seconds,
    overlap_seconds,
):
    with pytest.raises(ValueError):
        next(
            iter_audio_chunks(
                "test.mp3",
                chunk_seconds=chunk_seconds,
                overlap_seconds=overlap_seconds,
            )
        )